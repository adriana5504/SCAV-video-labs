import io
import tempfile
from pathlib import Path
import subprocess
from typing import Literal

import cv2
import numpy as np

import json
import math
import httpx

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

from P1.services.color import Color
from P1.services.ffmpeg_utils import FFmpegUtils

from P1.services.jpeg.codec import MiniJPEGCodec
from P1.services.metrics import ImageMetrics

app = FastAPI(title="Practice 1 - JPEG as a Service")


@app.get("/health")
def health():
    return {"status": "ok"}


async def read_image(file: UploadFile):
    """
    Read an uploaded image as a NumPy array.
    Used by the Mini-JPEG endpoint.
    """

    contents = await file.read()

    image_array = np.frombuffer(contents, dtype=np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if image is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid or unsupported image file"
        )

    return image


def image_response(image, filename):
    """
    Convert a NumPy image into PNG bytes.
    """

    success, buffer = cv2.imencode(".png", image)

    if not success:
        raise HTTPException(
            status_code=500,
            detail="Could not encode the output image"
        )

    return StreamingResponse(
        io.BytesIO(buffer.tobytes()),
        media_type="image/png",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        }
    )



# First endpoint: RGB to YUV conversion
class RGBInput(BaseModel):
    r: int = Field(ge=0, le=255)
    g: int = Field(ge=0, le=255)
    b: int = Field(ge=0, le=255)


@app.post("/color/rgb-to-yuv")
def rgb_to_yuv_endpoint(rgb: RGBInput):

    color = Color()
    y, u, v = color.rgb_to_yuv_limited(rgb.r, rgb.g, rgb.b)

    return {
        "y": y,
        "u": u,
        "v": v
    }

# Second endpoint: Resize
@app.post("/image/resize")
async def resize_endpoint(
    file: UploadFile = File(...),
    width: int = Form(..., gt=0),
    height: int = Form(..., gt=0)
):

    if width * height > 20_000_000:
        raise HTTPException(
            status_code=400,
            detail="Requested image is too large"
        )

    # Read the uploaded image
    image_bytes = await file.read()

    if not image_bytes:
        raise HTTPException(
            status_code=400,
            detail="Empty image file"
        )

    # Verify that the uploaded file is a valid image
    image_array = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if image is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid or unsupported image"
        )

    # Create temporary input and output files
    shared_dir = Path("/data") if Path("/data").is_dir() else None
    with tempfile.TemporaryDirectory(dir=shared_dir) as temp_dir:

        input_path = Path(temp_dir) / "input.png"
        output_path = Path(temp_dir) / "resized.png"

        # Save the uploaded image as PNG
        cv2.imwrite(str(input_path), image)

        # Call our S1 FFmpeg service
        ffmpeg = FFmpegUtils()

        try:
            ffmpeg.resize(
                input_path,
                width,
                height,
                output_path
            )
        except (subprocess.CalledProcessError, FileNotFoundError, httpx.HTTPError) as error:
            raise HTTPException(
                status_code=500,
                detail=f"FFmpeg resizing failed: {error}"
            )

        # Read the processed image before temporary files are deleted
        result_bytes = output_path.read_bytes()

    # Return the resized image to the client
    return StreamingResponse(
        io.BytesIO(result_bytes),
        media_type="image/png",
        headers={
            "Content-Disposition":
                'attachment; filename="resized.png"'
        }
    )

# Endpoint 3 for chroma subsampling
@app.post("/image/chroma")
async def chroma_endpoint(
    file: UploadFile = File(...),
    mode: Literal["4:4:4", "4:2:2", "4:2:0"] = Form(...)
):
    # Read uploaded image
    image_bytes = await file.read()

    if not image_bytes:
        raise HTTPException(
            status_code=400,
            detail="Empty image file"
        )

    # Check that the input is a valid image
    image_array = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if image is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid or unsupported image"
        )

    # Create temporary files
    shared_dir = Path("/data") if Path("/data").is_dir() else None
    with tempfile.TemporaryDirectory(dir=shared_dir) as temp_dir:

        input_path = Path(temp_dir) / "input.png"
        output_path = Path(temp_dir) / "chroma.png"

        # Save image to temporary input file
        if not cv2.imwrite(str(input_path), image):
            raise HTTPException(
                status_code=500,
                detail="Could not save temporary input image"
            )

        # Call existing S1 chroma subsampling method
        ffmpeg = FFmpegUtils()

        try:
            ffmpeg.chroma_subsampling(
                input_path,
                mode,
                output_path
            )

        except (subprocess.CalledProcessError, FileNotFoundError, httpx.HTTPError) as error:
            raise HTTPException(
                status_code=500,
                detail=f"FFmpeg chroma subsampling failed: {error}"
            ) from error

        # Read output before the temporary directory is deleted
        if not output_path.is_file():
            raise HTTPException(
                status_code=500,
                detail="FFmpeg did not produce an output image"
            )

        result_bytes = output_path.read_bytes()

    return StreamingResponse(
        io.BytesIO(result_bytes),
        media_type="image/png",
        headers={
            "Content-Disposition":
                'attachment; filename="chroma.png"'
        }
    )

#4th endpoint: Mini-JPEG encode (returns size and PSNR)
@app.post("/jpeg/encode")
async def jpeg_encode_endpoint(
    file: UploadFile = File(...),
    quality: int = Form(50, ge=1, le=100)
):
    image = await read_image(file)

    #Convert BGR image to grayscale as MiniJPEGCodec expects it
    img_gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    #Encode and decode using S1 MiniJPEGCodec
    codec = MiniJPEGCodec()
    rle_stream, orig_shape, padded_shape = codec.mini_jpeg_encode(img_gray, quality=quality)
    reconstructed = codec.mini_jpeg_decode(rle_stream, orig_shape, padded_shape, quality=quality)

    #Calculate PSNR using S1 ImageMetrics
    metrics = ImageMetrics()
    psnr_value = metrics.calculate_psnr(img_gray, reconstructed)
    psnr_out = None if math.isinf(psnr_value) else round(float(psnr_value), 4)

    #Calculate original and compressed sizes
    original_size_bytes = int(img_gray.nbytes)
    rle_pairs_count = len(rle_stream)
    compressed_size_bytes = len(json.dumps(rle_stream).encode("utf-8"))

    return { #What we see in the output of the endpoint (response)
        "quality": quality,
        "original_shape": list(orig_shape),
        "original_size_bytes": original_size_bytes,
        "rle_pairs_count": rle_pairs_count,
        "compressed_size_bytes": compressed_size_bytes,
        "psnr_db": psnr_out
    }

# 5th endpoint: POST /battle: JPEG vs JPEG2000
@app.post("/battle")
async def battle_endpoint(
    file: UploadFile = File(...),
    target_size_bytes: int = Form(..., gt=0)
):
    image_bytes = await file.read()

    if not image_bytes:
        raise HTTPException(
            status_code=400,
            detail="Empty image file"
        )

    image_array = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if image is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid or unsupported image"
        )

    shared_dir = Path("/data") if Path("/data").is_dir() else None
    with tempfile.TemporaryDirectory(dir=shared_dir) as temp_dir:
        input_path = Path(temp_dir) / "input.png"
        cv2.imwrite(str(input_path), image)

        ffmpeg = FFmpegUtils()
        try:
            result = ffmpeg.battle(input_path, target_size_bytes)
        except (subprocess.CalledProcessError, FileNotFoundError, httpx.HTTPError, RuntimeError) as error:
            raise HTTPException(
                status_code=500,
                detail=f"JPEG vs JPEG2000 battle failed: {error}"
            ) from error

    return result

