import numpy as np
import pytest

from P1.services import pec, dwt_codec


@pytest.fixture
def codec():
    return pec()

@pytest.mark.parametrize("rgb", [(0,0,0),(255,255,255),(255,0,0),(0,255,0),(0,0,255),(12,90,201)])
def test_limited_rgb_round_trip_is_close(codec, rgb):
    yuv=codec.rgb_to_yuv_limited(*rgb)
    restored=codec.yuv_to_rgb_limited(*yuv)
    assert all(0 <= v <= 255 for v in yuv+restored)
    assert max(abs(a-b) for a,b in zip(rgb,restored)) <= 3

@pytest.mark.parametrize("rgb", [(0,0,0),(255,255,255),(255,0,0),(0,255,0),(0,0,255),(12,90,201)])
def test_full_rgb_round_trip_is_close(codec, rgb):
    yuv=codec.rgb_to_yuv_full(*rgb)
    restored=codec.yuv_to_rgb_full(*yuv)
    assert all(0 <= v <= 255 for v in yuv+restored)
    assert max(abs(a-b) for a,b in zip(rgb,restored)) <= 2