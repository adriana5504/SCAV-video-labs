# P2 — AI pipelines and agents

P2 starts from the S2 FastAPI service, FFmpeg worker, and test suite. The API
and worker run in separate containers and exchange request files through
`/data`. P2 has its own Python package and Compose project. The host API
uses port **8002** by default so it can run alongside S2.

## Run and verify

From the repository root, with Docker running:

```powershell
docker compose -f P2/docker-compose.yml up --build -d --wait
docker compose -f P2/docker-compose.yml run --rm --no-deps api pytest P2/tests -q --cov=P2/app --cov=P2/services --cov-report=term --cov-fail-under=70
```

Open [Swagger UI](http://127.0.0.1:8002/docs) to see the inherited routes.
If you change `P2_API_PORT`, use the new port in the URL and smoke check.
The [S2 route examples](../S2/README.md#api-endpoints--curl-examples) also
work with P2's port.

For the live smoke check, install `httpx` in your host Python environment if
needed (`python -m pip install httpx`). Place the supplied BBB fixture at
`P2/video/BigBuckBunny.mp4`, or pass another path to that fixture with
`--input`. Git ignores MP4 files, so provide the fixture locally on a fresh
clone.

```powershell
python -m P2.smoke_check --input P2/video/BigBuckBunny.mp4
```

The check calls `/health`, posts the clip to `/video/package`, and uploads
the returned MP4 to `/video/tracks`. It exits nonzero if the requests or
track checks fail. On success it prints the file size and the verified H.264,
AAC, MP3, and AC3 tracks as JSON. It closes the temporary MP4 when finished.

## Exercise 1 — Level up your agent

The [P2 agent context](AGENTS.md) gives Codex the package boundaries, media
rules, a reusable task prompt, and the commands for tests and live endpoint
checks. S2 already recorded proof frame by frame. P2 adds a repeatable script
so the agent or student can run the same acceptance check after future
changes. The [first task log](PROMPTS.md) records the prompt, implementation,
and results.

Exercises 3 and 10 reserve the codec trade-off analysis and final reflection
for the student.

### Reusable task prompt

This is the template from [P2/AGENTS.md](AGENTS.md#reusable-task-prompt).

```text
Read /AGENTS.md and P2/AGENTS.md, P2/README.md and P2/PROMTPS.md. Implement exercise [...] under P2.
[Exercise instruction from slides]
Professor note: [...]
Success means: [...].
Save results in a exercise+number folder (for example, ex2-codec-converter).
Report the exact commands, observed results, caveats, and changed files. Add the prompt and verification to P2/PROMPTS.md.
```

The actual log filename is [PROMPTS.md](PROMPTS.md). The first line above
preserves the spelling in the original template.

## Exercise 2 — Codec converter

`POST /video/convert` takes multipart fields `file` (an uploaded video)
and `codec` (one of `vp8`, `vp9`, `h265`, or `av1`). It returns a
downloadable video. Repeat the request with a different value to get a
different encoding.

| Target | FFmpeg encoder | Container | Audio if present |
|---|---|---|---|
| `vp8` | `libvpx` | WebM | Opus |
| `vp9` | `libvpx-vp9` | WebM | Opus |
| `h265` | `libx265` | MP4 (`hvc1`) | AAC |
| `av1` | `libaom-av1` | MP4 | AAC |

From the repository root with the P2 stack running:

```powershell
curl.exe --fail -F "file=@P2/video/BigBuckBunny.mp4" -F "codec=vp9" http://127.0.0.1:8002/video/convert -o bbb-vp9.webm
ffprobe -v error -show_entries stream=codec_type,codec_name:format=format_name -of json bbb-vp9.webm
```

The worker reads any local upload its FFmpeg build can decode. It converts
the first video stream and, when present, the first audio stream to stereo.
Additional tracks and subtitles are omitted. The video uses 8-bit
`yuv420p`, with one pixel of padding on an odd dimension when needed.
The existing service limits apply (100 MiB upload, 200 MiB result, and a
300-second FFmpeg encode timeout). The endpoint presets are for demonstrating
conversion. The codec trade-off experiment has its own controlled settings.

The [verification record](PROMPTS.md#p2-exercise-2---codec-converter) includes
the commands and results. The [FFprobe evidence](ex2-codec-converter/) is
small enough to commit. Git ignores the generated MP4 and WebM files.

## Exercise 3 — Codec Wars

The benchmark runs on the host. It requires Python with Matplotlib and an
FFmpeg build with the `libvmaf` filter plus the four software encoders.

```powershell
ffmpeg -hide_banner -h filter=libvmaf
python P2/ex3-codec-wars/codec_wars.py P2/video/BigBuckBunny.mp4 --duration 7 --bitrate 1000k --out-dir P2/ex3-codec-wars/common-setting
python P2/ex3-codec-wars/codec_wars.py P2/video/BigBuckBunny.mp4 --duration 7 --bitrate 1000k --match-rate --out-dir P2/ex3-codec-wars/matched-rate
```

For the submitted comparison, use the **matched-rate run** (the second
command). It calibrates each encoder until its measured video packet rate is
within 3% of 1,000 kb/s, so file size and VMAF are compared at approximately
the same delivered bitrate. The reported encode time is for the accepted
encode; the manifest records every calibration attempt and its time.

The first command is retained as a secondary diagnostic: it passes the same
`-b:v 1000k` setting to every encoder, but FFmpeg's rate control produces
different measured rates on this short clip. It therefore is not the fair
same-delivered-bitrate comparison. Both protocols report file sizes in MiB
and check that every VMAF measurement covers the same 168 decoded frames.
Frame alignment uses frame index on the constant-frame-rate BBB clip.

- [Codec Wars comparison report](ex3-codec-wars/comparison.md).
- **Primary 7-second matched-rate table**
  ([results](ex3-codec-wars/matched-rate/results.md),
  [chart](ex3-codec-wars/matched-rate/codec_wars_chart.png)).
- Secondary 7-second common-setting table
  ([results](ex3-codec-wars/common-setting/results.md),
  [chart](ex3-codec-wars/common-setting/codec_wars_chart.png)).

The [student's justification](ex3-codec-wars/justification.txt) is stored
separately. The [benchmark log](PROMPTS.md#p2-exercise-3---7-second-codec-wars-rerun)
explains how the new evidence was collected.

## Exercise 4 — Encoding ladder

`POST /video/ladder` accepts a video upload and returns
`encoding_ladder.zip`. The endpoint creates source-aware H.264 MP4 renditions
by composing the existing `FFmpegUtils.resize_video` operation. It never
upscales: for the supplied BBB input, its AAC audio is copied into the 720p,
480p and 360p MP4s. The ZIP also contains `ladder.json` describing the exact
renditions and target bitrates.

| Rendition | Resolution | Target video bitrate |
|---|---:|---:|
| `bbb_720p.mp4` | 1280×720 | 2500 kb/s |
| `bbb_480p.mp4` | 854×480 | 1000 kb/s |
| `bbb_360p.mp4` | 640×360 | 600 kb/s |

```powershell
curl.exe --fail --max-time 600 `
  -F "file=@P2/video/BigBuckBunny.mp4" `
  -o P2/ex4/encoding_ladder.zip `
  http://127.0.0.1:8002/video/ladder
```

The supplied BBB video is 1280×720, so the ladder skips the conventional
1080p rung rather than upscaling the source. The complete request, FFprobe
measurements and test results are in
[the Exercise 4 evidence](ex4/evidence/ladder_results.md).

For other source resolutions, the same endpoint derives profiles from the
source's shorter dimension. It can expose 2160p, 1440p, 1080p, 720p, 480p and
360p where those profiles fit without upscaling, while preserving the source
aspect ratio.

BBB is an animated cartoon with broad, relatively uniform regions and less
fine texture than a football match, so it can normally use lower bitrates at
the same resolution. Football needs more bitrate because grass texture,
crowd detail, rapid motion and camera pans change many pixels between frames;
its ladder would usually keep higher bitrates and may include a useful 1080p
or 4K top rung.

## Exercise 5 — HLS adaptive stream

`P2/ex5-stream/package_hls.py` packages the three-rung Exercise 4 ladder as a VOD HLS
presentation. It writes one master playlist and one media playlist per
source-native rendition:

```powershell
Expand-Archive -LiteralPath P2/ex4/encoding_ladder.zip -DestinationPath P2/ex5-stream/_ladder-input -Force
python P2/ex5-stream/package_hls.py P2/ex5-stream/_ladder-input --out-dir P2/ex5-stream/hls --segment-time 4
Remove-Item -LiteralPath P2/ex5-stream/_ladder-input -Recurse -Force
```

The resulting `P2/ex5-stream/hls/master.m3u8` contains 720p, 480p and 360p only.
The player is `P2/ex5-stream/player.html`. Serve it over HTTP and open it in a
browser:

```powershell
python -m http.server 8000 --directory P2/ex5-stream
```

Then visit `http://127.0.0.1:8000/player.html`. The player starts at 720p and
provides a manual selector for 720p, 480p and 360p. Use browser DevTools
network throttling while selecting the renditions to demonstrate the different
stream qualities. The playlist and segment verification is documented in
[the Exercise 5 evidence](ex5-stream/evidence/hls_verification.md).

The current player uses a full-black AMOLED background, a responsive layout,
a native video control bar, a manual 720p/480p/360p quality selector, a status
badge, and a telemetry panel beside the video showing active resolution,
advertised bitrate, estimated bandwidth, buffer length, dropped frames and
playback time. The video itself has square corners. It also reports fatal HLS
errors and buffering state. A switch-history log is intentionally not included
in this version.

## Exercise 6 — Monster API Studio GUI

The Exercise 6 frontend is a separate metadata-first interface at
`P2/ex6/index.html`. It is styled like the Exercise 5 player, with an AMOLED
black background, responsive panels, square video output, progress feedback and
an API status badge. It calls the P2 API directly; it is not a mock interface.

Start the API and serve the frontend from the repository root:

```powershell
docker compose -f P2/docker-compose.yml up --build -d --wait
python -m http.server 8003 --directory P2/ex6
```

Open <http://127.0.0.1:8003/>. The default API URL is
`http://127.0.0.1:8002`, and can be changed in the interface.

When a video is selected, the GUI immediately calls `POST /video/info` and
shows container, video, audio, track and frame-type information. The API now
also returns `available_resolutions`, calculated from the source dimensions.
Resize choices are therefore predefined, even, aspect-preserving and never
larger than the source. The ladder preview lists every rendition that will be
generated before the job starts; the resulting ZIP includes `ladder.json`.
Metadata inspection is automatic rather than a separate operation. The
available operations are codec conversion, source-aware ladder generation,
profile-based resize and chroma subsampling.

The backend rejects odd dimensions, oversized requests and upscaling even if a
client bypasses the GUI. The existing upload limit is 100 MiB and FFmpeg jobs
retain their explicit timeouts. YouTube URL ingestion was deliberately left
out of this implementation and can be considered as a future, separately
validated feature.

The focused and complete host test suite passed 16 and 84 tests respectively;
the Compose verification command is:

```powershell
docker compose -f P2/docker-compose.yml run --rm --no-deps api pytest P2/tests -q --cov=P2/app --cov=P2/services --cov-report=term --cov-fail-under=70
```

## Exercise 7 — AI pipeline

Issue #3 adds a persistent dark/light theme to the Monster API Studio browser
client. The implementation is isolated in `P2/ex7-ai-pipeline/index.html` so
the completed Exercise 6 client remains unchanged. It follows the system
colour preference on first visit, falls back to dark mode, stores the choice in
`localStorage`, and preserves keyboard focus and readable contrast.

Run the API and this Exercise 7 client with:

```powershell
docker compose -f P2/docker-compose.yml up --build -d --wait
python -m http.server 8003 --directory P2/ex7-ai-pipeline
```

Open <http://127.0.0.1:8003/>. The implementation and verification log are in
[the Exercise 7 folder](ex7-ai-pipeline/README.md) and
[PROMPTS.md](PROMPTS.md#p2-exercise-7---ai-pipeline).
The AI review is recorded in
[ex7-ai-pipeline/CODEX_REVIEW.md](ex7-ai-pipeline/CODEX_REVIEW.md).
The human decisions and manual corrections are recorded in
[ex7-ai-pipeline/HUMAN_REVIEW.md](ex7-ai-pipeline/HUMAN_REVIEW.md).

## Exercise 8 — AI refactor

The Exercise 8 refactor is intentionally small and targets
`services/ffmpeg_utils.py`. Repeated worker HTTP request setup was centralized
in private helpers while all public service methods, payloads, timeouts and
local FFmpeg fallbacks stayed unchanged. The before/after metrics and diff
evidence are in [ex8-ai-refactor](ex8-ai-refactor/README.md), and the exact AI
prompt and verification log are in
[PROMPTS.md](PROMPTS.md#p2-exercise-8---refactor-with-ai).

| Metric | Before | After |
|---|---:|---:|
| cloc Python code lines | 3,124 | 3,066 |
| Radon average complexity | 4.41 | 4.27 |
| Docker test coverage | 80% | 81% |
| Tests | 84 passed | 84 passed |

## Exercise 9 — Evaluate your agent

[`ex9-agent-evaluation/AI_EVALUATION.md`](ex9-agent-evaluation/AI_EVALUATION.md)
evaluates the documented agent work from Exercises 1–8. It counts the
meaningful implementation/verification cycles and uses concrete evidence from
commits, failed commands, test output, FFprobe/HLS checks and the Exercise 7
review. It records both successful decisions and mistakes that required human
correction.

## Video thumbnails

`POST /video/thumbnail` accepts a multipart video `file`, a non-negative
`timestamp` in seconds (default `1.0`), and `format` (`jpg` or `png`, default
`jpg`). It returns one frame as a downloadable `image/jpeg` or `image/png`.
Uploads use the existing 100 MiB video size limit and filename validation.
The API delegates extraction to the FFmpeg worker; worker paths are restricted
to `/data`, and probing/extraction each have a 60-second timeout.

With the P2 stack running, request a PNG thumbnail at 2.5 seconds:

```powershell
curl.exe --fail -F "file=@P2/video/BigBuckBunny.mp4" -F "timestamp=2.5" -F "format=png" http://127.0.0.1:8002/video/thumbnail -o thumbnail.png
```

Invalid timestamps and uploads without a video stream return HTTP 422. Invalid
upload filenames return 400, and timeouts return 504. FFmpeg failures return
502. The verification log records the JPEG and PNG response headers, file
signatures, error responses, and full test result.
