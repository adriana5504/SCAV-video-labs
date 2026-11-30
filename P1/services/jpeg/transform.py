import numpy as np
from scipy.fft import dctn, idctn

from .quantization import Quantization

class DCTTransform(Quantization):
    # Function that takes a block of pixels and returns the quantized DCT coefficients
    def dct_encode(self, block, quality=50):
        shifted = np.array(block, dtype=float) - 128.0      
        dct_coeffs = dctn(shifted, type=2, norm='ortho')     
        q_table = self.get_qtable(quality)                   
        quantized = np.round(dct_coeffs / q_table).astype(int) 
        return quantized

    # Function that takes quantized DCT coefficients and returns the reconstructed block of pixels
    def dct_decode(self, quantized_block, quality=50):
        q_table = self.get_qtable(quality)
        dequantized = quantized_block * q_table              
        reconstructed = idctn(dequantized, type=2, norm='ortho') + 128.0 #
        return np.clip(np.round(reconstructed), 0, 255).astype(int)