"""
Production WSGI Entrypoint & Graceful Shutdown Runner for GraphShield v4.0.

Usage:
  - Linux / Docker:  gunicorn --workers 4 --threads 4 --bind 0.0.0.0:5000 wsgi:app
  - Windows / CLI:   python wsgi.py   (uses Waitress if installed, else multi-threaded WSGI server)
"""

from __future__ import annotations

import signal
import sys
from typing import Optional

from flask import Flask
from werkzeug.serving import make_server

from app import app, create_app
from graphshield.config import GraphShieldConfig
from graphshield.logging_utils import configure_json_logger, log_event


def run_server(flask_app: Optional[Flask] = None) -> None:
    application = flask_app if flask_app is not None else app
    cfg: GraphShieldConfig = application.extensions["graphshield"]["config"]
    logger = configure_json_logger("graphshield.wsgi", level=cfg.log_level)

    log_event(
        logger,
        "INFO",
        "server_starting",
        host=cfg.host,
        port=cfg.port,
        env=cfg.env,
        db_path=cfg.db_path,
        strict_auth=cfg.strict_auth,
    )
    print("=" * 72)
    print(f"  GRAPHIELD v4.0 PRODUCTION ENGINE  |  http://127.0.0.1:{cfg.port}")
    print(f"  Swagger OpenAPI 3.1 Docs:            http://127.0.0.1:{cfg.port}/api/docs")
    print(f"  Prometheus Metrics:                  http://127.0.0.1:{cfg.port}/metrics")
    print(f"  Readiness Probe:                     http://127.0.0.1:{cfg.port}/readyz")
    print("  Security: AES-256-GCM Vault · SHA-256 Audit Chain · HS256 JWT RBAC")
    print("=" * 72)

    try:
        from waitress import serve  # type: ignore

        serve(application, host=cfg.host, port=cfg.port, threads=8)
        return
    except ImportError:
        pass

    server = make_server(cfg.host, cfg.port, application, threaded=True)

    def _graceful_shutdown(signum, _frame):
        log_event(logger, "INFO", "server_shutting_down", signal=signum)
        server.shutdown()
        application.extensions["graphshield"]["storage"].close()
        sys.exit(0)

    signal.signal(signal.SIGINT, _graceful_shutdown)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _graceful_shutdown)

    server.serve_forever()


if __name__ == "__main__":
    run_server(create_app())
