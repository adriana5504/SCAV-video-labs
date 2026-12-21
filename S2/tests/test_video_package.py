from fastapi.testclient import TestClient

from S2.app.main import app
from S2.services.ffmpeg_utils import FFmpegUtils


client = TestClient(app)


def test_video_package_returns_mp4(monkeypatch):
    calls = []

    def fake_package(self, input_path, output_path):
        calls.append((input_path, output_path))
        output_path.write_bytes(b"fake-four-track-mp4")
        return str(output_path)

    monkeypatch.setattr(FFmpegUtils, "package_video_audio_tracks", fake_package)
    response = client.post(
        "/video/package",
        files={"file": ("bbb.mp4", b"input-video", "video/mp4")},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "video/mp4"
    assert response.content == b"fake-four-track-mp4"
    assert calls


def test_video_package_rejects_empty_upload():
    response = client.post(
        "/video/package",
        files={"file": ("bbb.mp4", b"", "video/mp4")},
    )
    assert response.status_code == 400


def test_video_package_backend_maps_three_audio_encoders(monkeypatch):
    calls = []
    codec = FFmpegUtils()
    codec.service_url = None
    monkeypatch.setattr(
        "S2.services.ffmpeg_utils.subprocess.run",
        lambda args, **kwargs: calls.append((args, kwargs)),
    )

    result = codec.package_video_audio_tracks("input.mp4", "output.mp4")

    assert result == "output.mp4"
    command = calls[0][0]
    assert command[0] == "ffmpeg"
    assert command.count("-map") == 4
    assert "aac" in command
    assert "libmp3lame" in command
    assert "ac3" in command
    assert "-ac:a:0" in command and "1" in command
    assert "-ac:a:1" in command and "2" in command
    assert calls[0][1]["timeout"] == 300
