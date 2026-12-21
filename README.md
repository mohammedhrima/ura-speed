# Speed compare

Same notes API twice: FastAPI + SQLAlchemy, and Ura + `@/orm`. Both use SQLite.

```
GET  /api/health
GET  /api/notes
GET  /api/notes/:id
POST /api/notes
```

```
python3 bench.py
```

FastAPI listens on `18081`. Ura listens on `18082`. Both seed 50 notes in SQLite through an ORM. Access logs stay off. The bench restarts both apps before each route so `GET /api/notes` always lists the same 50 rows.
