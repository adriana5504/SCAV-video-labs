# P2 agent task log

## Exercise 1 — Level up your agent

### User prompt (Exercise 1 excerpt)

> **1) Level up your agent**
>
> - Start from your agent setup in S2
> - Improve it: a better **`AI_CONTEXT.md`** (AGENTS.md), project rules, reusable prompts or commands…
> - Give it a first real task and let it complete it
>
> **Deliver: the improved setup + the log of its first task**
>
> Here they make the setup more professional. Explain what do you change after S2 and why.

The user also requested a runnable copy of S2 under `P2/` without the S2
exercise results. P2's Exercise 3 analysis and Exercise 10 reflection are
student-written.

### Agent task brief

Codex is the agent for this session. This task brief is scoped to the new
[P2 agent context](AGENTS.md).

> Implement a reusable smoke check for the inherited BBB workflow under P2.
> Accept a supplied clip path and a P2 API URL. Check health, package the clip,
> and send the returned MP4 to the track inspector. Pass only if the result
> has one H.264 video stream followed by AAC, MP3, and AC3 audio streams.
> Return a nonzero exit code on failure. Run the full P2 Docker test suite
> and invoke the smoke check against the live P2 worker using the supplied BBB
> clip. Record the commands and actual results.

### Actions

1. Checked Git status and inspected the S2 runtime files, Docker layout,
   tests, and supplied BBB fixture.
2. Copied the runtime and tests and the local fixture. Renamed Python
   references and the Docker entry point to `P2`. Set the host port to
   8002 so the P2 stack can run alongside S2.
3. Added a P2-scoped context file with a reusable task prompt, a baseline test
   command, a live acceptance check, evidence rules, and the two student-only
   deliverables.
4. Implemented `P2/smoke_check.py` using the existing HTTPX dependency.
   The command uses the returned MP4 as input to the second route and checks
   the complete track layout. The temporary MP4 is closed on exit.

### Verification

```powershell
docker compose -f P2/docker-compose.yml up --build -d --wait
docker compose -f P2/docker-compose.yml run --rm --no-deps api pytest P2/tests -q --cov=P2/app --cov=P2/services --cov-report=term --cov-fail-under=70
python -m P2.smoke_check --input P2/video/BigBuckBunny.mp4
curl.exe --fail -sS -o NUL -w 'docs HTTP %{http_code}\n' http://127.0.0.1:8002/docs
python -m P2.smoke_check --input P2/video/does-not-exist.mp4
docker compose -f P2/docker-compose.yml exec -T api find /data -mindepth 1 -maxdepth 2 -print
```

Both Compose services became healthy. Pytest reported **59 passed** and
**79.85% coverage** with one TestClient deprecation warning. The live smoke
check exited 0 and returned the following values:

```json
{
  "status": "ok",
  "package_bytes": 1539203,
  "track_count": 4,
  "tracks": [
    {"index": 0, "type": "video", "codec": "h264"},
    {"index": 1, "type": "audio", "codec": "aac"},
    {"index": 2, "type": "audio", "codec": "mp3"},
    {"index": 3, "type": "audio", "codec": "ac3"}
  ]
}
```

`/docs` returned HTTP 200. The deliberate missing-fixture check gave the
expected exit code 2 and a path-specific error. The `find` command returned
no entries under `/data` after the live check. The copied BBB fixture has the
same SHA-256 as the S2 fixture, and Git ignores the P2 copy.

## P2 Exercise 2 - Codec converter

### User prompt

> Read P2/AGENTS.md. Implement exercise 2 under P2.
>
> **2) Codec converter**
>
> - Create an endpoint to convert any input video into **VP8, VP9, H.265 and AV1**
> - Let your agent build it. You review it
>
> **Deliver: endpoint + what the agent did and what you had to fix**
>
> Professor note: Typical agent mistakes: wrong containers (VP8/VP9 go in WebM), forgetting audio codecs compatible with the container, AV1 encoders not compiled in their FFmpeg.
>
> Success means outputing a **endpoint + what the agent did and what you had to fix**. Report the exact commands, observed results, caveats, and changed files. Add the prompt and verification to P2/PROMPTS.md.

### What Codex did

1. Read the P2 context and inspected the API upload, worker HTTP, and
   shared-volume patterns. Checked the installed encoder list in the worker.
   The first probe piped through PowerShell and hit a Docker pipe permission
   error. Running the Docker command directly succeeded.
2. Added a multipart `POST /video/convert` endpoint, a worker client method,
   and a worker operation. The target codec is allowlisted. Both WebM presets
   use Opus, and the H.265 and AV1 MP4 presets use AAC. Audio is optional.
3. Added FFprobe input validation, FFmpeg subprocess timeouts, a file-based
   download, and cleanup when the download finishes or the request fails.
4. Added focused tests for all four download types, temporary-file cleanup,
   and unsupported targets. Rebuilt P2 and checked real worker outputs.

Changed files: `P2/app/main.py`, `P2/services/ffmpeg_utils.py`,
`P2/ffmpeg/server.py`, `P2/tests/test_video_convert.py`, `P2/README.md`,
and this log. The FFprobe responses are in
[`P2/ex2-codec-converter/`](ex2-codec-converter/).

### Commands run from the repository root

```powershell
docker compose -f P2/docker-compose.yml exec -T ffmpeg ffmpeg -hide_banner -encoders
docker compose -f P2/docker-compose.yml exec -T ffmpeg ffmpeg -version
docker compose -f P2/docker-compose.yml up --build -d --wait
docker compose -f P2/docker-compose.yml run --rm --no-deps api pytest P2/tests -q --cov=P2/app --cov=P2/services --cov-report=term --cov-fail-under=70

$dir = 'P2/ex2-codec-converter'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
foreach ($codec in 'vp8','vp9','h265','av1') {
    $container = if ($codec -in 'vp8','vp9') { 'webm' } else { 'mp4' }
    $output = "$dir/bbb-$codec.$container"
    curl.exe --max-time 350 --fail -sS -F 'file=@P2/video/BigBuckBunny.mp4' -F "codec=$codec" -o $output -w "$codec HTTP %{http_code} %{content_type} %{size_download} bytes\n" http://127.0.0.1:8002/video/convert
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    ffprobe -v error -count_frames -show_entries 'format=format_name,duration,size:stream=codec_type,codec_name,codec_tag_string,width,height,pix_fmt,nb_read_frames,channels' -of json -o "$dir/$codec.json" $output
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

ffmpeg -v error -y -i P2/video/BigBuckBunny.mp4 -map 0:v:0 -an -t 1 -c:v copy "$dir/bbb-silent.mkv"
curl.exe --max-time 350 --fail -sS -F "file=@$dir/bbb-silent.mkv" -F 'codec=vp8' -o "$dir/bbb-silent-vp8.webm" -w 'Silent MKV via VP8 HTTP %{http_code}\n' http://127.0.0.1:8002/video/convert
ffprobe -v error -show_entries stream=codec_type,codec_name -of json -o "$dir/vp8-silent.json" "$dir/bbb-silent-vp8.webm"
curl.exe -sS -o NUL -w '%{http_code}' -F 'file=@P2/README.md' -F 'codec=vp8' http://127.0.0.1:8002/video/convert
docker compose -f P2/docker-compose.yml exec -T api find /data -mindepth 1 -maxdepth 2 -print
python -m P2.smoke_check --input P2/video/BigBuckBunny.mp4
```

### Observed results

The worker reported FFmpeg `5.1.9-0+deb12u1` with `libvpx`,
`libvpx-vp9`, `libx265`, `libaom-av1`, `libopus`, and `aac` available.
The version check initially hit the same access error when included in the
multi-command shell call. A standalone invocation succeeded.

| Target | HTTP | Download | Video / audio reported by FFprobe | Decoded video frames |
|---|---:|---|---|---:|
| VP8 | 200 | WebM, 894,146 bytes | VP8 / Opus | 168 |
| VP9 | 200 | WebM, 932,257 bytes | VP9 / Opus | 168 |
| H.265 | 200 | MP4, 620,961 bytes | HEVC (`hvc1`) / AAC | 168 |
| AV1 | 200 | MP4, 1,040,248 bytes | AV1 / AAC | 168 |

The silent Matroska upload returned HTTP 200 with one VP8 stream and no
audio. The non-video upload returned HTTP 422. The shared volume was empty
after the requests, and the Exercise 1 smoke check still passed. Docker
pytest reported **64 passed**, **78.07% coverage**, and the existing
TestClient deprecation warning.

### Corrections and review handoff

The agent retried the encoder and version checks as standalone Docker
commands after the shell calls failed. All four codec choices passed with
the initial codec mappings. No student edits or fixes were made during this
session. The student can review the output mappings in the worker and the
five FFprobe records. The endpoint assumes a locally uploaded file readable
by the installed decoders, encodes the first video and optional first audio
only, and uses independent demonstration presets rather than equal-quality
or equal-bitrate experimental settings.

## P2 Issue — Video thumbnail endpoint

### User prompt (verbatim)

```text
implemente el Issue, haz `push`.

El issue es este:
### escription
Add a new endpoint `POST /video/thumbnail` to the FastAPI video service that extracts a single frame from an uploaded video at a given timestamp and returns it as a JPEG or PNG image.

### Requirements

- Endpoint: `POST /video/thumbnail`
- Inputs (`multipart/form-data`):
- `file`: uploaded video file (respect `MAX_VIDEO_UPLOAD_BYTES` and `validate_upload_filename`).
- `timestamp`: float >= 0 (seconds, default `1.0`).
- `format`: `"jpg"` or `"png"` (default `"jpg"`).
- Architecture:
- Reuse the existing `main.py` → `FFmpegUtils` → `server.py` pattern.
- Validate paths with `shared_path` in `server.py` and keep timeouts bounded.
- Response:
- Returns the extracted image with the appropriate `media_type` (`image/jpeg` or `image/png`) and `Content-Disposition: attachment`.
- Error handling:
- Return `400`/`422` for invalid timestamp or non-video files, `504` on timeout, `500`/`502` on FFmpeg failure.
```

### Agent actions and corrections

1. Confirmed the target service is `P2/`, inspected its upload helpers,
   `FFmpegUtils`, worker path validation, tests, and Compose setup. Existing
   staged edits to `P2/app/main.py` and `P2/ex6/index.html`, plus unrelated
   untracked VMAF JSON files, were preserved.
2. Added the API endpoint with bounded upload, filename checks, finite
   non-negative timestamp and format validation, image download headers,
   timeout/failure mapping, and temporary-directory cleanup. Added the
   `FFmpegUtils` worker request and a worker implementation that probes for a
   video stream, uses `shared_path` for input/output, and bounds both
   FFprobe and FFmpeg subprocesses to 60 seconds.
3. The host test command initially could not collect tests because FastAPI is
   not installed in the host Python. The first API-container test attempt then
   revealed that the API image does not include `P2/ffmpeg`; the test's
   direct worker import was replaced with a focused worker-client delegation
   test. The subsequent focused API tests passed.
4. Added README usage instructions and tests for both formats, defaults,
   invalid values, invalid filenames, upload-size enforcement, worker
   delegation, timeout, FFmpeg failure, and temporary cleanup.

### Commands and observed results

```powershell
python -m pytest P2/tests/test_video_thumbnail.py -q
```

Failed during collection: the host interpreter reported
`ModuleNotFoundError: No module named 'fastapi'`.

```powershell
docker compose -f P2/docker-compose.yml run --build --rm --no-deps api pytest P2/tests/test_video_thumbnail.py -q
```

The first run failed during collection because `P2.ffmpeg` is not copied into
the API image. After changing the test to exercise `FFmpegUtils` delegation
instead, the same command reported **10 passed** (with the existing
Starlette/httpx deprecation warning).

```powershell
docker compose -f P2/docker-compose.yml up --build -d --wait
```

Both the rebuilt API and FFmpeg worker became healthy. Live requests using
`P2/video/BigBuckBunny.mp4` returned:

| Request | Result |
|---|---|
| JPEG at 1.5 seconds | HTTP 200, `image/jpeg`, 67,258 bytes, attachment filename `thumbnail.jpg`, JPEG signature `FF-D8-FF` |
| PNG at 2 seconds | HTTP 200, `image/png`, 843,008 bytes, attachment filename `thumbnail.png`, PNG signature `89-50-4E-47-0D-0A-1A-0A` |
| Negative timestamp | HTTP 422 |
| Non-video `P2/README.md` upload | HTTP 422 |

The generated image and header files were removed after checking. The worker
shared `/data` directory was empty after the requests.

```powershell
docker compose -f P2/docker-compose.yml run --build --rm --no-deps api pytest P2/tests -q --cov=P2/app --cov=P2/services --cov-report=term --cov-fail-under=70
```

The first final run was made after stopping the stack, so the API test
container had no FFmpeg worker. It reported 5 unrelated inherited endpoint
failures (`test_resize`, three `test_chroma` cases, and `test_battle`); the
new thumbnail tests passed. The worker was started and the tests were rerun
with the same API test command while the worker remained healthy:

```powershell
docker compose -f P2/docker-compose.yml up --build -d --wait
docker compose -f P2/docker-compose.yml run --rm --no-deps api pytest P2/tests -q --cov=P2/app --cov=P2/services --cov-report=term --cov-fail-under=70
```

With the worker active, the full suite reported **76 passed**, **75.38% total
coverage**, and one existing Starlette/httpx deprecation warning. The final
live check against the rebuilt stack again returned HTTP 200 with
`image/jpeg`, attachment filename `thumbnail.jpg`, and JPEG signature
`FF-D8-FF`; a non-video upload returned 422. The shared-volume check and
cleanup commands were:

```powershell
docker compose -f P2/docker-compose.yml exec -T api python -c "from pathlib import Path; print(list(Path('/data').iterdir()))"
docker compose -f P2/docker-compose.yml down
```

The shared directory check printed `[]`; Compose stopped and removed the P2
containers and network.
