import json
import sys
from datetime import datetime, timezone

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)


HTTP_REQUESTS = Counter(
    "neural_blocks_http_requests_total",
    "HTTP requests handled by the API",
    ("method", "route", "status"),
)
HTTP_DURATION = Histogram(
    "neural_blocks_http_request_duration_seconds",
    "HTTP request duration in seconds",
    ("method", "route"),
)
HTTP_IN_PROGRESS = Gauge(
    "neural_blocks_http_requests_in_progress",
    "HTTP requests currently being processed",
)
JOB_STATUS = Gauge(
    "neural_blocks_background_jobs",
    "Persistent background jobs by status",
    ("status",),
)
APP_INFO = Gauge(
    "neural_blocks_app_info",
    "Neural Blocks Lab process information",
    ("database", "queue_mode", "version"),
)


def utc_timestamp():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def json_log(event, *, level="info", **fields):
    record = {
        "timestamp": utc_timestamp(),
        "level": level,
        "event": event,
        **fields,
    }
    print(
        json.dumps(record, ensure_ascii=False, separators=(",", ":")),
        file=sys.stderr if level in ("error", "critical") else sys.stdout,
        flush=True,
    )


def observe_request(method, route, status, duration):
    status_text = str(status)
    HTTP_REQUESTS.labels(method, route, status_text).inc()
    HTTP_DURATION.labels(method, route).observe(duration)


def configure_app_info(database, queue_mode, version):
    APP_INFO.labels(database, queue_mode, version).set(1)


def prometheus_payload(job_counts):
    for status in ("queued", "running", "succeeded", "failed"):
        JOB_STATUS.labels(status).set(job_counts.get(status, 0))
    return generate_latest(), CONTENT_TYPE_LATEST
