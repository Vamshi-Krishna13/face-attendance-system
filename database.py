"""SQLite storage for people, face samples and attendance."""
import sqlite3
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS people (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS samples (
    id INTEGER PRIMARY KEY,
    person_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
    face BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS attendance (
    id INTEGER PRIMARY KEY,
    person_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
    day TEXT NOT NULL,
    time TEXT NOT NULL,
    UNIQUE (person_id, day)
);
"""


class Database:
    def __init__(self, path):
        self.path = str(path)
        with self.connect() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def add_person(self, student_id, name):
        with self.connect() as db:
            return db.execute(
                "INSERT INTO people (student_id, name) VALUES (?, ?)", (student_id, name)
            ).lastrowid

    def people(self):
        with self.connect() as db:
            rows = db.execute(
                """SELECT p.id, p.student_id, p.name, COUNT(s.id) AS samples
                   FROM people p LEFT JOIN samples s ON s.person_id = p.id
                   GROUP BY p.id ORDER BY p.name"""
            )
            return [dict(row) for row in rows]

    def person(self, person_id):
        with self.connect() as db:
            row = db.execute("SELECT * FROM people WHERE id = ?", (person_id,)).fetchone()
            return dict(row) if row else None

    def delete_person(self, person_id):
        """Also deletes the person's face samples and attendance."""
        with self.connect() as db:
            return db.execute("DELETE FROM people WHERE id = ?", (person_id,)).rowcount > 0

    def add_sample(self, person_id, face_png):
        with self.connect() as db:
            db.execute("INSERT INTO samples (person_id, face) VALUES (?, ?)", (person_id, face_png))
            return db.execute(
                "SELECT COUNT(*) FROM samples WHERE person_id = ?", (person_id,)
            ).fetchone()[0]

    def samples(self):
        with self.connect() as db:
            return [tuple(r) for r in db.execute("SELECT person_id, face FROM samples ORDER BY id")]

    def mark(self, person_id, moment):
        """Return True for a new record, False if already marked that day."""
        with self.connect() as db:
            return db.execute(
                "INSERT OR IGNORE INTO attendance (person_id, day, time) VALUES (?, ?, ?)",
                (person_id, moment.date().isoformat(), moment.strftime("%H:%M:%S")),
            ).rowcount > 0

    def attendance(self, day):
        with self.connect() as db:
            rows = db.execute(
                """SELECT p.student_id, p.name, a.day, a.time
                   FROM attendance a JOIN people p ON p.id = a.person_id
                   WHERE a.day = ? ORDER BY a.time""",
                (day,),
            )
            return [dict(row) for row in rows]
