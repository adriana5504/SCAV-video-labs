# JPEG as a Service (P1)

A containerized REST API built with **FastAPI** and **FFmpeg** that exposes image color-space conversions, FFmpeg media processing (resizing, chroma subsampling, and codec quality battles), and a custom Mini-JPEG encoder pipeline.

---

## Architecture

The system runs as a **multi-container Docker Compose application** composed of two isolated services communicating over an internal Docker bridge network and a shared volume (`/data`):

* **`api` (`practice1-api`, port `8000`)**: Python 3.12 + FastAPI service handling HTTP requests, input validation, NumPy/OpenCV/SciPy image processing (`color.py`, `jpeg/`), and delegating FFmpeg workloads via HTTP.
* **`ffmpeg` (`practice1-ffmpeg`, port `8001`)**: Dedicated FFmpeg worker container running a lightweight Python HTTP microservice (`ffmpeg/server.py`) that executes `ffmpeg` and `ffprobe` commands on files stored in the shared `/data` volume.

```mermaid
flowchart LR
    Client["Client / Swagger UI<br/>(HTTP :8000)"]

    subgraph Docker["Docker Compose Network"]
        subgraph API["api container (practice1-api :8000)"]
            Main["FastAPI App<br/>(P1/app/main.py)"]
            Color["Color Service<br/>(BT.601 RGB ↔ YUV)"]
            JPEG["Mini-JPEG Pipeline<br/>(DCT → Quant → Zigzag → RLE)"]
            FFClient["FFmpegUtils HTTP Client<br/>(P1/services/ffmpeg_utils.py)"]
        end

        Volume[("Shared Volume<br/>/data")]

        subgraph FFMPEG["ffmpeg container (practice1-ffmpeg :8001)"]
            Worker["HTTP Worker<br/>(P1/ffmpeg/server.py)"]
            Bin["FFmpeg & FFprobe CLI<br/>(scale, rawvideo, libopenjpeg, psnr, ssim)"]
        end
    end

    Client -->|"REST Requests<br/>(JSON / multipart)"| Main
    Main --> Color
    Main --> JPEG
    Main --> FFClient
    FFClient -->|"Write temp input"| Volume
    FFClient -->|"POST /resize, /chroma, /battle<br/>(http://ffmpeg:8001)"| Worker
    Worker -->|"Read input / Write output"| Volume
    Worker --> Bin
    FFClient -->|"Read processed output"| Volume
    Main -->|"JSON / image/png"| Client
```

---

## Project Structure

```text
P1/
├── app/
│   └── main.py              # FastAPI endpoints
├── ffmpeg/
│   ├── Dockerfile           # FFmpeg + Python worker container
│   └── server.py            # Internal HTTP microservice (:8001)
├── services/
│   ├── color.py             # BT.601 RGB <-> YUV conversions
│   ├── ffmpeg_utils.py      # Client wrapper for FFmpeg worker / local fallback
│   ├── metrics.py           # PSNR calculation
│   ├── wavelets.py          # 2D DWT codec
│   └── jpeg/                # Custom DCT, quantization, zigzag, and RLE pipeline
├── tests/                   # Pytest unit and integration test suite
├── Dockerfile               # FastAPI container
├── docker-compose.yml       # Multi-container orchestration
└── requirements.txt         # Python dependencies
```

---

## Prerequisites

* [Docker](https://docs.docker.com/get-docker/) and **Docker Compose** installed and running (e.g., Docker Desktop).
* `curl` (or any HTTP client / browser to access Swagger UI at `http://localhost:8000/docs`).

---

## How to Run from Scratch

1. **Clone the repository and navigate to the `P1` directory:**
   ```bash
   git clone <your-repo-url>
   cd SCAV-video-labs/P1
   ```

2. **Build and start both containers (`api` and `ffmpeg`):**
   ```bash
   docker compose up --build
   ```
   * The FastAPI documentation (Swagger UI) will be available at: **`http://localhost:8000/docs`**
   * The internal FFmpeg worker listens on port `8001` inside the Docker network.

3. **Run the automated test suite with coverage inside Docker:**
   ```bash
   docker compose run --rm api pytest --cov=P1/app --cov=P1/services --cov-report=term-missing
   ```

4. **Stop the containers:**
   ```bash
   docker compose down
   ```

---

## API Endpoints & `curl` Examples

Replace `sample.jpg` with the path to any local `.jpg` or `.png` image.

### 1. Health Check — `GET /health`
Checks that the API service is up and running.

```bash
curl -X GET "http://localhost:8000/health"
```

**Example response:**
```json
{"status": "ok"}
```

---

### 2. RGB to YUV Conversion — `POST /color/rgb-to-yuv`
Converts an RGB pixel (`0–255`) into YUV using the BT.601 standard.

```bash
curl -X POST "http://localhost:8000/color/rgb-to-yuv" \
  -H "Content-Type: application/json" \
  -d '{"r": 255, "g": 0, "b": 0}'
```

**Example response:**
```json
{"y": 82, "u": 90, "v": 240}
```

---

### 3. Resize Image — `POST /image/resize`
Resizes an uploaded image to `(width, height)` using FFmpeg's `scale` filter in the `ffmpeg` container and returns a PNG image.

```bash
curl -X POST "http://localhost:8000/image/resize" \
  -F "file=@sample.jpg" \
  -F "width=320" \
  -F "height=240" \
  --output resized.png
```

---

### 4. Chroma Subsampling — `POST /image/chroma`
Applies chroma subsampling (`4:4:4`, `4:2:2`, `4:2:0`, or `4:1:1`) via FFmpeg raw YUV conversion and returns the reconstructed PNG image.

```bash
curl -X POST "http://localhost:8000/image/chroma" \
  -F "file=@sample.jpg" \
  -F "mode=4:2:0" \
  --output chroma_420.png
```

---

### 5. Mini-JPEG Encoder — `POST /jpeg/encode`
Compresses an uploaded image in grayscale using our custom 8x8 block pipeline (2D DCT $\rightarrow$ IJG quantization $\rightarrow$ zigzag scan $\rightarrow$ Run-Length Encoding) and reports size and PSNR metrics.

```bash
curl -X POST "http://localhost:8000/jpeg/encode" \
  -F "file=@sample.jpg" \
  -F "quality=50"
```

**Example response:**
```json
{
  "quality": 50,
  "original_shape": [512, 512],
  "padded_shape": [512, 512],
  "rle_pairs": 14820,
  "compressed_size_bytes": 29640,
  "psnr_db": 36.42
}
```

---

### 6. JPEG vs JPEG2000 Codec Battle — `POST /battle`
Compresses the uploaded image to both **JPEG** (`-q:v`) and **JPEG2000** (`libopenjpeg`, `-compression_level`) matching a target file size (`target_size_bytes`), then evaluates both outputs with FFmpeg's `psnr` and `ssim` filters.

```bash
curl -X POST "http://localhost:8000/battle" \
  -F "file=@sample.jpg" \
  -F "target_size_bytes=10000"
```

**Example response:**
```json
{
  "target_size_bytes": 10000,
  "jpeg": {
    "q_v": 24,
    "actual_size_bytes": 9939,
    "psnr_db": 37.9946,
    "ssim": 0.9658
  },
  "jpeg2000": {
    "compression_level": 40,
    "actual_size_bytes": 9768,
    "psnr_db": 34.0581,
    "ssim": 0.9397
  }
}
```