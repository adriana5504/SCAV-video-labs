import numpy as np

class ImageMetrics:
    #Peak Signal-to-Noise Ratio (PSNR) between original and reconstructed images
    #https://www.geeksforgeeks.org/python-peak-signal-to-noise-ratio-psnr/
    def calculate_psnr(self, original, reconstructed):
        mse = np.mean((original.astype(float) - reconstructed.astype(float)) ** 2)
        if mse == 0:
            return float('inf')
        return 10 * np.log10((255.0 ** 2) / mse)