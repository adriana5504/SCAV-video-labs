from io import BytesIO
import json
from zipfile import ZipFile

from fastapi.testclient import TestClient

from P2.app.main import app, resolution_options_for_source
from P2.services.ffmpeg_utils import FFmpegUtils


client = TestClient(app)


def test_resolution_profiles_preserve_vertical_aspect_ratio():
    profiles = resolution_options_for_source(1080, 1920)

    assert profiles[0]["name"] == "1080p"
    assert (profiles[0]["width"], profiles[0]["height"]) == (1080, 1920)
    assert (profiles[-1]["width"], profiles[-1]["height"]) == (360, 640)


def test_video_ladder_returns_all_configured_rungs(monkeypatch):
    calls = []

    def fake_resize_video(self, input_path, width, height, output_path, video_bitrate=None):
        calls.append((width, height, video_bitrate))
        output_path.write_bytes(f"{width}x{height}:{video_bitrate}".encode())
        return str(output_path)

    monkeypatch.setattr(FFmpegUtils, "resize_video", fake_resize_video)
    monkeypatch.setattr(
        FFmpegUtils,
        "probe_video_info",
        lambda self, input_path: {"video": {"width": 1280, "height": 720}},
    )

    response = client.post(
        "/video/ladder",
        files={"file": ("bbb.mp4", b"input-video", "video/mp4")},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"
    with ZipFile(BytesIO(response.content)) as archive:
        assert archive.namelist() == ["bbb_720p.mp4", "bbb_480p.mp4", "bbb_360p.mp4", "ladder.json"]
        assert [item["name"] for item in json.loads(archive.read("ladder.json"))["renditions"]] == ["720p", "480p", "360p"]

    assert calls == [
        (1280, 720, "2500k"),
        (854, 480, "1000k"),
        (640, 360, "600k"),
    ]


def test_video_ladder_rejects_empty_upload():
    response = client.post(
        "/video/ladder",
        files={"file": ("bbb.mp4", b"", "video/mp4")},
    )

    assert response.status_code == 400


def test_resize_video_backend_applies_optional_bitrate(monkeypatch):
    calls = []
    codec = FFmpegUtils()
    codec.service_url = None
    monkeypatch.setattr(
        "P2.services.ffmpeg_utils.subprocess.run",
        lambda args, **kwargs: calls.append((args, kwargs)),
    )

    codec.resize_video("input.mp4", 640, 360, "output.mp4", video_bitrate="600k")

    command = calls[0][0]
    assert command[command.index("-b:v") + 1] == "600k"
    assert command[command.index("-maxrate") + 1] == "600k"
    assert command[command.index("-bufsize") + 1] == "1200k"
