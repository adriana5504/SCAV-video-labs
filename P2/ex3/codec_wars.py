"""
Exercise 3 - Codec Wars benchmark.
Encodes a 20s clip of Big Buck Bunny with VP8, VP9, H.265, and AV1
at the same target video bitrate, measures encoding time, file size,
and VMAF quality (via FFmpeg libvmaf), and outputs a table + chart.
"""

import argparse
import csv
import json
import subprocess
import time
from pathlib import Path

import matplotlib.pyplot as plt


# Base encoder flags aligned with server.py, adapted to constant target bitrate.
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

    start = time.perf_counter()
    subprocess.run(cmd, check=True)
    return time.perf_counter() - start


def compute_vmaf(distorted_path: Path, reference_path: Path, log_path: Path) -> float:
    """Run FFmpeg libvmaf and return the harmonic/mean VMAF score."""
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-v", "error",
        "-i", str(distorted_path),
        "-i", str(reference_path),
        "-lavfi", f"libvmaf=log_fmt=json:log_path={log_path.as_posix()}",
        "-f", "null", "-",
    ]
    subprocess.run(cmd, check=True)

    data = json.loads(log_path.read_text(encoding="utf-8"))
    return float(data["pooled_metrics"]["vmaf"]["mean"])


def prepare_reference_clip(input_video: Path, ref_clip: Path, duration: int) -> None:
    """Cut the first `duration` seconds into a clean video-only MP4 reference."""
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-v", "error",
        "-i", str(input_video),
        "-t", str(duration),
        "-an",
        "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
        "-c:v", "libx264", "-crf", "12", "-preset", "fast",
        "-pix_fmt", "yuv420p",
        str(ref_clip),
    ]
    subprocess.run(cmd, check=True)


def save_markdown_table(results: list[dict], out_path: Path, bitrate: str) -> None:
    """Write a Markdown summary table for the README / deliverable."""
    lines = [
        f"## Codec Wars Results (Target Video Bitrate: {bitrate})",
        "",
        "| Codec | Container | Encode Time (s) | File Size (MB) | VMAF Score |",
        "| :--- | :--- | ---: | ---: | ---: |",
    ]
    for r in results:
        lines.append(
            f"| {r['codec'].upper()} | {r['container']} | "
            f"{r['encode_time_s']:.2f} | {r['file_size_mb']:.2f} | {r['vmaf']:.2f} |"
        )
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def save_csv(results: list[dict], out_path: Path) -> None:
    """Write raw benchmark data to CSV."""
    fieldnames = ["codec", "container", "encode_time_s", "file_size_mb", "vmaf"]
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)


def generate_chart(results: list[dict], out_path: Path, bitrate: str) -> None:
    """Create a 3-panel comparison chart: Encoding Time, File Size, and VMAF."""
    codecs = [r["codec"].upper() for r in results]
    times = [r["encode_time_s"] for r in results]
    sizes = [r["file_size_mb"] for r in results]
    vmafs = [r["vmaf"] for r in results]
    colors = ["#4C78A8", "#54A24B", "#F58518", "#E45756"]

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5))
    fig.suptitle(f"Codec Wars (BBB 20s @ {bitrate})", fontsize=13, fontweight="bold")

    # 1. Encoding time
    axes[0].bar(codecs, times, color=colors)
    axes[0].set_title("Encoding Time (lower is faster)")
    axes[0].set_ylabel("Seconds")
    for i, val in enumerate(times):
        axes[0].text(i, val, f"{val:.1f}s", ha="center", va="bottom", fontsize=9)

    # 2. File size
    axes[1].bar(codecs, sizes, color=colors)
    axes[1].set_title("File Size (target same bitrate)")
    axes[1].set_ylabel("MB")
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
    parser.add_argument("--bitrate", type=str, default="1000k", help="Target video bitrate.")
    parser.add_argument("--out-dir", type=Path, default=Path("ex3_results"), help="Output folder.")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    ref_clip = args.out_dir / "bbb_ref_20s.mp4"

    print(f"Preparing {args.duration}s reference clip...")
    prepare_reference_clip(args.input, ref_clip, args.duration)

    codecs = ["vp8", "vp9", "h265", "av1"]
    results = []

    for codec in codecs:
        container = "webm" if codec in ("vp8", "vp9") else "mp4"
        encoded_path = args.out_dir / f"bbb_{codec}.{container}"
        vmaf_log = args.out_dir / f"vmaf_{codec}.json"

        print(f"Encoding {codec.upper()} at {args.bitrate}...")
        elapsed = run_ffmpeg_encode(ref_clip, encoded_path, codec, args.bitrate)
        size_mb = encoded_path.stat().st_size / (1024 * 1024)

        print(f"Computing VMAF for {codec.upper()}...")
        vmaf_score = compute_vmaf(encoded_path, ref_clip, vmaf_log)

        results.append({
            "codec": codec,
            "container": container,
            "encode_time_s": round(elapsed, 2),
            "file_size_mb": round(size_mb, 3),
            "vmaf": round(vmaf_score, 2),
        })
        print(
            f"  -> {codec.upper()}: {elapsed:.2f}s | {size_mb:.2f} MB | VMAF {vmaf_score:.2f}"
        )

    save_csv(results, args.out_dir / "results.csv")
    save_markdown_table(results, args.out_dir / "results.md", args.bitrate)
    generate_chart(results, args.out_dir / "codec_wars_chart.png", args.bitrate)
    print(f"\nDone! Results saved to {args.out_dir}/")


if __name__ == "__main__":
    main()