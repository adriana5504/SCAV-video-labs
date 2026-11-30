import numpy as np
import pytest

from P1.services import pec, dwt_codec


@pytest.fixture
def codec():
    return pec()

def test_psnr_identical_is_infinite(codec):
    img=np.zeros((4,4),dtype=np.uint8)
    assert np.isinf(codec.calculate_psnr(img,img))

def test_psnr_decreases_with_error(codec):
    img=np.zeros((4,4),dtype=np.uint8)
    assert codec.calculate_psnr(img,img+10) < codec.calculate_psnr(img,img+1)

