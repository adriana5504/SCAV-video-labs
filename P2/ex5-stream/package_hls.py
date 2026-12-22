# Exercise 5 - Package the three-rung encoding ladder as HLS.

import argparse
import subprocess
from pathlib import Path

RUNGS = [
    {"name": "720p", "width": 1280, "height": 720, "bandwidth": 2_500_000},
    {"name": "480p", "width": 854, "height": 480, "bandwidth": 1_000_000},
    {"name": "360p", "width": 640, "height": 360, "bandwidth": 600_000},
]


def package_rung_to_hls(input_mp4: Path, out_dir: Path, segment_time: int) -> None:
    """Remux an MP4 rendition into an HLS playlist and .ts segments."""
    out_dir.mkdir(parents=True, exist_ok=True)
    playlist = out_dir / "index.m3u8"
    segment_pattern = out_dir / "seg_%03d.ts"

    cmd = [
        "ffmpeg", "-y", "-nostdin", "-v", "error",
        "-i", str(input_mp4),
        "-c", "copy",
        "-start_number", "0",
        "-hls_time", str(segment_time),
        "-hls_list_size", "0",
        "-hls_playlist_type", "vod",
        "-hls_flags", "independent_segments",
        "-hls_segment_filename", str(segment_pattern),
        "-f", "hls",
        str(playlist),
    ]
    subprocess.run(cmd, check=True, timeout=300)


def write_master_playlist(out_root: Path, available_rungs: list[dict]) -> None:
    """Generate master.m3u8 referencing every rendition playlist."""
    lines = ["#EXTM3U", "#EXT-X-VERSION:3"]
    for rung in available_rungs:
        lines.append(
            f"#EXT-X-STREAM-INF:BANDWIDTH={rung['bandwidth']},"
            f"RESOLUTION={rung['width']}x{rung['height']}"
        )
        lines.append(f"{rung['name']}/index.m3u8")
    (out_root / "master.m3u8").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Package MP4 ladder into HLS.")
    parser.add_argument("input_dir", type=Path, help="Folder with the bbb_720p.mp4, bbb_480p.mp4 and bbb_360p.mp4 files.")
    parser.add_argument("--out-dir", type=Path, default=Path("P2/ex5-stream/hls"))
    parser.add_argument("--segment-time", type=int, default=4)
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    available = []

    for rung in RUNGS:
        src = args.input_dir / f"bbb_{rung['name']}.mp4"
        if not src.is_file():
            print(f"Skipping {rung['name']} (not found: {src})")
            continue
        print(f"Packaging {rung['name']}...")
        package_rung_to_hls(src, args.out_dir / rung["name"], args.segment_time)
        available.append(rung)

    if not available:
        raise SystemExit("No ladder MP4 files found.")

    write_master_playlist(args.out_dir, available)
    print(f"Done! Master playlist ready at {args.out_dir / 'master.m3u8'}")


if __name__ == "__main__":
    main()
