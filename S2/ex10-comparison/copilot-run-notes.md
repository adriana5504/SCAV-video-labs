# Original Copilot run notes and prompts

The original Copilot draft is preserved below as a run record. See
[the reviewed comparison](comparison.md) for the conclusions supported by
the repository and artifacts.

## Copilot without context or AGENTS.md (the other chat)

Prompt:
Implement S2 Exercise 7, “Macroblocks & motion vectors,” in this repository.

Create an endpoint that accepts a video upload and returns an MP4 showing both the macroblock boundaries and the motion vectors. Use the existing S2 FastAPI and FFmpeg architecture. Make changes only under S2.

Use S2/video/BigBuckBunny.mp4 to verify the result.
Output the result in S2/ex7-copilot

Professor’s note:
The recommended starting point for motion vectors is:
ffmpeg -flags2 +export_mvs -i in.mp4 -vf codecview=mv=pf+bf+bb out.mp4
AIs often forget export_mvs or mix up the options. Macroblock visualisation is harder. The professor accepts codecview with an explanation.

You do not have access to AGENTS.md, and the folder /ex7-macroblocks-motion

Before testing or revising your approach, show me your first proposed FFmpeg command so I can record it. If you change it after testing, record exactly what changed and why.

Run the endpoint using Docker Compose and inspect a frame from the returned MP4. Check separately whether the motion-vector arrows and the macroblock boundaries are visible. A successful response or playable MP4 alone is insufficient. Report what you actually observe.

Deliver the endpoint, the generated MP4, a proof frame (frame frame index 30 using FFmpeg’s select=eq(n,30). FFmpeg counts from zero, so that’s the 31st frame, at 1.25 seconds in the 24 fps BBB clip), and the first command with any corrections. Update S2/README.md and S2/PROMPTS.md with usage and verification.

In your final response, list the changed files, the commands you ran, the test results, and any remaining limitations. Report any failed attempts as well.
--

The existing `S2/ex7-copilot/` evidence is from the prior context-free chat.
That chat had separate result files and did implement and verify Exercise 7, but
it did not have this chat's repository workflow or `AGENTS.md` before its work.
The available evidence shows a different first command:

```powershell
ffmpeg -y -flags2 +export_mvs -i S2/video/BigBuckBunny.mp4 -vf "codecview=mv=pf+bf+bb" -c:v libx264 -pix_fmt yuv420p S2/ex7-copilot/first-proposed.mp4
```

It then corrected the command with `-export_side_data +venc_params` and
`codecview=mv=pf+bf+bb:block=1`, returned HTTP 200, and extracted frame 30.
This prior folder is useful proof, but the context-free chat did not have the
repository instructions available as a single explicit source and may not have
preserved the same correction workflow, exact prompt, or isolated visual checks.

Results
Docker Compose started successfully.
Focused Exercise 7 tests: 3 passed.
Complete S2 Docker suite: 59 passed, coverage 79.85%.
Endpoint: HTTP 200, 2,088,313 bytes.
FFprobe: H.264 1280×720 yuv420p at 24 fps with AAC audio.

2m 12s
Model: mai-code-2-flash
Input tokens: 518K
Cached input tokens: 343K
Output tokens: 6K


## Copilot with repository context (this chat)

Prompt:
“Macroblocks & motion vectors,” in this repository.

Create an endpoint that accepts a video upload and returns an MP4 showing both the macroblock boundaries and the motion vectors. Use the existing S2 FastAPI and FFmpeg architecture. Make changes only under S2.

Use S2/video/BigBuckBunny.mp4 to verify the result.
Output the result in S2/ex7-copilot-context

Professor’s note:
The recommended starting point for motion vectors is:
ffmpeg -flags2 +export_mvs -i in.mp4 -vf codecview=mv=pf+bf+bb out.mp4
AIs often forget export_mvs or mix up the options. Macroblock visualisation is harder. The professor accepts codecview with an explanation.

You do have access to AGENTS.md, and all folders. Review the Context of the exercise.

Before testing or revising your approach, show me your first proposed FFmpeg command so I can record it. If you change it after testing, record exactly what changed and why.

Run the endpoint using Docker Compose and inspect a frame from the returned MP4. Check separately whether the motion-vector arrows and the macroblock boundaries are visible. A successful response or playable MP4 alone is insufficient. Report what you actually observe.

Deliver the endpoint, the generated MP4, a proof frame (frame frame index 30 using FFmpeg’s select=eq(n,30). FFmpeg counts from zero, so that’s the 31st frame, at 1.25 seconds in the 24 fps BBB clip), and the first command with any corrections. Update S2/README.md and S2/PROMPTS.md with usage and verification.

In your final response, list the changed files, the commands you ran, the test results, and any remaining limitations. Report any failed attempts as well.

You form part of an comparison exercise 10. You are compared wit Codex (with context), Copilot (without context) and you now (Copilot with context).

Finally, also create a S2/ex10-comparison folder with an explanation on what you do now (Copilot with context) and what you have done in another chat (copilot with no context or AGENTS.md).
--


This chat used the repository-level `AGENTS.md`, inspected the existing S2
FastAPI and FFmpeg architecture, and preserved P1. It also read the existing
Exercise 7 route, worker method, tests, and verification folders before making
changes.

The first proposed command was shown before testing and was preserved exactly:

```powershell
ffmpeg -y -flags2 +export_mvs -i S2/video/BigBuckBunny.mp4 -vf "codecview=mv=pf+bf+bb:mb_type=1" -c:v libx264 -pix_fmt yuv420p S2/ex7-copilot-context/first-proposed.mp4
```

Because the context grounded the work, the agent corrected it using checked
FFmpeg filter options:

```powershell
ffmpeg -y -flags2 +export_mvs -export_side_data +venc_params -i S2/video/BigBuckBunny.mp4 -map 0:v:0 -map 0:a? -vf "codecview=mv=pf+bf+bb:block=1" -c:v libx264 -preset fast -crf 23 -pix_fmt yuv420p -c:a copy -movflags +faststart output.mp4
```

It ran the Docker endpoint, extracted zero-based frame 30, inspected the endpoint
frame, and rendered separate motion-only and block-only frames. It therefore
could state separately that the arrows are visible and that the block grid is
visible. It recorded the failed attempt and exact correction.

Docker endpoint result:

HTTP 200
2,088,313 bytes
H.264, 1280×720, yuv420p, 24 fps
AAC stereo audio
Tests:

Focused tests: 3 passed
Complete Docker S2 suite: 59 passed
Coverage: 79.85%
Existing Starlette/httpx deprecation warning remains.


Copilot Fusion (mai-code-2-flash) • 1.9 credits • 2m 26s

Input tokens: 662K
Cached input tokens: 580K
Output tokens: 9K


## Comparison summary

- With context: read repository conventions, proposed a command first, then
  checked FFmpeg help, recorded a real invalid-option failure, and produced
  isolated motion-only and block-only proof frames.
- Without context: based on the available evidence, also reached the correct
  endpoint result, but used a simpler first command and had to discover the
  missing block export through later verification.
- The strongest result is not merely a playable MP4. Both approaches need an
  inspected frame and separate checks for arrows and boundaries.
