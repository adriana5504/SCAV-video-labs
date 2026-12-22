import subprocess

import pytest
from fastapi.testclient import TestClient

from P2.app.main import app
from P2.services.ffmpeg_utils import FFmpegUtils


@pytest.mark.parametrize(
    ("image_format", "media_type"),
    [("jpg", "image/jpeg"), ("png", "image/png")],
)
def test_video_thumbnail_returns_image_and_cleans_up(monkeypatch, image_format, media_type):
    job_directories = []

    def thumbnail(self, input_path, timestamp, output_format, output_path):
        assert input_path.read_bytes() == b"video"
        assert timestamp == 2.5
        assert output_format == image_format
        job_directories.append(output_path.parent)
        output_path.write_bytes(b"thumbnail")

    monkeypatch.setattr(FFmpegUtils, "video_thumbnail", thumbnail)
    with TestClient(app) as client:
        response = client.post(
            "/video/thumbnail",
            data={"timestamp": "2.5", "format": image_format},
            files={"file": ("sample.mp4", b"video", "video/mp4")},
        )

    assert response.status_code == 200
    assert response.headers["content-type"] == media_type
    assert response.headers["content-disposition"] == (
        f'attachment; filename="thumbnail.{image_format}"'
    )
    assert response.content == b"thumbnail"
    assert not job_directories[0].exists()


def test_video_thumbnail_uses_default_timestamp_and_format(monkeypatch):
    def thumbnail(self, input_path, timestamp, image_format, output_path):
        assert timestamp == 1.0
        assert image_format == "jpg"
        output_path.write_bytes(b"thumbnail")

    monkeypatch.setattr(FFmpegUtils, "video_thumbnail", thumbnail)
    with TestClient(app) as client:
        response = client.post(
            "/video/thumbnail",
            files={"file": ("sample.mp4", b"video", "video/mp4")},
        )

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"


@pytest.mark.parametrize(
    ("data", "status_code"),
    [
        ({"timestamp": "-0.1"}, 422),
        ({"timestamp": "inf"}, 422),
        ({"format": "gif"}, 422),
    ],
)
def test_video_thumbnail_rejects_invalid_parameters(monkeypatch, data, status_code):
    def fail_if_called(*args):
        pytest.fail("Invalid thumbnail parameters must not reach FFmpeg")

    monkeypatch.setattr(FFmpegUtils, "video_thumbnail", fail_if_called)
    with TestClient(app) as client:
        response = client.post(
            "/video/thumbnail",
            data=data,
            files={"file": ("sample.mp4", b"video", "video/mp4")},
        )

    assert response.status_code == status_code


def test_video_thumbnail_rejects_non_video(monkeypatch):
    def reject_video(*args):
        raise ValueError("The upload has no video stream")

    monkeypatch.setattr(FFmpegUtils, "video_thumbnail", reject_video)
    with TestClient(app) as client:
        response = client.post(
            "/video/thumbnail",
            files={"file": ("document.bin", b"not video", "application/octet-stream")},
        )

    assert response.status_code == 422


def test_video_thumbnail_rejects_invalid_filename():
    with TestClient(app) as client:
        response = client.post(
            "/video/thumbnail",
            files={"file": ("../sample.mp4", b"video", "video/mp4")},
        )

    assert response.status_code == 400


def test_video_thumbnail_enforces_video_upload_limit(monkeypatch):
    monkeypatch.setattr("P2.app.main.MAX_VIDEO_UPLOAD_BYTES", 3)
    with TestClient(app) as client:
        response = client.post(
            "/video/thumbnail",
            files={"file": ("sample.mp4", b"video", "video/mp4")},
        )

    assert response.status_code == 413


@pytest.mark.parametrize(
    ("error", "status_code"),
    [
        (subprocess.TimeoutExpired("ffmpeg", 60), 504),
        (subprocess.CalledProcessError(1, "ffmpeg"), 502),
    ],
)
def test_video_thumbnail_reports_ffmpeg_errors(monkeypatch, error, status_code):
    def fail_thumbnail(*args):
        raise error

    monkeypatch.setattr(FFmpegUtils, "video_thumbnail", fail_thumbnail)
    with TestClient(app) as client:
        response = client.post(
            "/video/thumbnail",
            files={"file": ("sample.mp4", b"video", "video/mp4")},
        )

    assert response.status_code == status_code


def test_ffmpeg_utils_delegates_thumbnail_to_worker(monkeypatch, tmp_path):
    calls = []

    class Response:
        def raise_for_status(self):
            pass

    def fake_post(url, json, timeout):
        calls.append((url, json, timeout))
        return Response()

    monkeypatch.setattr("P2.services.ffmpeg_utils.httpx.post", fake_post)
    ffmpeg = FFmpegUtils()
    ffmpeg.service_url = "http://ffmpeg:8001"
    input_path = tmp_path / "input"
    output_path = tmp_path / "thumbnail.png"

    result = ffmpeg.video_thumbnail(input_path, 1.25, "png", output_path)

    assert result == str(output_path)
    assert calls == [
        (
            "http://ffmpeg:8001/video/thumbnail",
            {
                "input_path": str(input_path),
                "timestamp": 1.25,
                "format": "png",
                "output_path": str(output_path),
            },
            65,
        )
    ]
