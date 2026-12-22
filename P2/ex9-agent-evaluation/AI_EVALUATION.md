# Exercise 9 — Evaluation of the coding agent

## How I counted iterations

I counted a meaningful implementation or verification cycle, not every chat
message. A cycle ends when the agent either produces a verified result or must
change its approach because a command, test, requirement or review exposed a
problem. The P2 prompt log is the primary record; commit IDs and generated
evidence are cross-checks.

The project required **18 documented cycles** across Exercises 1–8:

| Work | Cycles | What counted as a new cycle |
|---|---:|---|
| Ex1 setup/smoke check | 1 | Initial implementation and Compose/live verification |
| Ex2 codec converter | 2 | Failed combined Docker probe, then standalone retry |
| Thumbnail issue | 3 | Host collection failure, API-image collection failure, corrected test run |
| Ex3 Codec Wars | 2 | Common-setting measurement, then frame-aligned/matched-rate measurement |
| Ex4 encoding ladder | 2 | Initial ladder, then removal of the invalid 1080p upscale |
| Ex5 HLS/player | 3 | Initial 1080p package, three-rung repackaging, player refinements |
| Ex6 GUI | 2 | Initial GUI review, then metadata-first/source-aware redesign |
| Ex7 theme PR | 3 | Initial theme, Codex review, human contrast/icon correction |
| Ex8 refactor | 2 | First helper extraction, then smaller second pass that actually reduced code |

This is a minimum count: it excludes routine successful commands that did not
change the implementation.

## Where the agent shined

### 1. It preserved the architecture while adding the codec converter

For Exercise 2, the agent used the existing API → `FFmpegUtils` → FFmpeg-worker
path instead of putting subprocess logic in the route. It selected WebM for
VP8/VP9 and MP4 for H.265/AV1, and chose compatible audio codecs. Real FFprobe
checks reported all four expected video codecs and **64 passing Docker tests**.

Evidence: [commit `d067a83`](https://github.com/adriana5504/SCAV-video-labs/commit/d067a83)
and the Exercise 2 record in [`P2/PROMPTS.md`](../PROMPTS.md).

### 2. It caught a real measurement problem in Codec Wars

The first VMAF run exposed a frame-count mismatch: the reference had 168 frames,
while two WebM JSON logs scored 169 frames because of timestamp handling. The
agent did not silently keep the attractive numbers. It aligned frames by index,
checked decoded/scored counts, and added a matched-rate run because a seven-
second `-b:v 1000k` command did not produce equal measured video rates.

Evidence: the Exercise 3 measurement and comparison files under
[`P2/ex3-codec-wars`](../ex3-codec-wars/) and the Exercise 3 section in
[`P2/PROMPTS.md`](../PROMPTS.md).

### 3. It integrated the GUI with the real API

Exercise 6 was more than a static mock: the page inspected metadata on upload,
derived valid downscale profiles, previewed the source-aware ladder, showed
track details, and called the existing endpoints. The focused tests passed 16
tests and the recorded full suite passed 84 tests. The agent also explicitly
left YouTube ingestion out rather than pretending it had implemented it.

Evidence: [commit `50d85db`](https://github.com/adriana5504/SCAV-video-labs/commit/50d85db),
[`P2/ex6/index.html`](../ex6/index.html), and the Exercise 6 log in
[`P2/PROMPTS.md`](../PROMPTS.md).

### 4. It made a small, measurable refactor in Exercise 8

The final refactor centralized repeated worker HTTP request construction in
private helpers and preserved the public service methods. Docker verification
still reported **84 passed**; coverage rose from **80% to 81%**, cloc code lines
fell from **3,124 to 3,066**, and Radon average complexity fell from **4.41 to
4.27**.

Evidence: [commit `ea10039`](https://github.com/adriana5504/SCAV-video-labs/commit/ea10039)
and the metric files in [`P2/ex8-ai-refactor`](../ex8-ai-refactor/).

## Where it failed or got lost

### 1. It initially proposed an invalid 1080p ladder

The supplied BBB source is 1280×720. The first Exercise 4 ladder still
contained a 1080p rung, which would upscale the source and contradict the
source-aware requirement. The agent had to inspect the actual source and remove
that rung, leaving 720p, 480p and 360p.

Evidence: teammate commit [`5695a2f`](https://github.com/adriana5504/SCAV-video-labs/commit/5695a2f)
and the correction in [`50d85db`](https://github.com/adriana5504/SCAV-video-labs/commit/50d85db).

### 2. It repeated the same mistake in the first HLS package

The first Exercise 5 output contained a `hls/1080p/` directory and a master
playlist entry even though 1080p had already been removed from the ladder. The
agent had to delete the old output, repackage HLS, and verify that the master
playlist contained exactly 720p, 480p and 360p.

Evidence: initial commit [`047af97`](https://github.com/adriana5504/SCAV-video-labs/commit/047af97)
and the corrected package documented in [`P2/PROMPTS.md`](../PROMPTS.md).

### 3. It generated a test that could not run in the API image

For the thumbnail issue, the first Docker test collection failed because the
test imported `P2.ffmpeg`, but the API Dockerfile intentionally did not copy
that worker package into the API image. The test was corrected to mock the
`FFmpegUtils` delegation boundary instead. A separate final-suite failure was
caused by starting the API test container without the worker; rerunning with a
healthy worker passed.

Evidence: [commit `f6387ab`](https://github.com/adriana5504/SCAV-video-labs/commit/f6387ab)
and the thumbnail failure/correction recorded in the Issue section of
[`P2/PROMPTS.md`](../PROMPTS.md), ending with **10 focused passes** and **76
full-suite passes**.

### 4. Its first theme review missed an accessibility defect

The initial Exercise 7 page stated that readable contrast was retained, but
the download link still used hard-coded `#b7ffcf`. Codex review identified that
this pale green was insufficient on the light background. The human then
changed it to `#1a522c`, redesigned the control, and added the supplied sun and
moon icons.

Evidence: initial theme commit [`95e0bbb`](https://github.com/adriana5504/SCAV-video-labs/commit/95e0bbb),
[`CODEX_REVIEW.md`](../ex7-ai-pipeline/CODEX_REVIEW.md), and the follow-up
branch commit [`3369d52`](https://github.com/adriana5504/SCAV-video-labs/commit/3369d52).
The follow-up icon commit is on the feature branch, not in the merged `main`
commit, so it must be handled as a separate follow-up PR if required.

### 5. Its first Exercise 8 refactor did not meet the stated goal

The first helper extraction changed the working tree by **61 insertions and
56 deletions**—a net increase of five lines. It was technically functional but
did not reduce the code as requested. The agent was redirected to factor the
payload construction as well; the second pass produced **39 insertions and 92
deletions**, a net reduction of 53 lines, with coverage increasing to 81%.

Evidence: the final diff record in
[`P2/ex8-ai-refactor/git-diff-stat.txt`](../ex8-ai-refactor/git-diff-stat.txt)
and the two-pass explanation in [`P2/PROMPTS.md`](../PROMPTS.md).

## When it was overconfident

I did not find evidence of intentional deception, but I found several cases
where an agent result needed independent verification before being trusted:

- The Exercise 7 page claimed readable contrast before the review found the
  pale download-link color.
- Host test results were not reproducible in the current Windows environment:
  pytest repeatedly failed with temporary-directory `PermissionError`s, while
  the Docker environment passed. The logs now distinguish host and Compose
  results instead of presenting them as interchangeable.
- The initial ladder and HLS outputs assumed the requested rung list rather
  than checking the actual 1280×720 source and generated playlist contents.

These are why I treated FFprobe output, Docker tests, playlist inspection and
manual UI review as acceptance evidence rather than accepting the agent's
summary alone.

## Verdict

The agent was strongest at implementing repetitive FFmpeg/API plumbing and at
iterating when concrete tests or media inspection exposed a problem. It was
weakest when a requirement depended on checking the supplied artifact (source
resolution, HLS contents, accessibility contrast) or when the environment was
different from the one in its first test claim. My rule for future work is:

1. give the agent the architecture and exact acceptance command;
2. require it to inspect real media outputs, not just return HTTP 200;
3. run tests in the same Docker environment used for delivery;
4. review the diff and the user-facing result manually; and
5. record failed attempts instead of replacing them with a success-only story.
