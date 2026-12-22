# Exercise 3 — Codec Wars comparison

## Benchmark definition

The source was `P2/video/BigBuckBunny.mp4`. Its video stream is 1280×720 at
24 fps, with 168 frames and a measured video duration of 7.000 seconds. The
benchmark used video-only outputs and FFmpeg `libvmaf`. All four VMAF runs in
the corrected benchmark scored the same 168 frames.

The historical values below are the results that were previously committed by
the teammate. The two new tables were produced from the 7-second source with
the revised script in this folder.

## Historical results versus the 7-second replay

| Codec | Historical time (s) | Replay with `-b:v 1000k` (s) | Historical size (MiB) | Replay size (MiB) | Historical VMAF | Aligned replay VMAF |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| VP8 | 1.07 | 1.50 | 0.993 | 0.993 | 90.33 | 91.87 |
| VP9 | 7.01 | 9.86 | 1.656 | 1.656 | 93.52 | 95.23 |
| H.265 | 2.92 | 3.65 | 0.748 | 0.748 | 93.73 | 93.73 |
| AV1 | 26.21 | 36.72 | 1.548 | 1.548 | 96.72 | 96.72 |

The replay reproduced the historical sizes and VMAF values at their recorded
precision. Its times are separate observations, not a proof that the original
machine or process was identical. The old run did not record its invocation or
source hash. The corrected replay aligns frames by ordinal and avoids the
extra WebM VMAF frame seen in the original method.

## Primary result: matched measured bitrate

This is the result to use in the written comparison. Each encoder was
calibrated until its measured video packet rate was within 3% of 1,000 kb/s.

| Codec | Encoder setting (kb/s) | Measured video (kb/s) | Encode time (s) | File size (MiB) | Mean VMAF |
| :--- | ---: | ---: | ---: | ---: | ---: |
| VP8 | 872 | 1,021.32 | 1.36 | 0.854 | 90.36 |
| VP9 | 349 | 1,009.30 | 10.36 | 0.844 | 90.27 |
| H.265 | 1,123 | 1,007.10 | 5.10 | 0.845 | 94.33 |
| AV1 | 503 | 1,010.25 | 28.66 | 0.844 | 95.39 |

## Secondary result: common encoder setting

This run passed `-b:v 1000k` to every encoder, but the measured rates were not
equal because the encoders' rate-control behavior differs on a seven-second
clip.

| Codec | Measured video (kb/s) | Encode time (s) | File size (MiB) | Mean VMAF |
| :--- | ---: | ---: | ---: | ---: |
| VP8 | 1,187.52 | 1.50 | 0.993 | 91.87 |
| VP9 | 1,982.37 | 9.86 | 1.656 | 95.23 |
| H.265 | 890.41 | 3.65 | 0.748 | 93.73 |
| AV1 | 1,853.29 | 36.72 | 1.548 | 96.72 |

The primary evidence is in `matched-rate/`; `common-setting/` is retained to
show the literal same-command experiment. Generated video files are ignored
by Git; the CSV, JSON, command logs and chart are the reproducible evidence.
