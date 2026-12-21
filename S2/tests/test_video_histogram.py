from fastapi.testclient import TestClient

from S2.app.main import app
from S2.services.ffmpeg_utils import FFmpegUtils


def test_video_histogram_returns_mp4(monkeypatch):
    def render(self, input_path, output_path):
        assert input_path.read_bytes() == b"source-video"
        output_path.write_bytes(b"histogram-video")

    monkeypatch.setattr(FFmpegUtils, "video_histogram", render)
    with TestClient(app) as client:
        response = client.post(
            "/video/histogram",
            files={"file": ("bbb.mp4", b"source-video", "video/mp4")},
        )

    assert response.status_code == 200
    assert response.headers["content-type"] == "video/mp4"
    assert response.content == b"histogram-video"
