#!/usr/bin/env python3
"""Cold start (ms) + RSS (MB) for notes stacks on the host. One process at a time."""

from __future__ import annotations

import http.client
import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PORT = 8080
URA = Path(os.environ.get("URA_BIN", str(Path(__file__).resolve().parents[3] / "bin" / "ura")))


def port_free() -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((HOST, PORT))
            return True
        except OSError:
            return False


def wait_health(timeout: float = 120.0) -> float:
    start = time.time()
    deadline = start + timeout
    while time.time() < deadline:
        try:
            conn = http.client.HTTPConnection(HOST, PORT, timeout=1)
            conn.request("GET", "/api/health")
            res = conn.getresponse()
            raw = res.read()
            conn.close()
            if res.status == 200:
                doc = json.loads(raw.decode())
                if doc.get("notes") == 50:
                    return (time.time() - start) * 1000.0
        except (OSError, json.JSONDecodeError, ValueError):
            time.sleep(0.05)
    raise SystemExit(f"health never ready on {PORT}")


def rss_mb(pid: int) -> float:
    # Prefer cgroup / process tree max: sum children RSS for JVM/node helpers.
    total = 0
    pids = {pid}
    try:
        kids = Path("/proc").iterdir()
        for entry in kids:
            if not entry.name.isdigit():
                continue
            try:
                stat = (entry / "stat").read_text().split()
                ppid = int(stat[3])
                if ppid in pids:
                    pids.add(int(entry.name))
            except (OSError, IndexError, ValueError):
                continue
    except OSError:
        pass
    for child in pids:
        try:
            for line in Path(f"/proc/{child}/status").read_text().splitlines():
                if line.startswith("VmRSS:"):
                    total += int(line.split()[1])
                    break
        except OSError:
            continue
    if total <= 0:
        raise SystemExit(f"no VmRSS for tree {pid}")
    return total / 1024.0


def warm() -> None:
    for _ in range(300):
        conn = http.client.HTTPConnection(HOST, PORT, timeout=2)
        conn.request("GET", "/api/notes")
        res = conn.getresponse()
        res.read()
        conn.close()
        if res.status >= 300:
            raise SystemExit(f"warm GET /api/notes -> {res.status}")
    time.sleep(0.4)


def stop_proc(proc: subprocess.Popen[bytes] | None) -> None:
    if proc is None or proc.poll() is not None:
        return
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        proc.wait(timeout=6)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait(timeout=2)


def run_stack(name: str, cwd: Path, cmd: list[str], env: dict[str, str] | None = None) -> dict[str, float]:
    if not port_free():
        raise SystemExit(f"port {PORT} is busy; free it before bench-extras")
    full_env = os.environ.copy()
    if env:
        full_env.update(env)
    print(f"  {name:<8} starting", flush=True)
    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        env=full_env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )
    try:
        startup_ms = wait_health()
        warm()
        memory_mb = rss_mb(proc.pid)
        print(f"  {name:<8} start {startup_ms:,.0f} ms   rss {memory_mb:,.1f} MB", flush=True)
        return {"startup_ms": round(startup_ms, 1), "memory_mb": round(memory_mb, 1)}
    except Exception:
        err = ""
        if proc.stderr is not None:
            try:
                err = proc.stderr.read().decode(errors="replace")[-3000:]
            except OSError:
                pass
        stop_proc(proc)
        raise SystemExit(f"{name} failed\n{err}")
    finally:
        stop_proc(proc)


def prepare_ura() -> Path:
    app_dir = ROOT / "ura"
    if not URA.exists():
        raise SystemExit(f"missing ura binary: {URA}")
    print("prepare Ura", flush=True)
    subprocess.run([str(URA), "install"], cwd=str(app_dir), check=True)
    subprocess.run([str(URA), "backend/app.ura", "--O2", "-o", "app"], cwd=str(app_dir), check=True)
    return app_dir


def go_env() -> dict[str, str]:
    env = os.environ.copy()
    for root in (
        "/goinfre/mhrima/tools/go1.23",
        "/goinfre/mhrima/tools/go",
        "/usr/local/go",
        "/usr/lib/go",
    ):
        if (Path(root) / "bin" / "go").exists():
            env["GOROOT"] = root
            env["PATH"] = f"{root}/bin:" + env.get("PATH", "")
            break
    return env


def prepare_go() -> Path:
    app_dir = ROOT / "go"
    print("prepare Go", flush=True)
    env = go_env()
    go_bin = str(Path(env["GOROOT"]) / "bin" / "go")
    subprocess.run([go_bin, "mod", "tidy"], cwd=str(app_dir), check=True, env=env)
    subprocess.run([go_bin, "build", "-o", "notes", "."], cwd=str(app_dir), check=True, env=env)
    return app_dir


def prepare_fastapi() -> Path:
    app_dir = ROOT / "fastapi"
    venv = app_dir / ".venv"
    py = venv / "bin" / "python"
    print("prepare FastAPI", flush=True)
    if not py.exists():
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
        subprocess.run([str(py), "-m", "pip", "install", "--upgrade", "pip"], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([str(py), "-m", "pip", "install", "-r", "requirements.txt"], cwd=str(app_dir), check=True)
    return app_dir


def prepare_express() -> Path:
    app_dir = ROOT / "express"
    print("prepare Express", flush=True)
    if not (app_dir / "node_modules").exists():
        subprocess.run(["npm", "install", "--omit=dev"], cwd=str(app_dir), check=True)
    return app_dir


def prepare_nest() -> Path:
    app_dir = ROOT / "nest"
    print("prepare NestJS", flush=True)
    if not (app_dir / "node_modules").exists():
        subprocess.run(["npm", "install"], cwd=str(app_dir), check=True)
    subprocess.run(["npm", "run", "build"], cwd=str(app_dir), check=True)
    return app_dir


def mvn_bin() -> str | None:
    for path in (
        "/goinfre/mhrima/tools/maven/bin/mvn",
        "mvn",
    ):
        if path == "mvn":
            got = subprocess.run(["bash", "-lc", "command -v mvn"], capture_output=True, text=True)
            return got.stdout.strip() if got.returncode == 0 else None
        if Path(path).exists():
            return path
    return None


def cargo_bin() -> str | None:
    for path in (
        "/goinfre/mhrima/tools/cargo/bin/cargo",
        str(Path.home() / ".cargo" / "bin" / "cargo"),
        "cargo",
    ):
        if path == "cargo":
            got = subprocess.run(["bash", "-lc", "command -v cargo"], capture_output=True, text=True)
            return got.stdout.strip() if got.returncode == 0 else None
        if Path(path).exists():
            return path
    return None


def prepare_spring() -> Path | None:
    app_dir = ROOT / "spring"
    print("prepare Spring", flush=True)
    mvn = mvn_bin()
    if not mvn:
        print("  skip Spring (mvn missing)", flush=True)
        return None
    env = os.environ.copy()
    preferred = [
        env.get("JAVA_HOME", ""),
        "/usr/lib/jvm/java-17-openjdk-amd64",
        "/usr/lib/jvm/java-1.17.0-openjdk-amd64",
        "/usr/lib/jvm/default-java",
    ]
    env["JAVA_HOME"] = next((p for p in preferred if p and Path(p).exists()), preferred[1])
    env["PATH"] = f"{env['JAVA_HOME']}/bin:" + env.get("PATH", "")
    subprocess.run([mvn, "-q", "-DskipTests", "package"], cwd=str(app_dir), check=True, env=env)
    jars = [j for j in (app_dir / "target").glob("*.jar") if "original" not in j.name]
    if not jars:
        print("  skip Spring (jar missing)", flush=True)
        return None
    return app_dir


def prepare_rust() -> Path | None:
    app_dir = ROOT / "rust"
    print("prepare Rust", flush=True)
    cargo = cargo_bin()
    if not cargo:
        print("  skip Rust (cargo missing)", flush=True)
        return None
    env = os.environ.copy()
    env["CARGO_HOME"] = env.get("CARGO_HOME") or "/goinfre/mhrima/tools/cargo"
    env["RUSTUP_HOME"] = env.get("RUSTUP_HOME") or "/goinfre/mhrima/tools/rustup"
    env["PATH"] = f"{Path(cargo).parent}:{env.get('PATH', '')}"
    subprocess.run(
        [cargo, "build", "--release", "--target-dir", str(app_dir / "target")],
        cwd=str(app_dir),
        check=True,
        env=env,
    )
    return app_dir


def merge_results(extras: dict[str, dict[str, float]]) -> None:
    path = ROOT / "results.json"
    doc = json.loads(path.read_text()) if path.exists() else {}
    doc["startup_ms"] = {name: row["startup_ms"] for name, row in extras.items()}
    doc["memory_mb"] = {name: row["memory_mb"] for name, row in extras.items()}
    path.write_text(json.dumps(doc, indent=2) + "\n")
    print("wrote results.json startup_ms + memory_mb", flush=True)


def main() -> int:
    sys.stdout.reconfigure(line_buffering=True)
    print("Notes extras · host cold start + RSS")
    print(f"Listening checks use {HOST}:{PORT}. One stack at a time.\n")
    if not port_free():
        raise SystemExit(f"port {PORT} busy")

    extras: dict[str, dict[str, float]] = {}

    def attempt(name: str, fn) -> None:
        try:
            extras[name] = fn()
        except Exception as err:
            print(f"  skip {name}: {err}", flush=True)

    attempt("Ura", lambda: run_stack("Ura", prepare_ura(), ["./app"]))
    attempt("Go", lambda: run_stack("Go", prepare_go(), ["./notes"]))
    attempt(
        "FastAPI",
        lambda: run_stack(
            "FastAPI",
            prepare_fastapi(),
            [
                str((ROOT / "fastapi" / ".venv" / "bin" / "uvicorn")),
                "app:app",
                "--host",
                "0.0.0.0",
                "--port",
                str(PORT),
                "--log-level",
                "warning",
                "--no-access-log",
            ],
        ),
    )
    attempt("Express", lambda: run_stack("Express", prepare_express(), ["node", "server.js"]))
    attempt("NestJS", lambda: run_stack("NestJS", prepare_nest(), ["node", "dist/main.js"]))
    def run_spring() -> dict[str, float]:
        app_dir = prepare_spring()
        if app_dir is None:
            raise SystemExit("spring unavailable")
        jar = [j for j in (app_dir / "target").glob("*.jar") if "original" not in j.name][0]
        return run_stack("Spring", app_dir, ["java", "-jar", str(jar)])

    def run_rust() -> dict[str, float]:
        app_dir = prepare_rust()
        if app_dir is None:
            raise SystemExit("rust unavailable")
        binary = next(
            p
            for p in (app_dir / "target" / "release").iterdir()
            if p.is_file() and os.access(p, os.X_OK) and p.name not in {"build", "deps", "examples", "incremental"}
        )
        return run_stack("Rust", app_dir, [str(binary)])

    attempt("Spring", run_spring)
    attempt("Rust", run_rust)

    if not extras:
        raise SystemExit("no stacks measured")
    merge_results(extras)
    print("\nDone")
    for name, row in extras.items():
        print(f"  {name:<8} {row['startup_ms']:>8.1f} ms   {row['memory_mb']:>7.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
