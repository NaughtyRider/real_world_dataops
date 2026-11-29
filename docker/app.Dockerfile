# Runtime image for the platform's Python services: api now; collector, investigator
# and executor on later days. The base image is pinned by digest (ADR-0011), and
# dependencies come only from the hashed lock, as wheels.
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app

WORKDIR /app
COPY requirements/app.txt requirements/app.txt
RUN pip install --require-hashes --only-binary=:all: -r requirements/app.txt

COPY src/ src/
ENV PYTHONPATH=/app/src
USER app
EXPOSE 8000
CMD ["uvicorn", "dataops.api.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-server-header"]
