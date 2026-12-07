# Exercise 9: AI infrastructure review

Review date: 2026-12-07. Scope: `Dockerfile`, `ffmpeg/Dockerfile`,
`docker-compose.yml`, both Docker build contexts, and compatibility with the
existing endpoint and Docker test requirements. The exercise 5 justification
and the S1 files are not changed by this review.

## Prompts and context

The exercise 9 request is recorded in [PROMPTS.md](PROMPTS.md). The AI inspected
the actual Dockerfiles, Compose configuration, requirements, application/worker
entry points and tests, rather than reviewing a generic architecture.

## Suggestion decisions

| Suggestion | Decision | Reason and implementation |
|---|---|---|
| Use a slim Python base for the API | Accepted; already present | The original uses `python:3.12-slim`. Retain it; do not claim this as a new image-size saving. |
| Replace the broad LinuxServer FFmpeg image with a smaller CPU worker | Accepted, subject to runtime validation below | The lab uses image scaling, raw YUV, JPEG, JPEG2000 and metrics, not GPU acceleration. Use Debian bookworm-slim plus `python3` and `ffmpeg`, with `--no-install-recommends`. Check FFprobe, `libopenjpeg` and the complete endpoint suite before accepting compatibility. The FFmpeg version changes; identical encoded bytes are not promised. |
| Run both services as non-root | Accepted | Use UID/GID `10001:10001` in both images. Matching numeric IDs let the worker access API-created private request directories in `/data`. Source code stays root-owned and readable; only data/home/temp locations need runtime writes. |
| Fix shared-volume access using `chmod 777` | Rejected | World-write access is unnecessary. Matching IDs and an owned `/data` directory solve this without weakening permissions for every user. See the existing-volume migration note below. |
| Copy requirements before application source | Accepted; already present | Keep the dependency-install layer ahead of source/test copies so changing Python code does not reinstall packages. |
| Disable the Docker cache for every build | Rejected | This would discard useful dependency layers without making the application more correct. Use deliberate rebuild/update procedures when dependencies need refreshing. |
| Remove pip downloads and apt package lists from runtime layers | Accepted; partly already present | Retain `pip --no-cache-dir`; perform apt install and list cleanup in the same worker RUN instruction. This avoids preserving deleted lists in an earlier layer. |
| Restrict both build contexts | Accepted | API `.dockerignore` permits only required source, requirements and tests, with extra exclusions for nested credentials and generated files. The worker has its own `.dockerignore` permitting its Dockerfile and `server.py`. The parent ignore file does not govern the worker's separate context. Explicit COPY already excluded screenshots from the final image, so context filtering alone is not claimed as a large image reduction. |
| Remove tests, pytest and pytest-cov from the API image | Rejected for this lab | Exercise 7 explicitly requires `docker compose run api pytest`. Keep these dependencies and tests in the default image. A separate production target can be considered later. |
| Add a multi-stage build just to have multiple stages | Rejected for this change | There is no application compilation step or build toolchain to discard. Copying the same installed wheels between stages would add complexity without removing the NumPy/SciPy/OpenCV runtime footprint. |
| Switch the scientific Python API to Alpine solely for its smaller base | Rejected | Base size alone is insufficient: this API relies on scientific binary packages. Retaining the existing Debian-based Python environment avoids introducing a new wheel/libc compatibility problem solely for a nominal base-size saving. |
| Pin base images by digest | Accepted | Use the resolved base digests from this run. Rebuilds do not silently select a different base for the same tag. Digests need intentional updates for security fixes. Python requirements and apt repositories remain unpinned, so this is not a claim of fully reproducible builds. |
| Put secrets in Dockerfile ARG/ENV or copy `.env` into images | Rejected | No application credentials are needed here. `FFMPEG_SERVICE_URL` is an internal address, not a secret. Build-context allowlists exclude credential files. If credentials are introduced later, use runtime/build secrets rather than baking them into image layers. No secret values were needed or printed for this review. |
| Publish the worker port to the host | Rejected | Only the API needs a host port. Compose DNS already resolves `ffmpeg:8001`; the worker stays on the project network. |
| Bind the API to localhost for coursework | Accepted | Publish `127.0.0.1:8000:8000`. Swagger and the documented localhost commands still work; the service is not unintentionally published on every host interface. Intentional LAN access would need an explicit change. |
| Add startup readiness and health checks | Accepted | API checks `/health`; worker checks its listening TCP socket using Python's standard library. API depends on `service_healthy`. The TCP check establishes listener readiness, not codec correctness or concurrency capacity; tests verify processing separately. No curl package is needed in the images. |
| Drop Linux capabilities and prevent privilege escalation | Accepted | Both services use `cap_drop: [ALL]` and `no-new-privileges:true`; ports 8000/8001 and normal file processing do not need privileged capabilities. |
| Add an init process | Accepted | `init: true` helps manage child processes because the worker launches FFmpeg. It does not add cancellation or per-job timeouts. |
| Hard-code global container names | Rejected | Remove `container_name`; Compose generates names per project. This also avoids colliding with an older standalone `practice1-api` container already on this machine. Service DNS names remain `api` and `ffmpeg`. |
| Make the whole filesystem read-only immediately | Deferred | The non-root change is validated first. A read-only filesystem also requires explicitly provisioned writable temp/cache/coverage paths and a separate compatibility check. It is not necessary to claim this hardening before measuring it. |

## Image sizes: before and after

The comparison uses freshly built versions of the unchanged infrastructure as
the baseline, not the older standalone images already installed on the host.
Exact `docker image inspect` values and command output are retained in
`ex9-evidence/`. Baseline images are retained under `ex9-before` tags.

| Image | Before | After | Change |
|---|---:|---:|---:|
| API (`python:3.12-slim`) | 778,754,416 bytes (779 MB) | 778,832,514 bytes (779 MB) | +78,098 bytes (+0.01%) |
| FFmpeg worker (`lscr.io/linuxserver/ffmpeg:latest`) | 1,146,166,504 bytes (1.15 GB) | 809,161,511 bytes (809 MB) | -337,004,993 bytes (-29.4%) |

The API size stayed effectively unchanged because NumPy, SciPy, OpenCV,
PyWavelets, pytest and their native libraries dominate the image. Its useful
changes are caching, non-root execution and tighter build-context handling.
The worker became smaller after replacing the broad LinuxServer image with
Debian plus the required FFmpeg/Python packages. Docker's displayed MB/GB
values are rounded; the byte values are the comparison values.

Docker reports image size, not actual unique disk reclaimed: images share
layers, and this exercise deliberately keeps the baseline for comparison.

## Verification

Completed on 2026-12-07 using the rebuilt images and Compose stack:

- `docker compose ... up -d --wait`: both services became healthy.
- `docker compose ... run --rm --no-deps api id`: `uid=10001(app) gid=10001(app)`.
- `docker compose ... run --rm --no-deps ffmpeg id`: `uid=10001(app) gid=10001(app)`.
- `docker compose ... run --rm --no-deps api pytest P1/tests -q --cov=P1/app --cov=P1/services --cov-report=term-missing --cov-fail-under=70`: **33 passed, 1 warning; 90.16% coverage**.
- Worker codec check showed `libopenjpeg` and `jpeg2000` encoders.
- Host requests to `/image/resize`, `/image/chroma`, `/jpeg/encode` and `/battle` all returned HTTP 200. Response files and JSON are in `ex9-evidence/after/`.
- After the requests, `find /data -mindepth 1 -maxdepth 2 -print` returned no paths, confirming normal request cleanup.

The test warning is Starlette's deprecation warning about using `httpx` with
`TestClient`; it did not fail the suite. Coverage measures API/services, not
the separate worker process.

## Running and existing-volume permissions

From `P1`, use the normal commands:

```bash
docker compose up --build -d --wait
docker compose run --rm api pytest --cov=P1/app --cov=P1/services --cov-report=term-missing --cov-fail-under=70
```

Tests are included in the image. Pytest's cache and coverage data go under
`/tmp`, so the non-root runtime does not need to modify root-owned source files.
The coverage scope remains API/services; it does not instrument the separate
worker process.

For a new named volume, Docker initializes it from the image's `/data`, owned
by UID/GID 10001. A pre-existing root-owned volume retains its old permissions.
After stopping this project's services, inspect and, if necessary, migrate
only that volume's top-level directory:

```bash
docker compose stop
docker compose run --rm --no-deps --user 0:0 ffmpeg stat -c '%u:%g %a %n' /data
docker compose run --rm --no-deps --user 0:0 --cap-add CHOWN ffmpeg chown 10001:10001 /data
docker compose up -d --wait
```

The one-off `chown` does not recursively change or delete existing data. The
normal services still run as non-root. Old request directories, if any, need
separate inspection; do not use `docker compose down -v` to solve permissions
because that deletes the volume.

## Remaining limitations

The worker is still single-threaded, requests still use synchronous work, and
subprocesses have no per-job timeout. The infrastructure changes do not fix
application-level validation, concurrency or target-size-search limitations.
Python package versions and apt package versions are not locked; base digest
pinning alone does not freeze these dependencies. No vulnerability scan or
production security certification is claimed.

## References

- [Docker build best practices](https://docs.docker.com/build/building/best-practices/): base selection, USER, dependency ordering and apt cleanup.
- [Docker cache optimization](https://docs.docker.com/build/cache/optimize/): layer reuse and build contexts.
- [Compose startup order](https://docs.docker.com/compose/how-tos/startup-order/): readiness requires a health check and `service_healthy`.
- [Docker volumes](https://docs.docker.com/engine/storage/volumes/): named-volume initialization and persistence.
