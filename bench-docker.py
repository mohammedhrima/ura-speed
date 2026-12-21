#!/usr/bin/env python3
"""Bench the notes API in Docker, one stack at a time."""

from __future__ import annotations

import http.client
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PORT = 18090
SECONDS = 3.0
NAME = "notes-bench"
STACKS = [
    ("Ura", "notes-ura"),
    ("FastAPI", "notes-fastapi"),
    ("Express", "notes-express"),
    ("NestJS", "notes-nest"),
    ("Spring", "notes-spring"),
    ("Go", "notes-go"),
    ("Rust", "notes-rust"),
]
ROUTES = [
    ("GET", "/api/health", None),
    ("GET", "/api/notes", None),
    ("GET", "/api/notes/1", None),
    ("POST", "/api/notes", json.dumps({"title": "Bench", "body": "Speed"})),
]
CLIENTS = (1, 16)


def stop() -> None:
    subprocess.run(["docker", "rm", "-f", NAME], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def start(image: str) -> None:
    stop()
    subprocess.run(
        [
            "docker",
            "run",
            "-d",
            "--name",
            NAME,
            "--memory",
            "2g",
            "-p",
            f"{PORT}:8080",
            image,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
    )


def wait_up(timeout: float = 90.0) -> None:
    deadline = time.time() + timeout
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
                    return
        except (OSError, json.JSONDecodeError, ValueError):
            time.sleep(0.2)
    logs = subprocess.run(["docker", "logs", NAME], capture_output=True, text=True)
    raise SystemExit(f"{NAME} did not start\n{logs.stdout}\n{logs.stderr}")


def smoke(name: str) -> None:
    for method, path, body in ROUTES:
        conn = http.client.HTTPConnection(HOST, PORT, timeout=5)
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
            raise SystemExit(f"{name} {method} {path} -> {status} {raw!r}")
        if path == "/api/notes" and method == "POST":
            doc = json.loads(raw.decode())
            if not doc.get("id"):
                raise SystemExit(f"{name} POST missing id: {raw!r}")


def run_load(method: str, path: str, body: str | None, workers: int) -> dict:
    stop_at = time.time() + SECONDS
    ok = 0
    fail = 0

    def worker() -> tuple[int, int]:
        local_ok = 0
        local_fail = 0
        conn = http.client.HTTPConnection(HOST, PORT, timeout=5)
        headers = {"Connection": "keep-alive"}
        payload = None
        if body is not None:
            payload = body.encode()
            headers["Content-Type"] = "application/json"
        while time.time() < stop_at:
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
                conn = http.client.HTTPConnection(HOST, PORT, timeout=5)
        conn.close()
        return local_ok, local_fail

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(worker) for _ in range(workers)]
        for fut in futs:
            a, b = fut.result()
            ok += a
            fail += b
    return {"ok": ok, "fail": fail, "rps": ok / SECONDS}


def fmt_rps(value: float) -> str:
    return f"{value:,.0f}"


def fmt_times(ura: float, other: float) -> str:
    if other <= 0:
        return "n/a"
    return f"{ura / other:.1f}x"


def fmt_pct(ura: float, other: float) -> str:
    if other <= 0:
        return "n/a"
    delta = (ura / other - 1.0) * 100.0
    sign = "+" if delta >= 0 else ""
    return f"{sign}{delta:.0f}%"


def route_label(method: str, path: str) -> str:
    return f"{method} {path}"


def key_for(method: str, path: str, workers: int) -> str:
    return f"{route_label(method, path)}  ·  {workers} client" + ("s" if workers != 1 else "")


def print_banner() -> None:
    print("Notes API  ·  Docker bench")
    print("Every stack runs in its own container, one at a time.")
    print("Same image limits: 2 GB RAM, port 8080 inside, 18090 on the host.")
    print("Same API, 50 seed notes, SQLite WAL, 3 seconds of keep-alive traffic.")
    print()


def print_table(title: str, rows: list[list[str]], headers: list[str]) -> None:
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))
    print(title)
    line = "  ".join(h.ljust(widths[i]) if i == 0 else h.rjust(widths[i]) for i, h in enumerate(headers))
    print(line)
    print("  ".join("-" * w for w in widths))
    for row in rows:
        print("  ".join(cell.ljust(widths[i]) if i == 0 else cell.rjust(widths[i]) for i, cell in enumerate(row)))
    print()


def write_markdown(results: dict, fails: dict) -> str:
    names = [name for name, _ in STACKS]
    lines = [
        "# Notes API Docker bench",
        "",
        "Every stack ran in its own container, one at a time, with 2 GB RAM.",
        "Same notes API, 50 seed notes, SQLite WAL, 3 seconds of keep-alive traffic.",
        "Numbers are successful requests per second. Higher is better.",
        "",
    ]
    for workers in CLIENTS:
        lines.append(f"## {workers} client" + ("s" if workers != 1 else ""))
        lines.append("")
        header = "| Route | " + " | ".join(names) + " |"
        sep = "| --- | " + " | ".join("---:" for _ in names) + " |"
        lines.append(header)
        lines.append(sep)
        for method, path, _ in ROUTES:
            key = key_for(method, path, workers)
            cells = [fmt_rps(results[name][key]) for name in names]
            lines.append("| " + route_label(method, path) + " | " + " | ".join(cells) + " |")
        lines.append("")
        lines.append("Ura compared with each stack (`x` is how many times faster, `%` is the change):")
        lines.append("")
        others = [name for name in names if name != "Ura"]
        lines.append("| Route | " + " | ".join(others) + " |")
        lines.append("| --- | " + " | ".join("---:" for _ in others) + " |")
        for method, path, _ in ROUTES:
            key = key_for(method, path, workers)
            ura = results["Ura"][key]
            cells = [f"{fmt_times(ura, results[name][key])} ({fmt_pct(ura, results[name][key])})" for name in others]
            lines.append("| " + route_label(method, path) + " | " + " | ".join(cells) + " |")
        lines.append("")
    fail_bits = [f"{name} {fails[name]}" for name in names]
    lines.append("Failed requests: " + ", ".join(fail_bits) + ".")
    lines.append("")
    return "\n".join(lines)


def print_report(results: dict, fails: dict) -> None:
    names = [name for name, _ in STACKS]
    print()
    print("Requests per second  ·  higher is better")
    print()
    for workers in CLIENTS:
        rows = []
        for method, path, _ in ROUTES:
            key = key_for(method, path, workers)
            rows.append([route_label(method, path)] + [fmt_rps(results[name][key]) for name in names])
        print_table(f"{workers} client" + ("s" if workers != 1 else ""), rows, ["Route"] + names)

        others = [name for name in names if name != "Ura"]
        cmp_rows = []
        for method, path, _ in ROUTES:
            key = key_for(method, path, workers)
            ura = results["Ura"][key]
            cmp_rows.append(
                [route_label(method, path)]
                + [f"{fmt_times(ura, results[name][key])} {fmt_pct(ura, results[name][key])}" for name in others]
            )
        print_table(
            f"Ura vs others  ·  {workers} client" + ("s" if workers != 1 else ""),
            cmp_rows,
            ["Route"] + others,
        )

    print("Failed requests")
    for name in names:
        print(f"  {name:<8} {fails[name]}")
    print()


def main() -> int:
    sys.stdout.reconfigure(line_buffering=True)
    print_banner()

    results: dict[str, dict[str, float]] = {name: {} for name, _ in STACKS}
    fails: dict[str, int] = {name: 0 for name, _ in STACKS}

    print("Smoke test")
    for name, image in STACKS:
        print(f"  {name:<8} starting", end="", flush=True)
        start(image)
        try:
            wait_up()
            smoke(name)
            print("  ok")
        finally:
            stop()
    print()

    total = len(CLIENTS) * len(ROUTES) * len(STACKS)
    done = 0
    print("Load test")
    for workers in CLIENTS:
        for method, path, body in ROUTES:
            key = key_for(method, path, workers)
            for name, image in STACKS:
                done += 1
                print(
                    f"  {done:2d}/{total}  {name:<8}  {workers:2d} client"
                    f"{'s' if workers != 1 else ' '}  {route_label(method, path):<16}",
                    end="",
                    flush=True,
                )
                start(image)
                try:
                    wait_up()
                    got = run_load(method, path, body, workers)
                finally:
                    stop()
                results[name][key] = got["rps"]
                fails[name] += got["fail"]
                extra = f"  fail {got['fail']}" if got["fail"] else ""
                print(f"  {fmt_rps(got['rps']):>8} req/s{extra}")

    print_report(results, fails)
    (ROOT / "results.json").write_text(json.dumps({"rps": results, "fail": fails}, indent=2) + "\n")
    (ROOT / "results.md").write_text(write_markdown(results, fails))
    print("Wrote results.md and results.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
