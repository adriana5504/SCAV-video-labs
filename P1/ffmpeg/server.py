import json
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

CHROMA_FORMATS = {
    "4:4:4": "yuv444p",
    "4:2:2": "yuv422p",
    "4:2:0": "yuv420p",
    "4:1:1": "yuv411p",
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
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length).decode("utf-8"))

        try:
            if self.path == "/resize":
                subprocess.run(
                    [
                        "ffmpeg", "-y",
                        "-i", data["input_path"],
                        "-vf", f"scale={data['width']}:{data['height']}",
                        "-frames:v", "1",
                        data["output_path"],
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                self._send_json(200, {"status": "ok", "output_path": data["output_path"]})

            elif self.path == "/chroma":
                mode = data["mode"]
                if mode not in CHROMA_FORMATS:
                    self._send_json(400, {"detail": "Unsupported chroma mode"})
                    return

                pix_fmt = CHROMA_FORMATS[mode]
                input_path = data["input_path"]
                output_path = data["output_path"]

                probe = subprocess.run(
                    [
                        "ffprobe", "-v", "error",
                        "-select_streams", "v:0",
                        "-show_entries", "stream=width,height",
                        "-of", "json",
                        input_path,
                    ],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                info = json.loads(probe.stdout)
                width = info["streams"][0]["width"]
                height = info["streams"][0]["height"]

                with tempfile.TemporaryDirectory() as tmp_dir:
                    raw_path = str(Path(tmp_dir) / "image.yuv")
                    subprocess.run(
                        ["ffmpeg", "-y", "-i", input_path, "-frames:v", "1", "-pix_fmt", pix_fmt, "-f", "rawvideo", raw_path],
                        check=True, capture_output=True, text=True,
                    )
                    subprocess.run(
                        ["ffmpeg", "-y", "-f", "rawvideo", "-pixel_format", pix_fmt, "-video_size", f"{width}x{height}", "-i", raw_path, "-frames:v", "1", output_path],
                        check=True, capture_output=True, text=True,
                    )

                self._send_json(200, {"status": "ok", "output_path": output_path})

            else:
                self._send_json(404, {"detail": "Endpoint not found"})

        except subprocess.CalledProcessError as exc:
            self._send_json(500, {"detail": exc.stderr or str(exc)})


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", 8001), FFmpegHandler) #Port 8001 is used for the FFmpeg worker service
    print("FFmpeg worker listening on port 8001...")
    server.serve_forever()