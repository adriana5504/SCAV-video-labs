from fastapi.testclient import TestClient

from S2.app.main import app
from S2.services.ffmpeg_utils import FFmpegUtils


client = TestClient(app)


def test_video_chroma_returns_mp4(monkeypatch):
    calls = []

    def fake_chroma(self, input_path, mode, output_path):
        calls.append((input_path, mode, output_path))
        output_path.write_bytes(b"fake-mp4")
        return str(output_path)

    monkeypatch.setattr(FFmpegUtils, "chroma_subsampling_video", fake_chroma)
    response = client.post(
        "/video/chroma",
        files={"file": ("bbb.mp4", b"input-video", "video/mp4")},
        data={"mode": "4:2:0"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "video/mp4"
    assert response.content == b"fake-mp4"
    assert calls[0][1] == "4:2:0"


def test_video_chroma_rejects_unknown_mode():
    response = client.post(
        "/video/chroma",
        files={"file": ("bbb.mp4", b"input-video", "video/mp4")},
        data={"mode": "4:1:1"},
    )
    assert response.status_code == 422


def test_video_chroma_backend_uses_requested_pixel_format(monkeypatch):
    calls = []
    codec = FFmpegUtils()
    codec.service_url = None
    monkeypatch.setattr(
        "S2.services.ffmpeg_utils.subprocess.run",
        lambda args, **kwargs: calls.append((args, kwargs)),
    )

    result = codec.chroma_subsampling_video("input.mp4", "4:2:2", "output.mp4")

    assert result == "output.mp4"
    assert "-pix_fmt" in calls[0][0]
    assert calls[0][0][calls[0][0].index("-pix_fmt") + 1] == "yuv422p"
    assert "-c:a" in calls[0][0] and "copy" in calls[0][0]
    assert calls[0][1]["timeout"] == 300
