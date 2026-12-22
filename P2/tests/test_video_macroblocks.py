from fastapi.testclient import TestClient

from P2.app.main import app
from P2.services.ffmpeg_utils import FFmpegUtils


client = TestClient(app)


def test_video_macroblocks_returns_mp4(monkeypatch):
    calls = []

    def fake_visualize(self, input_path, output_path):
        calls.append((input_path, output_path))
        output_path.write_bytes(b"fake-visualized-mp4")
        return str(output_path)

    monkeypatch.setattr(FFmpegUtils, "visualize_macroblocks_motion", fake_visualize)
    response = client.post(
        "/video/macroblocks",
        files={"file": ("bbb.mp4", b"input-video", "video/mp4")},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "video/mp4"
    assert response.content == b"fake-visualized-mp4"
    assert calls


def test_video_macroblocks_rejects_empty_upload():
    response = client.post(
        "/video/macroblocks",
        files={"file": ("bbb.mp4", b"", "video/mp4")},
    )
    assert response.status_code == 400


def test_video_macroblocks_command_exports_both_overlays(monkeypatch):
    calls = []
    codec = FFmpegUtils()
    codec.service_url = None
    monkeypatch.setattr(
        "P2.services.ffmpeg_utils.subprocess.run",
        lambda args, **kwargs: calls.append((args, kwargs)),
    )

    result = codec.visualize_macroblocks_motion("input.mp4", "output.mp4")

    assert result == "output.mp4"
    command = calls[0][0]
    assert command[0] == "ffmpeg"
    input_index = command.index("-i")
    assert ["-flags2", "+export_mvs"] == command[input_index - 4:input_index - 2]
    assert ["-export_side_data", "+venc_params"] == command[input_index - 2:input_index]
    assert command[command.index("-vf") + 1] == "codecview=mv=pf+bf+bb:block=1"
    assert calls[0][1]["timeout"] == 300
