import sqlite3
from contextlib import contextmanager


class Database:
    def __init__(self, path):
        self.path = path
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS story_plans(
                    project INTEGER PRIMARY KEY REFERENCES projects(id) ON DELETE CASCADE,
                    draft TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS artwork_plans(
                    project INTEGER PRIMARY KEY REFERENCES projects(id) ON DELETE CASCADE,
                    draft TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS director_jobs(
                    key TEXT PRIMARY KEY, result TEXT);
                CREATE TABLE IF NOT EXISTS youtube_plans(
                    project INTEGER PRIMARY KEY REFERENCES projects(id) ON DELETE CASCADE,
                    draft TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS ocr_cache(
                    hash TEXT REFERENCES images(hash) ON DELETE CASCADE,
                    mode TEXT, result TEXT NOT NULL, PRIMARY KEY(hash, mode));
                CREATE TABLE IF NOT EXISTS projects(
                    id INTEGER PRIMARY KEY, name TEXT NOT NULL,
                    language TEXT NOT NULL, story TEXT NOT NULL,
                    updated TEXT DEFAULT CURRENT_TIMESTAMP);
                CREATE TABLE IF NOT EXISTS images(
                    hash TEXT PRIMARY KEY, data BLOB NOT NULL, thumb BLOB NOT NULL);
                CREATE TABLE IF NOT EXISTS pages(
                    project INTEGER REFERENCES projects(id), position INTEGER,
                    filename TEXT, hash TEXT REFERENCES images(hash),
                    PRIMARY KEY(project, position));
            """)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path)
        try:
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                yield db
        finally:
            db.close()
