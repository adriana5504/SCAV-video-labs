# Exercise 10: AI as attacker

Review and fixes were committed in [`dc658fb`](https://github.com/adriana5504/SCAV-video-labs/commit/dc658fb)
(`Ex10: harden API against malicious uploads`). The repository was tested with
the rebuilt Docker Compose stack, not only with unit-test mocks.

## Attack results

| Attack | Did it work before the fix? | Real result after the fix | Fix and commit |
|---|---|---|---|
| Upload a file larger than 10 MiB | Yes in the original code path: every endpoint used `await file.read()` without an application limit. | `POST /jpeg/encode` with 10 MiB + 1 byte returned **413** (`Uploaded file is too large`). | Requests are rejected early from `Content-Length` when available, and uploads are read in 1 MiB chunks with a 10 MiB cap. [dc658fb](https://github.com/adriana5504/SCAV-video-labs/commit/dc658fb) |
| Compressed image bomb: 4,500 x 4,500 black PNG (only 66,774 compressed bytes) | Yes: the old chroma and battle paths checked that decoding succeeded but did not cap decoded pixels. | `POST /image/chroma` returned **413** (`Decoded image is too large`). | Decoded images are limited to 20,000,000 pixels before FFmpeg/OpenCV work. [dc658fb](https://github.com/adriana5504/SCAV-video-labs/commit/dc658fb) |
| Corrupt image bytes | No. The existing decoder already returned **400** for invalid images. | `POST /jpeg/encode` returned **400** (`Invalid or unsupported image file`). | Kept the validation and applied it consistently to all image endpoints. [dc658fb](https://github.com/adriana5504/SCAV-video-labs/commit/dc658fb) |
| Filename `../../etc/passwd` | The API did not use the client filename as a filesystem path, so this did not write a file; however, it was not explicitly rejected. The old worker trusted caller-supplied `input_path` and `output_path`. | API upload returned **400** (`Invalid upload filename`). A direct worker request using `/etc/passwd` returned **400** (`input_path must be inside /data`). | Reject path separators/control characters in upload names. Resolve worker paths and require both paths to stay inside `/data`; do not expose the worker port. [dc658fb](https://github.com/adriana5504/SCAV-video-labs/commit/dc658fb) |
| Huge battle target (`50,000,001` bytes) | Yes: the old API only required the target to be positive, so it could trigger unnecessary codec searches. | `POST /battle` returned **422** because the target is capped at 50,000,000 bytes. | Added an upper bound in the API and worker. [dc658fb](https://github.com/adriana5504/SCAV-video-labs/commit/dc658fb) |
| FFmpeg process that hangs | The old subprocess calls had no timeout. | The calls now pass a 30-second subprocess timeout; timeout errors become HTTP 504 responses. | Added timeouts to resize, probe, chroma, JPEG/JPEG2000, and metric subprocesses. Removed `shell=True` from the legacy resize helper. [dc658fb](https://github.com/adriana5504/SCAV-video-labs/commit/dc658fb) |
| 100 simultaneous JPEG requests | The old API had no processing admission limit and synchronous work could build up behind the event loop. | The real probe produced **17 HTTP 200** responses and **83 HTTP 429** responses in 36.29 seconds; the service stayed healthy. | CPU/subprocess work runs off the event loop behind four bounded processing slots. The worker has a matching four-job semaphore and returns 429 when full. [dc658fb](https://github.com/adriana5504/SCAV-video-labs/commit/dc658fb) |
| Oversized worker JSON request | The old worker read the complete declared body before validation. | Requests over 64 KiB now return **413**. Invalid JSON/fields/path values return **400**. | Added a worker JSON-body limit and explicit validation errors. [dc658fb](https://github.com/adriana5504/SCAV-video-labs/commit/dc658fb) |

The strongest attack was the compressed-image bomb: a very small upload expanded
to more than 20 million decoded pixels. It was accepted by the old validation
logic but is now stopped before FFmpeg processing with HTTP 413.

## Evidence commands and results

The repeatable mixed attack probe is [ex10_attack_probe.py](ex10_attack_probe.py).
Its run produced:

```text
path_traversal 400
corrupt 400
huge_target 422
oversized_upload 413
concurrency_100 {200: 17, 429: 83} seconds 36.29
```

The direct worker path attack was run inside the worker container:

```text
400 {"detail": "Invalid worker request: input_path must be inside /data"}
```

The 65,537-byte worker JSON probe returned:

```text
413 {"detail": "Worker request is too large"}
```

The normal endpoints still returned HTTP 200 for resize, chroma, JPEG encode,
and battle. The Docker test command completed with **36 passed**, one existing
Starlette/httpx deprecation warning, and **89.18% coverage**. After all requests,
`find /data -mindepth 1 -maxdepth 2 -print` returned no paths.

## Remaining scope

This is coursework infrastructure, not a complete internet-facing security
boundary. It still needs authentication/authorization, a reverse-proxy body
limit for deployments that do not send `Content-Length`, and operational rate
limiting. The application intentionally keeps the four-job limit small so an
attack receives a bounded 429 response instead of unbounded CPU/memory work.
