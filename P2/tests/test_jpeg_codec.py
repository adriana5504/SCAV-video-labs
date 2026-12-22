import numpy as np
import pytest

from P2.services import pec


@pytest.fixture
def codec():
    return pec()

def test_zigzag_and_inverse(codec):
    matrix=np.arange(64).reshape(8,8)
    seq=codec.zigzag(matrix)
    assert len(seq)==64 and sorted(seq)==list(range(64))
    assert np.array_equal(codec.inverse_zigzag(seq),matrix)

@pytest.mark.parametrize("shape",[(8,8),(9,13),(16,16)])
def test_mini_jpeg_encode_decode_shape(codec,shape):
    img=np.arange(shape[0]*shape[1],dtype=np.uint8).reshape(shape)
    stream, orig_shape, padded_shape = codec.mini_jpeg_encode(img, 50)
    decoded = codec.mini_jpeg_decode(
    stream, orig_shape, padded_shape, quality=50)
    assert decoded.shape==img.shape
