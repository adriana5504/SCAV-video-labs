# Prebuilt FFmpeg image maintained by LinuxServer.io
# Source: https://docs.linuxserver.io/images/docker-ffmpeg/
FROM lscr.io/linuxserver/ffmpeg:latest

RUN apt-get update && apt-get install -y --no-install-recommends python3 && rm -rf /var/lib/apt/lists/*

WORKDIR /worker
COPY server.py /worker/server.py

EXPOSE 8001

# Allow Docker commands to run FFmpeg directly
# instead of using the image's default wrapper. (it removes the default entrypoint)
ENTRYPOINT []

CMD ["python3", "/worker/server.py"]
