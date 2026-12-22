import json
import math
import os
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


CHROMA_FORMATS = {
    "4:4:4": "yuv444p",
    "4:2:2": "yuv422p",
    "4:2:0": "yuv420p",
    "4:1:1": "yuv411p",
}
VIDEO_ENCODER_OPTIONS = {
    "vp8": ["-c:v", "libvpx", "-crf", "30", "-b:v", "1M", "-deadline", "good", "-cpu-used", "4"],
    "vp9": ["-c:v", "libvpx-vp9", "-crf", "32", "-b:v", "0", "-deadline", "good", "-cpu-used", "4"],
    "h265": ["-c:v", "libx265", "-crf", "28", "-preset", "fast", "-x265-params", "pools=2:frame-threads=2"],
    "av1": ["-c:v", "libaom-av1", "-crf", "34", "-b:v", "0", "-cpu-used", "8"],
}
SHARED_ROOT = Path("/data").resolve()
MAX_JSON_BYTES = 64 * 1024
MAX_TARGET_SIZE_BYTES = 50_000_000
FFMPEG_TIMEOUT_SECONDS = 30
VIDEO_FFMPEG_TIMEOUT_SECONDS = 300
VIDEO_INFO_TIMEOUT_SECONDS = 60
VIDEO_PACKAGE_TIMEOUT_SECONDS = 300
VIDEO_MV_TIMEOUT_SECONDS = 300
VIDEO_THUMBNAIL_TIMEOUT_SECONDS = 60
WORKER_SLOTS = threading.BoundedSemaphore(value=4)


def shared_path(value, field_name):
    """Resolve a worker path and require it to remain inside the shared volume."""
    try:
        candidate = Path(value).resolve(strict=False)
        candidate.relative_to(SHARED_ROOT)
    except (TypeError, ValueError, OSError) as error:
        raise ValueError(f"{field_name} must be inside /data") from error
    return candidate


def resize_video(input_path: Path, width: int, height: int, output_path: Path, video_bitrate: str | None = None):
    """Resize video and preserve compatible audio streams.
    
    When video_bitrate is provided (e.g. '2500k'), target that bitrate
    with VBV constraints; otherwise fall back to CRF 23."""

    if video_bitrate:
        rate_control = [
            "-b:v", video_bitrate,
            "-maxrate", video_bitrate,
            "-bufsize", f"{int(video_bitrate[:-1]) * 2}{video_bitrate[-1]}"
            if video_bitrate[-1].lower() in ("k", "m")
            else video_bitrate,
        ]
    else:
        rate_control = ["-crf", "23"]

    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(input_path),
            "-map", "0:v:0", "-map", "0:a?",
            "-vf", f"scale={width}:{height}",
            "-c:v", "libx264", "-preset", "fast", *rate_control,
            "-pix_fmt", "yuv420p", "-c:a", "copy",
            "-movflags", "+faststart", str(output_path),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=VIDEO_FFMPEG_TIMEOUT_SECONDS,
    )


def chroma_subsampling_video(input_path: Path, mode: str, output_path: Path):
    """Re-encode a video using one of the supported YUV pixel formats."""
    formats = {
        "4:4:4": "yuv444p",
        "4:2:2": "yuv422p",
        "4:2:0": "yuv420p",
    }
    if mode not in formats:
        raise ValueError("Unsupported video chroma subsampling mode")
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(input_path),
            "-map", "0:v:0", "-map", "0:a?",
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-pix_fmt", formats[mode], "-c:a", "copy",
            "-movflags", "+faststart", str(output_path),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=VIDEO_FFMPEG_TIMEOUT_SECONDS,
    )


def probe_video_info(input_path: Path):
    """Run ffprobe and return JSON containing stream and frame metadata."""
    entries = (
        "format=format_name,duration,size,bit_rate:"
        "stream=index,codec_type,codec_name,profile,level,width,height,"
        "display_aspect_ratio,sample_aspect_ratio,pix_fmt,color_space,"
        "duration,bit_rate,avg_frame_rate,nb_frames,channels,channel_layout,"
        "sample_rate:"
        "frame=pict_type"
    )
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", entries, "-of", "json", str(input_path)],
        check=True,
        capture_output=True,
        text=True,
        timeout=VIDEO_INFO_TIMEOUT_SECONDS,
    )
    return json.loads(result.stdout)


def probe_video_gop(input_path: Path):
    """Return display-order frames and their associated encoded packet sizes."""
    result = subprocess.run(
        [
            "ffprobe", "-v", "error", "-protocol_whitelist", "file",
            "-select_streams", "V:0", "-show_entries",
            "frame=pict_type,pkt_size,key_frame,best_effort_timestamp_time",
            "-of", "json", str(input_path),
        ],
        check=True, capture_output=True, text=True, timeout=VIDEO_INFO_TIMEOUT_SECONDS,
    )
    frames = []
    for frame in json.loads(result.stdout).get("frames", []):
        size = frame.get("pkt_size")
        timestamp = frame.get("best_effort_timestamp_time")
        frames.append({
            "frame_index": len(frames),
            "frame_type": frame.get("pict_type"),
            "size_bytes": int(size) if size not in (None, "N/A") else None,
            "key_frame": frame.get("key_frame") == 1,
            "timestamp_seconds": float(timestamp) if timestamp not in (None, "N/A") else None,
        })
    if not frames:
        raise ValueError("No video frames found")
    return {"frame_count": len(frames), "frames": frames}


def probe_video_tracks(input_path: Path):
    """Run ffprobe for stream index, media type, and codec."""
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "stream=index,codec_type,codec_name",
            "-of", "json", str(input_path),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=VIDEO_INFO_TIMEOUT_SECONDS,
    )
    return json.loads(result.stdout)


def package_video_audio_tracks(input_path: Path, output_path: Path):
    """Mux copied video with AAC mono, MP3 stereo, and AC3 stereo tracks."""
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(input_path),
            "-map", "0:v:0", "-c:v", "copy",
            "-map", "0:a:0", "-c:a:0", "aac", "-ac:a:0", "1", "-b:a:0", "128k",
            "-map", "0:a:0", "-c:a:1", "libmp3lame", "-ac:a:1", "2", "-b:a:1", "96k",
            "-map", "0:a:0", "-c:a:2", "ac3", "-ac:a:2", "2", "-b:a:2", "192k",
            "-metadata:s:a:0", "title=AAC mono",
            "-metadata:s:a:1", "title=MP3 stereo (96 kb/s)",
            "-metadata:s:a:2", "title=AC3 stereo",
            "-movflags", "+faststart", str(output_path),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=VIDEO_PACKAGE_TIMEOUT_SECONDS,
    )


def convert_video(input_path: Path, codec: str, output_path: Path):
    """Transcode the first video stream and optional first audio stream."""
    if codec not in VIDEO_ENCODER_OPTIONS:
        raise ValueError(f"Unsupported output video codec: {codec}")

    try:
        probe = subprocess.run(
            [
                "ffprobe", "-v", "error", "-protocol_whitelist", "file",
                "-select_streams", "V:0", "-show_entries", "stream=index",
                "-of", "json", str(input_path),
            ],
            check=True, capture_output=True, text=True, timeout=FFMPEG_TIMEOUT_SECONDS,
        )
    except subprocess.CalledProcessError as error:
        raise ValueError("Unreadable or unsupported input video") from error
    if not json.loads(probe.stdout).get("streams"):
        raise ValueError("The upload has no video stream")

    if codec in ("vp8", "vp9"):
        container_options = ["-c:a", "libopus", "-f", "webm"]
    else:
        container_options = ["-c:a", "aac", "-movflags", "+faststart", "-f", "mp4"]
        if codec == "h265":
            container_options += ["-tag:v", "hvc1"]

    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-nostdin", "-y", "-xerror",
            "-protocol_whitelist", "file", "-threads", "2", "-i", str(input_path),
            "-map", "0:V:0", "-map", "0:a:0?",
            "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-pix_fmt", "yuv420p",
            "-threads", "2", *VIDEO_ENCODER_OPTIONS[codec],
            "-b:a", "128k", "-ac", "2", *container_options, str(output_path),
        ],
        check=True, capture_output=True, text=True, timeout=VIDEO_FFMPEG_TIMEOUT_SECONDS,
    )


def extract_video_thumbnail(input_path: Path, timestamp: float, image_format: str, output_path: Path):
    """Extract one frame at the requested time as a JPEG or PNG image."""
    if not math.isfinite(timestamp) or timestamp < 0:
        raise ValueError("Timestamp must be a finite non-negative number")
    if image_format not in {"jpg", "png"}:
        raise ValueError("Unsupported thumbnail format")

    try:
        probe = subprocess.run(
            [
                "ffprobe", "-v", "error", "-protocol_whitelist", "file",
                "-select_streams", "V:0", "-show_entries", "stream=index",
                "-of", "json", str(input_path),
            ],
            check=True, capture_output=True, text=True,
            timeout=VIDEO_THUMBNAIL_TIMEOUT_SECONDS,
        )
    except subprocess.CalledProcessError as error:
        raise ValueError("Unreadable or unsupported input video") from error
    if not json.loads(probe.stdout).get("streams"):
        raise ValueError("The upload has no video stream")

    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-nostdin", "-y", "-protocol_whitelist", "file",
            "-i", str(input_path), "-ss", str(timestamp),
            "-map", "0:V:0", "-frames:v", "1", "-f", "image2",
            str(output_path),
        ],
        check=True, capture_output=True, text=True,
        timeout=VIDEO_THUMBNAIL_TIMEOUT_SECONDS,
    )


def render_video_histogram(input_path: Path, output_path: Path):
    """Draw the Y, Cb, and Cr distributions in three stacked panels."""
    subprocess.run(
        [
            "ffmpeg", "-y", "-protocol_whitelist", "file",
            "-i", str(input_path), "-map", "0:v:0", "-an",
            "-vf", "format=yuv420p,histogram=display_mode=stack:components=7:"
            "level_height=128:scale_height=12,setsar=1",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(output_path),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=VIDEO_FFMPEG_TIMEOUT_SECONDS,
    )


def visualize_macroblocks_motion(input_path: Path, output_path: Path):
    """Render motion vectors and codec block boundaries with codecview."""
    subprocess.run(
        [
            "ffmpeg", "-y", "-flags2", "+export_mvs",
            "-export_side_data", "+venc_params", "-i", str(input_path),
            "-map", "0:v:0", "-map", "0:a?",
            "-vf", "codecview=mv=pf+bf+bb:block=1",
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-pix_fmt", "yuv420p", "-c:a", "copy",
            "-movflags", "+faststart", str(output_path),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=VIDEO_MV_TIMEOUT_SECONDS,
    )

def compute_ffmpeg_metrics(compressed_path: str, original_path: str):
    res = subprocess.run(
        [
            "ffmpeg",
            "-i", compressed_path,
            "-i", original_path,
            "-lavfi", "[0:v][1:v]psnr;[0:v][1:v]ssim",
            "-f", "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=FFMPEG_TIMEOUT_SECONDS,
    )
    psnr_avg = None
    ssim_all = None
    for line in res.stderr.splitlines():
        if "Parsed_psnr" in line and "average:" in line:
            val = line.split("average:")[1].split()[0]
            psnr_avg = None if val == "inf" else round(float(val), 4)
        if "Parsed_ssim" in line and "All:" in line:
            ssim_all = round(float(line.split("All:")[1].split()[0]), 4)
    return psnr_avg, ssim_all


def run_codec_battle(input_path: str, target_size_bytes: int, work_dir: Path):
    # 1. Search best JPEG -q:v (2 = best quality/largest, 31 = lowest quality/smallest)
    best_jpg = work_dir / "best.jpg"
    temp_jpg = work_dir / "temp.jpg"
    best_jpg_diff = float("inf")
    best_qv = 2

    for qv in range(2, 32):
        res = subprocess.run(
            ["ffmpeg", "-y", "-i", input_path, "-frames:v", "1", "-q:v", str(qv), str(temp_jpg)],
            capture_output=True,
            text=True,
            timeout=FFMPEG_TIMEOUT_SECONDS,
        )
        if res.returncode == 0 and temp_jpg.exists():
            size = os.path.getsize(temp_jpg)
            diff = abs(size - target_size_bytes)
            if diff < best_jpg_diff:
                best_jpg_diff = diff
                best_qv = qv
                os.replace(temp_jpg, best_jpg)

    if temp_jpg.exists():
        temp_jpg.unlink()
    if not best_jpg.exists():
        raise RuntimeError("FFmpeg failed to encode JPEG at any quality level.")

    jpeg_size = os.path.getsize(best_jpg)
    jpeg_psnr, jpeg_ssim = compute_ffmpeg_metrics(str(best_jpg), input_path)

    # 2. Search best JPEG2000 (libopenjpeg) -compression_level closest to target_size_bytes
    best_jp2 = work_dir / "best.jp2"
    temp_jp2 = work_dir / "temp.jp2"
    best_jp2_diff = float("inf")
    best_lvl = 1
    last_jp2_err = ""

    candidate_levels = [1, 2, 4, 6, 8, 10, 15, 20, 30, 40, 50, 60, 80, 100, 120, 140, 160, 180, 200]
    for lvl in candidate_levels:
        res = subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", input_path,
                "-frames:v", "1",
                "-c:v", "libopenjpeg",
                "-pix_fmt", "rgb24",
                "-compression_level", str(lvl),
                str(temp_jp2),
            ],
            capture_output=True,
            text=True,
            timeout=FFMPEG_TIMEOUT_SECONDS,
        )
        if res.returncode == 0 and temp_jp2.exists():
            size = os.path.getsize(temp_jp2)
            diff = abs(size - target_size_bytes)
            if diff < best_jp2_diff:
                best_jp2_diff = diff
                best_lvl = lvl
                os.replace(temp_jp2, best_jp2)
        else:
            last_jp2_err = res.stderr

    if temp_jp2.exists():
        temp_jp2.unlink()
    if not best_jp2.exists():
        raise RuntimeError(f"FFmpeg failed to encode JPEG2000 (libopenjpeg): {last_jp2_err}")

    jp2_size = os.path.getsize(best_jp2)
    jp2_psnr, jp2_ssim = compute_ffmpeg_metrics(str(best_jp2), input_path)

    return {
        "target_size_bytes": target_size_bytes,
        "jpeg": {
            "q_v": best_qv,
            "actual_size_bytes": jpeg_size,
            "psnr_db": jpeg_psnr,
            "ssim": jpeg_ssim,
        },
        "jpeg2000": {
            "compression_level": best_lvl,
            "actual_size_bytes": jp2_size,
            "psnr_db": jp2_psnr,
            "ssim": jp2_ssim,
        },
    }

# This is a simple HTTP server that handles FFmpeg operations for image processing.
class FFmpegHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if not WORKER_SLOTS.acquire(timeout=0.1):
            self._send_json(429, {"detail": "Too many FFmpeg jobs; retry later"})
            return
        try:
            self._handle_post()
        finally:
            WORKER_SLOTS.release()

    def _handle_post(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            self._send_json(400, {"detail": "Invalid Content-Length header"})
            return
        if length < 0 or length > MAX_JSON_BYTES:
            self._send_json(413, {"detail": "Worker request is too large"})
            return

        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            if self.path == "/resize":
                width = int(data["width"])
                height = int(data["height"])
                if width <= 0 or height <= 0 or width * height > 20_000_000:
                    self._send_json(400, {"detail": "Invalid resize dimensions"})
                    return
                input_path = shared_path(data["input_path"], "input_path")
                output_path = shared_path(data["output_path"], "output_path")
                subprocess.run(
                    [
                        "ffmpeg", "-y",
                        "-i", str(input_path),
                        "-vf", f"scale={width}:{height}",
                        "-frames:v", "1",
                        str(output_path),
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                    timeout=FFMPEG_TIMEOUT_SECONDS,
                )
                self._send_json(200, {"status": "ok", "output_path": str(output_path)})

            elif self.path == "/video/resize":
                width = int(data["width"])
                height = int(data["height"])
                if width <= 0 or height <= 0 or width % 2 or height % 2 or width * height > 20_000_000:
                    self._send_json(400, {"detail": "Video dimensions must be positive even numbers within the limit"})
                    return
                input_path = shared_path(data["input_path"], "input_path")
                output_path = shared_path(data["output_path"], "output_path")
                video_bitrate = data.get("video_bitrate")
                resize_video(input_path, width, height, output_path, video_bitrate)
                self._send_json(200, {"status": "ok", "output_path": str(output_path)})

            elif self.path == "/video/chroma":
                mode = data["mode"]
                if mode not in {"4:4:4", "4:2:2", "4:2:0"}:
                    self._send_json(400, {"detail": "Unsupported video chroma mode"})
                    return
                input_path = shared_path(data["input_path"], "input_path")
                output_path = shared_path(data["output_path"], "output_path")
                chroma_subsampling_video(input_path, mode, output_path)
                self._send_json(200, {"status": "ok", "output_path": str(output_path)})

            elif self.path == "/video/info":
                input_path = shared_path(data["input_path"], "input_path")
                self._send_json(200, probe_video_info(input_path))

            elif self.path == "/video/package":
                input_path = shared_path(data["input_path"], "input_path")
                output_path = shared_path(data["output_path"], "output_path")
                package_video_audio_tracks(input_path, output_path)
                self._send_json(200, {"status": "ok", "output_path": str(output_path)})

            elif self.path == "/video/gop":
                input_path = shared_path(data["input_path"], "input_path")
                self._send_json(200, probe_video_gop(input_path))

            elif self.path == "/video/tracks":
                input_path = shared_path(data["input_path"], "input_path")
                self._send_json(200, probe_video_tracks(input_path))

            elif self.path == "/video/macroblocks":
                input_path = shared_path(data["input_path"], "input_path")
                output_path = shared_path(data["output_path"], "output_path")
                visualize_macroblocks_motion(input_path, output_path)
                self._send_json(200, {"status": "ok", "output_path": str(output_path)})

            elif self.path == "/video/convert":
                input_path = shared_path(data["input_path"], "input_path")
                output_path = shared_path(data["output_path"], "output_path")
                convert_video(input_path, data["codec"], output_path)
                self._send_json(200, {"status": "ok"})

            elif self.path == "/video/thumbnail":
                timestamp = float(data["timestamp"])
                image_format = data["format"]
                if not math.isfinite(timestamp) or timestamp < 0:
                    self._send_json(400, {"detail": "Timestamp must be a finite non-negative number"})
                    return
                if image_format not in {"jpg", "png"}:
                    self._send_json(400, {"detail": "Unsupported thumbnail format"})
                    return
                input_path = shared_path(data["input_path"], "input_path")
                output_path = shared_path(data["output_path"], "output_path")
                extract_video_thumbnail(input_path, timestamp, image_format, output_path)
                self._send_json(200, {"status": "ok"})

            elif self.path == "/video/histogram":
                input_path = shared_path(data["input_path"], "input_path")
                output_path = shared_path(data["output_path"], "output_path")
                render_video_histogram(input_path, output_path)
                self._send_json(200, {"status": "ok", "output_path": str(output_path)})

            elif self.path == "/chroma":
                mode = data["mode"]
                if mode not in CHROMA_FORMATS:
                    self._send_json(400, {"detail": "Unsupported chroma mode"})
                    return

                pix_fmt = CHROMA_FORMATS[mode]
                input_path = shared_path(data["input_path"], "input_path")
                output_path = shared_path(data["output_path"], "output_path")

                probe = subprocess.run(
                    [
                        "ffprobe", "-v", "error",
                        "-select_streams", "v:0",
                        "-show_entries", "stream=width,height",
                        "-of", "json",
                        str(input_path),
                    ],
                    capture_output=True,
                    text=True,
                    check=True,
                    timeout=FFMPEG_TIMEOUT_SECONDS,
                )
                info = json.loads(probe.stdout)
                width = info["streams"][0]["width"]
                height = info["streams"][0]["height"]
                if width <= 0 or height <= 0 or width * height > 20_000_000:
                    self._send_json(413, {"detail": "Input image is too large"})
                    return

                with tempfile.TemporaryDirectory() as tmp_dir:
                    raw_path = str(Path(tmp_dir) / "image.yuv")
                    subprocess.run(
                        ["ffmpeg", "-y", "-i", str(input_path), "-frames:v", "1", "-pix_fmt", pix_fmt, "-f", "rawvideo", raw_path],
                        check=True, capture_output=True, text=True,
                        timeout=FFMPEG_TIMEOUT_SECONDS,
                    )
                    subprocess.run(
                        ["ffmpeg", "-y", "-f", "rawvideo", "-pixel_format", pix_fmt, "-video_size", f"{width}x{height}", "-i", raw_path, "-frames:v", "1", str(output_path)],
                        check=True, capture_output=True, text=True,
                        timeout=FFMPEG_TIMEOUT_SECONDS,
                    )

                self._send_json(200, {"status": "ok", "output_path": str(output_path)})

            elif self.path == "/battle":
                input_path = shared_path(data["input_path"], "input_path")
                target_size_bytes = int(data["target_size_bytes"])
                if target_size_bytes <= 0 or target_size_bytes > MAX_TARGET_SIZE_BYTES:
                    self._send_json(400, {"detail": "Invalid target size"})
                    return
                result = run_codec_battle(str(input_path), target_size_bytes, input_path.parent)
                self._send_json(200, result)

            else:
                self._send_json(404, {"detail": "Endpoint not found"})

        except subprocess.TimeoutExpired as exc:
            self._send_json(504, {"detail": f"FFmpeg timed out: {exc}"})
        except (KeyError, TypeError, ValueError) as error:
            self._send_json(400, {"detail": f"Invalid worker request: {error}"})
        except subprocess.CalledProcessError as exc:
            self._send_json(500, {"detail": exc.stderr or str(exc)})
        except Exception as error:
            self._send_json(500, {"detail": str(error)})


if __name__ == "__main__":
    from http.server import ThreadingHTTPServer

    server = ThreadingHTTPServer(("0.0.0.0", 8001), FFmpegHandler) #Port 8001 is used for the FFmpeg worker service
    print("FFmpeg worker listening on port 8001...")
    server.serve_forever()
