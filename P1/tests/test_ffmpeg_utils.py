import pytest

from P1.services import pec


@pytest.fixture
def codec():
    return pec()


def test_resize_invokes_ffmpeg(codec, monkeypatch):
    calls=[]
    monkeypatch.setattr("P1.services.ffmpeg_utils.subprocess.run", lambda args, **kw: calls.append((args,kw)))
    codec.resize("in.png", 320, 240, "out.png")
    assert calls[0][0][0] == "ffmpeg" and "scale=320:240" in calls[0][0]
    assert calls[0][1].get("shell") is True


def test_resize_mitat_invokes_ffmpeg(codec, monkeypatch):
    calls=[]
    monkeypatch.setattr("P1.services.ffmpeg_utils.subprocess.run", lambda args, **kw: calls.append((args,kw)))
    codec.resize_mitat("in.png","out.png")
    assert "scale=iw/2:ih/2" in calls[0][0]