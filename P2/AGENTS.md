# P2 agent context

## Scope and architecture

- P2 is the final transcoding lab and starts from S2. Put new work in
  `P2/` and use `P2.*` imports. Earlier labs are historical baselines.
- `app/main.py` handles FastAPI uploads and responses.
  `services/ffmpeg_utils.py` delegates work to the internal HTTP worker in
  `ffmpeg/server.py`. The two containers exchange files through `/data`.
  The API binds to host loopback port 8002 by default. The worker is internal.
- The inherited image and video routes are the baseline. Add later lab
  features only when their exercise is assigned.
- Use the supplied clip at `P2/video/BigBuckBunny.mp4` or take an explicit media
  path. Git ignores MP4s. Keep screenshots, small JSON, and command logs in
  P2 when they are useful evidence.

## Workflow

1. Read the exercise, check Git status, and inspect the nearest route, worker
   operation, and tests. Write down what success looks like before editing.
2. Keep public routes stable unless the task calls for a contract change.
   Use argument-list FFmpeg/FFprobe calls with timeouts and per-request paths.
   Check temporary-file cleanup. For metadata, use FFprobe JSON and retain units.
3. Use a focused test for new behavior and the full Docker suite for the
   inherited baseline. For media output, verify the artifact through the live
   endpoint and inspect the relevant streams, metadata, or frames.
4. Update `P2/README.md` and `P2/PROMPTS.md`. Record the exact prompt, observed
   tool actions, failed attempts, fixes, commands, results, and remaining gaps.
   The student reviews the diff and decides what to commit or publish.

From the repository root:

```powershell
docker compose -f P2/docker-compose.yml up --build -d --wait
docker compose -f P2/docker-compose.yml run --rm --no-deps api pytest P2/tests -q --cov=P2/app --cov=P2/services --cov-report=term --cov-fail-under=70
python -m P2.smoke_check --input P2/video/BigBuckBunny.mp4
```

For encoder comparisons, record the source, FFmpeg version, exact commands,
settings held fixed, measured values and units, and any failed runs. The
student writes the **Exercise 3 codec trade-off analysis** and **Exercise 10
reflection** without AI. An agent may run measurements and prepare evidence
as allowed by the exercise.

## Reusable task prompt

> Read /AGENTS.md and P2/AGENTS.md, P2/README.md and P2/PROMTPS.md. Implement exercise [...] under P2. 
> [Exercise instruction from slides]
> Professor note: [...]
> Success means: [...]. 
> Save results in a exercise+number folder (for example, ex2-codec-converter).
> Report the exact commands, observed results, caveats, and changed files. Add the prompt and verification to P2/PROMPTS.md.
