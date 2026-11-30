import sys
from pathlib import Path
import numpy as np
import pytest

# Run from repository root: pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "S1"))
from copy_of_First_seminar import pec, dwt_codec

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

def test_resize_invokes_ffmpeg(codec, monkeypatch):
    calls=[]
    monkeypatch.setattr("First_seminar.subprocess.run", lambda args, **kw: calls.append((args,kw)))
    codec.resize("in.png", 320, 240, "out.png")
    assert calls[0][0][0] == "ffmpeg" and "scale=320:240" in calls[0][0]
    assert calls[0][1].get("shell") is True

def test_resize_mitat_invokes_ffmpeg(codec, monkeypatch):
    calls=[]
    monkeypatch.setattr("First_seminar.subprocess.run", lambda args, **kw: calls.append((args,kw)))
    codec.resize_mitat("in.png","out.png")
    assert "scale=iw/2:ih/2" in calls[0][0]

def test_zigzag_and_inverse(codec):
    matrix=np.arange(64).reshape(8,8)
    seq=codec.zigzag(matrix)
    assert len(seq)==64 and sorted(seq)==list(range(64))
    assert np.array_equal(codec.inverse_zigzag(seq),matrix)

def test_qtable(codec):
    q=codec.get_qtable(50)
    assert np.asarray(q).shape==(8,8)
    assert np.all(np.asarray(q)>0)

def test_dct_round_trip(codec):
    block=np.arange(64,dtype=float).reshape(8,8)
    assert np.allclose(codec.dct_decode(codec.dct_encode(block,100),100),block,atol=1)

def test_rle_round_trip(codec):
    data=[0,0,0,5,-2,-2,0]
    assert codec.rle_decode(codec.rle_encode(data))==data

@pytest.mark.parametrize("shape",[(8,8),(9,13),(16,16)])
def test_mini_jpeg_encode_decode_shape(codec,shape):
    img=np.arange(shape[0]*shape[1],dtype=np.uint8).reshape(shape)
    stream, orig_shape, padded_shape = codec.mini_jpeg_encode(img, 50)
    decoded = codec.mini_jpeg_decode(
    stream, orig_shape, padded_shape, quality=50
)
    assert decoded.shape==img.shape

def test_psnr_identical_is_infinite(codec):
    img=np.zeros((4,4),dtype=np.uint8)
    assert np.isinf(codec.calculate_psnr(img,img))

def test_psnr_decreases_with_error(codec):
    img=np.zeros((4,4),dtype=np.uint8)
    assert codec.calculate_psnr(img,img+10) < codec.calculate_psnr(img,img+1)

def test_dwt_even_image_round_trip():
    dwt=dwt_codec("haar")
    img=np.arange(64,dtype=np.uint8).reshape(8,8)
    coeffs=dwt.encode(img)
    restored=dwt.decode(*coeffs)
    assert restored.shape==img.shape
    assert np.max(np.abs(restored.astype(int)-img.astype(int)))<=1
