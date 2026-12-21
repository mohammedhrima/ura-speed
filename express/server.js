const path = require("path");
const express = require("express");
const Database = require("better-sqlite3");

const db = new Database(path.join(__dirname, "notes.db"));
db.pragma("journal_mode = WAL");
db.pragma("synchronous = NORMAL");
db.pragma("busy_timeout = 5000");
db.exec(`
  CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    body TEXT NOT NULL
  )
`);

const countNotes = db.prepare("SELECT COUNT(*) AS n FROM notes");
if (countNotes.get().n === 0) {
  const insert = db.prepare("INSERT INTO notes(title, body) VALUES (?, ?)");
  const seed = db.transaction(() => {
    for (let i = 1; i <= 50; i += 1) {
      insert.run(`Note ${i}`, `Body ${i}`);
    }
  });
  seed();
}

const listNotes = db.prepare("SELECT id, title, body FROM notes ORDER BY id");
const getNote = db.prepare("SELECT id, title, body FROM notes WHERE id = ?");
const addNote = db.prepare("INSERT INTO notes(title, body) VALUES (?, ?)");

const app = express();
app.use(express.json());

app.get("/api/health", (_req, res) => {
  res.json({ status: "ok", notes: countNotes.get().n });
});

app.get("/api/notes", (_req, res) => {
  res.json(listNotes.all());
});

app.get("/api/notes/:id", (req, res) => {
  const row = getNote.get(Number(req.params.id));
  if (!row) {
    res.status(404).json({ detail: "unknown note" });
    return;
  }
  res.json(row);
});

app.post("/api/notes", (req, res) => {
  const title = req.body && req.body.title;
  const body = req.body && req.body.body;
  if (!title || !body) {
    res.status(422).json({ detail: "title and body required" });
    return;
  }
  const info = addNote.run(title, body);
  res.status(201).json({ id: Number(info.lastInsertRowid), title, body });
});

app.listen(8080, "0.0.0.0");
