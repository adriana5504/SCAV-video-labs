"""Verify the BBB packaging and track inspection routes on a running P2 API."""

import argparse
import json
import sys
import tempfile
from pathlib import Path

import httpx


EXPECTED_TRACKS = [
    {"index": 0, "type": "video", "codec": "h264"},
    {"index": 1, "type": "audio", "codec": "aac"},
    {"index": 2, "type": "audio", "codec": "mp3"},
    {"index": 3, "type": "audio", "codec": "ac3"},
]


def check_package(base_url: str, source: Path) -> dict:
    timeout = httpx.Timeout(310.0, connect=5.0)
    with httpx.Client(base_url=base_url, timeout=timeout) as client:
        health = client.get("/health")
        health.raise_for_status()
        if health.json().get("status") != "ok":
            raise ValueError(f"Unexpected health response: {health.text}")

        with source.open("rb") as upload, tempfile.TemporaryFile() as packaged:
            files = {"file": (source.name, upload, "video/mp4")}
            with client.stream("POST", "/video/package", files=files) as response:
                response.raise_for_status()
                content_type = response.headers.get("content-type", "").split(";")[0]
                if content_type != "video/mp4":
                    raise ValueError(f"Expected an MP4 response, got {content_type!r}")
                for chunk in response.iter_bytes():
                    packaged.write(chunk)

            size = packaged.tell()
            packaged.seek(0)
            response = client.post(
                "/video/tracks",
                files={"file": ("bbb_4tracks.mp4", packaged, "video/mp4")},
            )
            response.raise_for_status()
            tracks = response.json()

    if tracks.get("track_count") != len(EXPECTED_TRACKS) or tracks.get("tracks") != EXPECTED_TRACKS:
        raise ValueError(f"Unexpected packaged track layout: {tracks}")
    return {"status": "ok", "package_bytes": size, **tracks}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8002")
    parser.add_argument(
        "--input", type=Path, default=Path(__file__).parent / "video" / "BigBuckBunny.mp4"
    )
    args = parser.parse_args()
    if not args.input.is_file():
        parser.error(f"BBB input not found: {args.input}")

    try:
        result = check_package(args.base_url, args.input)
    except (httpx.HTTPError, OSError, ValueError) as error:
        print(f"P2 smoke check failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
