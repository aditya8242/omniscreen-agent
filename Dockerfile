FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    OMNISCREEN_DATA_DIR=/data \
    OMNISCREEN_HEADLESS=1 \
    OMNISCREEN_HUB_ONLY=1

WORKDIR /app

# Create non-root runtime user owning /data for persistent SQLite storage
RUN groupadd --system omniscreen && \
    useradd --system --gid omniscreen --create-home --home-dir /home/omniscreen omniscreen && \
    mkdir -p /data && \
    chown -R omniscreen:omniscreen /data

COPY pyproject.toml requirements.txt README.md LICENSE ./
COPY hub ./hub
COPY agents ./agents
COPY assets ./assets
COPY main.py ./

RUN pip install --no-cache-dir . && \
    chown -R omniscreen:omniscreen /app

USER omniscreen

VOLUME ["/data"]
EXPOSE 8765 8766/udp

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/api/status', timeout=3)" || exit 1

CMD ["python", "main.py", "--hub-only"]
