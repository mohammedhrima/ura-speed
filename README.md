# Speed

Same HTTP + SQLite notes app in **Ura**, FastAPI, Express, NestJS, Spring, Go, and Rust.

Website charts use:

1. **Throughput (req/s)** — Docker load, 16 clients
2. **Cold start (ms)** — host process, lower is better
3. **Memory (MB)** — host RSS after warm-up, lower is better

## Workloads

| Name on site | Route | What it measures |
| --- | --- | --- |
| JSON reply | `GET /api/health` | Small JSON response |
| Read one row | `GET /api/notes/:id` | One SQLite row → JSON |
| Read 50 rows | `GET /api/notes` | Fifty rows → JSON |
| Write one row | `POST /api/notes` | Insert one row → JSON |
| Cold start | process → health ready | Time until `/api/health` reports 50 notes |
| Memory | RSS after list warm-up | Resident set size in MB |

## Throughput (Docker)

```
python3 bench-docker.py
```

Rules:

- One container at a time
- `--memory 2g`
- Host `18090` → container `8080`
- SQLite WAL, `synchronous=NORMAL`, `busy_timeout=5000`
- 50 seed notes; wait until `/api/health` reports `notes == 50`
- 3 seconds of keep-alive traffic
- Clients: 1 and 16
- Higher req/s is better

### Chart data (16 clients, req/s)

| Workload | Ura | FastAPI | Express | NestJS | Spring | Go | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| JSON reply | 13,487 | 1,496 | 11,944 | 9,936 | 4,926 | 13,575 | 16,328 |
| Read one row | 13,776 | 1,303 | 11,999 | 8,850 | 5,310 | 14,474 | 16,327 |
| Read 50 rows | 11,766 | 628 | 10,143 | 5,167 | 3,673 | 12,731 | 15,572 |
| Write one row | 10,224 | 874 | 8,400 | 4,367 | 4,098 | 8,796 | 9,851 |

Failed requests on every stack: **0**.

### Chart data (1 client, req/s)

| Workload | Ura | FastAPI | Express | NestJS | Spring | Go | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| JSON reply | 9,000 | 1,477 | 7,998 | 5,601 | 1,997 | 12,124 | 13,445 |
| Read one row | 8,378 | 1,277 | 7,677 | 5,265 | 2,146 | 12,518 | 14,330 |
| Read 50 rows | 2,902 | 1,042 | 6,395 | 3,567 | 1,390 | 8,353 | 11,419 |
| Write one row | 6,750 | 932 | 5,308 | 2,756 | 2,122 | 9,105 | 9,935 |

## Cold start + memory (host)

```
python3 bench-extras.py
```

One process at a time on port `8080`. Waits until `/api/health` reports 50 notes, warms with list reads, then records RSS.

### Chart data

| Metric | Ura | FastAPI | Express | NestJS | Spring | Go | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cold start (ms) | 52 | 412 | 106 | 307 | 4,014 | 52 | 52 |
| Memory (MB) | 8.4 | 68.1 | 76.9 | 129.4 | 317.7 | 12.1 | 4.4 |

## Older host throughput path

```
python3 bench.py
```

FastAPI on `18081`, Ura on `18082`.

## Website sync

Keep `results.json`, this README, and `projects/apps/website/src/services/bench.ts` aligned after a new run.

## Ura

- Compiler: [uranest/ura](https://github.com/uranest/ura)
- Site: [uranest.github.io/website](https://uranest.github.io/website)
- Repos: [github.com/uranest](https://github.com/uranest)
