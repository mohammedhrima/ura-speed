# Notes API Docker bench

Every stack ran in its own container, one at a time, with 2 GB RAM.
Same notes API, 50 seed notes, SQLite WAL, 3 seconds of keep-alive traffic.
Numbers are successful requests per second. Higher is better.

## 1 client

| Route | Ura | FastAPI | Express | NestJS | Spring | Go | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GET /api/health | 5,486 | 1,166 | 4,234 | 3,015 | 543 | 7,122 | 8,828 |
| GET /api/notes | 1,679 | 733 | 3,068 | 1,761 | 321 | 4,830 | 7,221 |
| GET /api/notes/1 | 5,808 | 1,036 | 3,811 | 2,609 | 505 | 6,733 | 8,656 |
| POST /api/notes | 4,343 | 666 | 2,489 | 1,302 | 376 | 5,080 | 6,337 |

Ura compared with each stack (`x` is how many times faster, `%` is the change):

| Route | FastAPI | Express | NestJS | Spring | Go | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GET /api/health | 4.7x (+371%) | 1.3x (+30%) | 1.8x (+82%) | 10.1x (+911%) | 0.8x (-23%) | 0.6x (-38%) |
| GET /api/notes | 2.3x (+129%) | 0.5x (-45%) | 1.0x (-5%) | 5.2x (+424%) | 0.3x (-65%) | 0.2x (-77%) |
| GET /api/notes/1 | 5.6x (+461%) | 1.5x (+52%) | 2.2x (+123%) | 11.5x (+1049%) | 0.9x (-14%) | 0.7x (-33%) |
| POST /api/notes | 6.5x (+552%) | 1.7x (+75%) | 3.3x (+234%) | 11.5x (+1054%) | 0.9x (-14%) | 0.7x (-31%) |

## 16 clients

| Route | Ura | FastAPI | Express | NestJS | Spring | Go | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GET /api/health | 8,462 | 1,273 | 6,208 | 4,614 | 1,798 | 10,168 | 11,226 |
| GET /api/notes | 5,042 | 496 | 4,125 | 1,661 | 960 | 8,474 | 10,455 |
| GET /api/notes/1 | 9,484 | 1,166 | 6,712 | 4,526 | 1,609 | 10,020 | 10,812 |
| POST /api/notes | 7,114 | 763 | 4,274 | 2,411 | 1,148 | 7,159 | 8,097 |

Ura compared with each stack (`x` is how many times faster, `%` is the change):

| Route | FastAPI | Express | NestJS | Spring | Go | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GET /api/health | 6.6x (+565%) | 1.4x (+36%) | 1.8x (+83%) | 4.7x (+371%) | 0.8x (-17%) | 0.8x (-25%) |
| GET /api/notes | 10.2x (+917%) | 1.2x (+22%) | 3.0x (+204%) | 5.3x (+425%) | 0.6x (-41%) | 0.5x (-52%) |
| GET /api/notes/1 | 8.1x (+713%) | 1.4x (+41%) | 2.1x (+110%) | 5.9x (+490%) | 0.9x (-5%) | 0.9x (-12%) |
| POST /api/notes | 9.3x (+832%) | 1.7x (+66%) | 3.0x (+195%) | 6.2x (+520%) | 1.0x (-1%) | 0.9x (-12%) |

Failed requests: Ura 0, FastAPI 0, Express 0, NestJS 0, Spring 0, Go 0, Rust 0.
