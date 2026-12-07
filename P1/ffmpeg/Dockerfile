# CPU image processing needs FFmpeg, FFprobe, libopenjpeg and Python, not GPU SDKs.
FROM debian:bookworm-slim@sha256:e67eeead736ff7bbe258ef088bff683635c561b1fcfefad0806c1df4ab49ce0e

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 ffmpeg \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 app \
    && useradd --uid 10001 --gid 10001 --create-home app \
    && install -d -o app -g app -m 0750 /data

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

WORKDIR /worker
COPY server.py /worker/server.py

USER 10001:10001
EXPOSE 8001

CMD ["python3", "/worker/server.py"]
