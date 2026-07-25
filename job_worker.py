#!/usr/bin/env python3
import json
import os
import signal
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from config_secrets import config_value
from job_queue import JobManager
from job_tasks import JobTaskRunner
from observability import json_log


ROOT = Path(__file__).resolve().parent
DATABASE_TARGET = config_value(
    "NBL_DATABASE_URL",
    os.environ.get("NBL_DATABASE_PATH", ROOT / ".data" / "neural_blocks.db"),
)
BASE_URL = config_value(
    "NBL_BASE_URL",
    "http://127.0.0.1:8770",
).rstrip("/")


class WorkerState:
    def __init__(self):
        self.lock = threading.Lock()
        self.initialized = False
        self.stopping = False
        self.recovered = 0
        self.consecutive_errors = 0
        self.last_job_id = None
        self.last_job_status = None
        self.last_error_type = None

    def mark_ready(self, recovered):
        with self.lock:
            self.initialized = True
            self.recovered = recovered
            self.consecutive_errors = 0
            self.last_error_type = None

    def mark_job(self, job):
        with self.lock:
            self.consecutive_errors = 0
            self.last_error_type = None
            if job:
                self.last_job_id = job["id"]
                self.last_job_status = job["status"]

    def mark_error(self, error):
        with self.lock:
            self.consecutive_errors += 1
            self.last_error_type = type(error).__name__

    def mark_stopping(self):
        with self.lock:
            self.stopping = True

    def snapshot(self):
        with self.lock:
            ready = (
                self.initialized
                and not self.stopping
                and self.consecutive_errors < 5
            )
            return {
                "status": "ready" if ready else "not_ready",
                "initialized": self.initialized,
                "stopping": self.stopping,
                "recovered": self.recovered,
                "consecutiveErrors": self.consecutive_errors,
                "lastJobId": self.last_job_id,
                "lastJobStatus": self.last_job_status,
                "lastErrorType": self.last_error_type,
            }


def create_health_handler(state):
    class WorkerHealthHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path not in ("/healthz", "/readyz"):
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            payload = state.snapshot()
            status = HTTPStatus.OK
            if self.path == "/readyz" and payload["status"] != "ready":
                status = HTTPStatus.SERVICE_UNAVAILABLE
            body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            return

    return WorkerHealthHandler


def start_health_server(state, port=None, host="0.0.0.0"):
    configured_port = (
        port
        if port is not None
        else os.environ.get("NBL_WORKER_HEALTH_PORT") or os.environ.get("PORT")
    )
    if configured_port in (None, ""):
        return None
    try:
        configured_port = int(configured_port)
    except (TypeError, ValueError) as error:
        raise RuntimeError("Worker health port must be an integer") from error
    server = ThreadingHTTPServer(
        (host, configured_port),
        create_health_handler(state),
    )
    thread = threading.Thread(
        target=server.serve_forever,
        name="worker-health-server",
        daemon=True,
    )
    thread.start()
    json_log(
        "worker.health_ready",
        host=host,
        port=server.server_port,
    )
    return server


def main():
    state = WorkerState()
    runner = JobTaskRunner(
        DATABASE_TARGET,
        base_url=BASE_URL,
        root=ROOT,
    )
    jobs = JobManager(
        DATABASE_TARGET,
        mode="redis",
        executor=runner,
    )
    recovered = jobs.recover_interrupted()
    state.mark_ready(recovered)
    health_server = start_health_server(state)
    json_log(
        "worker.ready",
        recovered=recovered,
        queue=jobs.queue_name,
    )
    stop_event = threading.Event()

    def stop_worker(*_):
        state.mark_stopping()
        stop_event.set()

    signal.signal(signal.SIGTERM, stop_worker)
    signal.signal(signal.SIGINT, stop_worker)
    try:
        while not stop_event.is_set():
            try:
                job = jobs.work_once(timeout=2)
                state.mark_job(job)
                if job:
                    json_log(
                        "worker.job_completed",
                        job_id=job["id"],
                        job_type=job["jobType"],
                        status=job["status"],
                        attempt=job["attempt"],
                    )
            except Exception as error:
                state.mark_error(error)
                snapshot = state.snapshot()
                delay = min(30, 2 ** min(snapshot["consecutiveErrors"], 5))
                json_log(
                    "worker.loop_error",
                    level="error",
                    error_type=type(error).__name__,
                    consecutive_errors=snapshot["consecutiveErrors"],
                    retry_delay_seconds=delay,
                )
                stop_event.wait(delay)
    finally:
        state.mark_stopping()
        if health_server:
            health_server.shutdown()
            health_server.server_close()


if __name__ == "__main__":
    main()
