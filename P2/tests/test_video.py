from fastapi.testclient import TestClient

from P2.app.main import app
from P2.services.ffmpeg_utils import FFmpegUtils


client = TestClient(app)


def fake_source_probe(self, input_path):
    return {"video": {"width": 1280, "height": 720}}


def test_video_resize_returns_mp4(monkeypatch):
    calls = []

    def fake_resize_video(self, input_path, width, height, output_path):
        calls.append((input_path, width, height, output_path))
        output_path.write_bytes(b"fake-mp4")
        return str(output_path)

    monkeypatch.setattr(FFmpegUtils, "resize_video", fake_resize_video)
    monkeypatch.setattr(FFmpegUtils, "probe_video_info", fake_source_probe)
    response = client.post(
        "/video/resize",
        files={"file": ("bbb_20s.mp4", b"input-video", "video/mp4")},
        data={"width": "640", "height": "360"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "video/mp4"
    assert response.content == b"fake-mp4"
    assert calls[0][1:3] == (640, 360)


def test_video_resize_rejects_resolution_above_limit(monkeypatch):
    monkeypatch.setattr(FFmpegUtils, "probe_video_info", fake_source_probe)
    response = client.post(
        "/video/resize",
        files={"file": ("bbb.mp4", b"input-video", "video/mp4")},
        data={"width": "5000", "height": "5000"},
    )
    assert response.status_code == 400


def test_video_resize_rejects_upscaling(monkeypatch):
    monkeypatch.setattr(FFmpegUtils, "probe_video_info", fake_source_probe)
    response = client.post(
        "/video/resize",
        files={"file": ("bbb.mp4", b"input-video", "video/mp4")},
        data={"width": "1920", "height": "1080"},
    )
    assert response.status_code == 400


def test_video_resize_rejects_odd_dimensions(monkeypatch):
    monkeypatch.setattr(FFmpegUtils, "probe_video_info", fake_source_probe)
    response = client.post(
        "/video/resize",
        files={"file": ("bbb.mp4", b"input-video", "video/mp4")},
        data={"width": "639", "height": "359"},
    )
    assert response.status_code == 400


def test_video_resize_rejects_empty_upload():
    response = client.post(
        "/video/resize",
        files={"file": ("bbb.mp4", b"", "video/mp4")},
        data={"width": "640", "height": "360"},
    )
    assert response.status_code == 400


def test_resize_video_backend_builds_safe_ffmpeg_command(monkeypatch):
    calls = []
    codec = FFmpegUtils()
    codec.service_url = None
    monkeypatch.setattr(
        "P2.services.ffmpeg_utils.subprocess.run",
        lambda args, **kwargs: calls.append((args, kwargs)),
    )

    result = codec.resize_video("input.mp4", 640, 360, "output.mp4")

    assert result == "output.mp4"
    assert calls[0][0][0] == "ffmpeg"
    assert "scale=640:360" in calls[0][0]
    assert "-c:a" in calls[0][0] and "copy" in calls[0][0]
    assert calls[0][1]["timeout"] == 300
