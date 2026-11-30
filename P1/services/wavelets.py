import numpy as np
import pywt

# Exercise 9: DWT (Discrete Wavelet Transform) Codec
# PyWavelets 2D DWT documentation: https://pywavelets.readthedocs.io/en/latest/ref/2d-dwt-and-idwt.html
class dwt_codec:
    def __init__(self, wavelet='haar'):
        self.wavelet = wavelet

    def encode(self, img_gray):
        #2D DWT decomposes the image into 4 subbands: Approximation (LL) and Details (LH, HL, HH)
        LL, (LH, HL, HH) = pywt.dwt2(img_gray.astype(float), self.wavelet)
        return LL, LH, HL, HH

    def decode(self, LL, LH, HL, HH):
        #Inverse 2D DWT reconstructs the original image from the 4 subbands
        reconstructed = pywt.idwt2((LL, (LH, HL, HH)), self.wavelet)
        return np.clip(np.round(reconstructed), 0, 255).astype(np.uint8)