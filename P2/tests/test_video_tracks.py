from fastapi.testclient import TestClient

from P2.app.main import app
from P2.services.ffmpeg_utils import FFmpegUtils, normalize_track_probe


client = TestClient(app)


def test_video_tracks_returns_count_and_codecs(monkeypatch):
    expected = {
        "track_count": 4,
        "tracks": [
            {"index": 0, "type": "video", "codec": "h264"},
            {"index": 1, "type": "audio", "codec": "aac"},
            {"index": 2, "type": "audio", "codec": "mp3"},
            {"index": 3, "type": "audio", "codec": "ac3"},
        ],
    }

    def fake_count(self, input_path):
        return expected

    monkeypatch.setattr(FFmpegUtils, "count_video_tracks", fake_count)
    response = client.post(
        "/video/tracks",
        files={"file": ("bbb_4tracks.mp4", b"input-video", "video/mp4")},
    )

    assert response.status_code == 200
    assert response.json() == expected


def test_video_tracks_rejects_empty_upload():
    response = client.post(
        "/video/tracks",
        files={"file": ("bbb_4tracks.mp4", b"", "video/mp4")},
    )
    assert response.status_code == 400


def test_normalize_track_probe():
    result = normalize_track_probe(
        {
            "streams": [
                {"index": 0, "codec_type": "video", "codec_name": "h264"},
                {"index": 1, "codec_type": "audio", "codec_name": "aac"},
            ]
        }
    )

    assert result == {
        "track_count": 2,
        "tracks": [
            {"index": 0, "type": "video", "codec": "h264"},
            {"index": 1, "type": "audio", "codec": "aac"},
        ],
    }


def test_count_video_tracks_builds_ffprobe_command(monkeypatch):
    calls = []
    codec = FFmpegUtils()
    codec.service_url = None

    class Result:
        stdout = '{"streams": [{"index": 0, "codec_type": "video", "codec_name": "h264"}]}'

    monkeypatch.setattr(
        "P2.services.ffmpeg_utils.subprocess.run",
        lambda args, **kwargs: (calls.append((args, kwargs)) or Result()),
    )

    result = codec.count_video_tracks("input.mp4")

    assert result["track_count"] == 1
    assert calls[0][0][0] == "ffprobe"
    assert "stream=index,codec_type,codec_name" in calls[0][0]
    assert calls[0][1]["timeout"] == 60
