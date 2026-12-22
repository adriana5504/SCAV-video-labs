"""
Exercise 3 - Codec Wars benchmark.
Encodes a bounded clip with VP8, VP9, H.265, and AV1. Records both configured
and measured video bitrates, encode time, file size and mean VMAF.
"""

import argparse
import csv
import hashlib
import json
import logging
import subprocess
import time
from pathlib import Path

import matplotlib.pyplot as plt

TIMEOUT_SECONDS = 300
LOGGER = logging.getLogger(__name__)


def run_command(cmd, *, cwd=None, capture=False):
    LOGGER.info("%s", json.dumps({"cwd": str(cwd or Path.cwd()), "argv": cmd}))
    return subprocess.run(
        cmd, check=True, capture_output=capture, text=True, cwd=cwd,
        timeout=TIMEOUT_SECONDS,
    )


def probe(path, entries, *options):
    result = run_command(
        ["ffprobe", "-v", "error", *options, "-show_entries", entries,
         "-of", "json", str(path)],
        capture=True,
    )
    return json.loads(result.stdout)


def video_info(path):
    return probe(
        path, "stream=codec_name,width,height,avg_frame_rate,duration,nb_read_frames",
        "-select_streams", "v:0", "-count_frames",
    )["streams"][0]


# Base encoder flags aligned with server.py, with a video bitrate target.
def get_encoder_options(codec: str, bitrate: str) -> list[str]:
    options = {
        "vp8": [
            "-c:v", "libvpx",
            "-b:v", bitrate,
            "-deadline", "good",
            "-cpu-used", "4",
        ],
        "vp9": [
            "-c:v", "libvpx-vp9",
            "-b:v", bitrate,
            "-deadline", "good",
            "-cpu-used", "4",
        ],
        "h265": [
            "-c:v", "libx265",
            "-b:v", bitrate,
            "-preset", "fast",
            "-x265-params", "pools=2:frame-threads=2",
        ],
        "av1": [
            "-c:v", "libaom-av1",
            "-b:v", bitrate,
            "-cpu-used", "8",
        ],
    }
    return options[codec]


def run_ffmpeg_encode(
    reference_path: Path,
    output_path: Path,
    codec: str,
    bitrate: str,
) -> float:
    """Encode reference video with the given codec and return elapsed seconds."""
    if codec in ("vp8", "vp9"):
        container_flags = ["-f", "webm"]
    else:
        container_flags = ["-movflags", "+faststart", "-f", "mp4"]
        if codec == "h265":
            container_flags += ["-tag:v", "hvc1"]

    cmd = [
        "ffmpeg", "-y", "-nostdin", "-v", "error",
        "-i", str(reference_path),
        "-an",  # Video-only so audio size/bitrate does not skew the comparison
        "-pix_fmt", "yuv420p",
        "-threads", "2",
        *get_encoder_options(codec, bitrate),
        *container_flags,
        str(output_path),
    ]

    LOGGER.info("%s", json.dumps({"cwd": str(Path.cwd()), "argv": cmd}))
    start = time.perf_counter()
    subprocess.run(cmd, check=True, timeout=TIMEOUT_SECONDS)
    return time.perf_counter() - start


def compute_vmaf(distorted_path, reference_path, log_path, frame_count, frame_rate):
    """Compare corresponding frames and return their arithmetic mean VMAF."""
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-v", "error",
        "-i", str(distorted_path.resolve()),
        "-i", str(reference_path.resolve()),
        "-lavfi",
        f"[0:v]settb=1/({frame_rate}),setpts=N[d];[1:v]settb=1/({frame_rate}),setpts=N[r];"
        f"[d][r]libvmaf=log_fmt=json:log_path={log_path.name}:shortest=1",
        "-fps_mode", "passthrough", "-f", "null", "-",
    ]
    run_command(cmd, cwd=log_path.parent)

    data = json.loads(log_path.read_text(encoding="utf-8"))
    if len(data["frames"]) != frame_count:
        raise ValueError(f"{distorted_path.name}: expected {frame_count} VMAF frames")
    return float(data["pooled_metrics"]["vmaf"]["mean"])


def prepare_reference_clip(input_video: Path, ref_clip: Path, duration: int) -> None:
    """Cut the first `duration` seconds into a clean video-only MP4 reference."""
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-v", "error",
        "-i", str(input_video), "-map", "0:V:0",
        "-t", str(duration),
        "-an",
        "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
        "-c:v", "libx264", "-crf", "12", "-preset", "fast",
        "-pix_fmt", "yuv420p",
        str(ref_clip),
    ]
    run_command(cmd)


def measured_video_kbps(encoded_path, duration):
    packets = probe(encoded_path, "packet=size", "-select_streams", "v:0")["packets"]
    return sum(int(packet["size"]) for packet in packets) * 8 / duration / 1000


def encode_at_rate(reference, output, codec, target_kbps, duration, tolerance):
    """Return one timed encode, optionally calibrating its measured packet rate."""
    setting = target_kbps
    attempts = []
    for _ in range(8 if tolerance is not None else 1):
        elapsed = run_ffmpeg_encode(reference, output, codec, f"{setting}k")
        measured = measured_video_kbps(output, duration)
        attempts.append({"encoder_kbps": setting, "measured_kbps": measured, "seconds": elapsed})
        LOGGER.info("%s %s", codec, json.dumps(attempts[-1]))
        if tolerance is None or abs(measured / target_kbps - 1) <= tolerance:
            return elapsed, setting, measured, attempts
        below = [attempt for attempt in attempts if attempt["measured_kbps"] < target_kbps]
        above = [attempt for attempt in attempts if attempt["measured_kbps"] > target_kbps]
        if below and above:
            low = max(below, key=lambda a: a["measured_kbps"])
            high = min(above, key=lambda a: a["measured_kbps"])
            fraction = (target_kbps - low["measured_kbps"]) / (high["measured_kbps"] - low["measured_kbps"])
            setting = round(low["encoder_kbps"] + fraction * (high["encoder_kbps"] - low["encoder_kbps"]))
        else:
            setting = max(1, round(setting * target_kbps / measured))
    raise ValueError(f"{codec}: measured bitrate did not reach the requested tolerance. See commands.txt.")


def save_markdown_table(results, out_path, protocol):
    """Write a Markdown summary table for the README / deliverable."""
    lines = [
        f"## Codec Wars — {protocol}",
        "",
        "| Codec | Container | Encoder setting (kb/s) | Measured video (kb/s) | Encode time (s) | File size (MiB) | Mean VMAF |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in results:
        lines.append(
            f"| {r['codec'].upper()} | {r['container']} | "
            f"{r['encoder_kbps']} | {r['measured_kbps']:.2f} | "
            f"{r['encode_time_s']:.2f} | {r['file_size_mib']:.3f} | {r['vmaf']:.2f} |"
        )
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def save_csv(results: list[dict], out_path: Path) -> None:
    """Write raw benchmark data to CSV."""
    fieldnames = list(results[0])
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)


def generate_chart(results, out_path, protocol):
    """Create a 3-panel comparison chart: Encoding Time, File Size, and VMAF."""
    codecs = [r["codec"].upper() for r in results]
    times = [r["encode_time_s"] for r in results]
    sizes = [r["file_size_mib"] for r in results]
    vmafs = [r["vmaf"] for r in results]
    colors = ["#4C78A8", "#54A24B", "#F58518", "#E45756"]

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5))
    fig.suptitle(f"Codec Wars — {protocol}", fontsize=13, fontweight="bold")

    # 1. Encoding time
    axes[0].bar(codecs, times, color=colors)
    axes[0].set_title("Encoding Time (lower is faster)")
    axes[0].set_ylabel("Seconds")
    for i, val in enumerate(times):
        axes[0].text(i, val, f"{val:.1f}s", ha="center", va="bottom", fontsize=9)

    # 2. File size
    axes[1].bar(codecs, sizes, color=colors)
    axes[1].set_title("File Size")
    axes[1].set_ylabel("MiB")
    for i, val in enumerate(sizes):
        axes[1].text(i, val, f"{val:.2f}", ha="center", va="bottom", fontsize=9)

    # 3. VMAF quality
    axes[2].bar(codecs, vmafs, color=colors)
    axes[2].set_title("Quality (VMAF, higher is better)")
    axes[2].set_ylabel("VMAF (0-100)")
    axes[2].set_ylim(0, 100)
    for i, val in enumerate(vmafs):
        axes[2].text(i, val, f"{val:.2f}", ha="center", va="bottom", fontsize=9)

    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Codec Wars benchmark.")
    parser.add_argument("input", type=Path, help="Path to BBB source video.")
    parser.add_argument("--duration", type=int, default=20, help="Clip duration in seconds.")
    parser.add_argument("--bitrate", default="1000k", help="Target video bitrate, e.g. 1000k.")
    parser.add_argument("--match-rate", action="store_true", help="Calibrate measured video rates to within 3%%.")
    parser.add_argument("--out-dir", type=Path, default=Path("ex3_results"), help="Output folder.")
    args = parser.parse_args()
    try:
        target_kbps = int(args.bitrate.removesuffix("k"))
    except ValueError:
        parser.error("bitrate must be an integer in kb/s, e.g. 1000k")
    if target_kbps <= 0 or args.duration <= 0:
        parser.error("bitrate and duration must be positive")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=args.out_dir / "commands.txt", filemode="w", level=logging.INFO,
        format="%(message)s", encoding="utf-8",
    )
    ref_clip = args.out_dir / "bbb_reference.mp4"

    print(f"Preparing {args.duration}s reference clip...")
    prepare_reference_clip(args.input, ref_clip, args.duration)
    reference = video_info(ref_clip)
    duration = float(reference["duration"])
    frame_count = int(reference["nb_read_frames"])
    comparison = f"matched {target_kbps} kb/s (±3%)" if args.match_rate else f"common {target_kbps} kb/s setting"
    protocol = f"{duration:g} s video, {frame_count} frames, {comparison}"
    manifest = {
        "input": str(args.input),
        "source_sha256": hashlib.sha256(args.input.read_bytes()).hexdigest(),
        "ffmpeg": run_command(["ffmpeg", "-version"], capture=True).stdout.splitlines()[0],
        "reference_video": reference,
        "target_kbps": target_kbps,
        "match_rate_tolerance": 0.03 if args.match_rate else None,
        "attempts": {},
    }

    codecs = ["vp8", "vp9", "h265", "av1"]
    results = []

    for codec in codecs:
        container = "webm" if codec in ("vp8", "vp9") else "mp4"
        encoded_path = args.out_dir / f"bbb_{codec}.{container}"
        vmaf_log = args.out_dir / f"vmaf_{codec}.json"

        print(f"Encoding {codec.upper()} at {args.bitrate}...")
        elapsed, setting, measured, attempts = encode_at_rate(
            ref_clip, encoded_path, codec, target_kbps, duration, manifest["match_rate_tolerance"],
        )
        manifest["attempts"][codec] = attempts
        size = encoded_path.stat().st_size
        if int(video_info(encoded_path)["nb_read_frames"]) != frame_count:
            raise ValueError(f"{codec}: frame count differs from the reference")

        print(f"Computing VMAF for {codec.upper()}...")
        vmaf_score = compute_vmaf(
            encoded_path, ref_clip, vmaf_log, frame_count, reference["avg_frame_rate"],
        )

        results.append({
            "codec": codec,
            "container": container,
            "encode_time_s": round(elapsed, 2),
            "encoder_kbps": setting,
            "measured_kbps": round(measured, 2),
            "file_size_bytes": size,
            "file_size_mib": round(size / (1024 * 1024), 3),
            "vmaf": round(vmaf_score, 2),
        })
        print(
            f"  -> {codec.upper()}: {elapsed:.2f}s | {measured:.2f} kb/s | VMAF {vmaf_score:.2f}"
        )

    save_csv(results, args.out_dir / "results.csv")
    save_markdown_table(results, args.out_dir / "results.md", protocol)
    generate_chart(results, args.out_dir / "codec_wars_chart.png", protocol)
    (args.out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"\nDone! Results saved to {args.out_dir}/")


if __name__ == "__main__":
    main()
