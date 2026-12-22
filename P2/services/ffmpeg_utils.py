import subprocess
import tempfile
import json
from pathlib import Path
import httpx
import os

FFMPEG_TIMEOUT_SECONDS = 30
VIDEO_FFMPEG_TIMEOUT_SECONDS = 300
VIDEO_INFO_TIMEOUT_SECONDS = 60
VIDEO_PACKAGE_TIMEOUT_SECONDS = 300
VIDEO_MV_TIMEOUT_SECONDS = 300
VIDEO_THUMBNAIL_TIMEOUT_SECONDS = 60


def _fraction_to_float(value):
    if value in (None, "", "0/0"):
        return None
    try:
        if isinstance(value, str) and "/" in value:
            numerator, denominator = value.split("/", 1)
            if float(denominator) == 0:
                return None
            return round(float(numerator) / float(denominator), 6)
        return round(float(value), 6)
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def normalize_video_probe(probe):
    """Return useful container, stream, and frame metadata from ffprobe JSON.

    The original S2 response shape is preserved for the fields it exposed.
    Additional fields are included when ffprobe supplied them so older callers
    that use small mocked probes continue to work.
    """
    streams = probe.get("streams", [])
    video_stream = next((stream for stream in streams if stream.get("codec_type") == "video"), {})
    audio_stream = next((stream for stream in streams if stream.get("codec_type") == "audio"), {})
    frame_types = [
        frame["pict_type"]
        for frame in probe.get("frames", [])
        if frame.get("pict_type")
    ]

    def as_float(value):
        try:
            return round(float(value), 6) if value is not None else None
        except (TypeError, ValueError):
            return None

    def as_int(value):
        try:
            return int(value) if value is not None else None
        except (TypeError, ValueError):
            return None

    container = {"format_name": probe.get("format", {}).get("format_name")}
    format_data = probe.get("format", {})
    for key in ("duration", "size", "bit_rate"):
        if format_data.get(key) is not None:
            container[key] = as_float(format_data[key]) if key == "duration" else as_int(format_data[key])

    video = {
            "codec_name": video_stream.get("codec_name"),
            "profile": video_stream.get("profile"),
            "level": as_int(video_stream.get("level")),
            "displayed_aspect_ratio": video_stream.get("display_aspect_ratio"),
            "pix_fmt": video_stream.get("pix_fmt"),
            "color_space": video_stream.get("color_space"),
            "duration": as_float(video_stream.get("duration")),
            "bit_rate": as_int(video_stream.get("bit_rate")),
            "fps": _fraction_to_float(video_stream.get("avg_frame_rate")),
    }
    for key in ("width", "height", "sample_aspect_ratio", "nb_frames"):
        if video_stream.get(key) is not None:
            video[key] = as_int(video_stream[key]) if key in {"width", "height", "nb_frames"} else video_stream[key]

    audio = {"codec_name": audio_stream.get("codec_name")}
    for key in ("channels", "channel_layout", "sample_rate", "profile", "bit_rate", "duration"):
        if audio_stream.get(key) is not None:
            if key in {"channels", "sample_rate", "bit_rate"}:
                audio[key] = as_int(audio_stream[key])
            elif key == "duration":
                audio[key] = as_float(audio_stream[key])
            else:
                audio[key] = audio_stream[key]

    tracks = []
    for stream in streams:
        track = {
            "index": stream.get("index"),
            "type": stream.get("codec_type"),
            "codec_name": stream.get("codec_name"),
            "profile": stream.get("profile"),
            "bit_rate": as_int(stream.get("bit_rate")),
            "duration": as_float(stream.get("duration")),
        }
        if stream.get("codec_type") == "video":
            track.update({"width": as_int(stream.get("width")), "height": as_int(stream.get("height"))})
        if stream.get("codec_type") == "audio":
            track.update({
                "channels": as_int(stream.get("channels")),
                "channel_layout": stream.get("channel_layout"),
                "sample_rate": as_int(stream.get("sample_rate")),
            })
        tracks.append(track)

    return {
        "container": container,
        "video": video,
        "audio": audio,
        "frames": {
            "pict_type": frame_types,
        },
        "tracks": tracks,
    }


def normalize_track_probe(probe):
    """Return a count and the type/codec of every media stream."""
    tracks = [
        {
            "index": stream.get("index"),
            "type": stream.get("codec_type"),
            "codec": stream.get("codec_name"),
        }
        for stream in probe.get("streams", [])
    ]
    return {"track_count": len(tracks), "tracks": tracks}

class FFmpegUtils:
    def __init__(self):
        # When running with docker-compose, this points to http://ffmpeg:8001
        self.service_url = os.getenv("FFMPEG_SERVICE_URL")

    # (Exercise 4)
    # Chat suggested us to change our previous implementation to this:
    def resize(self, input_path, width, height, output_path):
        if self.service_url:
            response = httpx.post(
                f"{self.service_url}/resize",
                json={
                    "input_path": str(input_path),
                    "width": width,
                    "height": height,
                    "output_path": str(output_path),
                },
                timeout=30.0,
            )
            response.raise_for_status()
            return str(output_path)

        subprocess.run(
            [
                "ffmpeg",
                "-y",       #allows FFmpeg to overwrite an existing output file without asking for confirmation
                "-i", str(input_path),
                "-vf", f"scale={width}:{height}",
                "-frames:v", "1",   #processes one image frame
                str(output_path)    #makes it convenient for the endpoint to know where the processed image is saved
            ],
            check=True,  # raises if FFmpeg exits unsuccessfully
            timeout=FFMPEG_TIMEOUT_SECONDS,
        )

        return str(output_path)


    def resize_video(
        self,
        input_path: Path,
        width: int,
        height: int,
        output_path: Path,
        video_bitrate: str | None = None,
    ):
        """Resize a video, optionally applying a target video bitrate."""
        payload = {
            "input_path": str(input_path),
            "width": int(width),
            "height": int(height),
            "output_path": str(output_path),
        }
        if video_bitrate is not None:
            payload["video_bitrate"] = video_bitrate

        if self.service_url:
            response = httpx.post(
                f"{self.service_url}/video/resize",
                json=payload,
                timeout=VIDEO_FFMPEG_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            return str(output_path)

        if video_bitrate:
            rate_control = [
                "-b:v", video_bitrate,
                "-maxrate", video_bitrate,
                "-bufsize", (
                    f"{int(video_bitrate[:-1]) * 2}{video_bitrate[-1]}"
                    if video_bitrate[-1].lower() in ("k", "m")
                    else video_bitrate
                ),
            ]
        else:
            rate_control = ["-crf", "23"]

        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(input_path),
                "-map", "0:v:0", "-map", "0:a?",
                "-vf", f"scale={int(width)}:{int(height)}",
                "-c:v", "libx264", "-preset", "fast", *rate_control,
                "-pix_fmt", "yuv420p", "-c:a", "copy",
                "-movflags", "+faststart", str(output_path),
            ],
            check=True,
            timeout=VIDEO_FFMPEG_TIMEOUT_SECONDS,
        )
        return str(output_path)

    def chroma_subsampling_video(self, input_path, mode, output_path):
        """Re-encode a video with the requested YUV chroma subsampling."""
        formats = {
            "4:4:4": "yuv444p",
            "4:2:2": "yuv422p",
            "4:2:0": "yuv420p",
        }
        if mode not in formats:
            raise ValueError("Unsupported video chroma subsampling mode")
        pixel_format = formats[mode]

        if self.service_url:
            response = httpx.post(
                f"{self.service_url}/video/chroma",
                json={
                    "input_path": str(input_path),
                    "mode": mode,
                    "output_path": str(output_path),
                },
                timeout=VIDEO_FFMPEG_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            return str(output_path)

        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(input_path),
                "-map", "0:v:0", "-map", "0:a?",
                "-c:v", "libx264", "-preset", "fast", "-crf", "23",
                "-pix_fmt", pixel_format, "-c:a", "copy",
                "-movflags", "+faststart", str(output_path),
            ],
            check=True,
            timeout=VIDEO_FFMPEG_TIMEOUT_SECONDS,
        )
        return str(output_path)


    def probe_video_info(self, input_path):
        """Read and normalize video metadata with ffprobe JSON output."""
        entries = (
            "format=format_name,duration,size,bit_rate:"
            "stream=index,codec_type,codec_name,profile,level,width,height,"
            "display_aspect_ratio,sample_aspect_ratio,pix_fmt,color_space,"
            "duration,bit_rate,avg_frame_rate,nb_frames,channels,channel_layout,"
            "sample_rate:"
            "frame=pict_type"
        )
        if self.service_url:
            response = httpx.post(
                f"{self.service_url}/video/info",
                json={"input_path": str(input_path)},
                timeout=VIDEO_INFO_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            return normalize_video_probe(response.json())

        probe = subprocess.run(
            [
                "ffprobe", "-v", "error", "-show_entries", entries,
                "-of", "json", str(input_path),
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=VIDEO_INFO_TIMEOUT_SECONDS,
        )
        return normalize_video_probe(json.loads(probe.stdout))


    def package_video_audio_tracks(self, input_path, output_path):
        """Create one MP4 containing the video and three encoded audio tracks."""
        if self.service_url:
            response = httpx.post(
                f"{self.service_url}/video/package",
                json={
                    "input_path": str(input_path),
                    "output_path": str(output_path),
                },
                timeout=VIDEO_PACKAGE_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            return str(output_path)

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
            timeout=VIDEO_PACKAGE_TIMEOUT_SECONDS,
        )
        return str(output_path)


    def video_gop(self, input_path):
        """Inspect the frame types and encoded sizes of the first video stream."""
        if self.service_url:
            response = httpx.post(
                f"{self.service_url}/video/gop",
                json={"input_path": str(input_path)},
                timeout=VIDEO_INFO_TIMEOUT_SECONDS + 5,
            )
            response.raise_for_status()
            return response.json()

        from P2.ffmpeg.server import probe_video_gop

        return probe_video_gop(input_path)

    def count_video_tracks(self, input_path):
        """Count MP4 streams and return each stream type and codec."""
        if self.service_url:
            response = httpx.post(
                f"{self.service_url}/video/tracks",
                json={"input_path": str(input_path)},
                timeout=VIDEO_INFO_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            return normalize_track_probe(response.json())

        probe = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "stream=index,codec_type,codec_name",
                "-of", "json", str(input_path),
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=VIDEO_INFO_TIMEOUT_SECONDS,
        )
        return normalize_track_probe(json.loads(probe.stdout))


    def visualize_macroblocks_motion(self, input_path, output_path):
        """Overlay codec motion vectors and block boundaries on a video."""
        if self.service_url:
            response = httpx.post(
                f"{self.service_url}/video/macroblocks",
                json={
                    "input_path": str(input_path),
                    "output_path": str(output_path),
                },
                timeout=VIDEO_MV_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            return str(output_path)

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
            timeout=VIDEO_MV_TIMEOUT_SECONDS,
        )
        return str(output_path)


    def convert_video(self, input_path, codec, output_path):
        if self.service_url:
            response = httpx.post(
                f"{self.service_url}/video/convert",
                json={
                    "input_path": str(input_path),
                    "codec": codec,
                    "output_path": str(output_path),
                },
                timeout=FFMPEG_TIMEOUT_SECONDS + VIDEO_FFMPEG_TIMEOUT_SECONDS + 10,
            )
            response.raise_for_status()
            return

        from P2.ffmpeg.server import convert_video

        convert_video(input_path, codec, output_path)

    def video_thumbnail(self, input_path, timestamp, image_format, output_path):
        if self.service_url:
            response = httpx.post(
                f"{self.service_url}/video/thumbnail",
                json={
                    "input_path": str(input_path),
                    "timestamp": timestamp,
                    "format": image_format,
                    "output_path": str(output_path),
                },
                timeout=VIDEO_THUMBNAIL_TIMEOUT_SECONDS + 5,
            )
            response.raise_for_status()
            return str(output_path)

        from P2.ffmpeg.server import extract_video_thumbnail

        extract_video_thumbnail(input_path, timestamp, image_format, output_path)
        return str(output_path)

    def video_histogram(self, input_path, output_path):
        """Render stacked YUV histograms using the worker or local FFmpeg."""
        if self.service_url:
            response = httpx.post(
                f"{self.service_url}/video/histogram",
                json={"input_path": str(input_path), "output_path": str(output_path)},
                timeout=VIDEO_FFMPEG_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            return str(output_path)

        from P2.ffmpeg.server import render_video_histogram

        render_video_histogram(input_path, output_path)
        return str(output_path)

    def resize_mitat(self, input_path, output_path):
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(input_path), "-vf", "scale=iw/2:ih/2", str(output_path)],
            check=True,
            timeout=FFMPEG_TIMEOUT_SECONDS,
        )

    # Alomillor hauriem d'afegir alguna nova funció perque es user pugui elegir per quant vol disminuir o augmentar sa resolucio de sa imatge

    def chroma_subsampling(self, input_path, mode, output_path):

        if self.service_url:
            response = httpx.post(
                f"{self.service_url}/chroma",
                json={
                    "input_path": str(input_path),
                    "mode": mode,
                    "output_path": str(output_path),
                },
                timeout=30.0,
            )
            response.raise_for_status()
            return str(output_path)
        
        """
        Apply chroma subsampling using FFmpeg.

        Supported modes: 4:4:4, 4:2:2, 4:2:0.
        Input: image file path.
        Output: reconstructed image file (e.g. PNG).

        Sources:
        https://ffmpeg.org/ffmpeg.html
        https://ffmpeg.org/ffmpeg-formats.html#rawvideo
        """

        # Associate each chroma mode with its FFmpeg pixel format
        formats = {
            "4:4:4": "yuv444p",
            "4:2:2": "yuv422p",
            "4:2:0": "yuv420p",
            "4:1:1": "yuv411p",
        }

        if mode not in formats:
            raise ValueError("Unsupported chroma subsampling mode")

        pixel_format = formats[mode]

        # Obtain original image dimensions with FFprobe
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", str(input_path)],
            capture_output=True,
            text=True,
            check=True,
            timeout=FFMPEG_TIMEOUT_SECONDS,
        )

        info = json.loads(probe.stdout)
        width = info["streams"][0]["width"]
        height = info["streams"][0]["height"]

        # Raw YUV is an intermediate file, removed automatically afterwards
        with tempfile.TemporaryDirectory() as temp_dir:

            raw_path = str(Path(temp_dir) / "image.yuv")

            # Step 1: Convert input image into raw YUV
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(input_path), "-frames:v", "1", "-pix_fmt", pixel_format, "-f", "rawvideo", raw_path],
                check=True,
                timeout=FFMPEG_TIMEOUT_SECONDS,
            )

            # Step 2: Convert raw YUV back into a viewable image
            subprocess.run(
                ["ffmpeg", "-y", "-f", "rawvideo", "-pixel_format", pixel_format, "-video_size", f"{width}x{height}", "-i", raw_path, "-frames:v", "1", str(output_path)],
                check=True,
                timeout=FFMPEG_TIMEOUT_SECONDS,
            )

        return str(output_path)
    
    #Exercise 6: Implement the battle function to call the /battle endpoint of the FFmpeg service
    def battle(self, input_path, target_size_bytes):
        if self.service_url:
            response = httpx.post(
                f"{self.service_url}/battle",
                json={
                    "input_path": str(input_path),
                    "target_size_bytes": int(target_size_bytes),
                },
                timeout=60.0,
            )
            if response.is_error:
                raise RuntimeError(f"FFmpeg worker error ({response.status_code}): {response.text}")
            return response.json()

        from P2.ffmpeg.server import run_codec_battle
        return run_codec_battle(str(input_path), int(target_size_bytes), Path(input_path).parent)
