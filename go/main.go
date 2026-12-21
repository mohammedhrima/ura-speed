package main

import (
	"database/sql"
	"encoding/json"
	"log"
	"net/http"
	"strconv"

	_ "github.com/mattn/go-sqlite3"
)

type Note struct {
	ID    int64  `json:"id"`
	Title string `json:"title"`
	Body  string `json:"body"`
}

type NoteIn struct {
	Title string `json:"title"`
	Body  string `json:"body"`
}

func main() {
	db, err := sql.Open("sqlite3", "notes.db")
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close()
	db.SetMaxOpenConns(1)
	if _, err = db.Exec("PRAGMA journal_mode=WAL"); err != nil {
		log.Fatal(err)
	}
	if _, err = db.Exec("PRAGMA synchronous=NORMAL"); err != nil {
		log.Fatal(err)
	}
	if _, err = db.Exec("PRAGMA busy_timeout=5000"); err != nil {
		log.Fatal(err)
	}

	_, err = db.Exec(`CREATE TABLE IF NOT EXISTS notes (
		id INTEGER PRIMARY KEY AUTOINCREMENT,
		title TEXT NOT NULL,
		body TEXT NOT NULL
	)`)
	if err != nil {
		log.Fatal(err)
	}

	var count int
	if err := db.QueryRow("SELECT COUNT(*) FROM notes").Scan(&count); err != nil {
		log.Fatal(err)
	}
	if count == 0 {
		tx, err := db.Begin()
		if err != nil {
			log.Fatal(err)
		}
		stmt, err := tx.Prepare("INSERT INTO notes(title, body) VALUES (?, ?)")
		if err != nil {
			log.Fatal(err)
		}
		for i := 1; i <= 50; i++ {
			if _, err := stmt.Exec("Note "+strconv.Itoa(i), "Body "+strconv.Itoa(i)); err != nil {
				log.Fatal(err)
			}
		}
		stmt.Close()
		if err := tx.Commit(); err != nil {
			log.Fatal(err)
		}
	}

	mux := http.NewServeMux()
	mux.HandleFunc("GET /api/health", func(w http.ResponseWriter, _ *http.Request) {
		var n int
		if err := db.QueryRow("SELECT COUNT(*) FROM notes").Scan(&n); err != nil {
			http.Error(w, err.Error(), 500)
			return
		}
		writeJSON(w, 200, map[string]any{"status": "ok", "notes": n})
	})
	mux.HandleFunc("GET /api/notes", func(w http.ResponseWriter, _ *http.Request) {
		rows, err := db.Query("SELECT id, title, body FROM notes ORDER BY id")
		if err != nil {
			http.Error(w, err.Error(), 500)
			return
		}
		defer rows.Close()
		notes := make([]Note, 0, 64)
		for rows.Next() {
			var note Note
			if err := rows.Scan(&note.ID, &note.Title, &note.Body); err != nil {
				http.Error(w, err.Error(), 500)
				return
			}
			notes = append(notes, note)
		}
		writeJSON(w, 200, notes)
	})
	mux.HandleFunc("GET /api/notes/{id}", func(w http.ResponseWriter, r *http.Request) {
		id, err := strconv.Atoi(r.PathValue("id"))
		if err != nil {
			http.Error(w, "bad id", 400)
			return
		}
		var note Note
		err = db.QueryRow("SELECT id, title, body FROM notes WHERE id = ?", id).Scan(&note.ID, &note.Title, &note.Body)
		if err == sql.ErrNoRows {
			writeJSON(w, 404, map[string]string{"detail": "unknown note"})
			return
		}
		if err != nil {
			http.Error(w, err.Error(), 500)
			return
		}
		writeJSON(w, 200, note)
	})
	mux.HandleFunc("POST /api/notes", func(w http.ResponseWriter, r *http.Request) {
		var in NoteIn
		if err := json.NewDecoder(r.Body).Decode(&in); err != nil || in.Title == "" || in.Body == "" {
			writeJSON(w, 422, map[string]string{"detail": "title and body required"})
			return
		}
		res, err := db.Exec("INSERT INTO notes(title, body) VALUES (?, ?)", in.Title, in.Body)
		if err != nil {
			http.Error(w, err.Error(), 500)
			return
		}
		id, _ := res.LastInsertId()
		writeJSON(w, 201, Note{ID: id, Title: in.Title, Body: in.Body})
	})

	log.Fatal(http.ListenAndServe("0.0.0.0:8080", mux))
}

func writeJSON(w http.ResponseWriter, status int, body any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(body)
}
