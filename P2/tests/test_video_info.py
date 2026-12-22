from fastapi.testclient import TestClient

from P2.app.main import app
from P2.services.ffmpeg_utils import FFmpegUtils, normalize_video_probe


client = TestClient(app)


def test_video_info_returns_requested_groups(monkeypatch):
    expected = {
        "container": {"format_name": "mov,mp4,m4a,3gp,3g2,mj2"},
        "video": {
            "codec_name": "h264",
            "profile": "High",
            "level": 31,
            "displayed_aspect_ratio": "16:9",
            "pix_fmt": "yuv420p",
            "color_space": "bt709",
            "duration": 7.0,
            "bit_rate": 1332577,
            "fps": 24.0,
        },
        "audio": {"codec_name": "aac"},
        "frames": {"pict_type": ["I", "B", "P"]},
    }

    def fake_probe(self, input_path):
        return expected

    monkeypatch.setattr(FFmpegUtils, "probe_video_info", fake_probe)
    response = client.post(
        "/video/info",
        files={"file": ("bbb.mp4", b"input-video", "video/mp4")},
    )

    assert response.status_code == 200
    body = response.json()
    assert body == {**expected, "available_resolutions": []}


def test_video_info_rejects_empty_upload():
    response = client.post(
        "/video/info",
        files={"file": ("bbb.mp4", b"", "video/mp4")},
    )
    assert response.status_code == 400


def test_video_info_returns_source_aware_resolution_profiles(monkeypatch):
    monkeypatch.setattr(
        FFmpegUtils,
        "probe_video_info",
        lambda self, input_path: {
            "video": {"width": 1920, "height": 1080},
            "container": {}, "audio": {}, "frames": {}, "tracks": [],
        },
    )

    response = client.post(
        "/video/info",
        files={"file": ("source.mp4", b"input-video", "video/mp4")},
    )

    assert response.status_code == 200
    assert [item["name"] for item in response.json()["available_resolutions"]] == [
        "1080p", "720p", "480p", "360p"
    ]


def test_normalize_video_probe_selects_requested_fields():
    probe = {
        "format": {"format_name": "mp4"},
        "streams": [
            {
                "codec_type": "video",
                "codec_name": "h264",
                "profile": "High",
                "level": 31,
                "display_aspect_ratio": "16:9",
                "pix_fmt": "yuv420p",
                "color_space": "bt709",
                "duration": "7.0",
                "bit_rate": "1000",
                "avg_frame_rate": "24/1",
            },
            {"codec_type": "audio", "codec_name": "aac"},
        ],
        "frames": [{"pict_type": "I"}, {"pict_type": "B"}, {}],
    }

    result = normalize_video_probe(probe)

    assert result["container"] == {"format_name": "mp4"}
    assert result["video"]["displayed_aspect_ratio"] == "16:9"
    assert result["video"]["fps"] == 24.0
    assert result["audio"] == {"codec_name": "aac"}
    assert result["frames"] == {"pict_type": ["I", "B"]}
    assert result["tracks"][0]["type"] == "video"


def test_normalize_video_probe_includes_dimensions_and_audio_details():
    result = normalize_video_probe({
        "format": {"format_name": "mp4", "duration": "7.0", "size": "1000", "bit_rate": "2000"},
        "streams": [{
            "index": 0, "codec_type": "video", "codec_name": "h264",
            "width": 1280, "height": 720, "avg_frame_rate": "24/1",
        }, {
            "index": 1, "codec_type": "audio", "codec_name": "aac",
            "channels": 2, "channel_layout": "stereo", "sample_rate": "48000",
        }],
        "frames": [],
    })

    assert result["video"]["width"] == 1280
    assert result["video"]["height"] == 720
    assert result["audio"]["channels"] == 2
    assert result["audio"]["sample_rate"] == 48000
    assert result["container"]["size"] == 1000


def test_probe_video_info_builds_ffprobe_json_command(monkeypatch):
    calls = []
    codec = FFmpegUtils()
    codec.service_url = None

    class Result:
        stdout = '{"format": {"format_name": "mp4"}, "streams": [], "frames": []}'

    def fake_run(args, **kwargs):
        calls.append((args, kwargs))
        return Result()

    monkeypatch.setattr("P2.services.ffmpeg_utils.subprocess.run", fake_run)

    result = codec.probe_video_info("input.mp4")

    assert result["container"]["format_name"] == "mp4"
    assert calls[0][0][0] == "ffprobe"
    assert "-of" in calls[0][0] and "json" in calls[0][0]
    assert "frame=pict_type" in next(value for value in calls[0][0] if value.startswith("format="))
    assert calls[0][1]["timeout"] == 60
