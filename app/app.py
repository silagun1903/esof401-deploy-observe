"""ESOF401 Final Assignment - Notes API.

Small Flask service used to practise packaging, deployment and observability.
Student: Hatice Sıla Gün (20222022432)
"""
import json
import logging
import os
import sys
import threading
import time
from datetime import datetime, timezone

from flask import Flask, jsonify, request, g, Response
from prometheus_client import (
    Counter,
    Histogram,
    generate_latest,
    CONTENT_TYPE_LATEST,
)

STUDENT_NAME = os.getenv("STUDENT_NAME", "Hatice Sıla Gün")
STUDENT_ID = os.getenv("STUDENT_ID", "20222022432")


# ---------------------------------------------------------------- logging ---
class JsonFormatter(logging.Formatter):
    """Write every log record as one JSON line (easy to search in Loki)."""

    def format(self, record):
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "student_id": STUDENT_ID,
            "student_name": STUDENT_NAME,
        }
        # extra fields passed with logger.info(..., extra={"fields": {...}})
        entry.update(getattr(record, "fields", {}))
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False)


handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
logger = logging.getLogger("notes-api")
logger.setLevel(logging.INFO)
logger.handlers = [handler]
logger.propagate = False

# ---------------------------------------------------------------- metrics ---
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
)

# ------------------------------------------------------------------- app ---
app = Flask(__name__)
app.json.ensure_ascii = False

_notes = {}
_next_id = 1
_lock = threading.Lock()


@app.before_request
def start_timer():
    g.start = time.perf_counter()


@app.after_request
def record_request(response):
    endpoint = request.url_rule.rule if request.url_rule else "unmatched"
    duration = time.perf_counter() - g.get("start", time.perf_counter())
    if endpoint != "/metrics":
        REQUEST_COUNT.labels(request.method, endpoint, response.status_code).inc()
        REQUEST_LATENCY.labels(request.method, endpoint).observe(duration)
        logger.info(
            "request handled",
            extra={"fields": {
                "method": request.method,
                "path": request.path,
                "status": response.status_code,
                "duration_ms": round(duration * 1000, 2),
            }},
        )
    return response


@app.get("/health")
def health():
    return jsonify(status="ok", student_id=STUDENT_ID, student_name=STUDENT_NAME)


@app.get("/notes")
def list_notes():
    with _lock:
        return jsonify(list(_notes.values()))


@app.post("/notes")
def create_note():
    global _next_id
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", "")).strip()
    if not text:
        logger.warning("note rejected: 'text' field is missing or empty")
        return jsonify(error="'text' is required"), 400
    with _lock:
        note = {"id": _next_id, "text": text}
        _notes[_next_id] = note
        _next_id += 1
    logger.info("note created", extra={"fields": {"note_id": note["id"]}})
    return jsonify(note), 201


@app.get("/notes/<int:note_id>")
def get_note(note_id):
    with _lock:
        note = _notes.get(note_id)
    if note is None:
        logger.warning("note not found", extra={"fields": {"note_id": note_id}})
        return jsonify(error="note not found"), 404
    return jsonify(note)


@app.get("/error-demo")
def error_demo():
    """Demo helper: always fails so we can show error logs and 5xx metrics."""
    try:
        1 / 0
    except ZeroDivisionError:
        logger.error("simulated failure in /error-demo", exc_info=True)
        return jsonify(error="simulated server error"), 500


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
