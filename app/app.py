"""Student Notes: a small Flask app that stores its data in PostgreSQL."""
import os
import time
import json

import psycopg
from flask import Flask, redirect, render_template, request
from waitress import serve

app = Flask(__name__)

# Connection settings come from environment variables set by the pipeline.
DB_SETTINGS = {
    "host": os.environ.get("DB_HOST", "notes-db"),
    "dbname": os.environ.get("POSTGRES_DB", "notes"),
    "user": os.environ.get("POSTGRES_USER", "notes"),
    "password": os.environ.get("POSTGRES_PASSWORD", ""),
    "connect_timeout": 3,
}
APP_VERSION = os.environ.get("APP_VERSION", "dev")


def connect():
    return psycopg.connect(**DB_SETTINGS)


def create_table():
    """Create the table, retrying because the database may start after the app."""
    for _ in range(30):
        try:
            with connect() as conn:
                conn.execute(
                    """CREATE TABLE IF NOT EXISTS notes (
                           id SERIAL PRIMARY KEY,
                           title TEXT NOT NULL,
                           body TEXT NOT NULL,
                           created_at TIMESTAMPTZ NOT NULL DEFAULT now()
                       )"""
                )
            return
        except psycopg.Error as error:
            print(f"Database not ready: {error}", flush=True)
            time.sleep(2)
    raise SystemExit("Could not reach the database")


@app.get("/")
def index():
    with connect() as conn:
        notes = conn.execute(
            "SELECT id, title, body, created_at FROM notes ORDER BY id DESC"
        ).fetchall()
    return render_template("index.html", notes=notes, version=APP_VERSION)


@app.post("/notes")
def add_note():
    title = request.form.get("title", "").strip()
    body = request.form.get("body", "").strip()
    if title and body:
        with connect() as conn:
            conn.execute(
                "INSERT INTO notes (title, body) VALUES (%s, %s)", (title, body)
            )
    return redirect("/")


@app.post("/notes/<int:note_id>/delete")
def delete_note(note_id):
    with connect() as conn:
        conn.execute("DELETE FROM notes WHERE id = %s", (note_id,))
    return redirect("/")


@app.get("/health")
def health():
    """Succeeds only when the app can reach its database."""
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
        return "ok: application and database are connected\n"
    except psycopg.Error:
        return "database unavailable\n", 503


if __name__ == "__main__":
    create_table()
    print("Serving on port 5000", flush=True)
    serve(app, host="0.0.0.0", port=5000, threads=8)
