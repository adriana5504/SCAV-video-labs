import subprocess
import tempfile
import json
from pathlib import Path
import httpx
import os

FFMPEG_TIMEOUT_SECONDS = 30
VIDEO_FFMPEG_TIMEOUT_SECONDS = 300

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


    def resize_video(self, input_path, width, height, output_path):
        """Resize a video while copying its audio through the FFmpeg worker."""
        if self.service_url:
            response = httpx.post(
                f"{self.service_url}/video/resize",
                json={
                    "input_path": str(input_path),
                    "width": int(width),
                    "height": int(height),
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
                "-vf", f"scale={int(width)}:{int(height)}",
                "-c:v", "libx264", "-preset", "fast", "-crf", "23",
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

        from S2.ffmpeg.server import run_codec_battle
        return run_codec_battle(str(input_path), int(target_size_bytes), Path(input_path).parent)
