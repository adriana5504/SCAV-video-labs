import numpy as np
import pytest

from P1.services import pec, dwt_codec


@pytest.fixture
def codec():
    return pec()

def test_rle_round_trip(codec):
    data=[0,0,0,5,-2,-2,0]
    assert codec.rle_decode(codec.rle_encode(data))==data

