use axum::extract::{Path, State};
use axum::http::StatusCode;
use axum::routing::{get, post};
use axum::{Json, Router};
use rusqlite::{params, Connection};
use serde::{Deserialize, Serialize};
use std::sync::{Arc, Mutex};

#[derive(Clone)]
struct AppState {
    db: Arc<Mutex<Connection>>,
}

#[derive(Serialize)]
struct Note {
    id: i64,
    title: String,
    body: String,
}

#[derive(Deserialize)]
struct NoteIn {
    title: String,
    body: String,
}

#[derive(Serialize)]
struct Health {
    status: &'static str,
    notes: i64,
}

fn setup(db: &Connection) {
    db.execute_batch(
        "PRAGMA journal_mode=WAL;
         PRAGMA synchronous=NORMAL;
         PRAGMA busy_timeout=5000;",
    )
    .unwrap();
    db.execute_batch(
        "CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            body TEXT NOT NULL
        )",
    )
    .unwrap();
    let count: i64 = db
        .query_row("SELECT COUNT(*) FROM notes", [], |row| row.get(0))
        .unwrap();
    if count > 0 {
        return;
    }
    for i in 1..=50 {
        db.execute(
            "INSERT INTO notes(title, body) VALUES (?1, ?2)",
            params![format!("Note {i}"), format!("Body {i}")],
        )
        .unwrap();
    }
}

async fn health(State(state): State<AppState>) -> Json<Health> {
    let db = state.db.lock().unwrap();
    let notes: i64 = db
        .query_row("SELECT COUNT(*) FROM notes", [], |row| row.get(0))
        .unwrap();
    Json(Health {
        status: "ok",
        notes,
    })
}

async fn list_notes(State(state): State<AppState>) -> Json<Vec<Note>> {
    let db = state.db.lock().unwrap();
    let mut stmt = db
        .prepare("SELECT id, title, body FROM notes ORDER BY id")
        .unwrap();
    let rows = stmt
        .query_map([], |row| {
            Ok(Note {
                id: row.get(0)?,
                title: row.get(1)?,
                body: row.get(2)?,
            })
        })
        .unwrap();
    Json(rows.map(|row| row.unwrap()).collect())
}

async fn get_note(
    State(state): State<AppState>,
    Path(id): Path<i64>,
) -> Result<Json<Note>, StatusCode> {
    let db = state.db.lock().unwrap();
    db.query_row(
        "SELECT id, title, body FROM notes WHERE id = ?1",
        params![id],
        |row| {
            Ok(Note {
                id: row.get(0)?,
                title: row.get(1)?,
                body: row.get(2)?,
            })
        },
    )
    .map(Json)
    .map_err(|_| StatusCode::NOT_FOUND)
}

async fn create_note(
    State(state): State<AppState>,
    Json(payload): Json<NoteIn>,
) -> Result<(StatusCode, Json<Note>), StatusCode> {
    if payload.title.is_empty() || payload.body.is_empty() {
        return Err(StatusCode::UNPROCESSABLE_ENTITY);
    }
    let db = state.db.lock().unwrap();
    db.execute(
        "INSERT INTO notes(title, body) VALUES (?1, ?2)",
        params![payload.title, payload.body],
    )
    .unwrap();
    Ok((
        StatusCode::CREATED,
        Json(Note {
            id: db.last_insert_rowid(),
            title: payload.title,
            body: payload.body,
        }),
    ))
}

#[tokio::main]
async fn main() {
    let db = Connection::open("notes.db").unwrap();
    setup(&db);
    let state = AppState {
        db: Arc::new(Mutex::new(db)),
    };
    let app = Router::new()
        .route("/api/health", get(health))
        .route("/api/notes", get(list_notes).post(create_note))
        .route("/api/notes/:id", get(get_note))
        .with_state(state);
    let listener = tokio::net::TcpListener::bind("0.0.0.0:8080").await.unwrap();
    axum::serve(listener, app).await.unwrap();
}
