from fastapi.testclient import TestClient

from S2.app.main import app
from S2.services.ffmpeg_utils import FFmpegUtils


def test_video_gop_returns_ordered_frame_types_and_sizes(monkeypatch):
    expected = {
        "frame_count": 3,
        "frames": [
            {"frame_index": 0, "frame_type": "I", "size_bytes": 1000,
             "key_frame": True, "timestamp_seconds": 0.0},
            {"frame_index": 1, "frame_type": "B", "size_bytes": 30,
             "key_frame": False, "timestamp_seconds": 0.04},
            {"frame_index": 2, "frame_type": "P", "size_bytes": 120,
             "key_frame": False, "timestamp_seconds": 0.08},
        ],
    }

    def probe(self, input_path):
        assert input_path.read_bytes() == b"source-video"
        return expected

    monkeypatch.setattr(FFmpegUtils, "video_gop", probe)
    with TestClient(app) as client:
        response = client.post(
            "/video/gop",
            files={"file": ("bbb.mp4", b"source-video", "video/mp4")},
        )

    assert response.status_code == 200
    assert response.json() == expected
