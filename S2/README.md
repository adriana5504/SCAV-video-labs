# MP4 Video Service (S2)

S2 is a FastAPI and FFmpeg lab for processing and inspecting MP4 video.
It builds on P1's image services and adds video resizing, chroma subsampling,
metadata and track inspection, audio packaging, macroblock and motion-vector
overlays, YUV histograms, and GOP analysis.

## Exercise evidence

| Exercise | Evidence |
|---|---|
| 1. Agent context | [Repository context](../AGENTS.md) · [With/without context comparison](PROMPTS.md#s2-exercise-1---agent-context) |
| 2. Resolution | [Endpoint result](ex2-resolution/endpoint_result.txt) · [Resized video metadata](ex2-resolution/ffprobe_resized.json) |
| 3. Chroma subsampling | [Measured size comparison](ex3-chroma/size-comparison.txt) |
| 4. Video info | [Complete example JSON](ex4-video-info/example-response.json) |
| 5. BBB container | [Four-track FFprobe result](ex5-bbb-container/ffprobe-final.json) · [Selected metadata](ex5-bbb-container/relevant-data.json) |
| 6. Track counter | [Endpoint response](ex6-track-counter/example-response.json) |
| 7. Macroblocks and motion vectors | [Proof frame](ex7-macroblocks-motion/endpoint-frame.png) · [Commands and corrections](ex7-macroblocks-motion/verification.txt) |
| 8. YUV histogram | [Histogram screenshot](ex8-yuv-histogram/screenshot.png) |
| 9. GOP explorer | [Comparison JSON](ex9-gop-explorer/comparison.json) · [GOP endpoint and student paragraph](#11-gop-explorer--post-videogop) |
| 10. Prompt battle | [Comparison table and verdict](ex10-comparison/comparison.md) |

The [S2 prompt log](PROMPTS.md) contains the exercise prompts, commands, and
verification records.

---

## Architecture

The system runs as a **multi-container Docker Compose application** composed of two isolated services communicating over an internal Docker bridge network and a shared volume (`/data`):

* **`api` (Compose-generated container name, host `127.0.0.1:8000`)**: Python 3.12 + FastAPI service handling HTTP requests, input validation, NumPy/OpenCV/SciPy image processing (`color.py`, `jpeg/`), and delegating FFmpeg workloads via HTTP.
* **`ffmpeg` (Compose-generated container name, internal port `8001`)**: Dedicated FFmpeg worker container running a lightweight Python HTTP microservice (`ffmpeg/server.py`) that executes `ffmpeg` and `ffprobe` commands on files stored in the shared `/data` volume.

```mermaid
flowchart LR
    Client["Client / Swagger UI<br/>(HTTP :8000)"]

    subgraph Docker["Docker Compose Network"]
        subgraph API["api container (:8000)"]
            Main["FastAPI App<br/>(S2/app/main.py)"]
            Color["Color Service<br/>(BT.601 RGB ↔ YUV)"]
            JPEG["Mini-JPEG Pipeline<br/>(DCT → Quant → Zigzag → RLE)"]
            FFClient["FFmpegUtils HTTP Client<br/>(S2/services/ffmpeg_utils.py)"]
        end

        Volume[("Shared Volume<br/>/data")]

        subgraph FFMPEG["ffmpeg container (:8001)"]
            Worker["HTTP Worker<br/>(S2/ffmpeg/server.py)"]
            Bin["FFmpeg & FFprobe CLI<br/>(scale, rawvideo, libopenjpeg, psnr, ssim)"]
        end
    end

    Client -->|"REST Requests<br/>(JSON / multipart)"| Main
    Main --> Color
    Main --> JPEG
    Main --> FFClient
    Main -->|"Write temp input / read output"| Volume
    FFClient -->|"POST /resize, /video/resize, /video/chroma,<br/>/video/info, /video/package, /video/tracks,<br/>/video/macroblocks, /video/histogram, /video/gop, /chroma, /battle"| Worker
    Worker -->|"Read input / Write output"| Volume
    Worker --> Bin
    Main -->|"JSON / image/png / video/mp4"| Client
```

---

## Project Structure

```text
S2/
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
├── ex2-resolution/          # Exercise 2 output and ffprobe evidence
├── ex3-chroma/              # Exercise 3 outputs and size comparison
├── ex4-video-info/           # Exercise 4 example ffprobe response
├── ex5-bbb-container/        # Exercise 5 four-track ffprobe evidence
├── ex6-track-counter/        # Exercise 6 track-counter response
├── ex7-macroblocks-motion/   # Exercise 7 video and visual verification
├── ex8-yuv-histogram/        # Exercise 8 histogram screenshot
├── ex9-gop-explorer/         # Exercise 9 comparison and per-frame JSON
├── ex10-comparison/          # Prompt battle, verdict, and original run notes
├── Dockerfile               # FastAPI container
├── docker-compose.yml       # Multi-container orchestration
└── requirements.txt         # Python dependencies
```

---

## Prerequisites

* [Docker](https://docs.docker.com/get-docker/) and **Docker Compose** installed and running (e.g., Docker Desktop).
* `curl` (or any HTTP client / browser to access Swagger UI at `http://localhost:8000/docs`).
* Put the supplied BBB clip at `S2/video/BigBuckBunny.mp4` before running the
  video examples. Create `S2/video/` if needed. Git ignores the source and
  generated MP4s. The repository includes the saved screenshots, comparison
  data, and verification notes. You can use another local MP4 by changing the upload
  path, but its results will differ from the saved BBB evidence.
* Install FFmpeg and FFprobe on the host if you want to run the inspection
  and evidence-generation commands locally. The API uses the Compose worker.

---

## How to Run from Scratch

1. **Clone the repository and navigate to the `S2` directory:**
   ```bash
   git clone https://github.com/adriana5504/SCAV-video-labs.git
   cd SCAV-video-labs/S2
   ```

2. **Build and start both containers (`api` and `ffmpeg`):**
   ```bash
   docker compose up --build -d --wait
   ```
   * The FastAPI documentation (Swagger UI) will be available at: **`http://localhost:8000/docs`**
   * The internal FFmpeg worker listens on port `8001` inside the Docker network.

3. **Run the automated test suite with coverage inside Docker:**
   ```bash
   docker compose run --rm --no-deps api pytest S2/tests -q --cov=S2/app --cov=S2/services --cov-report=term-missing --cov-fail-under=70
   ```

4. **Stop the containers:**
   ```bash
   docker compose down
   ```

---

## API Endpoints & `curl` Examples

Run the examples from `S2/`. On Windows PowerShell, use `curl.exe` and
either put the command on one line or use PowerShell backticks for
continuation. Replace `sample.jpg` with a local JPEG or PNG path.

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

### 4. Resize Video — `POST /video/resize`
Uploads an MP4, resizes its video stream in the FFmpeg worker, copies a
compatible audio stream, and returns a new MP4. The example uses the supplied
Big Buck Bunny file when it is available locally.

```bash
curl -X POST "http://localhost:8000/video/resize" \
  -F "file=@video/BigBuckBunny.mp4" \
  -F "width=640" \
  -F "height=360" \
  --output bbb_640x360.mp4
```

Inspect the result instead of trusting the filename:

```bash
ffprobe -v error -show_streams -show_format -of json bbb_640x360.mp4
```

---

### 5. Video Chroma Subsampling — `POST /video/chroma`
Re-encodes the video stream with the selected chroma format (`4:4:4`,
`4:2:2`, or `4:2:0`) and copies compatible audio. The codec, CRF, and preset
are held constant so the output sizes can be compared fairly.

```bash
curl -X POST "http://localhost:8000/video/chroma" \
  -F "file=@video/BigBuckBunny.mp4" \
  -F "mode=4:2:0" \
  --output BigBuckBunny_420.mp4
```

Inspect the pixel format and size for each result:

```bash
ffprobe -v error -select_streams v:0 \
  -show_entries stream=pix_fmt,width,height -of json BigBuckBunny_420.mp4
```

---

### 6. Video Information — `POST /video/info`
Uploads a video and uses the FFmpeg worker's `ffprobe -of json` output. The API
returns the selected container, video, audio, and frame fields, including
codec, profile, level, aspect ratio, pixel format, color space, duration,
bitrate, FPS, audio codec, and the I/P/B frame-type sequence.

```bash
curl -X POST "http://localhost:8000/video/info" \
  -F "file=@video/BigBuckBunny.mp4"
```

Example response:

```json
{
  "container": {"format_name": "mov,mp4,m4a,3gp,3g2,mj2"},
  "video": {
    "codec_name": "h264",
    "profile": "High",
    "level": 31,
    "displayed_aspect_ratio": "16:9",
    "pix_fmt": "yuv420p",
    "color_space": "bt709",
    "duration": 7.0,
    "bit_rate": 1332577,
    "fps": 24.0
  },
  "audio": {"codec_name": "aac"},
  "frames": {"pict_type": ["I", "B", "B", "B", "B", "P"]}
}
```

The real response contains the complete frame-type sequence; the example is
shortened for readability.

---

### 7. BBB Container — `POST /video/package`
Creates one MP4 containing the original H.264 video plus three audio tracks
derived from its audio: AAC mono at 128 kb/s, MP3 stereo at the lower bitrate
of 96 kb/s, and AC3 stereo at 192 kb/s. The audio tracks are labelled in the
container so they can be identified in `ffprobe` or a media player.

```bash
curl -X POST "http://localhost:8000/video/package" \
  -F "file=@video/BigBuckBunny.mp4" \
  --output BigBuckBunny_4tracks.mp4
```

Verify that the output contains exactly four streams:

```bash
ffprobe -v error -show_streams -show_format -of json BigBuckBunny_4tracks.mp4
```

The saved proof is in `ex5-bbb-container/ffprobe-final.json`. The selected
Exercise 4 fields, adapted to list all three audio tracks, are extracted in
`ex5-bbb-container/relevant-data.json`.

---

### 8. Track Counter — `POST /video/tracks`
Reads an MP4 with `ffprobe`, counts its streams, and reports each stream's
index, media type, and codec. Run the preceding BBB Container example
first to generate `BigBuckBunny_4tracks.mp4` in the current directory.

```bash
curl -X POST "http://localhost:8000/video/tracks" \
  -F "file=@BigBuckBunny_4tracks.mp4"
```

Example response:

```json
{
  "track_count": 4,
  "tracks": [
    {"index": 0, "type": "video", "codec": "h264"},
    {"index": 1, "type": "audio", "codec": "aac"},
    {"index": 2, "type": "audio", "codec": "mp3"},
    {"index": 3, "type": "audio", "codec": "ac3"}
  ]
}
```

The tested response is saved in `ex6-track-counter/example-response.json`.

---

### 9. Macroblocks and Motion Vectors — `POST /video/macroblocks`
Produces an MP4 with two FFmpeg `codecview` overlays. The decoder exports motion
vectors with `-flags2 +export_mvs` and block geometry with
`-export_side_data +venc_params`. The filter `codecview=mv=pf+bf+bb:block=1`
draws P- and B-frame arrows and outlines the H.264 macroblocks reported by the
decoder. Both export options go before `-i`. The block overlay depends on the
input decoder providing that geometry.

```bash
curl -X POST "http://localhost:8000/video/macroblocks" \
  -F "file=@video/BigBuckBunny.mp4" \
  --output BigBuckBunny_macroblocks_mv.mp4
```

The [verified endpoint frame](ex7-macroblocks-motion/endpoint-frame.png) shows
the macroblock outlines across the image and motion arrows around the rabbit
and tree. The [verification notes](ex7-macroblocks-motion/verification.txt)
record the first command and the separate fix for the missing block boundaries.

Exercise 10 compares the original Codex implementation with Copilot's two
verification runs. The report includes first commands, corrections, code and
test measurements, and the verdict. The proof frames use zero-based frame 30
(1.25 seconds at 24 fps). [Exercise 10 comparison](ex10-comparison/comparison.md)

---

### 10. YUV Histogram — `POST /video/histogram`

Upload a video as multipart field `file`. The FFmpeg worker converts frames
to 8-bit `yuv420p` and uses `histogram` in stack mode to render the three
component distributions for each frame. The response is an MP4 of the
histograms without audio.

```bash
curl --fail -F "file=@video/BigBuckBunny.mp4" \
  http://localhost:8000/video/histogram -o BigBuckBunny_yuv_histogram.mp4
```

![Big Buck Bunny frame 30 histogram with Y on top, Cb in the middle, and Cr at the bottom](ex8-yuv-histogram/screenshot.png)

- **Top, grayscale strip** — Y (luma).
- **Middle, yellow-green to violet strip** — U (Cb, blue-difference chroma).
- **Bottom, green to pink strip** — V (Cr, red-difference chroma).

Left to right runs from low to high sample values. A taller bar means that
sample value occurs more often within the corresponding component.

---

### 11. GOP Explorer — `POST /video/gop`

Upload an MP4 as the multipart field `file`. The response lists the frames
of the first video stream in presentation order. Each entry contains the
zero-based frame index, picture type, encoded packet size in bytes, keyframe
flag, and timestamp in seconds. The size comes from
[FFprobe's frame packet metadata](https://ffmpeg.org/doxygen/5.1/structAVFrame.html).

```bash
curl --fail -F "file=@video/BigBuckBunny.mp4" \
  http://localhost:8000/video/gop -o bbb-gop.json
```

The [comparison JSON](ex9-gop-explorer/comparison.json) lists file sizes,
keyframe indices, and per-type counts and mean sizes for the four BBB
encodes. Each row links by filename to a complete frame sequence saved from
the endpoint. See the [experiment commands](PROMPTS.md#s2-exercise-9---gop-explorer)
to regenerate the video-only MP4s.

EXPLANATION PARAGRAPH:
Depending on the number of -g that we put, the number of keyframes changes. For instance, when -g is 24, we have more keyframes, and hence, seven I-frames. But when, -g is grater, the number of I-frames is reduced with the number of keyframes. Therefore, since we have less I-frames, we are reducing the size (I-frames are the largest frame). Then, changing the -bf value, controls the number of consecutive B-frames So, when more B-frames, the smaller the size (since B-frames are the smallest frames because use references from both earlier and later pictures). Overall, the most efficient configuration is -g 96 and -bf 3. While the largest file is produced with -g 24 -bf 0. However, this only affect to the internal frame structure, altough visually I do not observe any difference.


---

### 12. Image Chroma Subsampling — `POST /image/chroma`
Applies chroma subsampling (`4:4:4`, `4:2:2`, `4:2:0`) via FFmpeg raw YUV conversion and returns the reconstructed PNG image.

```bash
curl -X POST "http://localhost:8000/image/chroma" \
  -F "file=@sample.jpg" \
  -F "mode=4:2:0" \
  --output chroma_420.png
```

---

### 13. Mini-JPEG Encoder — `POST /jpeg/encode`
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
  "original_size_bytes": 262144,
  "rle_pairs_count": 14820,
  "compressed_size_bytes": 29640,
  "psnr_db": 36.42
}
```

---

### 14. JPEG vs JPEG2000 Codec Battle — `POST /battle`
Compresses the uploaded image to both **JPEG** (`-q:v`) and **JPEG2000** (`libopenjpeg`, `-compression_level`) selecting the closest result from a finite search (`target_size_bytes`), then evaluates both outputs with FFmpeg's `psnr` and `ssim` filters.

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
