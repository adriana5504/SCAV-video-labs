import pytest
from fastapi.testclient import TestClient

from P2.app.main import app
from P2.services.ffmpeg_utils import FFmpegUtils


@pytest.mark.parametrize(
    ("codec", "container"),
    [("vp8", "webm"), ("vp9", "webm"), ("h265", "mp4"), ("av1", "mp4")],
)
def test_video_convert_download_and_cleanup(monkeypatch, codec, container):
    job_directories = []

    def convert(self, input_path, target_codec, output_path):
        assert input_path.read_bytes() == b"input"
        assert target_codec == codec
        assert output_path.suffix == f".{container}"
        job_directories.append(output_path.parent)
        output_path.write_bytes(b"encoded")

    monkeypatch.setattr(FFmpegUtils, "convert_video", convert)
    with TestClient(app) as client:
        response = client.post(
            "/video/convert",
            data={"codec": codec},
            files={"file": ("sample.mov", b"input", "video/quicktime")},
        )

    assert response.status_code == 200
    assert response.headers["content-type"] == f"video/{container}"
    assert response.headers["content-disposition"] == (
        f'attachment; filename="converted_{codec}.{container}"'
    )
    assert response.content == b"encoded"
    assert not job_directories[0].exists()


def test_video_convert_rejects_unknown_codec(monkeypatch):
    def fail_if_called(*args):
        pytest.fail("An unsupported target must never reach the worker")

    monkeypatch.setattr(FFmpegUtils, "convert_video", fail_if_called)
    with TestClient(app) as client:
        response = client.post(
            "/video/convert",
            data={"codec": "h264"},
            files={"file": ("sample.mp4", b"input", "video/mp4")},
        )

    assert response.status_code == 422
