import numpy as np

from .blocks import Block
from .transform import DCTTransform
from .entropy import RunLengthEncoding

class MiniJPEGCodec(Block, DCTTransform, RunLengthEncoding):
    #Ex8. Edge padding using numpy.pad: https://numpy.org/doc/stable/reference/generated/numpy.pad.html
    #Grayscale -> 8x8 blocks -> DCT + Quantization -> Zigzag -> RLE
    def mini_jpeg_encode(self, img_gray, quality=50):
        h, w = img_gray.shape #Original height and width of the grayscale image
        
        #Calculate how many extra pixels are needed so both dimensions are multiples of 8
        pad_h = (8 - h % 8) % 8
        pad_w = (8 - w % 8) % 8
        padded = np.pad(img_gray, ((0, pad_h), (0, pad_w)), mode='edge')

        rle_stream = [] #Store RLE pairs for the entire image
        for i in range(0, padded.shape[0], 8):
            for j in range(0, padded.shape[1], 8):
                block = padded[i:i+8, j:j+8]
                q_block = self.dct_encode(block, quality=quality)      # Ex. 6: DCT + Quantization
                zz = self.zigzag(q_block.tolist())                     # Ex. 5: Zigzag
                rle = self.rle_encode(zz)                              # Ex. 7: RLE
                rle_stream.extend(rle)

        return rle_stream, (h, w), padded.shape #Return encoded data and image dimensions required for reconstruction

    #RLE -> Inverse Zigzag -> Dequantization + IDCT -> Image
    #Mini-JPEG decoder following the standard JPEG decoding pipeline (ITU-T T.81) (https://www.w3.org/Graphics/JPEG/itu-t81.pdf)
    def mini_jpeg_decode(self, rle_stream, orig_shape, padded_shape, quality=50):
        #Decode the RLE stream to get all quantized coeff in zigzag order
        all_coeffs = self.rle_decode(rle_stream)                       #Ex. 7: Inverse RLE
        reconstructed = np.zeros(padded_shape, dtype=int)

        idx = 0
        for i in range(0, padded_shape[0], 8):
            for j in range(0, padded_shape[1], 8):
                zz = all_coeffs[idx : idx + 64]                        #Take 64 values per block
                idx += 64
                q_block = np.array(self.inverse_zigzag(zz))            #Ex. 5: Inverse Zigzag
                reconstructed[i:i+8, j:j+8] = self.dct_decode(q_block, quality=quality) #Ex. 6: DCT + Quantization

        #Cut the size to the original image dimensions
        h, w = orig_shape
        return reconstructed[:h, :w].astype(np.uint8)