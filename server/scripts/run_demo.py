"""Cross-platform local service runner for `make demo`.

Starts all local services together in a single terminal and cleans up the full
process tree on Ctrl+C across Windows, macOS, and Linux:
  1. FastAPI backend API   (http://localhost:8000, docs at /docs)
  2. React + Vite frontend (http://localhost:3000)
  3. MLflow Tracking UI    (http://localhost:5001, if mlflow is available)
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
SERVER_DIR = ROOT_DIR / "server"
MLFLOW_DIR = SERVER_DIR / "outputs" / "mlflow"

IS_WINDOWS = os.name == "nt"


def _resolve_npm() -> str | None:
    if IS_WINDOWS:
        return shutil.which("npm.cmd") or shutil.which("npm")
    return shutil.which("npm")


def _port_in_use(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.3)
        return sock.connect_ex((host, port)) == 0


def _preflight(api_port: int, web_port: int, mlflow_port: int, enable_mlflow: bool) -> tuple[str, bool]:
    missing_py = [
        pkg for pkg in ("fastapi", "uvicorn", "slowapi") if importlib.util.find_spec(pkg) is None
    ]
    if missing_py:
        print(
            f"[demo] Missing Python packages: {', '.join(missing_py)}.\n"
            "[demo] Run 'make install' first to install backend dependencies.",
            file=sys.stderr,
        )
        sys.exit(1)

    npm_bin = _resolve_npm()
    if not npm_bin:
        print(
            "[demo] 'npm' was not found on PATH. Install Node.js (>= 20) and run 'make install'.",
            file=sys.stderr,
        )
        sys.exit(1)

    if not (ROOT_DIR / "node_modules").exists():
        print(
            "[demo] Frontend dependencies (node_modules) not found.\n"
            "[demo] Run 'make install' first.",
            file=sys.stderr,
        )
        sys.exit(1)

    for label, port in (("FastAPI backend", api_port), ("Vite frontend", web_port)):
        if _port_in_use(port):
            print(
                f"[demo] Port {port} ({label}) is already in use. Stop the existing process or override the port.",
                file=sys.stderr,
            )
            sys.exit(1)

    run_mlflow = enable_mlflow and importlib.util.find_spec("mlflow") is not None and MLFLOW_DIR.exists()
    if run_mlflow and _port_in_use(mlflow_port):
        print(
            f"[demo] Warning: Port {mlflow_port} is already in use; skipping MLflow UI.",
            file=sys.stderr,
        )
        run_mlflow = False

    return npm_bin, run_mlflow


def _stream_output(proc: subprocess.Popen[str], prefix: str) -> None:
    if proc.stdout is None:
        return
    try:
        for line in proc.stdout:
            text = line.rstrip("\r\n")
            if text:
                print(f"[{prefix}] {text}", flush=True)
    except (OSError, ValueError):
        pass


def _spawn(cmd: list[str], cwd: Path, env: dict[str, str]) -> subprocess.Popen[str]:
    kwargs: dict[str, object] = {
        "cwd": str(cwd),
        "env": env,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "bufsize": 1,
    }
    if IS_WINDOWS:
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    return subprocess.Popen(cmd, **kwargs)  # type: ignore[arg-type]


def _terminate_tree(proc: subprocess.Popen[str]) -> None:
    if proc.poll() is not None:
        return
    try:
        if IS_WINDOWS:
            subprocess.run(
                ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        else:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        try:
            proc.kill()
        except OSError:
            pass


def _wait_ready(urls: list[tuple[str, str]], procs: list[tuple[str, subprocess.Popen[str], bool]], timeout: float = 30.0) -> None:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    deadline = time.monotonic() + timeout
    pending = dict(urls)
    while pending and time.monotonic() < deadline:
        for _name, proc, required in procs:
            if required and proc.poll() is not None:
                return
        for name, url in list(pending.items()):
            try:
                with opener.open(url, timeout=3.0) as resp:
                    if resp.status < 500:
                        pending.pop(name, None)
            except (urllib.error.URLError, OSError, ValueError):
                pass
        if pending:
            time.sleep(0.5)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run all IPL Winner Prediction services locally.")
    parser.add_argument("--api-port", type=int, default=int(os.getenv("BACKEND_PORT", "8000")))
    parser.add_argument("--web-port", type=int, default=int(os.getenv("FRONTEND_PORT", "3000")))
    parser.add_argument("--mlflow-port", type=int, default=int(os.getenv("MLFLOW_PORT", "5001")))
    parser.add_argument("--no-mlflow", action="store_true", help="Skip starting MLflow UI.")
    args = parser.parse_args()

    npm_bin, run_mlflow = _preflight(
        args.api_port, args.web_port, args.mlflow_port, not args.no_mlflow
    )

    base_env = os.environ.copy()
    base_env.setdefault("PYTHONUNBUFFERED", "1")
    base_env.setdefault("DB_ENGINE", "sqlite")

    services: list[tuple[str, subprocess.Popen[str], bool]] = []

    api_cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "server:app",
        "--host",
        "0.0.0.0",
        "--port",
        str(args.api_port),
        "--reload",
    ]
    services.append(("api", _spawn(api_cmd, SERVER_DIR, base_env), True))

    web_cmd = [npm_bin, "run", "dev", "--", "--port", str(args.web_port)]
    services.append(("web", _spawn(web_cmd, ROOT_DIR, base_env), True))

    if run_mlflow:
        mlflow_env = base_env.copy()
        mlflow_env["MLFLOW_ALLOW_FILE_STORE"] = "true"
        tracking_uri = MLFLOW_DIR.resolve().as_uri()
        mlflow_cmd = [
            sys.executable,
            "-m",
            "mlflow",
            "ui",
            "--backend-store-uri",
            tracking_uri,
            "--host",
            "127.0.0.1",
            "--port",
            str(args.mlflow_port),
        ]
        services.append(("mlflow", _spawn(mlflow_cmd, SERVER_DIR, mlflow_env), False))

    for name, proc, _ in services:
        t = threading.Thread(target=_stream_output, args=(proc, name), daemon=True)
        t.start()

    stop_event = threading.Event()

    def _handle_signal(_signum: int, _frame: object) -> None:
        stop_event.set()

    signal.signal(signal.SIGINT, _handle_signal)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handle_signal)

    ready_urls = [
        ("api", f"http://localhost:{args.api_port}/"),
        ("web", f"http://localhost:{args.web_port}/"),
    ]
    _wait_ready(ready_urls, services)

    if not stop_event.is_set():
        print("\n============================================================", flush=True)
        print("  IPL Winner Prediction — Local Demo Services Running", flush=True)
        print(f"  Dashboard : http://localhost:{args.web_port}", flush=True)
        print(f"  API Docs  : http://localhost:{args.api_port}/docs", flush=True)
        if run_mlflow:
            print(f"  MLflow UI : http://localhost:{args.mlflow_port}", flush=True)
        print("  Press Ctrl+C to stop all services.", flush=True)
        print("============================================================\n", flush=True)

    exit_code = 0
    try:
        while not stop_event.is_set():
            for name, proc, required in services:
                rc = proc.poll()
                if rc is not None and required:
                    print(f"[demo] Service '{name}' exited with code {rc}. Stopping all services...", file=sys.stderr)
                    exit_code = rc if rc != 0 else 1
                    stop_event.set()
                    break
            time.sleep(0.4)
    except KeyboardInterrupt:
        pass
    finally:
        print("\n[demo] Shutting down services...", flush=True)
        for _, proc, _ in reversed(services):
            _terminate_tree(proc)

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
