# Notes API Docker bench

Every stack ran in its own container, one at a time, with 2 GB RAM.
Same notes API, 50 seed notes, SQLite WAL, 3 seconds of keep-alive traffic.
Numbers are successful requests per second. Higher is better.

## 1 client

| Route | Ura | FastAPI | Express | NestJS | Spring | Go | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GET /api/health | 9,000 | 1,477 | 7,998 | 5,601 | 1,997 | 12,124 | 13,445 |
| GET /api/notes | 2,902 | 1,042 | 6,395 | 3,567 | 1,390 | 8,353 | 11,419 |
| GET /api/notes/1 | 8,378 | 1,277 | 7,677 | 5,265 | 2,146 | 12,518 | 14,330 |
| POST /api/notes | 6,750 | 932 | 5,308 | 2,756 | 2,122 | 9,105 | 9,935 |

Ura compared with each stack (`x` is how many times faster, `%` is the change):

| Route | FastAPI | Express | NestJS | Spring | Go | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GET /api/health | 6.1x (+509%) | 1.1x (+13%) | 1.6x (+61%) | 4.5x (+351%) | 0.7x (-26%) | 0.7x (-33%) |
| GET /api/notes | 2.8x (+178%) | 0.5x (-55%) | 0.8x (-19%) | 2.1x (+109%) | 0.3x (-65%) | 0.3x (-75%) |
| GET /api/notes/1 | 6.6x (+556%) | 1.1x (+9%) | 1.6x (+59%) | 3.9x (+290%) | 0.7x (-33%) | 0.6x (-42%) |
| POST /api/notes | 7.2x (+624%) | 1.3x (+27%) | 2.4x (+145%) | 3.2x (+218%) | 0.7x (-26%) | 0.7x (-32%) |

## 16 clients

| Route | Ura | FastAPI | Express | NestJS | Spring | Go | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GET /api/health | 13,487 | 1,496 | 11,944 | 9,936 | 4,926 | 13,575 | 16,328 |
| GET /api/notes | 11,766 | 628 | 10,143 | 5,167 | 3,673 | 12,731 | 15,572 |
| GET /api/notes/1 | 13,776 | 1,303 | 11,999 | 8,850 | 5,310 | 14,474 | 16,327 |
| POST /api/notes | 10,224 | 874 | 8,400 | 4,367 | 4,098 | 8,796 | 9,851 |

Ura compared with each stack (`x` is how many times faster, `%` is the change):

| Route | FastAPI | Express | NestJS | Spring | Go | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GET /api/health | 9.0x (+802%) | 1.1x (+13%) | 1.4x (+36%) | 2.7x (+174%) | 1.0x (-1%) | 0.8x (-17%) |
| GET /api/notes | 18.7x (+1773%) | 1.2x (+16%) | 2.3x (+128%) | 3.2x (+220%) | 0.9x (-8%) | 0.8x (-24%) |
| GET /api/notes/1 | 10.6x (+957%) | 1.1x (+15%) | 1.6x (+56%) | 2.6x (+159%) | 1.0x (-5%) | 0.8x (-16%) |
| POST /api/notes | 11.7x (+1069%) | 1.2x (+22%) | 2.3x (+134%) | 2.5x (+149%) | 1.2x (+16%) | 1.0x (+4%) |

Failed requests: Ura 0, FastAPI 0, Express 0, NestJS 0, Spring 0, Go 0, Rust 0.

## Cold start + memory (host)

One process at a time on port 8080. Lower is better.

| Metric | Ura | FastAPI | Express | NestJS | Spring | Go | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cold start (ms) | 52 | 412 | 106 | 307 | 4,014 | 52 | 52 |
| Memory (MB) | 8.4 | 68.1 | 76.9 | 129.4 | 317.7 | 12.1 | 4.4 |

