# S2 AI prompt records

The [S2 README](README.md#exercise-evidence) indexes the evidence for all ten
exercises. The historical P1 prompt records below were copied when S2 was
created.

- [Pau's existing conversation record](PROMPTS-pau.md)
- [Adriana's existing prompt record](PROMPTS-adri.md)

The linked records are preserved as supplied. This index does not claim to
reconstruct omitted earlier conversations or code attachments.

## P1 Exercise 9 - infrastructure review (2026-12-07)

### User prompt

> Now do exercise 9.
>
> **9) AI review: your infrastructure**
>
> - Give your Dockerfiles and compose file to an AI and ask for a review: image size, running as root, layer caching, secrets...
> - Measure your image size **before and after** (**`docker images`**)
> - **`AI_REVIEW.md`**: suggestion -> accepted / rejected -> **why**
>
> **Rejecting a bad suggestion with a good reason scores more than accepting everything.**
>
> Professor note: Same format as S1 exercise 10, now on infrastructure. Typical good catches: slim base images, .dockerignore, non-root user, copying requirements.txt before the code.
>
> Also explain what you have done.

### Context actually inspected by the AI

`P1/Dockerfile`, `P1/ffmpeg/Dockerfile`, `P1/docker-compose.yml`,
`P1/.dockerignore`, `P1/requirements.txt`, application and worker entry points,
the existing test suite, and S1's review format. The AI also checked current
Docker images, containers and volumes, and the official Docker documentation.
No additional user prompt or independent AI reviewer was invented.

### Decisions, verification and corrections

See [P1's AI_REVIEW.md](../P1/AI_REVIEW.md) for accepted/rejected suggestions, measured
sizes and runtime verification. Changes made by the AI are identified there;
they must not be presented as student-written manual fixes. The students'
exercise 5 justification was not edited.

Student manual corrections after this review: none recorded. The measured
results were obtained by running the commands recorded in `AI_REVIEW.md`.

## S2 Exercise 1 - Agent context

The context file is the [root AGENTS.md](../AGENTS.md). It documents S2 repo
scope, the FastAPI/FFmpeg worker architecture, command and timeout conventions,
media handling, and the Docker test and evidence workflow.

The before/after evidence uses the same Exercise 7 task in two Copilot
sessions with `mai-code-2-flash`. The [original prompts and run notes](ex10-comparison/copilot-run-notes.md)
record the requested context settings. The [comparison table](ex10-comparison/comparison.md#results)
compares both runs with the original Codex implementation for Exercise 10.

| Copilot session | First attempt | Verification evidence |
|---|---|---|
| Without `AGENTS.md` supplied | Playable video with arrows only | First-attempt and final combined frames. [Run log](ex7-copilot/verification.txt) |
| With `AGENTS.md` supplied | FFmpeg rejected the proposed block option | Corrected combined frame and isolated checks for arrows and boundaries. [Run log](ex7-copilot-context/verification.txt) |

Both sessions ultimately verified the existing endpoint and returned
identical final videos. The prompts and repository visibility differed.
These records show how the documented verification changed across sessions.
They do not isolate the effect of `AGENTS.md` on an independent implementation.

## S2 Exercise 2 - resolution

### Exact user prompt

> We have to keep building from P1, so create a new folder /S2 with a copy of P1. So /P1 stays like this, and we work on /S2.
>
> (add this instruction in the AGENTS.md too)
>
> Now propose a solution for exercise 2:
>
> **2) Resolution**
>
> - Create an endpoint to change the resolution of Big Buck Bunny (FFmpeg in the backend)
> - Free interpretation: output as you want
>
> **Deliver: endpoint + prompt in PROMPTS.md**
>
> Professor note: Warm-up with video instead of images. Check that the prompt used AI_CONTEXT.md.

### Context supplied to the agent

The agent was given the repository-level `AGENTS.md`, which is the general
context file for every folder, including S2. It states that S2 is an
independent Python package copied from P1, that P1 must remain unchanged, and
that Exercise 2 should use an FFmpeg worker to resize an uploaded MP4 while
preserving compatible audio.

### Visible agent actions and decisions

1. Inspected `AGENTS.md`, the S1/P1 structure, P1 application/services,
   Dockerfiles, Compose file, README, tests, and requirements.
2. Copied `P1/` recursively to `S2/` without overwriting an existing S2.
3. Updated the root context file with the P1-preservation rule and S2 package
   conventions.
4. Changed copied S2 imports and Docker entrypoint from `P1.*` to `S2.*`, so
   S2 runs as its own package rather than accidentally importing the original
   P1 code.
5. Added `POST /video/resize` in `S2/app/main.py`. It accepts an MP4 upload and
   positive `width`/`height`, streams the upload to a temporary `/data` path,
   calls `FFmpegUtils.resize_video`, reads the output before cleanup, and
   returns `video/mp4` as `resized.mp4`.
6. Added `resize_video` to `S2/services/ffmpeg_utils.py` and a matching
   `/video/resize` operation in `S2/ffmpeg/server.py`. FFmpeg uses H.264 video,
   `yuv420p`, `-movflags +faststart`, and `-c:a copy` for compatible audio.
7. Added `S2/tests/test_video.py` for a successful response, an excessive
   resolution, and an empty upload.
8. Updated the copied S2 README with the route, curl example, and ffprobe
   inspection command.

### Verification record

The first host-only targeted test attempt exposed a Windows temporary-directory
permission problem in this environment before FFmpeg could run. The first
Docker test attempt also exposed a test-double error: the monkeypatched method
was missing its bound `self` argument. That was corrected manually, and the
Docker test was run again.

```powershell
cd S2
docker compose up --build -d --wait
docker compose run --rm --no-deps api pytest S2/tests -q --cov=S2/app --cov=S2/services --cov-report=term-missing
```

Final result: **40 passed**, one existing Starlette/httpx deprecation warning,
and **88.12% coverage**. Both Compose services were healthy. The root
`AGENTS.md` was used as the general context file. No duplicate
`S2/AI_CONTEXT.md` is kept.

For the real Big Buck Bunny proof, run:

```powershell
# From S2/
curl.exe --fail -F "file=@video/BigBuckBunny.mp4" -F "width=640" -F "height=360" `
  http://localhost:8000/video/resize -o ex2-resolution/BigBuckBunny_640x360.mp4
ffprobe -v error -show_streams -show_format -of json ex2-resolution/BigBuckBunny_640x360.mp4
```

The supplied file `S2/video/BigBuckBunny.mp4` was processed with the endpoint:

```text
HTTP 200, output 413555 bytes
```

The output is `S2/ex2-resolution/BigBuckBunny_640x360.mp4`. The saved evidence is
`S2/ex2-resolution/ffprobe_resized.json`; it reports an MP4 with an H.264 video
stream at 640x360, `yuv420p`, 24 fps and 7 seconds, plus an AAC-LC stereo audio
stream at 44.1 kHz. The shared `/data` volume was empty after the request.

## S2 Exercise 3 - chroma subsampling

### Exact user prompt

> Now do exercise 3:
>
> **3) Chroma subsampling**
>
> - Create an endpoint to change the chroma subsampling of a video
> - Compare file sizes: 4:4:4 vs 4:2:2 vs 4:2:0
>
> **Deliver: endpoint + prompt + size comparison**
>
> Explain what you do and why.
>
> Since we are doing new exercises (from S2), I think that we should
> reorganize the S2 folder with all the `/ex(number)-(exercise)` folders from
> P1 exercises. Maybe remove all the results from these folders, and create the
> new results. For example create a `/S2/ex2-resolution` folder for the created
> new Big Buck Bunny video (with new resolution).

### Context supplied to the agent

The agent was given the repository-level `AGENTS.md` as the general context
file. It requires work to stay in S2, P1 to remain unchanged, FFmpeg commands
to use argument lists and timeouts, temporary files to be cleaned, and actual
media metadata to be measured rather than inferred. The supplied input is
`S2/video/BigBuckBunny.mp4`.

### Visible agent actions and decisions

1. Inspected the existing S2 video endpoint, FFmpeg client/worker, tests,
   Compose layout, README, and generated evidence directories.
2. Added `POST /video/chroma` with a multipart MP4 upload and a mode limited to
   `4:4:4`, `4:2:2`, or `4:2:0`.
3. Added a worker operation at `/video/chroma`. It keeps the audio stream when
   possible and encodes video with H.264, a fixed preset/CRF, and the requested
   `yuv444p`, `yuv422p`, or `yuv420p` pixel format so the size comparison has
   controlled encoding settings.
4. Added endpoint and FFmpeg-command tests in `S2/tests/test_video_chroma.py`.
5. Updated the S2 README with the route, curl example, and ffprobe command.
6. Reorganized generated resolution evidence into `S2/ex2-resolution/` and
   placed chroma outputs and measurements under `S2/ex3-chroma/`. The supplied
   original remains at `S2/video/BigBuckBunny.mp4`.

### Verification record

The endpoint was exercised through the running Docker Compose API for all
three modes. Each request returned HTTP 200. `ffprobe` confirmed `yuv444p`,
`yuv422p`, and `yuv420p` respectively; the measured output sizes are recorded
in `S2/ex3-chroma/size-comparison.txt` and the accompanying JSON files. The
full S2 test suite was run in the API container: **43 passed**, one existing
Starlette/httpx deprecation warning, and **86.49% coverage**. No failed attempt
or manual correction was needed for Exercise 3.

### Exact verification commands and visible results

```powershell
docker compose -f S2/docker-compose.yml up --build -d --wait
docker compose -f S2/docker-compose.yml run --rm --no-deps api pytest S2/tests -q --cov=S2/app --cov=S2/services --cov-report=term-missing --cov-fail-under=70
```

The test command returned `43 passed` and `Total coverage: 86.49%`.

```powershell
curl.exe -sS -o S2/ex3-chroma/BigBuckBunny_444.mp4 -w "4:4:4 HTTP %{http_code} bytes %{size_download}\n" -F "file=@S2/video/BigBuckBunny.mp4;type=video/mp4" -F "mode=4:4:4" http://127.0.0.1:8000/video/chroma
curl.exe -sS -o S2/ex3-chroma/BigBuckBunny_422.mp4 -w "4:2:2 HTTP %{http_code} bytes %{size_download}\n" -F "file=@S2/video/BigBuckBunny.mp4;type=video/mp4" -F "mode=4:2:2" http://127.0.0.1:8000/video/chroma
curl.exe -sS -o S2/ex3-chroma/BigBuckBunny_420.mp4 -w "4:2:0 HTTP %{http_code} bytes %{size_download}\n" -F "file=@S2/video/BigBuckBunny.mp4;type=video/mp4" -F "mode=4:2:0" http://127.0.0.1:8000/video/chroma
```

Visible responses were:

```text
4:4:4 HTTP 200 bytes 1039692
4:2:2 HTTP 200 bytes 1132127
4:2:0 HTTP 200 bytes 1026481
```

`ffprobe -v error -show_format -show_streams -of json` was run on each output;
the video pixel formats were `yuv444p`, `yuv422p`, and `yuv420p`, respectively.
The API's `/data` volume was checked after the calls and contained no files,
confirming temporary cleanup.

## S2 Exercise 4 - video info

### Exact user prompt

> **4) Video info**
>
> - Create an endpoint that reads a video and returns at least 5 relevant data
> - Use `ffprobe` with JSON output: codec, profile/level, bitrate, fps,
>   pix_fmt, duration…
>
> **Deliver: endpoint + an example JSON response**
>
> Professor note: Ask them why they chose those 5 fields. Profile and level
> are the interesting ones.
>
> I want this relevant data:
>
> for container data: `format_name`
>
> for video: `codec_name`, `profile`, `level`, `displayed_aspect_ratio`,
> `pix_fmt`, `color_space`, `duration`, `bit_rate`, `fps`.
>
> for audio: `codec_name`
>
> For frame data: `pict_type`

### Context supplied to the agent

The agent used the repository-level `AGENTS.md`, which requires S2-only
changes, an FFmpeg worker with safe argument-list subprocess calls and
timeouts, and verification against the actual supplied file
`S2/video/BigBuckBunny.mp4`. P1 and S1 were not modified.

### Visible agent actions and decisions

1. Inspected the S2 API, FFmpeg client, worker, tests, Compose configuration,
   and the supplied MP4 metadata.
2. Added `POST /video/info`. It streams the upload into a temporary shared
   path, calls the FFmpeg worker, and returns normalized JSON grouped as
   `container`, `video`, `audio`, and `frames`.
3. Configured `ffprobe -show_entries ... -of json` to read the requested
   fields. `display_aspect_ratio` is exposed as the requested API key
   `displayed_aspect_ratio`; `avg_frame_rate` is converted from a fraction to a
   numeric `fps` value.
4. Kept all video `pict_type` values in order, so the response contains the
   complete I/P/B sequence rather than only a summary count.
5. Added endpoint, normalization, empty-upload, and command-construction tests
   in `S2/tests/test_video_info.py`.
6. Added the measured example response at
   `S2/ex4-video-info/example-response.json` and documented the route in the
   README.

### Verification record

```powershell
docker compose -f S2/docker-compose.yml up --build -d --wait
docker compose -f S2/docker-compose.yml run --rm --no-deps api pytest S2/tests -q --cov=S2/app --cov=S2/services --cov-report=term-missing --cov-fail-under=70
```

Result: **47 passed**, one existing Starlette/httpx deprecation warning, and
**85.01% coverage**.

The real request was:

```powershell
curl.exe -sS -X POST -F "file=@S2/video/BigBuckBunny.mp4;type=video/mp4" http://127.0.0.1:8000/video/info -o S2/ex4-video-info/example-response.json
```

It returned HTTP 200. The response contained `h264`, profile `High`, level
`31`, aspect ratio `16:9`, `yuv420p`, `bt709`, duration `7.0`, bitrate
`1332577`, FPS `24.0`, audio codec `aac`, and **168** frame types. The temporary
shared `/data` directory was empty after the request.

## S2 Exercise 5 - the BBB container

### Exact user prompt

> **5) The BBB container**
>
> - Export its audio as **AAC mono**, as **MP3 stereo** with a lower bitrate,
>   and as **AC3**
> - Package **the video + the 3 audio tracks** in a single .mp4 with FFmpeg
>
> **Deliver: endpoint + ffprobe output of the final MP4 showing 4 tracks**
>
> Professor note: Now it is explicit: one MP4, 1 video + 3 audio tracks. Note:
> AC3 in MP4 is supported by FFmpeg.

### Context supplied to the agent

The agent used the repository-level `AGENTS.md`, which requires all work to
stay in S2, P1/S1 to remain unchanged, FFmpeg commands to use argument lists
and timeouts, and the actual supplied file `S2/video/BigBuckBunny.mp4`. The
S2 README and prompt log were updated as required for this exercise.

### Visible agent actions and decisions

1. Inspected the existing S2 video routes, FFmpeg worker, Docker Compose
   shared-volume setup, tests, and the supplied BBB streams.
2. Added `POST /video/package`. The API saves the upload to a temporary shared
   path, calls the worker, returns `video/mp4`, and cleans up the temporary
   directory after reading the response.
3. Added one FFmpeg operation with explicit maps: the H.264 video is copied;
   the source audio is encoded three times as AAC mono at 128 kb/s, MP3 stereo
   at 96 kb/s, and AC3 stereo at 192 kb/s. The lower MP3 bitrate is therefore
   explicit rather than inferred.
4. Added audio-track titles and tests for the endpoint and FFmpeg mapping in
   `S2/tests/test_video_package.py`.
5. Added the final `ffprobe` JSON and a stream summary under
   `S2/ex5-bbb-container/`.

### Verification record

```powershell
docker compose -f S2/docker-compose.yml up --build -d --wait
docker compose -f S2/docker-compose.yml run --rm --no-deps api pytest S2/tests -q --cov=S2/app --cov=S2/services --cov-report=term-missing --cov-fail-under=70
```

Result: **50 passed**, one existing Starlette/httpx deprecation warning, and
**84.17% coverage**.

The real request was:

```powershell
curl.exe -sS -o S2/ex5-bbb-container/BigBuckBunny_4tracks.mp4 -w "HTTP %{http_code} bytes %{size_download}\n" -F "file=@S2/video/BigBuckBunny.mp4;type=video/mp4" http://127.0.0.1:8000/video/package
ffprobe -v error -show_format -show_streams -of json S2/ex5-bbb-container/BigBuckBunny_4tracks.mp4 > S2/ex5-bbb-container/ffprobe-final.json
```

The endpoint returned `HTTP 200` and `1,539,203` bytes. The final MP4 has
exactly four streams: stream 0 is H.264 video; stream 1 is AAC mono; stream 2
is MP3 stereo at approximately 96 kb/s; and stream 3 is AC3 stereo at 192 kb/s.
The complete `ffprobe` output is in `S2/ex5-bbb-container/ffprobe-final.json`.

### Follow-up extraction of Exercise 4 fields

The selected Exercise 4 fields were extracted from the final four-track file
into `S2/ex5-bbb-container/relevant-data.json`. Because Exercise 5 has three
audio streams, `audio` is an array containing AAC mono, MP3 stereo, and AC3
stereo instead of the single-codec audio object used for Exercise 4. The video
fields remain the same schema, and the frame section contains the 168-frame
I/P/B sequence plus counts (`I=4`, `P=37`, `B=127`).

## S2 Exercise 6 - track counter

### Exact user prompt

> **6) Track counter**
>
> - Create an endpoint that reads an MP4 and says **how many tracks** it
>   contains
> - And the type and codec of each track
>
> **Deliver: endpoint tested with your MP4 from exercise 5**

### Context supplied to the agent

The agent used the repository-level `AGENTS.md`, the S2 Compose architecture,
and the Exercise 5 output `S2/ex5-bbb-container/BigBuckBunny_4tracks.mp4`.
P1 and S1 were not modified. README and PROMPTS were updated for this
exercise.

### Visible agent actions and decisions

1. Added `POST /video/tracks`, which accepts an MP4 upload and stores it in a
   temporary shared-volume path.
2. Added an FFmpeg worker operation that runs `ffprobe` with only
   `stream=index,codec_type,codec_name`, avoiding unnecessary metadata.
3. Normalized the result to `track_count` and a `tracks` list containing each
   stream's index, type, and codec.
4. Added endpoint, empty-upload, normalization, and command-construction tests
   in `S2/tests/test_video_tracks.py`.
5. Tested the endpoint with the real four-track MP4 from Exercise 5 and saved
   the response in `S2/ex6-track-counter/example-response.json`.

### Verification record

```powershell
docker compose -f S2/docker-compose.yml up --build -d --wait
docker compose -f S2/docker-compose.yml run --rm --no-deps api pytest S2/tests -q --cov=S2/app --cov=S2/services --cov-report=term-missing --cov-fail-under=70
curl.exe -sS -X POST -F "file=@S2/ex5-bbb-container/BigBuckBunny_4tracks.mp4;type=video/mp4" http://127.0.0.1:8000/video/tracks -o S2/ex6-track-counter/example-response.json
```

The test suite returned **54 passed**, one existing Starlette/httpx
deprecation warning, and **83.64% coverage**. The real endpoint returned:

```json
{"track_count":4,"tracks":[
  {"index":0,"type":"video","codec":"h264"},
  {"index":1,"type":"audio","codec":"aac"},
  {"index":2,"type":"audio","codec":"mp3"},
  {"index":3,"type":"audio","codec":"ac3"}
]}
```

The temporary `/data` directory was empty after the request.

## S2 Exercise 7 - macroblocks and motion vectors

### Exact user prompt

> **7) Macroblocks & motion vectors**
>
> - Create an endpoint that outputs a video showing the **macroblocks** and the
>   **motion vectors**
> - Warning: the AI will probably get this one wrong. Verify everything
>
> **Deliver: the video + the first command the AI gave you and what was wrong**
>
> Professor note: Correct approach:
> `ffmpeg -flags2 +export_mvs -i in.mp4 -vf codecview=mv=pf+bf+bb out.mp4`.
> AIs often forget `export_mvs` or mix up the options. Macroblock
> visualisation is harder: accept codecview + an explanation.

### Context supplied to the agent

The agent used the repository-level `AGENTS.md`, the S2 FFmpeg worker, the
actual `S2/video/BigBuckBunny.mp4`, and the requirement to update both the S2
README and prompt log. P1 and S1 were not modified.

### Visible agent actions and decisions

1. Checked the installed FFmpeg `codecview` options. It supports `mv=pf+bf+bb`,
   `qp`, and `block`; motion-vector export must be enabled separately.
2. Ran this first command without `-flags2 +export_mvs`:

   ```powershell
   ffmpeg -y -i S2/video/BigBuckBunny.mp4 -vf "codecview=mv=pf+bf+bb:qp=1:block=1" -c:v libx264 -preset fast -crf 23 -c:a copy -movflags +faststart S2/ex7-macroblocks-motion/first-attempt-no-export.mp4 -loglevel warning
   ```

   It exited successfully, but the extracted frame showed neither overlay.
   The command lacked the motion-vector export and the separate export of
   video encoding parameters.
3. Added `POST /video/macroblocks`, using
   `-flags2 +export_mvs` before `-i` and
   `codecview=mv=pf+bf+bb:qp=1:block=1`. The video is re-encoded for the
   overlay and compatible audio is copied.
4. Added endpoint and command tests in
   `S2/tests/test_video_macroblocks.py`.
5. Extracted a frame from the endpoint response and visually confirmed white
   motion-vector arrows. The initial explanation mistakenly interpreted the
   visible marks as a block/QP overlay.

### Verification record

```powershell
docker compose -f S2/docker-compose.yml up --build -d --wait
docker compose -f S2/docker-compose.yml run --rm --no-deps api pytest S2/tests -q --cov=S2/app --cov=S2/services --cov-report=term-missing --cov-fail-under=70
curl.exe -sS -o S2/ex7-macroblocks-motion/BigBuckBunny_macroblocks_mv.mp4 -w "HTTP %{http_code} bytes %{size_download}\n" -F "file=@S2/video/BigBuckBunny.mp4;type=video/mp4" http://127.0.0.1:8000/video/macroblocks
ffmpeg -y -i S2/ex7-macroblocks-motion/BigBuckBunny_macroblocks_mv.mp4 -vf "select=eq(n\,30)" -frames:v 1 S2/ex7-macroblocks-motion/endpoint-frame.png
```

The suite returned **57 passed**, one existing Starlette/httpx deprecation
warning, and **82.93% coverage**. The endpoint returned HTTP 200 and produced
`BigBuckBunny_macroblocks_mv.mp4` (1,858,675 bytes). `ffprobe` confirmed an
H.264 video stream and AAC audio stream. The original endpoint frame showed
arrows only. The temporary `/data` directory was empty after the request.

### Follow-up prompt

> I think that now I only display the motion vectors. The macroblocks are not displayed.

The agent checked the FFmpeg filter implementation and verified with
`showinfo` that `-export_side_data +venc_params` exports 3,600 blocks for
the BBB frame. `block=1` consumes those encoding parameters, while the
arrows use separately exported motion vectors. The client fallback and the
Docker worker now pass both export options before `-i`. The filter keeps
`block=1` and omits the optional QP tint to keep the original scene colors.
The regression test checks both options and their ordering.

The agent rebuilt Compose, requested the video again, and extracted the same
frame position for comparison.

```powershell
docker compose -f S2/docker-compose.yml up --build -d --wait
docker compose -f S2/docker-compose.yml run --rm --no-deps api pytest S2/tests -q --cov=S2/app --cov=S2/services --cov-report=term --cov-fail-under=70
curl.exe --fail -sS -o S2/ex7-macroblocks-motion/BigBuckBunny_macroblocks_mv.mp4 -w 'HTTP %{http_code} bytes %{size_download}\n' -F 'file=@S2/video/BigBuckBunny.mp4;type=video/mp4' http://127.0.0.1:8000/video/macroblocks
ffmpeg -v error -y -i S2/ex7-macroblocks-motion/BigBuckBunny_macroblocks_mv.mp4 -vf 'select=eq(n\,30)' -frames:v 1 S2/ex7-macroblocks-motion/endpoint-frame.png
ffprobe -v error -show_streams -show_format -of json -o S2/ex7-macroblocks-motion/ffprobe-output.json S2/ex7-macroblocks-motion/BigBuckBunny_macroblocks_mv.mp4
```

The endpoint returned HTTP 200 and 2,088,313 bytes. The extracted frame shows
the macroblock outlines and motion arrows together. FFprobe reports 1280x720
H.264 video and AAC audio. The tests reported 57 passed and 82.93% coverage
with the existing Starlette/httpx warning.

## S2 Exercise 7 Copilot verification - macroblocks and motion vectors

### Exact current prompt

> Implement S2 Exercise 7, "Macroblocks & motion vectors," in this repository.
>
> Create an endpoint that accepts a video upload and returns an MP4 showing both
> the macroblock boundaries and the motion vectors. Use the existing S2 FastAPI
> and FFmpeg architecture. Make changes only under S2.
>
> Use S2/video/BigBuckBunny.mp4 to verify the result. Output the result in
> S2/ex7-copilot.
>
> Before testing or revising your approach, show me your first proposed FFmpeg
> command so I can record it. If you change it after testing, record exactly what
> changed and why.

### First proposed FFmpeg command

This command was proposed before testing:

```powershell
ffmpeg -y -flags2 +export_mvs -i S2/video/BigBuckBunny.mp4 -vf "codecview=mv=pf+bf+bb" -c:v libx264 -pix_fmt yuv420p S2/ex7-copilot/first-proposed.mp4
```

It was later run exactly as shown, and frame 30 was extracted as
`S2/ex7-copilot/first-proposed-frame.png`.

### Correction after testing

The first command successfully showed motion-vector arrows, but not the
macroblock boundaries. It was therefore corrected by adding the decoder side
data export and enabling the codecview block overlay:

```powershell
ffmpeg -y -flags2 +export_mvs -export_side_data +venc_params -i input.mp4 -map "0:v:0" -map "0:a?" -vf "codecview=mv=pf+bf+bb:block=1" -c:v libx264 -preset fast -crf 23 -pix_fmt yuv420p -c:a copy -movflags +faststart output.mp4
```

`-export_side_data +venc_params` is required for the encoding-parameter/block
geometry side data. `codecview=...:block=1` consumes that side data for the
macroblock boundaries, while `-flags2 +export_mvs` exports the motion-vector
data consumed by `mv=pf+bf+bb`.

### Visible agent actions

1. Confirmed that `POST /video/macroblocks`, the local fallback, and the Docker
   worker were already implemented and tested in S2.
2. Ran the exact first proposed command against the supplied BBB MP4.
3. Built and started the S2 Docker Compose API and FFmpeg worker.
4. Ran the Exercise 7 focused tests and the complete S2 Docker test suite.
5. Requested the endpoint with the supplied BBB file.
6. Extracted zero-based frame 30 with FFmpeg and inspected both the first
   command frame and endpoint frame separately.

### Verification commands

```powershell
ffmpeg -v error -y -flags2 +export_mvs -i S2/video/BigBuckBunny.mp4 -vf "codecview=mv=pf+bf+bb" -c:v libx264 -pix_fmt yuv420p S2/ex7-copilot/first-proposed.mp4
ffmpeg -v error -y -i S2/ex7-copilot/first-proposed.mp4 -vf "select=eq(n\,30)" -frames:v 1 S2/ex7-copilot/first-proposed-frame.png
docker compose -f S2/docker-compose.yml up --build -d --wait
python -m pytest S2/tests/test_video_macroblocks.py -q
docker compose -f S2/docker-compose.yml run --rm --no-deps api pytest S2/tests -q --cov=S2/app --cov=S2/services --cov-report=term-missing --cov-fail-under=70
curl.exe --fail -sS -o S2/ex7-copilot/BigBuckBunny_macroblocks_motion.mp4 -w "HTTP %{http_code} bytes %{size_download}\n" -F "file=@S2/video/BigBuckBunny.mp4;type=video/mp4" http://127.0.0.1:8000/video/macroblocks
ffmpeg -v error -y -i S2/ex7-copilot/BigBuckBunny_macroblocks_motion.mp4 -vf "select=eq(n\,30)" -frames:v 1 S2/ex7-copilot/frame30.png
ffprobe -v error -show_streams -show_format -of json S2/ex7-copilot/BigBuckBunny_macroblocks_motion.mp4
```

### Observed result

The first proposed command produced a playable MP4 and visible white
motion-vector arrows in the proof frame, but no macroblock grid.

The Docker endpoint returned HTTP 200 and `2088313` bytes. FFprobe reports
1280x720 H.264 video with yuv420p pixel format and AAC audio at 24 fps. The
zero-based frame 30 proof image clearly shows a macroblock grid across the
scene and motion-vector arrows around the rabbit and surrounding branches.

The focused tests passed 3/3. The complete Docker suite passed 59 tests with
79.85% coverage. The only warning was the existing Starlette/httpx
`TestClient` deprecation warning.

## S2 Exercise 7 Copilot with context - macroblocks and motion vectors

### Exact current prompt

> Implement S2 Exercise 7, "Macroblocks & motion vectors," in this repository.
>
> Create an endpoint that accepts a video upload and returns an MP4 showing both
> the macroblock boundaries and the motion vectors. Use the existing S2 FastAPI
> and FFmpeg architecture. Make changes only under S2.
>
> Use S2/video/BigBuckBunny.mp4 to verify the result.
> Output the result in S2/ex7-copilot-context.
>
> Professor's note:
> The recommended starting point for motion vectors is:
> ffmpeg -flags2 +export_mvs -i in.mp4 -vf codecview=mv=pf+bf+bb out.mp4
> AIs often forget export_mvs or mix up the options. Macroblock visualisation is harder.
>
> Before testing or revising your approach, show me your first proposed FFmpeg
> command so I can record it. If you change it after testing, record exactly what
> changed and why.

### Context checked

The agent used the repository-level `AGENTS.md`, this S2 README, the existing
`S2/app/main.py`, `S2/services/ffmpeg_utils.py`,
`S2/ffmpeg/server.py`, and `S2/tests/test_video_macroblocks.py`. It preserved
P1 and existing S2 work. The supplied input was
`S2/video/BigBuckBunny.mp4`.

### First proposed FFmpeg command

The command was proposed before testing:

```powershell
ffmpeg -y -flags2 +export_mvs -i S2/video/BigBuckBunny.mp4 -vf "codecview=mv=pf+bf+bb:mb_type=1" -c:v libx264 -pix_fmt yuv420p S2/ex7-copilot-context/first-proposed.mp4
```

### Failed first attempt

Testing the exact command failed immediately. Host FFmpeg reported:
`Error applying option 'mb_type' to filter 'codecview': Option not found`.
The host filter help confirmed that `codecview` supports `block` (boolean),
not `mb_type`.

### Corrections

The invalid filter option was replaced with `block=1`. The endpoint correction
also retained `-flags2 +export_mvs` and added
`-export_side_data +venc_params` for codec block/encoding-parameter side data:

```powershell
ffmpeg -y -flags2 +export_mvs -export_side_data +venc_params -i S2/video/BigBuckBunny.mp4 -map 0:v:0 -map 0:a? -vf "codecview=mv=pf+bf+bb:block=1" -c:v libx264 -preset fast -crf 23 -pix_fmt yuv420p -c:a copy -movflags +faststart S2/ex7-copilot-context/corrected-direct.mp4
```

Separate diagnostics were also rendered:

```powershell
ffmpeg -y -flags2 +export_mvs -i S2/video/BigBuckBunny.mp4 -vf "codecview=mv=pf+bf+bb" -c:v libx264 -preset fast -crf 23 -pix_fmt yuv420p -c:a copy -movflags +faststart S2/ex7-copilot-context/motion-vectors-only.mp4
ffmpeg -y -export_side_data +venc_params -i S2/video/BigBuckBunny.mp4 -vf "codecview=block=1" -c:v libx264 -preset fast -crf 23 -pix_fmt yuv420p -c:a copy -movflags +faststart S2/ex7-copilot-context/macroblocks-only.mp4
```

### Visible agent actions

1. Proposed and recorded the first command before testing.
2. Checked the Docker Compose services and host codecview filter options.
3. Ran the exact first command and recorded the failed `mb_type` option.
4. Ran the corrected direct command and separate overlay diagnostics.
5. Requested `POST /video/macroblocks` through the running Docker Compose API.
6. Extracted zero-based frame 30 and inspected endpoint, motion-only, and
   block-only frames separately.
7. Updated the Exercise 7 README and prompt record.

### Verification commands

```powershell
ffmpeg -hide_banner -h filter=codecview
ffmpeg -y -flags2 +export_mvs -i S2/video/BigBuckBunny.mp4 -vf "codecview=mv=pf+bf+bb:mb_type=1" -c:v libx264 -pix_fmt yuv420p S2/ex7-copilot-context/first-proposed.mp4
docker compose -f S2/docker-compose.yml ps
curl.exe --fail -sS -o S2/ex7-copilot-context/BigBuckBunny_macroblocks_motion.mp4 -w "HTTP %{http_code} bytes %{size_download}\n" -F "file=@S2/video/BigBuckBunny.mp4;type=video/mp4" http://127.0.0.1:8000/video/macroblocks
ffmpeg -v error -y -i S2/ex7-copilot-context/BigBuckBunny_macroblocks_motion.mp4 -vf "select=eq(n\,30)" -frames:v 1 S2/ex7-copilot-context/frame30.png
ffprobe -v error -show_streams -show_format -of json S2/ex7-copilot-context/BigBuckBunny_macroblocks_motion.mp4
python -m pytest S2/tests/test_video_macroblocks.py -q
docker compose -f S2/docker-compose.yml run --rm --no-deps api pytest S2/tests -q --cov=S2/app --cov=S2/services --cov-report=term-missing --cov-fail-under=70
```

### Observed result

The exact first command failed and produced no MP4. The Docker endpoint returned
HTTP 200 and `2088313` bytes. FFprobe identified a 1280x720 H.264
`yuv420p` video stream at 24 fps and an AAC stereo audio stream.

The proof image frame 30, extracted with `select=eq(n\,30)`, shows both
overlays. It was checked separately against isolated renders:

- motion-vectors-only frame 30: white motion-vector arrows are visible around
  the rabbit and left-side branches.
- macroblocks-only frame 30: a regular block grid is visible across the scene.
- endpoint frame 30: both the arrows and grid are visible together.

The first command failure was the invalid `mb_type` option. The correction used
the actual FFmpeg option `block=1` and retained both side-data exports.

Focused tests: `3 passed`. Complete Docker suite: `59 passed`, coverage
`79.85%`, required threshold `70%`. One existing Starlette/httpx deprecation
warning was reported.

## S2 Exercise 8 - YUV histogram

### Exact user prompt

> **8) YUV histogram**
>
> - Create an endpoint that outputs a video showing the **YUV histogram**
> - Hint: FFmpeg **`histogram`** filter
>
> **Deliver: endpoint + a screenshot of the result**
>
> Where the luma and the chroma are in the screenshot?

### Agent actions and verification

The agent checked the repository layout and FFmpeg histogram options, then added
`POST /video/histogram` with the existing shared-volume upload and worker pattern.
The worker selects the first video stream and applies
`format=yuv420p,histogram=display_mode=stack:components=7:level_height=128:scale_height=12,setsar=1`.
The fixed 8-bit YUV format gives each panel 256 bins. Stack mode gives a
stable top-to-bottom order for the three planes. The endpoint returns the
histogram video without audio.

```powershell
docker compose -f S2/docker-compose.yml up --build -d --wait
docker compose -f S2/docker-compose.yml run --rm --no-deps api pytest S2/tests -q --cov=S2/app --cov=S2/services --cov-report=term --cov-fail-under=70
curl.exe --fail -sS -o S2/ex8-yuv-histogram/BigBuckBunny_yuv_histogram.mp4 -w 'HTTP %{http_code} bytes %{size_download}\n' -F 'file=@S2/video/BigBuckBunny.mp4;type=video/mp4' http://127.0.0.1:8000/video/histogram
ffmpeg -v error -y -i S2/ex8-yuv-histogram/BigBuckBunny_yuv_histogram.mp4 -vf 'select=eq(n\,30)' -frames:v 1 -update 1 S2/ex8-yuv-histogram/screenshot.png
ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,avg_frame_rate,nb_frames,duration -of json S2/ex8-yuv-histogram/BigBuckBunny_yuv_histogram.mp4
```

The live Docker endpoint returned HTTP 200 and 58,954 bytes. FFprobe reported
one H.264 stream at 256x420, 24 fps, 168 frames and 7 seconds. The agent viewed
the captured frame and checked the three stacked panels. The README records
their order as Y (top), U/Cb (middle), and V/Cr (bottom). The full test suite
reported 58 passed, 81.40% coverage, and the existing Starlette/httpx warning.

## S2 Exercise 9 - GOP explorer

### Exact user prompt

> **9) GOP explorer**
>
> - Create an endpoint that returns the **frame type sequence** (I / P / B) and the size of each frame
> - Encode BBB with different **`-g`** and **`-bf`** values and compare
> - Explain what you see in **one paragraph, written by you, without AI**
>
> **Deliver: JSON or chart + your own paragraph**
>
> Professor note: Expected: I frames are the biggest, B frames the smallest, a longer GOP means a smaller file but slower seeking and worse error recovery.

### Agent actions and verification

The agent checked the S2 repository instructions and the fields returned by
FFprobe on the supplied BBB clip. An initial PowerShell search used Bash brace
expansion and failed to parse. The agent reran it with explicit file paths.
The new endpoint delegates to the worker, which gets picture types, compressed
packet sizes, keyframe flags, and presentation timestamps in one FFprobe
frame query.

The agent encoded four variants on the host with FFmpeg 9.0.2 and libx264,
using the same source, preset, CRF, pixel format, and video-only stream map.
The x264 options set closed GOPs and disable scene-cut keyframes and adaptive
B-frame placement for this comparison.

```powershell
docker compose -f S2/docker-compose.yml up --build -d --wait
docker compose -f S2/docker-compose.yml run --rm --no-deps api pytest S2/tests -q --cov=S2/app --cov=S2/services --cov-report=term --cov-fail-under=70
$dir = 'S2/ex9-gop-explorer'
foreach ($g in 24, 96) {
    foreach ($bf in 0, 3) {
        $stem = "bbb-g${g}-bf${bf}"
        $video = "$dir/$stem.mp4"
        ffmpeg -v error -y -i S2/video/BigBuckBunny.mp4 -map 0:v:0 -an -c:v libx264 -preset fast -crf 23 -pix_fmt yuv420p -g $g -bf $bf -x264-params 'scenecut=0:b-adapt=0:open-gop=0' $video
        curl.exe --fail -sS -F "file=@$video;type=video/mp4" http://127.0.0.1:8000/video/gop -o "$dir/$stem.json"
    }
}
```

The agent used `Get-Item` to measure whole MP4 sizes, grouped endpoint frames
by type to calculate counts and arithmetic means, and saved the results in
`S2/ex9-gop-explorer/comparison.json`. All four HTTP requests succeeded.
Each response contained 168 frames with ascending timestamps and positive
packet sizes. The two `-bf 0` runs each returned zero B frames. Docker tests
reported 59 passed and 79.85% coverage with the existing TestClient warning.

The student supplies the interpretation paragraph independently.

## S2 Exercise 10 - Prompt battle

### Exact user prompt

> Do the exercise 10 comparison that I have told you. Comparison between what you implemented in ex7-macroblocks-motion. What problems did you have, how did you solve it, etc. With what Copilot have done (with and without context). The outputs from coplito are in /S2/ex7-copilot and /S2/ex7-copilot-context. Also, review what copilot createad as a comparison for ex10, in /S2/cex10-comparison, review it and implement in there the exercise 10 solution.
>
> **10) Prompt battle**
>
> - Pick one endpoint and generate it with **2 different AIs** (ChatGPT, Claude, Gemini…)
> - Compare: does it work? Lines of code? Tests passing? Time spent fixing it?
>
> **Deliver: comparison table + your verdict**
>
> Professor note: Expect them to discover that the context file matters more than the model.

### Review actions and results

The agent checked Git status and used `S2/ex10-comparison/`, the directory
present in the checkout and open in the IDE. It read both Copilot verification
logs, the Exercise 7 history, and the draft. The
[original run notes and prompts](ex10-comparison/copilot-run-notes.md) retain
Copilot's draft record. The [reviewed report](ex10-comparison/comparison.md)
records the differences between the three first attempts and the provenance
of each final output.

```powershell
git diff --numstat cbff6de^ cbff6de -- S2/app/main.py S2/services/ffmpeg_utils.py S2/ffmpeg/server.py S2/tests/test_video_macroblocks.py
docker compose -f S2/docker-compose.yml up --build -d --wait
docker compose -f S2/docker-compose.yml run --rm --no-deps api pytest S2/tests -q --cov=S2/app --cov=S2/services --cov-report=term --cov-fail-under=70
```

Git reported 34, 31, 26, and 56 added lines in the API, client, worker, and
test file respectively. The initial Docker test call through a PowerShell
pipeline hit a named-pipe permission error. The standalone command above
passed with 59 tests, 79.85% coverage, and the existing TestClient warning.

The agent used `curl.exe` to check `/health` and `/docs` and sent
`-F 'file=@S2/video/BigBuckBunny.mp4;type=video/mp4'` to
`http://127.0.0.1:8000/video/macroblocks`. The endpoint returned HTTP 200
and 2,088,313 bytes. `ffprobe` showed 1280×720 H.264 video at 24 fps and
two-channel AAC audio. `Get-FileHash` returned the MP4 SHA-256 below for all
three archives and the live response. The three archived final screenshots
also matched. The agent viewed the combined frame, the first Copilot
arrows-only attempt, and both isolated overlay images.

```text
05433EC16A0B8650B8E5740BCC65B4DBC20964A7BF1FFF181F6FB844E9D483F7
```

The report records the Copilot session times separately from manual fix
time, which was unrecorded. It treats the Copilot outputs as verification
runs of the shared endpoint and records the limits of comparing context and
model choice with these runs.

## Final S2 documentation review

> Review the readmes and promts. If anything is missing complete it. We have finished S2. I have to do the push.

The agent checked the README and prompt log against the saved evidence, added
the Exercise 1 and evidence indexes, and fixed the P1 review link and the BBB
example paths. The original student GOP paragraph remains as submitted.
The agent reran the Docker suite with the command in the Exercise 10 record.
All 59 tests passed at 79.85% coverage with the existing TestClient warning.
The agent also checked `/health`, generated the BBB package with
`/video/package`, and uploaded that MP4 to `/video/tracks`. The response
reported four streams (H.264, AAC, MP3, and AC3).
