import numpy as np
import pytest

from P1.services import pec, dwt_codec


@pytest.fixture
def codec():
    return pec()

def test_qtable(codec):
    q=codec.get_qtable(50)
    assert np.asarray(q).shape==(8,8)
    assert np.all(np.asarray(q)>0)

def test_dct_round_trip(codec):
    block=np.arange(64,dtype=float).reshape(8,8)
    assert np.allclose(codec.dct_decode(codec.dct_encode(block,100),100),block,atol=1)


