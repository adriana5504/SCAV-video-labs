# SCAV repository instructions for AI coding agents

## 1. Purpose and current checkout

This repository contains coursework for Audio and Video Coding Systems (SCAV).
The work covers image coding, FFmpeg, Docker, FastAPI, and multimedia
containers. Inspect the repository and the exercise instructions before
editing; do not assume that a planned exercise or media file already exists.

At the time this file was written, the checkout contains:

- `S1/`: the original image-coding seminar and its tests/results.
- `P1/`: a modular FastAPI image service migrated from S1.
- `S2/`: a working recursive copy of `P1/` for the second seminar. Keep `P1/`
  unchanged; all S2 implementation, tests, evidence, and prompt logs belong in
  `S2/`.
- The supplied S2 media is `S2/video/BigBuckBunny.mp4` (a short MP4). S2 work
  must use this actual file or another explicitly supplied media path and must
  not invent metadata.

Preserve the original S1 files. Do not rewrite or delete S1 merely to make a
new exercise easier. Preserve `P1/` as the completed first-lab baseline; do not
edit it while implementing S2. Work only in `S2/` for the new lab unless the
user explicitly asks for a shared repository-level documentation change.

## 2. Existing architecture

### S1

`S1/First_seminar.py` is the original, mostly monolithic implementation. Its
public classes are:

- `pec`: RGB/YCbCr conversion, FFmpeg resize helpers, educational Mini-JPEG
  operations, PSNR, and the supporting DCT, quantization, zigzag, and RLE
  methods.
- `dwt_codec`: a Haar/DWT encode/decode experiment.

`S1/test_first_seminar.py` adds `S1/` to `sys.path` and imports those classes
directly. Run it from the repository root. Several S1 methods have historical
coursework behavior; do not silently change their public names or semantics.

### P1

P1 is a Python package rooted at `P1/`:

```text
P1/
|-- app/main.py                 # FastAPI routes and request validation
|-- services/
|   |-- color.py                # Color conversion service
|   |-- ffmpeg_utils.py         # Worker HTTP client and local FFmpeg fallback
|   |-- metrics.py              # PSNR
|   |-- wavelets.py             # DWT codec
|   `-- jpeg/                   # Educational Mini-JPEG pipeline
|-- ffmpeg/server.py            # Internal FFmpeg/FFprobe HTTP worker
|-- tests/                      # Unit, API, and security tests
|-- Dockerfile                  # FastAPI image
|-- ffmpeg/Dockerfile           # FFmpeg worker image
|-- docker-compose.yml          # API, worker, and shared /data volume
`-- requirements.txt
```

The API routes are `/health`, `/color/rgb-to-yuv`, `/image/resize`,
`/image/chroma`, `/jpeg/encode`, and `/battle`. The API writes request files
under the shared `/data` volume and calls the worker at `http://ffmpeg:8001`
when Compose sets `FFMPEG_SERVICE_URL`. The worker is not published to the
host. The API and worker run as UID/GID `10001:10001` in the current images.

`P1/services/__init__.py` exposes the compatibility class `pec`, which combines
several service classes. Inspect it before changing a service class or public
method because existing tests may import that interface.

### S2

`S2/` starts as a copy of P1 so the second seminar can reuse its Compose
architecture without changing the P1 submission. Treat the S2 copy as the
active project. It initially has the same `app/`, `services/`, `ffmpeg/`, and
`tests/` layout; add S2-specific routes, worker operations, tests, evidence,
and prompt logs under `S2/`. S2 is its own Python package: its imports and
Docker command use `S2.*`, not `P1.*`. Do not rely on files being synchronized
between P1 and S2 after the copy.

Current S2 video routes are `/video/resize` (resolution), `/video/chroma`
(4:4:4, 4:2:2, or 4:2:0), `/video/info` (selected `ffprobe` metadata), and
`/video/package` (one video plus AAC, MP3, and AC3 audio tracks). Keep their
FFmpeg output settings explicit when measuring results so comparisons are
reproducible. `/video/tracks` reports the number, type, and codec of each
stream. `/video/macroblocks` must use `-flags2 +export_mvs` before decoding and
must be visually checked because `codecview` otherwise may produce a valid
video with no motion-vector overlay.

## 3. Image-coding terminology and limits

S1 often calls the color channels YUV, but the RGB conversion methods implement
YCbCr-style BT.601 limited-range or full-range equations. Keep the existing
method names for compatibility and use the more precise terminology in new
documentation when it helps.

Mini-JPEG is an educational grayscale 8x8 pipeline:

```text
level shift -> 2D DCT -> quantization -> zigzag -> RLE
```

It does not serialize a standards-compliant JPEG bitstream or perform complete
JPEG Huffman coding. Its reported compressed size is an estimate based on the
RLE representation and must not be described as the size of a real JPEG file.
JPEG2000/DWT experiments are separate from Mini-JPEG.

## 4. FFmpeg and media rules

- Prefer `ffprobe` JSON for machine-readable metadata.
- Use argument lists with `subprocess.run([...], check=True)`; do not add
  `shell=True` unless the exercise explicitly requires it and the reason is
  documented.
- Add an explicit timeout to FFmpeg/FFprobe subprocesses that can process
  uploaded or supplied media. Capture stderr when it is needed for an error or
  measurement.
- Keep container, stream/track, codec, pixel format, and frame type distinct.
  An MP4 is a container, not a codec. Do not infer H.264 GOP structure or audio
  codec details from the assignment diagram; measure them with `ffprobe`.
- Never overwrite original media. Use a new output path or a temporary
  directory and check that temporary files are cleaned up.
- Raw YUV has no metadata. Always provide the width, height, pixel format, and
  frame size when reading or writing rawvideo.
- Do not commit large generated videos, decoded frame dumps, secrets, or local
  virtual environments unless the exercise explicitly asks for them. Store
  small, reproducible proof under an exercise-specific evidence directory.

For S2, begin by discovering the supplied media rather than assuming the
slide's example name. Useful inspection commands from the repository root are:

```powershell
ffprobe -v error -show_format -show_streams -of json <input.mp4>
ffprobe -v error -select_streams a -show_entries stream=index,codec_name,channels,channel_layout,sample_rate -of json <input.mp4>
ffprobe -v error -select_streams v:0 -show_frames -show_entries frame=best_effort_timestamp_time,key_frame,pict_type,coded_picture_number -of json <input.mp4>
```

Use the actual output to identify video/audio tracks, H.264 frame types, key
frames, and GOP boundaries. Do not claim that a track, codec, or frame pattern
exists without keeping the command output as evidence.

## 5. Python and import conventions

- Use Python 3 and follow the style of the neighboring code.
- Run commands from the repository root when importing `P1` or `S2`, for
  example:

  ```python
  from P1.app.main import app
  from P1.services.ffmpeg_utils import FFmpegUtils
  from S2.app.main import app
  ```

- Do not silently rename public methods, modules, API paths, or test fixtures.
  Update all dependent imports/tests if a justified change is necessary.
- Prefer a small change in an existing appropriate module over a new utility
  module with overlapping responsibilities.
- Do not add a dependency without explaining why it is needed and updating the
  relevant requirements file.

## 6. Testing and proof

From the repository root on Windows, the normal host test command is:

```powershell
python -m pip install -r P1/requirements.txt
python -m pytest S1/test_first_seminar.py -q
python -m pytest P1/tests -q
```

The P1 API tests exercise local FFmpeg when `FFMPEG_SERVICE_URL` is absent, so
the host must have `ffmpeg` and `ffprobe` on `PATH`. The reproducible Compose
verification is:

```powershell
docker compose -f P1/docker-compose.yml up --build -d --wait
docker compose -f P1/docker-compose.yml run --rm --no-deps api pytest P1/tests -q --cov=P1/app --cov=P1/services --cov-report=term-missing --cov-fail-under=70
```

If the shell is already inside `P1/`, omit `-f P1/docker-compose.yml` and use
the commands in `P1/README.md`. Check `/docs` and `/health` when a running API
is part of the exercise. For S2, also keep the exact FFmpeg/FFprobe commands,
their relevant output, generated artifact paths, and test results as proof.
For S2's independent Compose project, run from `S2/` and use the `S2.*`
coverage targets, for example:

```powershell
cd S2
docker compose up --build -d --wait
docker compose run --rm --no-deps api pytest S2/tests -q --cov=S2/app --cov=S2/services --cov-report=term-missing
```

Never claim that a command, test, endpoint, or media operation passed unless it
was actually run and its result inspected. Record failed attempts and manual
fixes as well as successful commands.

## 7. S2 agent workflow and logs

AI coding agents are allowed in S2, but the student reviews every change and
must be able to explain it. For each exercise:

1. Read the exercise statement, this file, the relevant source, and `git status`.
2. State the intended files and verification plan before editing.
3. Give the agent the exact exercise prompt and the relevant repository context.
4. Preserve the exact prompt, visible agent response/tool actions, failed
   attempts, manual corrections, and verification commands in the required
   `PROMPTS.md` (or the exercise's required prompt-log file). Do not replace a
   transcript with a retrospective summary.
5. Add proof: test output, FFmpeg/FFprobe output, JSON results, screenshots, or
   small generated artifacts as requested by the exercise.
6. Review the diff line by line and run the relevant tests before reporting
   completion.

Use `S2/PROMPTS.md` for S2's exact prompts and visible agent log. The root
`AGENTS.md` is the general context file for every folder, including S2; do not
create a duplicate context file inside S2 unless the course explicitly asks
for one. Do not overwrite the existing P1 prompt records. If the course
requires one root-level log, append the S2 entries with clear exercise
headings instead.

For every S2 exercise, update both `S2/README.md` and `S2/PROMPTS.md`:
`README.md` must document the resulting feature and how to use it, while
`PROMPTS.md` must preserve the exact prompt, visible agent actions, manual
corrections, and verification evidence.

## 8. Academic-integrity exception

S2 Exercise 9's GOP explanation/justification is written by the student
without AI. An agent may help run measurements or produce code when the
exercise allows it, but must not write, rewrite, translate, summarize, or
polish that explanatory paragraph. The student must write that part from the
measured evidence.

## 9. Safe working procedure

- Inspect `git status` first and preserve unrelated user changes.
- Do not edit or delete S1 originals as part of S2.
- Do not expose secrets or copy `.env`, keys, or credentials into images or
  prompt logs.
- Avoid destructive shell commands and broad deletes. Do not reset, checkout,
  commit, or push Git changes unless the user explicitly authorizes it.
- Ask the user when a missing media file, external service, or choice of output
  would materially change the result; do not invent it.
- Report changed files, assumptions, commands, results, limitations, and any
  remaining issue in the final handoff.
