# CycloTron Coach 2.0 for ZimaOS (D3 section 9; v1 Dockerfile). Port 8743, so v1 on 8742 keeps running.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CYCLOTRON_DATA_DIR=/data

WORKDIR /srv

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY cyclotron ./cyclotron
COPY entrypoint.sh /usr/local/bin/entrypoint.sh

# The app runs as this user, not root (entrypoint.sh drops root after fixing data folder ownership).
RUN useradd --system --uid 10001 --home-dir /srv --shell /usr/sbin/nologin cyclotron \
    && chmod 0755 /usr/local/bin/entrypoint.sh

VOLUME ["/data"]
EXPOSE 8743

HEALTHCHECK --interval=60s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8743/healthz')" || exit 1

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["uvicorn", "cyclotron.web.api:create_app", "--factory", "--host", "0.0.0.0", "--port", "8743", "--workers", "1"]
