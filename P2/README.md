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
