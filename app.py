import json
import logging
import os
import resource
import socket
import sqlite3
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional

from flask import Flask, Response, g, jsonify, render_template, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

# Module-level Prometheus metrics (registered once to avoid duplicate timeseries in tests)
HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total number of HTTP requests processed",
    ["method", "endpoint", "status"],
)
HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)
HTTP_ERRORS_TOTAL = Counter(
    "http_errors_total",
    "Total number of HTTP error responses (status >= 400)",
    ["method", "endpoint", "status"],
)
VOTES_TOTAL = Counter(
    "votes_total",
    "Total number of votes cast by animal choice",
    ["choice"],
)
APP_UP = Gauge(
    "app_up",
    "Application availability gauge (1 = healthy, 0 = unhealthy)",
)
APP_INFO = Gauge(
    "app_info",
    "Application metadata labels",
    ["app_name", "version", "image_version", "environment", "theme"],
)
APP_PROCESS_CPU_SECONDS = Gauge(
    "app_process_cpu_seconds_total",
    "Total user and system CPU time spent by the application process in seconds",
)
APP_PROCESS_MEMORY_BYTES = Gauge(
    "app_process_memory_bytes",
    "Peak/resident memory usage of the application process in bytes",
)

_DB_LOCK = threading.Lock()
VALID_CHOICES = {
    "cat": "cats",
    "cats": "cats",
    "dog": "dogs",
    "dogs": "dogs",
}
VALID_THEMES = {"light", "dark", "ocean", "sunset"}


def _configure_logging(level_name: str) -> logging.Logger:
    """Configure application logger without exposing sensitive environment variables."""
    level = getattr(logging, level_name.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    )
    app_logger = logging.getLogger("cats_vs_dogs")
    app_logger.setLevel(level)
    return app_logger


def _get_db_connection(db_path: str) -> sqlite3.Connection:
    """Open a SQLite connection configured for concurrent lightweight reads/writes."""
    conn = sqlite3.connect(db_path, timeout=10.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str) -> None:
    """Initialize the votes table and default rows if not present."""
    parent = Path(db_path).parent
    if str(parent) and str(parent) != ".":
        parent.mkdir(parents=True, exist_ok=True)

    with _DB_LOCK:
        conn = _get_db_connection(db_path)
        try:
            try:
                conn.execute("PRAGMA journal_mode=WAL;")
            except sqlite3.DatabaseError:
                pass
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS votes (
                    choice TEXT PRIMARY KEY,
                    count INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            conn.execute("INSERT OR IGNORE INTO votes (choice, count) VALUES ('cats', 0)")
            conn.execute("INSERT OR IGNORE INTO votes (choice, count) VALUES ('dogs', 0)")
            conn.commit()
        finally:
            conn.close()


def fetch_vote_counts(db_path: str) -> Dict[str, int]:
    """Read current vote counts for cats and dogs."""
    with _DB_LOCK:
        conn = _get_db_connection(db_path)
        try:
            rows = conn.execute("SELECT choice, count FROM votes").fetchall()
        finally:
            conn.close()

    counts = {"cats": 0, "dogs": 0}
    for row in rows:
        if row["choice"] in counts:
            counts[row["choice"]] = int(row["count"])
    return counts


def record_vote(db_path: str, choice: str) -> Dict[str, int]:
    """Atomically increment the vote count for the given choice and return updated totals."""
    with _DB_LOCK:
        conn = _get_db_connection(db_path)
        try:
            conn.execute(
                "UPDATE votes SET count = count + 1 WHERE choice = ?",
                (choice,),
            )
            conn.commit()
            rows = conn.execute("SELECT choice, count FROM votes").fetchall()
        finally:
            conn.close()

    counts = {"cats": 0, "dogs": 0}
    for row in rows:
        if row["choice"] in counts:
            counts[row["choice"]] = int(row["count"])
    return counts


def compute_results_payload(counts: Dict[str, int], cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Build the standardized voting results JSON payload."""
    cats = counts.get("cats", 0)
    dogs = counts.get("dogs", 0)
    total = cats + dogs
    cats_pct = round((cats / total) * 100, 1) if total > 0 else 0.0
    dogs_pct = round((dogs / total) * 100, 1) if total > 0 else 0.0

    return {
        "cats": cats,
        "dogs": dogs,
        "total": total,
        "cats_percentage": cats_pct,
        "dogs_percentage": dogs_pct,
        "hostname": socket.gethostname(),
        "app_name": cfg["APP_NAME"],
        "version": cfg["APP_VERSION"],
        "image_version": cfg["IMAGE_VERSION"],
        "environment": cfg["APP_ENV"],
        "theme": cfg["APP_THEME"],
    }


def load_safe_config(overrides: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Load non-sensitive configuration from environment variables with safe defaults."""
    image_version = os.getenv("IMAGE_VERSION", "v1").strip() or "v1"
    app_version = (os.getenv("APP_VERSION") or image_version).strip() or image_version
    raw_theme = os.getenv("APP_THEME", "light").strip().lower()
    theme = raw_theme if raw_theme in VALID_THEMES else "light"

    cfg: Dict[str, Any] = {
        "APP_NAME": os.getenv("APP_NAME", "Cats vs Dogs").strip() or "Cats vs Dogs",
        "APP_ENV": os.getenv("APP_ENV", "development").strip() or "development",
        "APP_VERSION": app_version,
        "IMAGE_VERSION": image_version,
        "APP_THEME": theme,
        "LOG_LEVEL": os.getenv("LOG_LEVEL", "INFO").strip().upper() or "INFO",
        "VOTE_DB_PATH": os.getenv("VOTE_DB_PATH", "/tmp/cats_vs_dogs_votes.db").strip()
        or "/tmp/cats_vs_dogs_votes.db",
    }
    if overrides:
        cfg.update(overrides)
    return cfg


def create_app(test_config: Optional[Dict[str, Any]] = None) -> Flask:
    """Application factory for the Cats vs Dogs Flask app."""
    cfg = load_safe_config(test_config)
    app_logger = _configure_logging(cfg["LOG_LEVEL"])

    flask_app = Flask(__name__)
    flask_app.config.update(cfg)
    if test_config:
        flask_app.config.update(test_config)

    init_db(flask_app.config["VOTE_DB_PATH"])
    APP_UP.set(1)
    APP_INFO.clear()
    APP_INFO.labels(
        app_name=flask_app.config["APP_NAME"],
        version=flask_app.config["APP_VERSION"],
        image_version=flask_app.config["IMAGE_VERSION"],
        environment=flask_app.config["APP_ENV"],
        theme=flask_app.config["APP_THEME"],
    ).set(1)

    app_logger.info(
        "Initialized %s (version=%s, image=%s, env=%s, theme=%s)",
        flask_app.config["APP_NAME"],
        flask_app.config["APP_VERSION"],
        flask_app.config["IMAGE_VERSION"],
        flask_app.config["APP_ENV"],
        flask_app.config["APP_THEME"],
    )

    @flask_app.before_request
    def _start_timer() -> None:
        g.start_time = time.perf_counter()

    @flask_app.after_request
    def _record_metrics(response: Response) -> Response:
        elapsed = time.perf_counter() - getattr(g, "start_time", time.perf_counter())
        endpoint = request.url_rule.rule if request.url_rule else "unknown"
        status_str = str(response.status_code)

        HTTP_REQUESTS_TOTAL.labels(
            method=request.method,
            endpoint=endpoint,
            status=status_str,
        ).inc()
        HTTP_REQUEST_DURATION_SECONDS.labels(
            method=request.method,
            endpoint=endpoint,
        ).observe(elapsed)

        if response.status_code >= 400:
            HTTP_ERRORS_TOTAL.labels(
                method=request.method,
                endpoint=endpoint,
                status=status_str,
            ).inc()

        return response

    @flask_app.route("/", methods=["GET"])
    def index() -> str:
        counts = fetch_vote_counts(flask_app.config["VOTE_DB_PATH"])
        results = compute_results_payload(counts, flask_app.config)
        return render_template("index.html", results=results)

    @flask_app.route("/vote", methods=["POST"])
    def vote() -> tuple[Response, int]:
        raw_choice = None
        if request.is_json:
            payload = request.get_json(silent=True) or {}
            if isinstance(payload, dict):
                raw_choice = payload.get("choice") or payload.get("vote")
        else:
            raw_choice = request.form.get("choice") or request.form.get("vote")

        if not isinstance(raw_choice, str):
            return jsonify({"error": "Invalid voting input. Expected 'cats' or 'dogs'."}), 400

        normalized = VALID_CHOICES.get(raw_choice.strip().lower())
        if not normalized:
            return jsonify({"error": "Invalid voting input. Expected 'cats' or 'dogs'."}), 400

        counts = record_vote(flask_app.config["VOTE_DB_PATH"], normalized)
        VOTES_TOTAL.labels(choice=normalized).inc()
        result = compute_results_payload(counts, flask_app.config)
        result["voted_for"] = normalized
        app_logger.info("Vote recorded for %s (total=%d)", normalized, result["total"])
        return jsonify(result), 200

    @flask_app.route("/results", methods=["GET"])
    def results() -> tuple[Response, int]:
        counts = fetch_vote_counts(flask_app.config["VOTE_DB_PATH"])
        return jsonify(compute_results_payload(counts, flask_app.config)), 200

    @flask_app.route("/health", methods=["GET"])
    def health() -> tuple[Response, int]:
        try:
            conn = _get_db_connection(flask_app.config["VOTE_DB_PATH"])
            try:
                conn.execute("SELECT 1").fetchone()
            finally:
                conn.close()
            APP_UP.set(1)
            return (
                jsonify(
                    {
                        "status": "healthy",
                        "storage": "ok",
                        "hostname": socket.gethostname(),
                        "app_name": flask_app.config["APP_NAME"],
                        "version": flask_app.config["APP_VERSION"],
                        "image_version": flask_app.config["IMAGE_VERSION"],
                        "environment": flask_app.config["APP_ENV"],
                    }
                ),
                200,
            )
        except Exception as exc:  # pragma: no cover - defensive runtime safeguard
            APP_UP.set(0)
            app_logger.error("Health check failed: %s", exc)
            return (
                jsonify(
                    {
                        "status": "unhealthy",
                        "storage": "error",
                        "hostname": socket.gethostname(),
                    }
                ),
                503,
            )

    @flask_app.route("/ready", methods=["GET"])
    def ready() -> tuple[Response, int]:
        try:
            counts = fetch_vote_counts(flask_app.config["VOTE_DB_PATH"])
            return (
                jsonify(
                    {
                        "status": "ready",
                        "votes_loaded": True,
                        "total_votes": counts["cats"] + counts["dogs"],
                        "hostname": socket.gethostname(),
                        "version": flask_app.config["APP_VERSION"],
                    }
                ),
                200,
            )
        except Exception as exc:  # pragma: no cover - defensive runtime safeguard
            app_logger.error("Readiness check failed: %s", exc)
            return jsonify({"status": "not_ready", "hostname": socket.gethostname()}), 503

    @flask_app.route("/version", methods=["GET"])
    def version() -> tuple[Response, int]:
        return (
            jsonify(
                {
                    "app_name": flask_app.config["APP_NAME"],
                    "version": flask_app.config["APP_VERSION"],
                    "image_version": flask_app.config["IMAGE_VERSION"],
                    "environment": flask_app.config["APP_ENV"],
                    "theme": flask_app.config["APP_THEME"],
                    "hostname": socket.gethostname(),
                }
            ),
            200,
        )

    @flask_app.route("/metrics", methods=["GET"])
    def metrics() -> Response:
        cpu_times = os.times()
        APP_PROCESS_CPU_SECONDS.set(round(cpu_times.user + cpu_times.system, 6))
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        rss_bytes = rss if sys.platform == "darwin" else rss * 1024
        APP_PROCESS_MEMORY_BYTES.set(rss_bytes)
        return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)

    return flask_app


def generate_health_report() -> str:
    """Run one-time configuration and datastore validation (used by Kubernetes Job)."""
    cfg = load_safe_config()
    required_keys = ["APP_NAME", "APP_ENV", "APP_VERSION", "APP_THEME", "LOG_LEVEL"]
    missing = [key for key in required_keys if not cfg.get(key)]
    db_secret_present = bool(os.getenv("DB_USERNAME") and os.getenv("DB_PASSWORD"))

    init_db(cfg["VOTE_DB_PATH"])
    counts = fetch_vote_counts(cfg["VOTE_DB_PATH"])

    report = {
        "report_type": "initial-config-and-health-validation",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "pod_hostname": socket.gethostname(),
        "config_valid": len(missing) == 0,
        "missing_keys": missing,
        "app_name": cfg["APP_NAME"],
        "app_env": cfg["APP_ENV"],
        "app_version": cfg["APP_VERSION"],
        "app_theme": cfg["APP_THEME"],
        "log_level": cfg["LOG_LEVEL"],
        "db_credentials_injected": db_secret_present,
        "datastore_status": "ok",
        "initial_vote_counts": counts,
    }
    if missing:
        raise RuntimeError(f"Missing required configuration keys: {missing}")
    return json.dumps(report, indent=2)


def run_maintenance(service_url: Optional[str] = None) -> str:
    """Run scheduled maintenance check and SQLite compaction (used by Kubernetes CronJob)."""
    cfg = load_safe_config()
    init_db(cfg["VOTE_DB_PATH"])
    with _DB_LOCK:
        conn = _get_db_connection(cfg["VOTE_DB_PATH"])
        try:
            conn.execute("VACUUM;")
            conn.commit()
        finally:
            conn.close()

    target_url = service_url or os.getenv("APP_SERVICE_URL", "http://cats-vs-dogs:5000")
    service_health = "skipped"
    service_results: Optional[Dict[str, Any]] = None

    for endpoint in ("/health", "/results"):
        url = f"{target_url.rstrip('/')}{endpoint}"
        try:
            with urllib.request.urlopen(url, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if endpoint == "/health":
                    service_health = data.get("status", "unknown")
                else:
                    service_results = {
                        "total": data.get("total"),
                        "cats": data.get("cats"),
                        "dogs": data.get("dogs"),
                        "served_by_pod": data.get("hostname"),
                    }
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            if endpoint == "/health":
                service_health = f"unreachable ({exc})"

    summary = {
        "task": "scheduled-maintenance",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "cronjob_pod": socket.gethostname(),
        "sqlite_vacuum": "completed",
        "service_url": target_url,
        "service_health": service_health,
        "service_results": service_results,
    }
    return json.dumps(summary, indent=2)


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
