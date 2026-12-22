import asyncio
import io
import tempfile
from pathlib import Path
import subprocess
import threading
from typing import Literal

import cv2
import numpy as np

import json
import math
import httpx

import zipfile

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask

from P2.services.color import Color
from P2.services.ffmpeg_utils import FFmpegUtils

from P2.services.jpeg.codec import MiniJPEGCodec
from P2.services.metrics import ImageMetrics


app = FastAPI(title="P2 - MP4 Video Service")

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Keep request bodies bounded before OpenCV/FFmpeg see them.  The decoded-image
# limit below also protects against compressed image bombs.
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_VIDEO_UPLOAD_BYTES = 100 * 1024 * 1024
MAX_VIDEO_OUTPUT_BYTES = 200 * 1024 * 1024
MAX_REQUEST_BYTES = MAX_VIDEO_UPLOAD_BYTES + 256 * 1024
MAX_IMAGE_PIXELS = 20_000_000
MAX_TARGET_SIZE_BYTES = 50_000_000
PROCESSING_SLOTS = threading.BoundedSemaphore(value=4)


@app.middleware("http")
async def request_size_limit(request: Request, call_next):
    content_length = request.headers.get("content-length")
    if content_length is not None:
        try:
            if int(content_length) > MAX_REQUEST_BYTES:
                return JSONResponse(
                    status_code=413,
                    content={"detail": "Request body is too large"},
                )
        except ValueError:
            return JSONResponse(
                status_code=400,
                content={"detail": "Invalid Content-Length header"},
            )
    return await call_next(request)


@app.get("/health")
def health():
    return {"status": "ok"}


def validate_upload_filename(file: UploadFile):
    """Reject path-like upload names; endpoints never use client names as paths."""
    filename = file.filename or ""
    if (
        filename in {".", ".."}
        or "/" in filename
        or "\\" in filename
        or any(ord(char) < 32 for char in filename)
    ):
        raise HTTPException(status_code=400, detail="Invalid upload filename")


async def read_upload_bytes(file: UploadFile) -> bytes:
    """Read an upload in bounded chunks instead of allocating it all at once."""
    validate_upload_filename(file)
    chunks = []
    total = 0
    while True:
        chunk = await file.read(1024 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="Uploaded file is too large")
        chunks.append(chunk)
    return b"".join(chunks)


async def save_upload_file(file: UploadFile, destination: Path, max_bytes: int):
    """Stream a large upload to a private temporary path with a hard limit."""
    validate_upload_filename(file)
    total = 0
    with destination.open("wb") as stream:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise HTTPException(status_code=413, detail="Uploaded video is too large")
            stream.write(chunk)
    if total == 0:
        raise HTTPException(status_code=400, detail="Empty video file")
    return total


def decode_image_bytes(contents: bytes):
    if not contents:
        raise HTTPException(status_code=400, detail="Empty image file")
    image_array = np.frombuffer(contents, dtype=np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid or unsupported image file",
        )
    if image.shape[0] * image.shape[1] > MAX_IMAGE_PIXELS:
        raise HTTPException(status_code=413, detail="Decoded image is too large")
    return image


async def read_image(file: UploadFile):
    """
    Read an uploaded image as a NumPy array.
    Used by the Mini-JPEG endpoint.
    """

    contents = await read_upload_bytes(file)
    return await run_processing(decode_image_bytes, contents)


async def run_processing(function, *args):
    """Run CPU/subprocess work off the event loop with a small admission limit."""
    try:
        acquired = await asyncio.wait_for(
            asyncio.to_thread(PROCESSING_SLOTS.acquire, True, 0.1),
            timeout=0.25,
        )
    except asyncio.TimeoutError:
        raise HTTPException(status_code=429, detail="Too many media jobs; retry later")
    if not acquired:
        raise HTTPException(status_code=429, detail="Too many media jobs; retry later")
    try:
        return await asyncio.to_thread(function, *args)
    finally:
        PROCESSING_SLOTS.release()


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


def encode_mini_jpeg_result(image, quality):
    """Run the CPU-heavy mini-JPEG round trip as one bounded job."""
    # Convert BGR image to grayscale as MiniJPEGCodec expects it.
    img_gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    codec = MiniJPEGCodec()
    rle_stream, orig_shape, padded_shape = codec.mini_jpeg_encode(
        img_gray, quality=quality
    )
    reconstructed = codec.mini_jpeg_decode(
        rle_stream, orig_shape, padded_shape, quality=quality
    )

    metrics = ImageMetrics()
    psnr_value = metrics.calculate_psnr(img_gray, reconstructed)
    psnr_out = None if math.isinf(psnr_value) else round(float(psnr_value), 4)

    return {
        "quality": quality,
        "original_shape": list(orig_shape),
        "original_size_bytes": int(img_gray.nbytes),
        "rle_pairs_count": len(rle_stream),
        "compressed_size_bytes": len(json.dumps(rle_stream).encode("utf-8")),
        "psnr_db": psnr_out,
    }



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

    if width * height > MAX_IMAGE_PIXELS:
        raise HTTPException(
            status_code=400,
            detail="Requested image is too large"
        )

    # Read the uploaded image
    image = await read_image(file)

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
            await run_processing(
                ffmpeg.resize,
                input_path,
                width,
                height,
                output_path
            )
        except subprocess.TimeoutExpired as error:
            raise HTTPException(status_code=504, detail="FFmpeg resizing timed out") from error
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


# S2 Exercise 2: video resolution change via the FFmpeg worker.
def _even_dimension(value: float) -> int:
    """Round a scaled dimension to an even value for yuv420-compatible output."""
    return max(2, int(round(value / 2.0) * 2))


RESOLUTION_PROFILES = (
    {"name": "2160p", "short_side": 2160, "bitrate": "12000k"},
    {"name": "1440p", "short_side": 1440, "bitrate": "6000k"},
    {"name": "1080p", "short_side": 1080, "bitrate": "4500k"},
    {"name": "720p", "short_side": 720, "bitrate": "2500k"},
    {"name": "480p", "short_side": 480, "bitrate": "1000k"},
    {"name": "360p", "short_side": 360, "bitrate": "600k"},
)


def resolution_options_for_source(width: int, height: int):
    """Return non-upscaled, aspect-preserving profiles for a source video."""
    if width <= 0 or height <= 0:
        return []
    portrait = height > width
    source_short_side = min(width, height)
    source_short_side -= source_short_side % 2
    aspect = width / height
    options = []
    for profile in RESOLUTION_PROFILES:
        short_side = profile["short_side"]
        if short_side > source_short_side:
            continue
        if portrait:
            target_width = short_side
            target_height = _even_dimension(short_side / aspect)
        else:
            target_height = short_side
            target_width = _even_dimension(short_side * aspect)
        options.append({
            "name": profile["name"],
            "width": target_width,
            "height": target_height,
            "bitrate": profile["bitrate"],
        })
    return options


def validate_video_resize_dimensions(width: int, height: int, source_width: int, source_height: int):
    if width <= 0 or height <= 0 or width % 2 or height % 2:
        raise HTTPException(status_code=400, detail="Video dimensions must be positive even numbers")
    if width * height > MAX_IMAGE_PIXELS:
        raise HTTPException(status_code=400, detail="Requested video resolution is too large")
    if width > source_width or height > source_height:
        raise HTTPException(
            status_code=400,
            detail="Upscaling is not enabled; choose a resolution no larger than the source",
        )


@app.post("/video/resize")
async def video_resize_endpoint(
    file: UploadFile = File(...),
    width: int = Form(..., gt=0),
    height: int = Form(..., gt=0),
):
    shared_dir = Path("/data") if Path("/data").is_dir() else None
    with tempfile.TemporaryDirectory(dir=shared_dir) as temp_dir:
        input_path = Path(temp_dir) / "input.mp4"
        output_path = Path(temp_dir) / "resized.mp4"
        await save_upload_file(file, input_path, MAX_VIDEO_UPLOAD_BYTES)

        ffmpeg = FFmpegUtils()
        try:
            metadata = await run_processing(ffmpeg.probe_video_info, input_path)
            source_video = metadata.get("video", {})
            source_width = int(source_video.get("width") or 0)
            source_height = int(source_video.get("height") or 0)
            validate_video_resize_dimensions(width, height, source_width, source_height)
            await run_processing(
                ffmpeg.resize_video,
                input_path,
                width,
                height,
                output_path,
            )
        except HTTPException:
            raise
        except (subprocess.TimeoutExpired, httpx.TimeoutException) as error:
            raise HTTPException(status_code=504, detail="FFmpeg video resizing timed out") from error
        except (subprocess.CalledProcessError, FileNotFoundError, httpx.HTTPError, ValueError, KeyError, json.JSONDecodeError) as error:
            raise HTTPException(status_code=500, detail=f"FFmpeg video resizing failed: {error}") from error

        if not output_path.is_file():
            raise HTTPException(status_code=500, detail="FFmpeg did not produce a video")
        if output_path.stat().st_size > MAX_VIDEO_OUTPUT_BYTES:
            raise HTTPException(status_code=413, detail="Resized video is too large")
        result_bytes = output_path.read_bytes()

    return StreamingResponse(
        io.BytesIO(result_bytes),
        media_type="video/mp4",
        headers={"Content-Disposition": 'attachment; filename="resized.mp4"'},
    )

# P2 exercise 4/6: Encoding ladder renditions (source-aware, H.264).
ENCODING_LADDER = (
    {"name": "2160p", "width": 3840, "height": 2160, "bitrate": "12000k"},
    {"name": "1440p", "width": 2560, "height": 1440, "bitrate": "6000k"},
    {"name": "1080p", "width": 1920, "height": 1080, "bitrate": "4500k"},
    {"name": "720p", "width": 1280, "height": 720, "bitrate": "2500k"},
    {"name": "480p", "width": 854, "height": 480, "bitrate": "1000k"},
    {"name": "360p", "width": 640, "height": 360, "bitrate": "600k"},
)


def build_encoding_ladder_zip(input_path: Path, temp_dir: Path, zip_path: Path, rungs=None):
    """Generate each ladder rendition by reusing FFmpegUtils.resize_video."""
    rungs = tuple(rungs or ENCODING_LADDER)
    ffmpeg = FFmpegUtils()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_STORED) as archive:
        manifest = {"renditions": list(rungs)}
        for rung in rungs:
            output_path = temp_dir / f"bbb_{rung['name']}.mp4"
            ffmpeg.resize_video(
                input_path,
                rung["width"],
                rung["height"],
                output_path,
                video_bitrate=rung["bitrate"],
            )
            if not output_path.is_file() or output_path.stat().st_size == 0:
                raise RuntimeError(f"FFmpeg did not produce {rung['name']} rendition")
            archive.write(output_path, arcname=output_path.name)
        archive.writestr("ladder.json", json.dumps(manifest, indent=2))


@app.post("/video/ladder", response_class=FileResponse)
async def video_ladder_endpoint(file: UploadFile = File(...)):
    """Generate all non-upscaled ladder renditions and return them as a ZIP."""
    shared_dir = Path("/data") if Path("/data").is_dir() else None
    job = tempfile.TemporaryDirectory(dir=shared_dir)
    input_path = Path(job.name) / "input.mp4"
    zip_path = Path(job.name) / "encoding_ladder.zip"

    try:
        await save_upload_file(file, input_path, MAX_VIDEO_UPLOAD_BYTES)
        ffmpeg = FFmpegUtils()
        try:
            metadata = await run_processing(ffmpeg.probe_video_info, input_path)
            source_video = metadata.get("video", {})
            source_width = int(source_video.get("width") or 0)
            source_height = int(source_video.get("height") or 0)
            rungs = resolution_options_for_source(source_width, source_height)
            if not rungs:
                raise HTTPException(status_code=400, detail="Could not derive a supported ladder from the source resolution")
            await run_processing(
                build_encoding_ladder_zip, input_path, Path(job.name), zip_path, rungs
            )
        except HTTPException:
            raise
        except (subprocess.TimeoutExpired, httpx.TimeoutException) as error:
            raise HTTPException(
                status_code=504, detail="Encoding ladder generation timed out"
            ) from error
        except (
            subprocess.CalledProcessError,
            FileNotFoundError,
            httpx.HTTPError,
            RuntimeError,
            ValueError,
            KeyError,
            json.JSONDecodeError,
        ) as error:
            raise HTTPException(
                status_code=500, detail=f"Encoding ladder generation failed: {error}"
            ) from error

        if zip_path.stat().st_size > MAX_VIDEO_OUTPUT_BYTES:
            raise HTTPException(status_code=413, detail="Encoding ladder ZIP is too large")

        return FileResponse(
            zip_path,
            media_type="application/zip",
            filename="encoding_ladder.zip",
            background=BackgroundTask(job.cleanup),
        )
    except BaseException:
        job.cleanup()
        raise


# S2 Exercise 3: video chroma subsampling via the FFmpeg worker.
@app.post("/video/chroma")
async def video_chroma_endpoint(
    file: UploadFile = File(...),
    mode: Literal["4:4:4", "4:2:2", "4:2:0"] = Form(...),
):
    shared_dir = Path("/data") if Path("/data").is_dir() else None
    with tempfile.TemporaryDirectory(dir=shared_dir) as temp_dir:
        input_path = Path(temp_dir) / "input.mp4"
        output_path = Path(temp_dir) / "chroma.mp4"
        await save_upload_file(file, input_path, MAX_VIDEO_UPLOAD_BYTES)

        ffmpeg = FFmpegUtils()
        try:
            await run_processing(
                ffmpeg.chroma_subsampling_video,
                input_path,
                mode,
                output_path,
            )
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        except subprocess.TimeoutExpired as error:
            raise HTTPException(status_code=504, detail="FFmpeg video chroma conversion timed out") from error
        except (subprocess.CalledProcessError, FileNotFoundError, httpx.HTTPError) as error:
            raise HTTPException(status_code=500, detail=f"FFmpeg video chroma conversion failed: {error}") from error

        if not output_path.is_file():
            raise HTTPException(status_code=500, detail="FFmpeg did not produce a video")
        if output_path.stat().st_size > MAX_VIDEO_OUTPUT_BYTES:
            raise HTTPException(status_code=413, detail="Chroma-converted video is too large")
        result_bytes = output_path.read_bytes()

    return StreamingResponse(
        io.BytesIO(result_bytes),
        media_type="video/mp4",
        headers={"Content-Disposition": 'attachment; filename="chroma.mp4"'},
    )


# S2 Exercise 4: video metadata extracted with ffprobe JSON.
@app.post("/video/info")
async def video_info_endpoint(file: UploadFile = File(...)):
    shared_dir = Path("/data") if Path("/data").is_dir() else None
    with tempfile.TemporaryDirectory(dir=shared_dir) as temp_dir:
        input_path = Path(temp_dir) / "input.mp4"
        await save_upload_file(file, input_path, MAX_VIDEO_UPLOAD_BYTES)

        ffmpeg = FFmpegUtils()
        try:
            result = await run_processing(ffmpeg.probe_video_info, input_path)
        except subprocess.TimeoutExpired as error:
            raise HTTPException(status_code=504, detail="ffprobe video information timed out") from error
        except (subprocess.CalledProcessError, FileNotFoundError, httpx.HTTPError, json.JSONDecodeError) as error:
            raise HTTPException(status_code=400, detail=f"Could not inspect video: {error}") from error

    video = result.get("video", {})
    width = int(video.get("width") or 0)
    height = int(video.get("height") or 0)
    result["available_resolutions"] = resolution_options_for_source(width, height)
    return result


# S2 Exercise 5: one video plus three differently encoded audio tracks.
@app.post("/video/package")
async def video_package_endpoint(file: UploadFile = File(...)):
    shared_dir = Path("/data") if Path("/data").is_dir() else None
    with tempfile.TemporaryDirectory(dir=shared_dir) as temp_dir:
        input_path = Path(temp_dir) / "input.mp4"
        output_path = Path(temp_dir) / "bbb_4tracks.mp4"
        await save_upload_file(file, input_path, MAX_VIDEO_UPLOAD_BYTES)

        ffmpeg = FFmpegUtils()
        try:
            await run_processing(
                ffmpeg.package_video_audio_tracks,
                input_path,
                output_path,
            )
        except subprocess.TimeoutExpired as error:
            raise HTTPException(status_code=504, detail="FFmpeg audio packaging timed out") from error
        except (subprocess.CalledProcessError, FileNotFoundError, httpx.HTTPError) as error:
            raise HTTPException(status_code=500, detail=f"FFmpeg audio packaging failed: {error}") from error

        if not output_path.is_file():
            raise HTTPException(status_code=500, detail="FFmpeg did not produce the packaged video")
        if output_path.stat().st_size > MAX_VIDEO_OUTPUT_BYTES:
            raise HTTPException(status_code=413, detail="Packaged video is too large")
        result_bytes = output_path.read_bytes()

    return StreamingResponse(
        io.BytesIO(result_bytes),
        media_type="video/mp4",
        headers={"Content-Disposition": 'attachment; filename="bbb_4tracks.mp4"'},
    )


# S2 Exercise 6: count MP4 tracks and identify their type and codec.
@app.post("/video/tracks")
async def video_tracks_endpoint(file: UploadFile = File(...)):
    shared_dir = Path("/data") if Path("/data").is_dir() else None
    with tempfile.TemporaryDirectory(dir=shared_dir) as temp_dir:
        input_path = Path(temp_dir) / "input.mp4"
        await save_upload_file(file, input_path, MAX_VIDEO_UPLOAD_BYTES)

        ffmpeg = FFmpegUtils()
        try:
            result = await run_processing(ffmpeg.count_video_tracks, input_path)
        except subprocess.TimeoutExpired as error:
            raise HTTPException(status_code=504, detail="ffprobe track counting timed out") from error
        except (subprocess.CalledProcessError, FileNotFoundError, httpx.HTTPError, json.JSONDecodeError) as error:
            raise HTTPException(status_code=400, detail=f"Could not inspect video tracks: {error}") from error

    return result


# S2 Exercise 7: visualize motion vectors and codec block information.
@app.post("/video/macroblocks")
async def video_macroblocks_endpoint(file: UploadFile = File(...)):
    shared_dir = Path("/data") if Path("/data").is_dir() else None
    with tempfile.TemporaryDirectory(dir=shared_dir) as temp_dir:
        input_path = Path(temp_dir) / "input.mp4"
        output_path = Path(temp_dir) / "macroblocks_motion.mp4"
        await save_upload_file(file, input_path, MAX_VIDEO_UPLOAD_BYTES)

        ffmpeg = FFmpegUtils()
        try:
            await run_processing(
                ffmpeg.visualize_macroblocks_motion,
                input_path,
                output_path,
            )
        except subprocess.TimeoutExpired as error:
            raise HTTPException(status_code=504, detail="FFmpeg motion-vector visualization timed out") from error
        except (subprocess.CalledProcessError, FileNotFoundError, httpx.HTTPError) as error:
            raise HTTPException(status_code=500, detail=f"FFmpeg motion-vector visualization failed: {error}") from error

        if not output_path.is_file():
            raise HTTPException(status_code=500, detail="FFmpeg did not produce the visualization video")
        if output_path.stat().st_size > MAX_VIDEO_OUTPUT_BYTES:
            raise HTTPException(status_code=413, detail="Visualization video is too large")
        result_bytes = output_path.read_bytes()

    return StreamingResponse(
        io.BytesIO(result_bytes),
        media_type="video/mp4",
        headers={"Content-Disposition": 'attachment; filename="macroblocks_motion.mp4"'},
    )

@app.post("/video/convert", response_class=FileResponse)
async def video_convert_endpoint(
    file: UploadFile = File(...),
    codec: Literal["vp8", "vp9", "h265", "av1"] = Form(...),
):
    """Convert an uploaded video to the requested codec."""
    container = "webm" if codec in ("vp8", "vp9") else "mp4"
    shared_dir = Path("/data") if Path("/data").is_dir() else None
    job = tempfile.TemporaryDirectory(dir=shared_dir)
    input_path = Path(job.name) / "input"
    output_path = Path(job.name) / f"converted_{codec}.{container}"

    try:
        await save_upload_file(file, input_path, MAX_VIDEO_UPLOAD_BYTES)
        try:
            await run_processing(FFmpegUtils().convert_video, input_path, codec, output_path)
        except (subprocess.TimeoutExpired, httpx.TimeoutException) as error:
            raise HTTPException(status_code=504, detail="Video conversion timed out") from error
        except httpx.HTTPStatusError as error:
            status = {400: 422, 429: 429, 504: 504}.get(error.response.status_code, 502)
            raise HTTPException(status_code=status, detail="Could not convert video") from error
        except ValueError as error:
            raise HTTPException(status_code=422, detail="Invalid or unsupported video") from error
        except (FileNotFoundError, subprocess.CalledProcessError, httpx.RequestError) as error:
            raise HTTPException(status_code=502, detail="Video conversion failed") from error

        if not output_path.is_file() or output_path.stat().st_size == 0:
            raise HTTPException(status_code=502, detail="FFmpeg did not produce a video")
        if output_path.stat().st_size > MAX_VIDEO_OUTPUT_BYTES:
            raise HTTPException(status_code=413, detail="Converted video is too large")

        return FileResponse(
            output_path, media_type=f"video/{container}", filename=output_path.name,
            background=BackgroundTask(job.cleanup),
        )
    except BaseException:
        job.cleanup()
        raise


@app.post("/video/thumbnail", response_class=FileResponse)
async def video_thumbnail_endpoint(
    file: UploadFile = File(...),
    timestamp: float = Form(1.0, ge=0),
    image_format: Literal["jpg", "png"] = Form("jpg", alias="format"),
):
    """Extract a frame from an uploaded video and return it as an image."""
    if not math.isfinite(timestamp):
        raise HTTPException(status_code=422, detail="Timestamp must be finite")

    shared_dir = Path("/data") if Path("/data").is_dir() else None
    job = tempfile.TemporaryDirectory(dir=shared_dir)
    input_path = Path(job.name) / "input"
    output_path = Path(job.name) / f"thumbnail.{image_format}"

    try:
        await save_upload_file(file, input_path, MAX_VIDEO_UPLOAD_BYTES)
        try:
            await run_processing(
                FFmpegUtils().video_thumbnail,
                input_path,
                timestamp,
                image_format,
                output_path,
            )
        except (subprocess.TimeoutExpired, httpx.TimeoutException) as error:
            raise HTTPException(status_code=504, detail="Thumbnail extraction timed out") from error
        except httpx.HTTPStatusError as error:
            status = {400: 422, 429: 429, 504: 504}.get(error.response.status_code, 502)
            raise HTTPException(status_code=status, detail="Could not extract video thumbnail") from error
        except ValueError as error:
            raise HTTPException(status_code=422, detail="Invalid or unsupported video") from error
        except (FileNotFoundError, subprocess.CalledProcessError, httpx.RequestError) as error:
            raise HTTPException(status_code=502, detail="Thumbnail extraction failed") from error

        if not output_path.is_file() or output_path.stat().st_size == 0:
            raise HTTPException(status_code=502, detail="FFmpeg did not produce a thumbnail")

        media_type = "image/jpeg" if image_format == "jpg" else "image/png"
        return FileResponse(
            output_path,
            media_type=media_type,
            filename=output_path.name,
            background=BackgroundTask(job.cleanup),
        )
    except BaseException:
        job.cleanup()
        raise


@app.post("/video/histogram")
async def video_histogram_endpoint(file: UploadFile = File(...)):
    """Return a video of the per-frame Y, Cb, and Cr histograms."""
    shared_dir = Path("/data") if Path("/data").is_dir() else None
    with tempfile.TemporaryDirectory(dir=shared_dir) as temp_dir:
        input_path = Path(temp_dir) / "input.mp4"
        output_path = Path(temp_dir) / "yuv_histogram.mp4"
        await save_upload_file(file, input_path, MAX_VIDEO_UPLOAD_BYTES)

        try:
            await run_processing(FFmpegUtils().video_histogram, input_path, output_path)
        except (subprocess.TimeoutExpired, httpx.TimeoutException) as error:
            raise HTTPException(status_code=504, detail="Histogram rendering timed out") from error
        except (subprocess.CalledProcessError, FileNotFoundError, httpx.HTTPError) as error:
            if isinstance(error, httpx.HTTPStatusError) and error.response.status_code == 504:
                raise HTTPException(status_code=504, detail="Histogram rendering timed out") from error
            raise HTTPException(status_code=500, detail="Could not render the video histogram") from error

        if not output_path.is_file():
            raise HTTPException(status_code=500, detail="FFmpeg did not produce the histogram video")
        if output_path.stat().st_size > MAX_VIDEO_OUTPUT_BYTES:
            raise HTTPException(status_code=413, detail="Histogram video is too large")
        result = output_path.read_bytes()

    return StreamingResponse(
        io.BytesIO(result),
        media_type="video/mp4",
        headers={"Content-Disposition": 'attachment; filename="yuv_histogram.mp4"'},
    )


@app.post("/video/gop")
async def video_gop_endpoint(file: UploadFile = File(...)):
    """Return frame types and encoded packet sizes in presentation order."""
    shared_dir = Path("/data") if Path("/data").is_dir() else None
    with tempfile.TemporaryDirectory(dir=shared_dir) as temp_dir:
        input_path = Path(temp_dir) / "input.mp4"
        await save_upload_file(file, input_path, MAX_VIDEO_UPLOAD_BYTES)
        try:
            return await run_processing(FFmpegUtils().video_gop, input_path)
        except (subprocess.TimeoutExpired, httpx.TimeoutException) as error:
            raise HTTPException(status_code=504, detail="GOP inspection timed out") from error
        except httpx.HTTPStatusError as error:
            status = {400: 422, 429: 429, 504: 504}.get(error.response.status_code, 502)
            raise HTTPException(status_code=status, detail="Could not inspect video frames") from error
        except (subprocess.CalledProcessError, ValueError) as error:
            raise HTTPException(status_code=422, detail="Could not inspect video frames") from error
        except (FileNotFoundError, httpx.RequestError) as error:
            raise HTTPException(status_code=502, detail="GOP inspector unavailable") from error


# Endpoint 3 for chroma subsampling
@app.post("/image/chroma")
async def chroma_endpoint(
    file: UploadFile = File(...),
    mode: Literal["4:4:4", "4:2:2", "4:2:0"] = Form(...)
):
    # Read and validate the uploaded image before FFmpeg sees it.
    image_bytes = await read_upload_bytes(file)
    image = await run_processing(decode_image_bytes, image_bytes)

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
            await run_processing(
                ffmpeg.chroma_subsampling,
                input_path,
                mode,
                output_path
            )

        except subprocess.TimeoutExpired as error:
            raise HTTPException(status_code=504, detail="FFmpeg chroma subsampling timed out") from error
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

    return await run_processing(encode_mini_jpeg_result, image, quality)

# 5th endpoint: POST /battle: JPEG vs JPEG2000
@app.post("/battle")
async def battle_endpoint(
    file: UploadFile = File(...),
    target_size_bytes: int = Form(..., gt=0, le=MAX_TARGET_SIZE_BYTES)
):
    image_bytes = await read_upload_bytes(file)
    image = await run_processing(decode_image_bytes, image_bytes)

    shared_dir = Path("/data") if Path("/data").is_dir() else None
    with tempfile.TemporaryDirectory(dir=shared_dir) as temp_dir:
        input_path = Path(temp_dir) / "input.png"
        cv2.imwrite(str(input_path), image)

        ffmpeg = FFmpegUtils()
        try:
            result = await run_processing(ffmpeg.battle, input_path, target_size_bytes)
        except subprocess.TimeoutExpired as error:
            raise HTTPException(status_code=504, detail="JPEG vs JPEG2000 battle timed out") from error
        except (subprocess.CalledProcessError, FileNotFoundError, httpx.HTTPError, RuntimeError) as error:
            raise HTTPException(
                status_code=500,
                detail=f"JPEG vs JPEG2000 battle failed: {error}"
            ) from error

    return result

