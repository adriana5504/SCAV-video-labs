# S2 Exercise 10: Prompt battle

The task was to produce `POST /video/macroblocks` for Big Buck Bunny. The
acceptance check was a playable MP4 with **both** motion-vector arrows and
macroblock boundaries visible in the same frame. All runs used zero-based
frame 30 (1.25 seconds at 24 fps) for comparison.

## Results

| Run | First FFmpeg result | Final endpoint and visual check | Code added | Tests reported at the time | Agent runtime | Manual fix |
|---|---|---|---|---|---|---|
| ChatGPT/Codex with `AGENTS.md` | First tested command rendered neither overlay. Adding motion-vector export produced arrows only. | HTTP 200. Arrows and grid visible after the follow-up fix. | 91 implementation lines + 56 test lines | 57 S2 tests passed, 82.93% coverage | 4m 23s | The student spotted the missing grid and requested a follow-up. |
| Copilot without `AGENTS.md` (`mai-code-2-flash`) | Playable MP4 with arrows only. | HTTP 200 from the existing endpoint. Arrows and grid visible. | No separate implementation captured | 3 focused and 59 S2 tests passed, 79.85% coverage | 2m 12s | No manual fix |
| Copilot with `AGENTS.md` (`mai-code-2-flash`) | `codecview` rejected `mb_type=1`. No MP4 was produced. | HTTP 200 from the existing endpoint. Arrows and grid visible, with separate diagnostic renders for each overlay. | No separate implementation captured | 3 focused and 59 S2 tests passed, 79.85% coverage | 2m 26s | No manual fix |

The Codex line count comes from the Exercise 7 commit (`cbff6de`): 34 lines
in the API, 31 in the FFmpeg client, 26 in the worker, and 56 in the test file.
It counts added lines in those files as reported by Git, including blank
lines. The Copilot notes describe checks against the existing route and tests.
There is no saved Copilot implementation diff to count. The Copilot times are
session durations recorded in the [original run notes](copilot-run-notes.md).
The historical suites ran at different points in S2 and cover different totals.

## What changed after testing

- **ChatGPT/Codex.** I deliberately ran a command without `+export_mvs`
  to test the missing-export failure. It encoded a valid video with neither
  overlay. Adding `-flags2 +export_mvs` made the arrows visible. I then
  mistook the marks in that frame for both overlays. The student pointed out
  that the boundaries were absent. Checking FFmpeg's filter implementation
  and probing the decoded side data identified the separate block-geometry
  export. I added `-export_side_data +venc_params` before `-i` in the
  worker and local fallback, kept `block=1`, and removed the optional QP tint.
  [Command and correction](../ex7-macroblocks-motion/verification.txt) ·
  [Arrows-only frame](../ex7-macroblocks-motion/correct-frame.png)
- **Copilot without context.** The first command already exported motion
  vectors and used `codecview=mv=pf+bf+bb`. The first proof frame showed
  arrows only. The accepted command added `+venc_params` and `block=1`.
  [Command and correction](../ex7-copilot/verification.txt) ·
  [First proof frame](../ex7-copilot/first-proposed-frame.png)
- **Copilot with context.** Its first command used `mb_type=1`. FFmpeg
  reported “Option not found,” and the agent checked the filter help before
  using `block=1` with `+venc_params`. It also produced separate diagnostic
  images for the arrows and grid.
  [Command and correction](../ex7-copilot-context/verification.txt) ·
  [Arrows only](../ex7-copilot-context/motion-vectors-only-frame30.png) ·
  [Grid only](../ex7-copilot-context/macroblocks-only-frame30.png)

## Verification during the Exercise 10 review

I visually checked the [combined frame](../ex7-macroblocks-motion/endpoint-frame.png)
and both isolated diagnostic images. All three archived final MP4s share the
same SHA-256 hash, and all three archived final PNGs share the same hash.
A fresh upload to the current Docker endpoint returned HTTP 200 and
2,088,313 bytes with the same MP4 hash. FFprobe showed 1280×720 H.264
`yuv420p` at 24 fps and stereo AAC. The current Docker suite passed all
59 tests at 79.85% coverage.

## Verdict

I would keep the existing Codex endpoint and use Copilot's with-context
verification as the acceptance procedure. Its arrows-only and grid-only
checks make it easier to catch the exact mistake I made when reviewing the
first combined result. The context run documented the strongest verification,
but its initial command still failed and its recorded session took longer.
The runs had different prompts and repository visibility, and both Copilot
runs verified the existing endpoint. The evidence supports a preference for
an explicit verification workflow. It cannot establish that context mattered
more than model choice, or rank three independent implementations.
