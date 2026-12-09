# syntax=docker/dockerfile:1
FROM python:3.12-slim AS builder
ENV VIRTUAL_ENV=/opt/venv
RUN python -m venv "$VIRTUAL_ENV"
ENV PATH="$VIRTUAL_ENV/bin:$PATH"
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

FROM python:3.12-slim AS runtime
ARG APP_VERSION=0.1.0
ENV APP_VERSION=${APP_VERSION} \
    PORT=8115 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"
LABEL org.opencontainers.image.source="https://github.com/DualSense01/rsiot-gitops-lab7" \
      org.bstu.course="RSIOT" \
      org.bstu.student.id="230240" \
      org.bstu.variant="35" \
      org.bstu.slug="230240-v35"
RUN groupadd --gid 10001 app \
    && useradd --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app
WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY --chown=10001:10001 main.py /app/
USER 10001:10001
EXPOSE 8115
STOPSIGNAL SIGTERM
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8115", "--timeout-graceful-shutdown", "20"]