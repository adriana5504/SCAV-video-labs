FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

# Set the working directory to the parent of P1
WORKDIR /workspace
ENV PYTHONPATH=/workspace

# Install dependencies
COPY requirements.txt ./P1/requirements.txt
RUN pip install --no-cache-dir -r P1/requirements.txt

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    COVERAGE_FILE=/tmp/.coverage \
    PYTEST_ADDOPTS="-o cache_dir=/tmp/pytest_cache"

# Both containers use the same identity for private request directories in /data.
RUN groupadd --gid 10001 app \
    && useradd --uid 10001 --gid 10001 --create-home app \
    && install -d -o app -g app -m 0750 /data

# Copy the P1 Python package
COPY __init__.py ./P1/__init__.py
COPY app ./P1/app
COPY services ./P1/services
COPY tests ./P1/tests
# Tests stay available for the required `docker compose run api pytest` command.
# Application code stays root-owned; the runtime user only needs read access.
USER 10001:10001

# Expose FastAPI port
EXPOSE 8000

# Start FastAPI using the P1 package
CMD ["uvicorn", "P1.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
