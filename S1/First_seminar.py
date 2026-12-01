import os
import cv2
import numpy as np
import matplotlib.pyplot as plt
import subprocess
import pywt
from scipy.fft import dctn, idctn   # from https://docs.scipy.org/doc/scipy/tutorial/fft.html#type-i-dct:~:text=from%20scipy%2Efft%20import%20dct%2C%20idct


class pec:                  # The name of the class is because we say ffmpeg as pec ^^

    # Following the T2 (slide 40) YCbCr formula from RGB -> BT.601 (Limited range)
    def rgb_to_yuv_limited(self, r, g, b):

        r, g, b = int(r), int(g), int(b)    # Perque quan faig sa ex2_prova.py de sa imatge me surt malament (sa imatge surt rosa envers de blava)

        y = 0.257*r + 0.504*g + 0.098*b + 16
        u = -0.148*r - 0.291*g + 0.439*b + 128
        v = 0.439*r - 0.368*g - 0.071*b + 128

        y = round(max(0, min(255, y)))
        u = round(max(0, min(255, u)))
        v = round(max(0, min(255, v)))

        return (y, u, v)
    
    def yuv_to_rgb_limited(self, y, u, v):

        y, u, v = int(y), int(u), int(v)        # Perque quan faig sa ex2_prova.py de sa imatge me surt malament (sa imatge surt rosa envers de blava)

        r = 1.164*(y - 16) + 1.596*(v - 128)
        g = 1.164*(y - 16) - 0.813*(v - 128) - 0.391*(u - 128)
        b = 1.164*(y - 16) + 2.018*(u - 128)

        r = round(max(0, min(255, r)))
        g = round(max(0, min(255, g)))
        b = round(max(0, min(255, b)))

        return (r, g, b)
    
    # From https://en.wikipedia.org/wiki/YCbCr?#JPEG_conversion at the JPEG section -> BT.601 (Full-range)
    def rgb_to_yuv_full(self, r, g, b):
        y = 0.299*r + 0.587*g + 0.114*b
        u = -0.168736*r - 0.331264*g + 0.5*b + 128
        v = 0.5*r - 0.418688*g - 0.081312*b + 128

        y = round(max(0, min(255, y)))
        u = round(max(0, min(255, u)))
        v = round(max(0, min(255, v)))

        return (y, u, v)

    def yuv_to_rgb_full(self, y, u, v):
        r = y + 1.402*(v - 128)
        g = y - 0.344136*(u - 128) - 0.714136*(v - 128)
        b = y + 1.772*(u - 128)

        r = round(max(0, min(255, r)))
        g = round(max(0, min(255, g)))
        b = round(max(0, min(255, b)))

        return (r, g, b)
    
    # (Exercise 4)
    def resize(self, input_path, width, height, output_path):
            
            subprocess.run(["ffmpeg", "-i", input_path, "-vf", f"scale={width}:{height}", output_path], shell=True)
    
    def resize_mitat(self, input_path, output_path):
        
        subprocess.run(["ffmpeg", "-i", input_path, "-vf", "scale=iw/2:ih/2", output_path], shell=True)


    # (Exercise 5)
    def zigzag(self, matrix):
        length = len(matrix)

        new = []
        n = 0

        while n <= length - 1:
            i = n
            j = 0

            temp = []

            while i >= 0 and j <= length - 1:
                temp.append(matrix[i][j])

                i -= 1
                j += 1

            new.append(temp)

            n += 1

        k = 1

        while k <= length - 1:
            i = length - 1
            j = k

            temp = []

            while i >= 0 and j <= length - 1:
                temp.append(matrix[i][j])

                i -= 1
                j += 1

            new.append(temp)

            k += 1

        for diagonal in range(len(new)):
            if diagonal % 2 == 1:
                new[diagonal].reverse()

        result = []

        for diagonal in new:
            for value in diagonal:
                result.append(value)

        return result

    def inverse_zigzag(self, new):
        length = 8      # Because we know it will be an 8x8 matrix

        matrix = []

        for i in range(length):
            row = []

            for j in range(length):
                row.append(0)

            matrix.append(row)

        diagonals = []

        n = 0

        while n <= length - 1:
            i = n
            j = 0

            temp = []

            while i >= 0 and j <= length - 1:
                temp.append((i, j))

                i -= 1
                j += 1

            diagonals.append(temp)

            n += 1

        k = 1

        while k <= length - 1:
            i = length - 1
            j = k

            temp = []

            while i >= 0 and j <= length - 1:
                temp.append((i, j))

                i -= 1
                j += 1

            diagonals.append(temp)

            k += 1


        for diagonal in range(len(diagonals)):
            if diagonal % 2 == 1:
                diagonals[diagonal].reverse()

        index = 0

        for diagonal in diagonals:
            for i, j in diagonal:
                matrix[i][j] = new[index]
                index += 1

        return matrix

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

    # (Exercise 7) Run-Length Encoding (RLE): https://en.wikipedia.org/wiki/Run-length_encoding
    def rle_encode(self, data):
        if not data:
            return []

        encoded = []
        count = 1
        current = data[0]

        for value in data[1:]:
            if value == current:
                count += 1
            else:
                encoded.append((count, int(current)))
                current = value
                count = 1

        #Add the last run
        encoded.append((count, int(current)))
        return encoded

    # Decode RLE data back to the original sequence
    def rle_decode(self, encoded_data):
        decoded = []
        for count, value in encoded_data:
            decoded.extend([value] * count)
        return decoded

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

    #Peak Signal-to-Noise Ratio (PSNR) between original and reconstructed images
    #https://www.geeksforgeeks.org/python-peak-signal-to-noise-ratio-psnr/
    def calculate_psnr(self, original, reconstructed):
        mse = np.mean((original.astype(float) - reconstructed.astype(float)) ** 2)
        if mse == 0:
            return float('inf')
        return 10 * np.log10((255.0 ** 2) / mse)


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

    

# Exercise 2: RGB <-> YUV

r, g, b = 0, 0, 255

# Limited experiments
y_limited, u_limited, v_limited = pec().rgb_to_yuv_limited(r, g, b)
y_full, u_full, v_full = pec().rgb_to_yuv_full(r, g, b)

r_new_limited, g_new_limited, b_new_limited = pec().yuv_to_rgb_limited(y_limited, u_limited, v_limited)
r_new_full, g_new_full, b_new_full = pec().yuv_to_rgb_full(y_full, u_full, v_full)

# Since the results we get differ by some decimals, we have to round the values to the nearest integer for comparison taking into account that the values must be in [0, 255]
print("\nEXERCISE 2:")
print("Limited range:")
print(r, g, b)
print(y_limited, u_limited, v_limited)
print(r_new_limited, g_new_limited, b_new_limited)
print("\nFull range:")
print(r, g, b)
print(y_full, u_full, v_full)
print(r_new_full, g_new_full, b_new_full)



# Exercise 3: The Chroma Lie

# ffmpeg -i input.avi output.mp4 -> Convert an input media file to a different format, by re-encoding media streams (https://www.ffmpeg.org/ffmpeg.html#:~:text=Convert%20an%20input%20media%20file%20to%20a%20different%20format%2C%20by%20re%2Dencoding%20media%20streams%3A)

# Then,     (https://www.ffmpeg.org/ffmpeg.html#:~:text=%2Ds%20480x576%20%2Dpix%5Ffmt%20yuv420p%20%2Dr%2025)
# -pix_fmt yuv420p -> Set the pixel format of the output to YUV 4:2:0
# -pix_fmt yuv422p -> Set the pixel format of the output to YUV 4:2:2
# -pix_fmt yuv444p -> Set the pixel format of the output to YUV 4:4:4
# -pix_fmt yuv411p -> Set the pixel format of the output to YUV 4:1:1

# ffmpeg -i ferminazo.jpg -pix_fmt yuv420p ferminazo_420.yuv (this for yuv420p)
# ffmpeg -i images/fermin.jpg -pix_fmt yuv420p ex3_results/fermin_420.yuv
# etc.
print("\nEXERCISE 3:")
path = "C:/SCAV/video-coding-materials/S1/ex3_results/"

# To get the size of the file we use: https://docs.python.org/3/library/os.path.html#os.path.getsize:~:text=os%2Epath%2Egetsize,inaccessible
size_444 = os.path.getsize(path + "fermin_444.yuv")
size_422 = os.path.getsize(path + "fermin_422.yuv")
size_420 = os.path.getsize(path + "fermin_420.yuv")
size_411 = os.path.getsize(path + "fermin_411.yuv")

print("4:4:4:", size_444, "bytes")
print("4:2:2:", size_422, "bytes")
print("4:2:0:", size_420, "bytes")
print("4:1:1:", size_411, "bytes")

# This happens because we are implementing less resolution for chroma information than for luma information, 
# taking advantage of the human visual system's lower acuity for color differences than for luminance.


# For blurring the image (chroma/luma) we have used the suggested commands: FFmpeg extractplanes and mergeplanes from https://ffmpeg.org/ffmpeg-filters.html#extractplanes:~:text=ffmpeg%20%2Di%20video%2Eavi%20%2Dfilter%5Fcomplex%20%27extractplanes%3Dy%2Bu%2Bv%5By%5D%5Bu%5D%5Bv%5D%27%20%2Dmap%20%27%5By%5D%27%20y%2Eavi%20%2Dmap%20%27%5Bu%5D%27%20u%2Eavi%20%2Dmap%20%27%5Bv%5D%27%20v%2Eavi

# We first tryied this command (following the documentation)) -> ffmpeg -i ex3_results/fermin_444.yuv -filter_complex 'extractplanes=y+u+v[y][u][v]' -map '[y]' ex3_results/y.yuv -map '[u]' ex3_results/u.yuv -map '[v]' ex3_results/v.yuv
# But it returns an error: Picture size 0x0 is invalid. So we have to explicity define the size of the image (in this case 512x512) -> ffmpeg -s 512x512 -i ex3_results/fermin_444.yuv -filter_complex 'extractplanes=y+u+v[y][u][v]' -map '[y]' ex3_results/y.yuv -map '[u]' ex3_results/u.yuv -map '[v]' ex3_results/v.yuv
# Now since we are obtaining:
# Stream #0:0: Video: rawvideo (Y800 / 0x30303859), gray(progressive), 512x512, q=2-31, 52428 kb/s, 25 fps, 25 tbn
# Stream #1:0: Video: rawvideo (Y800 / 0x30303859), gray(progressive), 256x256, q=2-31, 13107 kb/s, 25 fps, 25 tbn
# Stream #2:0: Video: rawvideo (Y800 / 0x30303859), gray(progressive), 256x256, q=2-31, 13107 kb/s, 25 fps, 25 tbn
# We can see that Y has a resolution of 512x512, while U and V have half the resolution (256x256)
# Due to this, it seems that it uses a 4:2:0 chroma subsampling, instead of the 4:4:4 that we want. Since by default is uses yuv420p (https://ffmpeg.org/ffmpeg-formats.html?#rawvideo:~:text=Default%20value%20is%20yuv420p%2E)
# Then, we have to also explicitly define the pixel format -> ffmpeg -s 512x512 -pix_fmt yuv444p -i ex3_results/fermin_444.yuv -filter_complex 'extractplanes=y+u+v[y][u][v]' -map '[y]' ex3_results/y.yuv -map '[u]' ex3_results/u.yuv -map '[v]' ex3_results/v.yuv

# Following the documentation, we apply the blur with boxblur (https://ffmpeg.org/ffmpeg-filters.html?#boxblur)
# -> ffmpeg -s 512x512 -pix_fmt yuv444p -i ex3_results/u.yuv -vf "boxblur=20:2" ex3_results/u_blur.yuv
# -> ffmpeg -s 512x512 -pix_fmt yuv444p -i ex3_results/v.yuv -vf "boxblur=20:2" ex3_results/v_blur.yuv
# -> ffmpeg -s 512x512 -pix_fmt yuv444p -i ex3_results/y.yuv -vf "boxblur=20:2" ex3_results/y_blur.yuv
# (We have not merge the planes back toghether)

# However, we can directly apply the boxblur to the image (instead of channel by chanel as the documentation suggests extractplanes and mergeplanes):
# -> ffmpeg -s 512x512 -pix_fmt yuv444p -i ex3_results/fermin_444.yuv -vf "boxblur=lr=20:lp=2:cr=0:cp=0" ex3_results/fermin_444_luma_blur.yuv
# -> ffmpeg -s 512x512 -pix_fmt yuv444p -i ex3_results/fermin_444.yuv -vf "boxblur=lr=0:lp=0:cr=20:cp=2" ex3_results/fermin_444_chroma_blur.yuv

# Now we visualize the results with ffplay (https://ffmpeg.org/ffmpeg-formats.html?#rawvideo)
# -> ffplay -f rawvideo -pixel_format yuv444p -video_size 512x512 ex3_results/fermin_444.yuv
# -> ffplay -f rawvideo -pixel_format yuv444p -video_size 512x512 ex3_results/fermin_444_chroma_blur.yuv
# -> ffplay -f rawvideo -pixel_format yuv444p -video_size 512x512 ex3_results/fermin_444_luma_blur.yuv

# Observing the results, we can crearly see that with the same value of blur, the luma is more sentitive than the chroma.
# The fermin_444_luma_blur.yuv is extremely blurred, while fermin_444_chroma_blur.yuv is still very clear.



# Exercise 4: Resize with FFmpeg

# From https://ffmpeg.org/ffmpeg-filters.html?#scale:~:text=ffmpeg%20%2Di%20infile%20%2Dvf%20scale%3D640%3A360%20outfile

# -> ffmpeg -i images/fermin.jpg -vf "scale=iw/2:ih/2" ex4_results/fermin_unmig.jpg
# -> ffmpeg -i images/fermin.jpg -vf "scale=iw/4:ih/4" ex4_results/fermin_unquart.jpg
# -> ffmpeg -i images/fermin.jpg -vf "scale=iw/8:ih/8" ex4_results/fermin_unvuite.jpg

# By default, ffmpeg uses a scale algorithm called 'bicubic' (https://www.ffmpeg.org/ffmpeg-scaler.html#scaler_005foptions:~:text=Default%20value%20is%20%E2%80%98bicubic%E2%80%99%2E)
# We try others algorihms using -sws_flags:
# -> ffmpeg -i images/fermin.jpg -vf "scale=iw/2:ih/2" -sws_flags gauss ex4_results/fermin_unmig_gauss.jpg
# -> ffmpeg -i images/fermin.jpg -vf "scale=iw/2:ih/2" -sws_flags experimental ex4_results/fermin_unmig_experimental.jpg

# More blurry the default (bicubic) than the gauss and exerimental.

# To automate the process, we can use the subprocess library (import subprocess) from https://www.geeksforgeeks.org/python/executing-shell-commands-with-python/

# We have added the functions to the already created class.
'''
    def resize(self, input_path, width, height, output_path):
            
            subprocess.run(["ffmpeg", "-i", input_path, "-vf", f"scale={width}:{height}", output_path], shell=True)
    
    def resize_mitat(self, input_path, output_path):
        
        subprocess.run(["ffmpeg", "-i", input_path, "-vf", "scale=iw/2:ih/2", output_path], shell=True)
'''


# Exercise 5: Zigzag
print("\nEXERCISE 5: ")
matrix_8x8 = [[ 1,  2,  3,  4,  5,  6,  7,  8],         # We create the 8x8 matrix (https://www.geeksforgeeks.org/python/python-matrix/)
              [ 9, 10, 11, 12, 13, 14, 15, 16],
              [17, 18, 19, 20, 21, 22, 23, 24],
              [25, 26, 27, 28, 29, 30, 31, 32],
              [33, 34, 35, 36, 37, 38, 39, 40],
              [41, 42, 43, 44, 45, 46, 47, 48],
              [49, 50, 51, 52, 53, 54, 55, 56],
              [57, 58, 59, 60, 61, 62, 63, 64]]

rows = len(matrix_8x8)
columns = len(matrix_8x8[0])
print(rows)
print(columns)

# From https://www.reddit.com/r/learnpython/comments/pgkzzl/how_do_i_get_all_the_diagonals_from_a_matrix/

length = len(matrix_8x8)

new = []
n = 0

while n <= length - 1:
    i = n
    j = 0

    temp = []

    while i >= 0 and j <= length - 1:
        temp.append(matrix_8x8[i][j])

        i -= 1
        j += 1

    new.append(temp)

    n += 1

k = 1

while k <= length - 1:
    i = length - 1
    j = k

    temp = []

    while i >= 0 and j <= length - 1:
        temp.append(matrix_8x8[i][j])

        i -= 1
        j += 1

    new.append(temp)

    k += 1

print(new)

# With this approach, we obtain [[1], [9, 2], [17, 10, 3], [25, 18, 11, 4], [33, 26, 19, 12, 5], [41, 34, 27, 20, 13, 6], [49, 42, 35, 28, 21, 14, 7], [57, 50, 43, 36, 29, 22, 15, 8], [58, 51, 44, 37, 30, 23, 16], [59, 52, 45, 38, 31, 24], [60, 53, 46, 39, 32], [61, 54, 47, 40], [62, 55, 48], [63, 56], [64]]
# Not exactly the zigzag (serpentine) order. So we have to reverse the 2nd, 4th, 6th, etc. diagonal (the ones that go down) -> even

for diagonal in range(len(new)):
    if diagonal % 2 == 1:
        new[diagonal].reverse()

print("\n", new)

# We implemented in the created class.
# Now we do the inverse zigzag function -> direcly in the class

print("\nChecking the functions:")

print(matrix_8x8, "\n")

zigzag_result = pec().zigzag(matrix_8x8)
print(zigzag_result)

print("\n", pec().inverse_zigzag(zigzag_result))

'''
This zigzag (serpentine) order is from the CAVLC entropy coding, that is specifically applied to encode residual DCT coefficient blocks in zigzag order after quantization. 
It orders the quantized transform coefficients from low to high spatial frequencies, so the many high-frequency zeros tend to be grouped together and can be compressed efficiently with run-length/entropy coding.
'''

# Execise 6: DCT + Quantization

print("\nEXERCISE 6:")

img_gray = cv2.imread("C:/SCAV/video-coding-materials/S1/images/fermin.jpg", cv2.IMREAD_GRAYSCALE)
h, w = img_gray.shape
block_8x8 = img_gray[h//2 : h//2 + 8, w//2 : w//2 + 8]

print("Original 8x8 block:\n", block_8x8)

for q in [90, 50, 10]:
    encoded = pec().dct_encode(block_8x8, quality=q)
    decoded = pec().dct_decode(encoded, quality=q)
    
    print("\n--- Quality =", q, "---")
    print("Quantized DCT coefficients:\n", encoded)
    print("Reconstructed 8x8 block:\n", decoded)

'''
As the quality factor decreases (from 90 to 50 and 10), the scaling factor increases the values 
in the quantization table, especially in the bottom-right region, which corresponds to high spatial frequencies.
Larger quantization divisors force high-frequency coefficients to round to zero (leaving only the DC value -6 at quality 10),
removing fine details and turning the reconstructed block into a uniform 68.

'''

# Exercise 7: Run-Length Encoding (RLE)
print("\nEXERCISE 7:")

# We use the quantized block at quality 50 from Exercise 6
quantized_50 = pec().dct_encode(block_8x8, quality=50)
zigzag_50 = pec().zigzag(quantized_50)

rle_encoded = pec().rle_encode(zigzag_50)
rle_decoded = pec().rle_decode(rle_encoded)

print("Zigzag output (64 values):\n", zigzag_50)
print("\nRLE encoded (count, value):\n", rle_encoded)
print("\nCompression: from", len(zigzag_50), "values to", len(rle_encoded), "pairs")
print("Matches original zigzag?:", zigzag_50 == rle_decoded)

'''
Exercise 7:
Because zigzag scanning groups all the high-frequency zeros together at the end, Run-Length Encoding (RLE)
compresses the 64 values into just 5 (count, value) pairs: [(1, -31), (1, 1), (3, 0), (1, -1), (58, 0)].
Decoding restores the exact original list (Matches original zigzag?: True), proving it is a lossless compression step.

'''

#Exercise 8: Mini-JPEG vs FFmpeg
#grayscale image (or the Y channel) → 8x8 blocks → DCT → quantization → zigzag → RLE
print("\nEXERCISE 8:")

img_gray = cv2.imread("images/fermin.jpg", cv2.IMREAD_GRAYSCALE)
raw_bytes = img_gray.size

print("Original image shape:", img_gray.shape)
print("Original grayscale raw size:", raw_bytes, "bytes")

print("\n--- Mini-JPEG (3 Quality Factors) ---")
for q in [90, 50, 10]:
    rle_data, orig_shape, pad_shape = pec().mini_jpeg_encode(img_gray, quality=q)
    rec_img = pec().mini_jpeg_decode(rle_data, orig_shape, pad_shape, quality=q)

    #Each RLE pair (count, value) takes 2 bytes (1 byte for count + 1 byte for value)
    compressed_bytes = len(rle_data) * 2
    psnr_val = pec().calculate_psnr(img_gray, rec_img)

    cv2.imwrite("ex8_results/fermin_minijpeg_q" + str(q) + ".png", rec_img)
    print("Quality =", q, "| RLE pairs:", len(rle_data), "| Estimated bytes:", compressed_bytes, "| PSNR:", round(psnr_val, 2), "dB")

print("\n--- FFmpeg Comparison ---")
cv2.imwrite("ex8_results/fermin_gray_input.png", img_gray)

#In FFmpeg, -q:v goes from 2 (best quality) to 31 (worst quality / hardest compression)
#https://ffmpeg.org/ffmpeg.html#Main-options
for qv in [2, 15, 31]:
    out_jpg = "ex8_results/ffmpeg_qv" + str(qv) + ".jpg"
    subprocess.run(["ffmpeg", "-y", "-i", "ex8_results/fermin_gray_input.png", "-vf", "format=gray", "-q:v", str(qv), out_jpg],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    ff_img = cv2.imread(out_jpg, cv2.IMREAD_GRAYSCALE)
    ff_bytes = os.path.getsize(out_jpg)
    ff_psnr = pec().calculate_psnr(img_gray, ff_img)
    print("FFmpeg -q:v", qv, "| File size:", ff_bytes, "bytes | PSNR:", round(ff_psnr, 2), "dB")

'''
Lowering Mini-JPEG quality (90 -> 50 -> 10) reduces the size from 59,518 bytes (57.82 dB) down to 23,538 bytes (33.44 dB).
However, at a similar PSNR (~33.5 dB), FFmpeg's hardest grayscale compression (-q:v 31) achieves 6,122 bytes (~3.8x smaller)
because standard JPEG packs the RLE symbols into variable-length bit codes (Huffman coding) instead of using fixed 2-byte pairs.

'''

#Exercise 9: DWT: JPEG vs JPEG2000 battle
print("\nEXERCISE 9:")
img_gray = cv2.imread("images/fermin.jpg", cv2.IMREAD_GRAYSCALE)

#DWT Encode, Decode & Show Subbands (LL, LH, HL, HH)
codec = dwt_codec(wavelet='haar')
LL, LH, HL, HH = codec.encode(img_gray)
reconstructed_dwt = codec.decode(LL, LH, HL, HH)

print("DWT exact reconstruction?", np.array_equal(img_gray, reconstructed_dwt))

fig, axes = plt.subplots(2, 2, figsize=(8, 8))
axes[0, 0].imshow(LL, cmap='gray')
axes[0, 0].set_title("LL (Approximation)")
axes[0, 1].imshow(LH, cmap='gray')
axes[0, 1].set_title("LH (Horizontal details)")
axes[1, 0].imshow(HL, cmap='gray')
axes[1, 0].set_title("HL (Vertical details)")
axes[1, 1].imshow(HH, cmap='gray')
axes[1, 1].set_title("HH (Diagonal details)")
for ax in axes.flat:
    ax.axis('off')
plt.tight_layout()
plt.savefig("ex9_results/dwt_subbands.png")
plt.close()

#Compress the same image to JPEG and JPEG2000 at the same small file size
jpeg_out = "ex9_results/battle_jpeg.jpg"
subprocess.run(["ffmpeg", "-y", "-i", "images/fermin.jpg", "-q:v", "31", jpeg_out],
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
jpeg_size = os.path.getsize(jpeg_out)

#Find the compression_level in JPEG2000 (libopenjpeg) that matches the JPEG file size. https://ffmpeg.org/ffmpeg-codecs.html#libopenjpeg
#Using -pix_fmt rgb24 so OpenCV can read the .jp2 file directly 
jp2_out = "ex9_results/battle_jpeg2000.jp2"
best_diff = float('inf')
best_lvl = 1
for lvl in [60, 80, 100, 120, 140, 160, 180]:
    temp_jp2 = "ex9_results/temp.jp2"
    subprocess.run(["ffmpeg", "-y", "-i", "images/fermin.jpg", "-c:v", "libopenjpeg", "-pix_fmt", "rgb24", "-compression_level", str(lvl), temp_jp2],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if os.path.exists(temp_jp2):
        diff = abs(os.path.getsize(temp_jp2) - jpeg_size)
        if diff < best_diff:
            best_diff = diff
            best_lvl = lvl
            os.replace(temp_jp2, jp2_out)

if os.path.exists("ex9_results/temp.jp2"):
    os.remove("ex9_results/temp.jp2")

jp2_size = os.path.getsize(jp2_out)
print("JPEG file size:", jpeg_size, "bytes")
print("JPEG2000 file size (compression_level=" + str(best_lvl) + "):", jp2_size, "bytes")

#Compare PSNR and SSIM using FFmpeg filters
#FFmpeg PSNR filter: https://ffmpeg.org/ffmpeg-filters.html#psnr
#FFmpeg SSIM filter: https://ffmpeg.org/ffmpeg-filters.html#ssim
print("\n--- FFmpeg PSNR & SSIM Metrics ---")
for name, path, size in [("JPEG", jpeg_out, jpeg_size), ("JPEG2000", jp2_out, jp2_size)]:
    res = subprocess.run(
        ["ffmpeg", "-i", path, "-i", "images/fermin.jpg", "-lavfi", "[0:v][1:v]psnr;[0:v][1:v]ssim", "-f", "null", "-"],
        capture_output=True, text=True
    )
    psnr_avg = ""
    ssim_all = ""
    for line in res.stderr.splitlines():
        if "Parsed_psnr" in line:
            psnr_avg = round(float(line.split("average:")[1].split()[0]), 2)
        if "Parsed_ssim" in line:
            ssim_all = round(float(line.split("All:")[1].split()[0]), 4)

    print(name, "| File size:", size, "bytes | PSNR:", psnr_avg, "dB | SSIM:", ssim_all)

#Save side-by-side comparison + zoomed crop to inspect artifacts
orig_rgb = cv2.cvtColor(cv2.imread("images/fermin.jpg"), cv2.COLOR_BGR2RGB)
jpeg_rgb = cv2.cvtColor(cv2.imread(jpeg_out), cv2.COLOR_BGR2RGB)
jp2_rgb = cv2.cvtColor(cv2.imread(jp2_out), cv2.COLOR_BGR2RGB)

h, w, _ = orig_rgb.shape
crop_slice = (slice(h//3, h//3 + 120), slice(w//3, w//3 + 120))

fig, axes = plt.subplots(2, 3, figsize=(12, 8))
titles = ["Original", "JPEG (" + str(jpeg_size) + " B)", "JPEG2000 (" + str(jp2_size) + " B)"]
imgs = [orig_rgb, jpeg_rgb, jp2_rgb]

for idx in range(3):
    axes[0, idx].imshow(imgs[idx])
    axes[0, idx].set_title(titles[idx])
    axes[0, idx].axis('off')
    axes[1, idx].imshow(imgs[idx][crop_slice])
    axes[1, idx].set_title("Zoomed (" + titles[idx] + ")")
    axes[1, idx].axis('off')

plt.tight_layout()
plt.savefig("ex9_results/jpeg_vs_jp2_artifacts.png")
plt.close()

'''
One paragraph: if JPEG2000 wins… why is the whole world still using JPEG?

At a similar file size (around 6,000 bytes), JPEG2000 gets better PSNR (34.21 dB vs 33.98 dB) and SSIM (0.9489 vs 0.9367) than standard JPEG.
In the zoomed images, JPEG shows clear 8x8 square blocks (blocking) around the collar and the nike logo, while JPEG2000 keeps the edges smooth.
Even though JPEG2000 looks better, the whole world still uses standard JPEG because JPEG was already everywhere before JPEG2000 was created.
Also, JPEG2000 is more expensive (computationaly speaking), and had patent doubts at the beginning,
and web browsers like Chrome and Firefox never added native support for processing it.

'''

