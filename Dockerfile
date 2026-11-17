# Runtime for the retail-feed-standardizer container. Built and run on 17 Nov 2026.
# Base image: official python 3.13-slim-bookworm, pinned by its index digest.
FROM python:3.13-slim-bookworm@sha256:a5a7017efc5969e00ae2b91c8eb0631049a569652aa4ffc4501769049ae45c72

ENV PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/src

# Spark 4.2.0 needs Java 17 or newer.
RUN apt-get update \
    && apt-get install -y --no-install-recommends openjdk-17-jre-headless

WORKDIR /app

COPY requirements-spark.txt ./
RUN pip install -r requirements-spark.txt

# Dev pins are a separate layer so test changes do not rebuild Spark.
COPY requirements-dev.txt ./
RUN pip install -r requirements-dev.txt

# Source is copied in. The repo folder on the PC is not mounted.
COPY src ./src
COPY configs ./configs
COPY scripts ./scripts
COPY tests ./tests
COPY docs/fixture_manifest.md ./docs/fixture_manifest.md

# /app/data is the only place the container writes files that matter.
# At run time a fresh folder on the PC is mounted here.
RUN mkdir -p /app/data

CMD ["python", "scripts/smoke_runtime.py"]
