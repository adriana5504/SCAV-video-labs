import pytest

from P1.services import pec


@pytest.fixture
def codec():
    return pec()


def test_resize_invokes_ffmpeg(codec, monkeypatch):
    calls = []

    monkeypatch.setattr(
        "P1.services.ffmpeg_utils.subprocess.run",
        lambda args, **kw: calls.append((args, kw))
    )

    result = codec.resize("in.png", 320, 240, "out.png")

    # Check that FFmpeg is executed
    assert calls[0][0][0] == "ffmpeg"

    # Check that the resizing dimensions are correct
    assert "scale=320:240" in calls[0][0]

    # Check that errors are detected
    assert calls[0][1].get("check") is True

    # Check that the correct output path is returned
    assert result == "out.png"


def test_resize_invokes_ffmpeg(codec, monkeypatch):
    calls = []
    codec.service_url = None

    monkeypatch.setattr(
        "P1.services.ffmpeg_utils.subprocess.run",
        lambda args, **kw: calls.append((args, kw))
    )

    result = codec.resize("in.png", 320, 240, "out.png")

    assert result == "out.png"
    assert len(calls) == 1
    assert calls[0][0][0] == "ffmpeg"