# Exercise 8 — AI refactor

## Scope

The refactor targets `P2/services/ffmpeg_utils.py`, which had the same worker
HTTP request setup repeated across many public service methods. I used one
private `_worker_post` function plus `_post_input` and `_post_output` helpers.
The public `FFmpegUtils` method names, routes, payload fields, timeouts, local
FFmpeg fallback, and return values remain unchanged.

This is intentionally a small refactor: it removes duplication without moving
the endpoint architecture or changing media-processing behavior.

## AI task and human review

The exact prompt and visible verification log are in the Exercise 8 section of
[`P2/PROMPTS.md`](../PROMPTS.md#p2-exercise-8---refactor-with-ai). I accepted the
helper extraction because it centralizes the repeated worker request and keeps
the existing tests' mocked `httpx.post` and `subprocess.run` seams intact. I
rejected broader endpoint rewrites because they would increase regression risk
for a working API.

## Metrics

| Metric | Before | After | Result |
|---|---:|---:|---|
| cloc Python code lines (P2) | 3,124 | 3,066 | 58 fewer |
| Radon analyzed blocks | 93 | 97 | 4 helper blocks added |
| Radon average complexity | 4.41 | 4.27 | lower average |
| Docker test coverage | 80% (868 statements) | 81% (866 statements) | improved |
| Tests | 84 passed | 84 passed | unchanged |

The block count rises because the shared helpers are now measured explicitly;
the average complexity falls and the endpoint behavior is unchanged. The full
command output is preserved in [`metrics-before.txt`](metrics-before.txt) and
[`metrics-after.txt`](metrics-after.txt).

## Diff evidence

The implementation-only diff statistic is saved in
[`git-diff-stat.txt`](git-diff-stat.txt). It records **39 insertions and 92
deletions** in `ffmpeg_utils.py` (net reduction: 53 source lines).

## Verification commands

```powershell
python -m py_compile P2/services/ffmpeg_utils.py
python -m pytest P2/tests/test_ffmpeg_utils.py P2/tests/test_video.py::test_resize_video_backend_builds_safe_ffmpeg_command P2/tests/test_video_chroma.py::test_video_chroma_backend_uses_requested_pixel_format P2/tests/test_video_ladder.py::test_resize_video_backend_applies_optional_bitrate P2/tests/test_video_info.py::test_probe_video_info_builds_ffprobe_json_command -q
docker compose -f P2/docker-compose.yml up --build -d --wait
docker compose -f P2/docker-compose.yml run --rm --no-deps api pytest P2/tests -q --cov=P2/app --cov=P2/services --cov-report=term-missing
```

Observed: the focused tests passed (**5 passed**) and the rebuilt Docker suite
passed (**84 passed**, **81%** coverage). Host pytest runs remain affected by
the previously documented Windows temporary-directory permission error, so the
Compose result is the reproducible coverage measurement.
