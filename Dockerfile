FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# install dependencies first so Docker can cache this layer
COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/app.py .

# do not run as root inside the container
RUN useradd --create-home appuser
USER appuser

EXPOSE 5000

HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/health')" || exit 1

# one worker so the in-memory notes and the Prometheus counters stay consistent
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "app:app"]

LABEL org.opencontainers.image.source="https://github.com/silagun1903/esof401-deploy-observe"
