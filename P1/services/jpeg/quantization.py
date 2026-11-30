import numpy as np

class Quantization:
    # Ex6.
    #Official standard JPEG quantization table for luminance (Y) (https://en.wikipedia.org/wiki/JPEG#Quantization)
    JPEG_LUMA_TABLE = np.array([
        [16, 11, 10, 16,  24,  40,  51,  61],
        [12, 12, 14, 19,  26,  58,  60,  55],
        [14, 13, 16, 24,  40,  57,  69,  56],
        [14, 17, 22, 29,  51,  87,  80,  62],
        [18, 22, 37, 56,  68, 109, 103,  77],
        [24, 35, 55, 64,  81, 104, 113,  92],
        [49, 64, 78, 87, 103, 121, 120, 101],
        [72, 92, 95, 98, 112, 100, 103,  99]
    ], dtype=float)

    # # IJG (Independent JPEG Group) quality scaling formula:
    # https://stackoverflow.com/questions/29215879/how-can-i-generalize-the-quantization-matrix-in-jpeg-compression
    def get_qtable(self, quality):
        quality = max(1, min(100, quality))
        scale = (5000 / quality) if quality < 50 else (200 - 2 * quality)
        q_table = np.floor((self.JPEG_LUMA_TABLE * scale + 50) / 100)
        q_table[q_table < 1] = 1
        return q_table 