import numpy as np

from P2.services.wavelets import dwt_codec

def test_dwt_even_image_round_trip():
    dwt=dwt_codec("haar")
    img=np.arange(64,dtype=np.uint8).reshape(8,8)
    coeffs=dwt.encode(img)
    restored=dwt.decode(*coeffs)
    assert restored.shape==img.shape
    assert np.max(np.abs(restored.astype(int)-img.astype(int)))<=1
