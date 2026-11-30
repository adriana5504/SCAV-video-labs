# Prebuilt FFmpeg image maintained by LinuxServer.io
# Source: https://docs.linuxserver.io/images/docker-ffmpeg/
FROM lscr.io/linuxserver/ffmpeg:latest

# Allow Docker commands to run FFmpeg directly
# instead of using the image's default wrapper. (it removes the default entrypoint)
ENTRYPOINT []

# Default command if no arguments are provided
CMD ["ffmpeg", "-version"]