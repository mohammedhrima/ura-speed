#!/usr/bin/env python3
"""Compare the FastAPI and Ura notes apps on the same routes."""

from __future__ import annotations

import http.client
import json
import os
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FAST = ("127.0.0.1", 18081)
URA = ("127.0.0.1", 18082)
SECONDS = 3.0
ROUTES = [
    ("GET", "/api/health", None),
    ("GET", "/api/notes", None),
    ("GET", "/api/notes/1", None),
    ("POST", "/api/notes", json.dumps({"title": "Bench", "body": "Speed"})),
]


def wait_up(host: str, port: int) -> None:
    deadline = time.time() + 15
    while time.time() < deadline:
        try:
            conn = http.client.HTTPConnection(host, port, timeout=1)
            conn.request("GET", "/api/health")
            res = conn.getresponse()
            res.read()
            conn.close()
            if res.status == 200:
                return
        except OSError:
            time.sleep(0.1)
    raise SystemExit(f"{host}:{port} did not start")


def hit(host: str, port: int, method: str, path: str, body: str | None) -> int:
    conn = http.client.HTTPConnection(host, port, timeout=5)
    headers = {"Connection": "keep-alive"}
    payload = None
    if body is not None:
        payload = body.encode()
        headers["Content-Type"] = "application/json"
    conn.request(method, path, body=payload, headers=headers)
    res = conn.getresponse()
    res.read()
    status = res.status
    conn.close()
    return status


def run_load(host: str, port: int, method: str, path: str, body: str | None, workers: int) -> dict:
    stop = time.time() + SECONDS
    ok = 0
    fail = 0

    def worker() -> tuple[int, int]:
        local_ok = 0
        local_fail = 0
        conn = http.client.HTTPConnection(host, port, timeout=5)
        headers = {"Connection": "keep-alive"}
        payload = None
        if body is not None:
            payload = body.encode()
            headers["Content-Type"] = "application/json"
        while time.time() < stop:
            try:
                conn.request(method, path, body=payload, headers=headers)
                res = conn.getresponse()
                res.read()
                if 200 <= res.status < 300:
                    local_ok += 1
                else:
                    local_fail += 1
            except OSError:
                local_fail += 1
                try:
                    conn.close()
                except OSError:
                    pass
                conn = http.client.HTTPConnection(host, port, timeout=5)
        conn.close()
        return local_ok, local_fail

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(worker) for _ in range(workers)]
        for fut in futs:
            a, b = fut.result()
            ok += a
            fail += b
    rps = ok / SECONDS
    return {"ok": ok, "fail": fail, "rps": rps}


def start_fastapi() -> subprocess.Popen:
    env = os.environ.copy()
    log = open(ROOT / "fastapi" / "server.log", "w")
    return subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app:app",
            "--host",
            "127.0.0.1",
            "--port",
            "18081",
            "--log-level",
            "warning",
            "--no-access-log",
        ],
        cwd=ROOT / "fastapi",
        stdout=log,
        stderr=log,
        env=env,
    )


def start_ura() -> subprocess.Popen:
    env = os.environ.copy()
    native = str(ROOT / "ura" / "native")
    env["LD_LIBRARY_PATH"] = native + (":" + env["LD_LIBRARY_PATH"] if env.get("LD_LIBRARY_PATH") else "")
    log = open(ROOT / "ura" / "server.log", "w")
    return subprocess.Popen(
        [str(ROOT / "ura" / "app")],
        cwd=ROOT / "ura",
        stdout=log,
        stderr=log,
        env=env,
    )


def stop(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    proc.send_signal(signal.SIGTERM)
    try:
        proc.wait(timeout=3)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=3)


def smoke(host: str, port: int, name: str) -> None:
    for method, path, body in ROUTES:
        conn = http.client.HTTPConnection(host, port, timeout=5)
        headers = {"Connection": "close"}
        payload = None
        if body is not None:
            payload = body.encode()
            headers["Content-Type"] = "application/json"
        conn.request(method, path, body=payload, headers=headers)
        res = conn.getresponse()
        raw = res.read()
        status = res.status
        conn.close()
        if status >= 300:
            raise SystemExit(f"{name} {method} {path} -> {status}")
        if path == "/api/notes" and method == "POST":
            doc = json.loads(raw.decode())
            if not doc.get("id"):
                raise SystemExit(f"{name} POST /api/notes missing id: {raw!r}")


def wipe_db() -> None:
    for db in (ROOT / "fastapi" / "notes.db", ROOT / "ura" / "database" / "notes.db"):
        if db.exists():
            db.unlink()


def boot() -> tuple[subprocess.Popen, subprocess.Popen]:
    wipe_db()
    fast = start_fastapi()
    ura = start_ura()
    wait_up(*FAST)
    wait_up(*URA)
    return fast, ura


def main() -> int:
    fast, ura = boot()
    try:
        smoke(*FAST, "fastapi")
        smoke(*URA, "ura")
    finally:
        stop(fast)
        stop(ura)

    print(f"{'route':<22} {'clients':>7} {'fastapi':>10} {'ura':>10} {'winner':>8}")
    for workers in (1, 16):
        for method, path, body in ROUTES:
            fast, ura = boot()
            try:
                label = f"{method} {path}"
                a = run_load(*FAST, method, path, body, workers)
                b = run_load(*URA, method, path, body, workers)
                winner = "ura" if b["rps"] > a["rps"] else "fastapi"
                if a["fail"] or b["fail"]:
                    winner += f" fail f{a['fail']}/u{b['fail']}"
                print(
                    f"{label:<22} {workers:7d} {a['rps']:10.0f} {b['rps']:10.0f} {winner:>8}"
                )
            finally:
                stop(fast)
                stop(ura)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
