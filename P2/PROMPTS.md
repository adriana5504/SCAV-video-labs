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

## P2 Exercise 3 - 7-second Codec Wars rerun

> Could you rerun the tests and reencode the BBB (7s) video with the different 4 codecs with the same bitrate. Compare it with the results she obtained.
>
> Also, if she missed something, do it you correctly.

### Agent actions

1. Probed `P2/video/BigBuckBunny.mp4` and confirmed 7.000 seconds of video,
   168 frames at 24 fps. Confirmed the host FFmpeg has `libvmaf`.
2. Before editing the script, replayed the original method at `--duration 7`.
   The four file sizes and VMAF scores reproduced the committed table at its
   reported precision. The encode times differed. FFmpeg printed a
   non-monotonic DTS warning for the two WebM VMAF runs, whose JSON logs
   contained 169 scored entries each. The two MP4 logs contained 168.
3. Updated `codec_wars.py` to align frames by index on this CFR clip before
   VMAF scoring and check the decoded and scored frame counts. Recorded the
   duration, source SHA-256, FFmpeg version, commands, actual video packet
   bitrate and file size in MiB. The charts now use the measured duration.
4. Added a bitrate-matched mode that adjusts the encoder's setting and
   records each attempt. The rate is calculated from encoded video packet
   bytes divided by the verified reference duration. The reported encode
   time in each result row is the accepted attempt's FFmpeg wall time.
5. Kept the student's justification in the new `ex3-codec-wars/` folder and
   retained only the reproducible common-setting and matched-rate evidence
   there. The historical table is referenced by the comparison report rather
   than copied into the new result folder.

### Commands and tests

```powershell
ffmpeg -hide_banner -h filter=libvmaf
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,avg_frame_rate,duration,nb_frames -of json P2/video/BigBuckBunny.mp4
docker compose -f P2/docker-compose.yml up --build -d --wait
docker compose -f P2/docker-compose.yml run --rm --no-deps api pytest P2/tests -q --cov=P2/app --cov=P2/services --cov-report=term --cov-fail-under=70
python -u P2/ex3-codec-wars/codec_wars.py P2/video/BigBuckBunny.mp4 --duration 7 --bitrate 1000k --out-dir P2/ex3-codec-wars/common-setting
python -u P2/ex3-codec-wars/codec_wars.py P2/video/BigBuckBunny.mp4 --duration 7 --bitrate 1000k --match-rate --out-dir P2/ex3-codec-wars/matched-rate
```

The first replay used the script before the changes; that temporary
`original-method` folder was removed when the exercise was reorganized.
The Docker suite returned **76 passed** and **75.38% coverage**, with the
existing TestClient warning. The two revised runs were executed sequentially
after the tests. The command log filename changed during the common-setting
run, so its generated `commands.log` was moved to `commands.txt`.

The [comparison report](ex3-codec-wars/comparison.md) records the historical
and repeated measurements. At the common setting, the four actual video
rates ranged from 890.41 to 1,982.37 kb/s. The calibrated rates were
1,021.32, 1,009.30, 1,007.10, and 1,010.25 kb/s (VP8, VP9, H.265, AV1).
Both revised runs reported 168 VMAF frames for all four codecs. The agent
checked both charts. The historical values are preserved in the comparison
report, and the student's justification remains in `ex3-codec-wars/`.

### Submission choice

The matched-rate run is the primary result for the exercise because it
compares the codecs at approximately the same *measured* video bitrate. The
common-setting run is kept as secondary evidence: it passes `-b:v 1000k` to
all encoders, but the measured rates differ substantially on a seven-second
clip. The README now labels these roles explicitly. No AI-generated prose was
added to or edited in the student's Exercise 3 justification; the choice of
primary table is a methodological note based on the recorded measurements.

## P2 Exercise 4 - Encoding ladder

> Read /AGENTS.md and P2/AGENTS.md, P2/README.md and P2/PROMTPS.md. Implement exercise 4 under P2.
> Create an endpoint that generates an encoding ladder (e.g. 1080p, 720p, 480p, 360p) with bitrates you choose.
> Reuse your previous methods (inheritance, composition…), don't repeat code.
> Justify your ladder: why those resolutions and bitrates?
> Professor note: Why would a cartoon like BBB need a different ladder than a football match?
> Success means: endpoint + ladder output + student-written justification.

### Review and verification

The teammate's commit `5695a2fca2734fe50c587cd92701f43241a380b6` added
`POST /video/ladder` in `P2/app/main.py`, extended the worker and
`FFmpegUtils.resize_video` with an optional bitrate, and returned the three
source-native renditions as a ZIP. The composition choice is correct: the ladder calls the
existing resize operation instead of duplicating FFmpeg commands.

The review found two points. First, `FFmpegUtils.resize_video` had been
defined twice; the second definition silently replaced the first. It was
consolidated into one method while preserving both worker and local-fallback
behavior. Second, BBB is only 1280x720, so an 1080p rendition would be an
upscale. The ladder was therefore changed to 720p, 480p and 360p only.

The agent added `P2/tests/test_video_ladder.py`, which checks the ZIP members,
all configured rung dimensions/bitrates, and empty-upload rejection.

```powershell
docker compose -f P2/docker-compose.yml up --build -d --wait
curl.exe --fail --max-time 600 -F "file=@P2/video/BigBuckBunny.mp4" -o P2/ex4/encoding_ladder.zip -w "HTTP %{http_code}; bytes %{size_download}\n" http://127.0.0.1:8002/video/ladder
docker compose -f P2/docker-compose.yml run --rm --no-deps api pytest P2/tests/test_video_ladder.py -q
docker compose -f P2/docker-compose.yml run --rm --no-deps api pytest P2/tests -q --cov=P2/app --cov=P2/services --cov-report=term --cov-fail-under=70
```

Observed: HTTP 200 and a 3,563,559-byte three-rung ZIP containing three
7-second MP4s;
the focused test passed 3 tests; the full suite passed **79 tests** with
**78.79%** coverage and one existing TestClient deprecation warning. FFprobe
confirmed 1280x720, 854x480 and 640x360 H.264 renditions at 24 fps.
The detailed measurements are in `P2/ex4/evidence/ladder_results.md`.

An initial host-side `python -m pytest P2/tests -q` run was not used as the
final result: Windows returned temporary-directory permission errors while
the FFmpeg subprocesses were running. Rebuilding and running the same tests
inside the Compose API container completed successfully.

After the student-requested change removing the upscale, Docker was rebuilt
and the live endpoint was called again. The final response was HTTP 200 with
a 3,563,559-byte ZIP containing exactly `bbb_720p.mp4`, `bbb_480p.mp4` and
`bbb_360p.mp4`. The focused ladder tests passed **3 tests**, and the final
full Docker suite passed **79 tests** with **78.79%** coverage.

## P2 Exercise 5 - Stream it as HLS

> Review commit `047af97fa421f9dcd52a1d0bc78d9d1babc37aae` for Exercise 5 and redo the HLS packaging using only the 720p, 480p and 360p resolutions. Do not reintroduce 1080p.

### Agent actions and review

The teammate's commit used a sensible HLS structure: one `master.m3u8`, one
media playlist per rendition, two `.ts` segments per playlist, and an hls.js
player with a quality selector. However, `package_hls.py` still listed 1080p
and the committed output contained a `hls/1080p/` directory. The agent removed
that rung, added an explicit FFmpeg timeout, `-nostdin`, VOD playlist metadata
and independent-segment flags, deleted the old 1080p output, and repackaged the
current Exercise 4 ZIP.

### Commands and observed result

```powershell
Expand-Archive -LiteralPath P2/ex4/encoding_ladder.zip -DestinationPath P2/ex5-stream/_ladder-input -Force
python P2/ex5-stream/package_hls.py P2/ex5-stream/_ladder-input --out-dir P2/ex5-stream/hls --segment-time 4
python -m http.server 8000 --directory P2/ex5-stream
```

The master playlist now references exactly `720p/index.m3u8`,
`480p/index.m3u8` and `360p/index.m3u8`. Each media playlist is VOD with two
segments and `#EXT-X-INDEPENDENT-SEGMENTS`. FFprobe confirmed six H.264 TS
segments at 1280x720, 854x480 and 640x360, all at 24 fps. The player loads
`hls/master.m3u8` through hls.js and lets the user choose 720p, 480p or 360p
manually, starting at 720p. The full playlist and segment evidence is in
`P2/ex5-stream/evidence/hls_verification.md`.

No 1080p playlist, segment or master-playlist entry remains. A browser screen
recording/GIF still has to be captured manually by opening
`http://127.0.0.1:8000/player.html` and using the selector or DevTools network
throttling; this environment did not have a browser automation tool, so no
recording is claimed here.

### Player improvements

> Improve the video player. Implement all the proposed improvements except the switch-history improvement. Use a full-black AMOLED background.

The player was upgraded in `P2/ex5-stream/player.html` with an AMOLED-black
responsive layout, a manual 720p/480p/360p selector that starts at 720p,
telemetry placed to the right of the video on wide screens, square video
corners, telemetry for resolution, advertised bitrate, estimated bandwidth,
buffered seconds, dropped frames and playback time, plus buffering and fatal
HLS error feedback. Accessibility labels and focus styles were added for the
controls. The separate Available qualities section, quality cards, and
switch-history logging were intentionally omitted.

### Final player layout adjustment

> Remove the Available qualities section and the Auto option. Put stream
> telemetry to the right of the video and do not round the video corners.

The selector now contains only the three real HLS renditions. The telemetry
panel is the second column beside the video on wide screens and moves below it
on narrow screens. The video shell uses square corners while the surrounding
telemetry panel remains visually grouped. Node syntax and static HTTP checks
were rerun after this adjustment.

Verification: the embedded JavaScript passed a Node syntax check, and a static
server returned HTTP 200 for both `player.html` and `hls/master.m3u8` after the
folder rename to `P2/ex5-stream`.

## P2 Exercise 6 - Monster API Studio GUI

> Based on the changes and visual style of the new Exercise 5 video player,
> change the Monster API Studio in `P2/ex6/index.html`. After a video is
> uploaded, show only resolution options that are no larger than the source,
> including 1080p, 2K/1440p or 4K when the source supports them. Inspect the
> uploaded video's specifications, video details, audio data and codec
> information automatically. Make the encoding ladder source-aware and show
> which resolutions it will output. Replace arbitrary resize fields with
> predefined valid profiles, including vertical-video handling. Perform
> metadata inspection directly on upload. Do all these improvements, but do
> not implement YouTube links yet.

### Agent actions and manual review

The original page was a basic two-card form. It called `/video/info` only when
the user selected that operation, allowed arbitrary width and height values,
and displayed a stale `1080p->360p` ladder label. The implementation was
changed in four parts:

1. `P2/ex6/index.html` was redesigned around the Exercise 5 visual language:
   AMOLED-black responsive panels, upload-first metadata inspection, a result
   player/download area, stream/track summaries, ladder preview, progress
   feedback and API/error status.
2. `P2/services/ffmpeg_utils.py` and `P2/ffmpeg/server.py` now request and
   preserve dimensions, sample aspect ratio, audio channels/layout/sample
   rate, container duration/size/bitrate and per-track details from FFprobe.
3. `P2/app/main.py` now derives 2160p/1440p/1080p/720p/480p/360p profiles
   from the input's shorter dimension, preserves aspect ratio, rejects odd or
   oversized resize requests and rejects upscaling. `/video/info` returns the
   calculated `available_resolutions`; `/video/ladder` uses the same source-
   aware profiles and adds `ladder.json` to the ZIP.
4. The tests were updated for the richer metadata contract and added coverage
   for upscaling/odd-dimension rejection and the dynamic ladder manifest.

No YouTube downloader or URL endpoint was added. That remains future work
because it would require URL allowlisting, SSRF protection, download limits,
timeouts, cleanup and a maintained downloader dependency.

### Verification

```powershell
python -m py_compile P2/app/main.py P2/services/ffmpeg_utils.py P2/ffmpeg/server.py
node -e "const fs=require('fs'); const html=fs.readFileSync('P2/ex6/index.html','utf8'); const a=html.indexOf('<script>')+8,b=html.indexOf('</script>'); new Function(html.slice(a,b)); console.log('Exercise 6 JavaScript syntax OK')"
python -m pytest P2/tests/test_video_info.py P2/tests/test_video.py P2/tests/test_video_ladder.py -q
python -m pytest P2/tests -q
docker compose -f P2/docker-compose.yml up --build -d --wait
curl.exe --fail -sS -F "file=@P2/video/BigBuckBunny.mp4" http://127.0.0.1:8002/video/info
curl.exe --fail -sS -F "file=@P2/video/BigBuckBunny.mp4" -F "width=640" -F "height=360" http://127.0.0.1:8002/video/resize -o P2/ex6/resize-result.mp4
curl.exe --fail -sS -F "file=@P2/video/BigBuckBunny.mp4" http://127.0.0.1:8002/video/ladder -o P2/ex6/ladder-result.zip
```

Observed: JavaScript syntax passed; the focused suite passed **16 tests** and
the full host suite passed **84 tests**. The live `/video/info` response for
the supplied 1280x720 BBB reported H.264 High level 31, yuv420p, 24 fps, AAC
stereo audio at 44.1 kHz, and available profiles 720p/480p/360p. The live
resize endpoint returned a 413,555-byte 640x360 MP4. The live ladder endpoint
returned a ZIP containing `bbb_720p.mp4`, `bbb_480p.mp4`, `bbb_360p.mp4` and
`ladder.json`. The frontend JavaScript was not browser-automated in this
environment; the documented HTTP/API checks and syntax validation are the
available proof.

## Browser tab icon

The supplied `P2/app/play-icon.png` was copied beside both browser pages as
`P2/ex6/play-icon.png` and `P2/ex5-stream/play-icon.png`. Each page references
its local copy, so it works even when the exercise folder is served directly:

```powershell
python -m http.server 8003 --directory P2/ex6
```

Use `http://127.0.0.1:8003/` for the GUI. For the HLS player, run
`python -m http.server 8000 --directory P2/ex5-stream` and open
`http://127.0.0.1:8000/player.html`.

## P2 Exercise 7 - AI pipeline

### Issue and implementation prompt

GitHub issue: <https://github.com/adriana5504/SCAV-video-labs/issues/3>

Branch: `feature/3-dark-light-theme`

```text
Implement GitHub issue #3 on the feature/3-dark-light-theme branch (do it inside P2/ex7-ai-pipeline).
```

### Agent actions

The implementation was placed in `P2/ex7-ai-pipeline/index.html` as a
standalone copy of the Exercise 6 client, with `play-icon.png` copied beside
it. The existing Exercise 6 page and API routes were not changed. The new
client adds a theme button, system preference detection, dark-mode fallback,
`localStorage` persistence under `monster-api-theme`, a no-flash head script,
and light-theme variables for panels, controls, errors and result output.

The first implementation was manually reviewed for contrast and responsive
layout. Error and notice colours were also converted to theme variables so
they remain readable in light mode. You must still push this branch, open the
Pull Request, request Copilot's review, read its comments, and record the
human merge/reject decision here before the exercise is complete.

### Verification

```powershell
node -e "const fs=require('fs'); const html=fs.readFileSync('P2/ex7-ai-pipeline/index.html','utf8'); const a=html.indexOf('<script>')+8,b=html.indexOf('</script>'); if(a<8||b<0) throw Error('script missing'); new Function(html.slice(a,b)); if(!html.includes('localStorage')||!html.includes('themeToggle')) throw Error('theme feature incomplete'); console.log('Exercise 7 JavaScript and theme checks OK')"
python -m http.server 8003 --directory P2/ex7-ai-pipeline
```

The JavaScript/theme check passed. A browser interaction check should confirm
that the toggle changes themes without reload and that a reload restores the
saved choice. The Copilot review and final human decision are pending the PR.

### Codex Pull Request review

Review prompt used:

```text
@codex review this pull request (https://github.com/adriana5504/SCAV-video-labs/pull/4#issue-7194991236) against issue #3 (https://github.com/adriana5504/SCAV-video-labs/issues/3#issue-7194611431) and AGENTS.md.
Focus on theme persistence, accessibility, responsive layout, regressions,
and test coverage. Do not modify the code. Please generate in ex7-ai-pipeline a review file documenting all of this.
```

The resulting review is in
[`P2/ex7-ai-pipeline/CODEX_REVIEW.md`](ex7-ai-pipeline/CODEX_REVIEW.md). It
found one important issue: the light-theme download link uses a pale
hard-coded colour instead of a theme variable. It also identified the absence
of an automated browser interaction test as a minor coverage gap. No
implementation code was modified during the review. The human merge decision
remains pending.

A later host rerun of `python -m pytest P2/tests -q` was blocked by Windows
`PermissionError` failures while pytest created and cleaned temporary
directories. The failures happened during local test setup/cleanup rather than
as assertions against the reviewed theme code; the earlier recorded review run
completed with 84 passing tests.

### Human review and manual correction

I accepted the contrast finding and manually changed the download-link colour
from `#b7ffcf` to `#1a522c`. I also rejected the original pill-shaped theme
button in favor of a compact rectangular two-choice control: ASCII `*` for the
light/sun option and ASCII `)` for the dark/moon option, separated by a vertical
line. Both choices are accessible buttons with `aria-pressed`, and the active
choice uses the same `var(--accent)` and `var(--accent-soft)` colors as the
other selected controls.

The detailed reasoning is in
[`P2/ex7-ai-pipeline/HUMAN_REVIEW.md`](ex7-ai-pipeline/HUMAN_REVIEW.md). The
implementation changes are in
[`P2/ex7-ai-pipeline/index.html`](ex7-ai-pipeline/index.html). Browser
interaction automation remains a documented future improvement; the available
syntax and API verification do not simulate clicks and reloads.

### Follow-up icon refinement

The student supplied `sun-icon.png` and `moon-icon.png` in
`P2/ex7-ai-pipeline`. I replaced the temporary ASCII symbols in the theme
control with these local assets. CSS masking applies the current theme accent
to the icons, and the buttons retain accessible labels, titles, and
`aria-pressed` states. The README and `HUMAN_REVIEW.md` document this manual
refinement; no external icon library was added.

## P2 Exercise 8 - Refactor with AI

### Prompt used

```text
Read /AGENTS.md and P2/AGENTS.md, P2/README.md and P2/PROMPTS.md. Implement exercise 8 under P2.

Exercise instruction:
Use AI to reduce and improve the code. Measure before and after: lines of code (cloc), test coverage, and complexity (radon).
Deliver: git diff --stat plus a metrics table.
Professor note: fewer lines is not always better; check that coverage did not drop.

Keep the existing API behavior and public method names unchanged. Do not overcomplicate a working project. Choose a small, low-risk refactor, review the diff, run focused tests and the full Docker test suite, and save the diff-stat and metrics evidence in P2/ex8-ai-refactor. Report the exact commands, observed results, caveats, and changed files.
```

### Agent analysis and change

The agent inspected the duplicated worker calls in
`P2/services/ffmpeg_utils.py` and chose a focused service-only refactor. The
same `httpx.post` setup was repeated in the worker branches of resize, chroma,
metadata, packaging, tracks, macroblocks, conversion, thumbnail and histogram
methods. The refactor added `_worker_post`, `_post_worker`, `_post_input` and
`_post_output` helpers and routed those existing branches through them. Public
method names, URLs, payload keys, timeouts, local FFmpeg fallbacks and return
values were preserved.

I rejected a broader rewrite of `app/main.py` because the API was already
working and a larger endpoint change would make the exercise harder to verify.

### Failed attempts and manual corrections

- The first helper extraction reduced repeated request blocks but produced a
  working-tree diff of 61 insertions and 56 deletions, so it increased the
  implementation by five lines and did not satisfy the exercise's reduction
  goal. I did not keep that intermediate version; I added the payload helpers
  and reran the metrics before recording the final diff.
- `npx cloc` initially failed because the Windows environment had no Perl
  executable. I used the `aldanial/cloc:latest` container with the repository
  mounted read-only instead.
- The first host `pip install radon` attempt could not access the package
  index. After permission was granted, Radon 6.0.1 was installed for the
  measurement only; it was not added to P2 runtime requirements.
- Host pytest was blocked by Windows `PermissionError` failures while pytest
  created and removed temporary directories. The reproducible measurements
  therefore use the Docker Compose test command.

### Verification

Focused verification:

```powershell
python -m py_compile P2/services/ffmpeg_utils.py
python -m pytest P2/tests/test_ffmpeg_utils.py P2/tests/test_video.py::test_resize_video_backend_builds_safe_ffmpeg_command P2/tests/test_video_chroma.py::test_video_chroma_backend_uses_requested_pixel_format P2/tests/test_video_ladder.py::test_resize_video_backend_applies_optional_bitrate P2/tests/test_video_info.py::test_probe_video_info_builds_ffprobe_json_command -q
```

Result: **5 passed**.

Full verification:

```powershell
docker compose -f P2/docker-compose.yml up --build -d --wait
docker compose -f P2/docker-compose.yml run --rm --no-deps api pytest P2/tests -q --cov=P2/app --cov=P2/services --cov-report=term-missing
```

Result: **84 passed**, **81%** total coverage. The baseline run before the
change was **84 passed** and **80%** coverage.

The metrics table and raw command summaries are in
[`P2/ex8-ai-refactor/README.md`](ex8-ai-refactor/README.md), with the cloc and
Radon records in `metrics-before.txt` and `metrics-after.txt`. The
implementation-only diff statistic is in `git-diff-stat.txt`.

## P2 Exercise 9 - Evaluate your agent

### Prompt used

```text
Read /AGENTS.md and P2/PROMPTS.md. Create P2/ex9-agent-evaluation/AI_EVALUATION.md for Exercise 9.

Exercise instruction:
Evaluate your agent. How many iterations did it need? Which bugs did it introduce? When did it lie or get lost? Give concrete examples with commits or screenshots: where it shined and where it failed.

Deliver AI_EVALUATION.md with real cases. Do not write generic praise or complaints. Review the existing P2 prompt log, commits, test results and exercise evidence before writing it.
```

### Review performed

I reviewed the complete P2 prompt log, the exercise evidence folders and the
Git history. The evaluation counts **18 documented implementation or
verification cycles** across Exercises 1–8. It does not count every chat
message. The cases include the 720p-upscale ladder, the stale 1080p HLS output,
the thumbnail test importing a package absent from the API image, the VMAF
frame-count mismatch, the Exercise 7 contrast defect, and the first Exercise 8
refactor that increased rather than reduced the line count.

The final evaluation is in
[`P2/ex9-agent-evaluation/AI_EVALUATION.md`](ex9-agent-evaluation/AI_EVALUATION.md).
It distinguishes agent mistakes from environment failures, links each case to
commits or recorded command output, and records the human verification rules
used for the next exercises. No implementation code was changed for Exercise 9.
