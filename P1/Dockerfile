FROM python:3.12-slim

# Set the working directory to the parent of P1
WORKDIR /workspace

# Install FFmpeg (needed by FFmpegUtils for resize and chroma endpoints)
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*

# Install dependencies
COPY requirements.txt ./P1/requirements.txt
RUN pip install --no-cache-dir -r P1/requirements.txt

# Copy the P1 Python package
COPY __init__.py ./P1/__init__.py
COPY app ./P1/app
COPY services ./P1/services

# We exclude tests and capturas folders to keep the image size small in the docker image.

# Expose FastAPI port
EXPOSE 8000

# Start FastAPI using the P1 package
CMD ["uvicorn", "P1.app.main:app", "--host", "0.0.0.0", "--port", "8000"]