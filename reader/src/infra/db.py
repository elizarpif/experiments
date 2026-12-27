import sqlite3
from contextlib import contextmanager


def connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def session(db_path: str):
    """One short-lived connection per unit of work: commit on success, rollback on error."""
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str) -> None:
    with session(db_path) as conn:
        c = conn.cursor()
        c.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            hashed_password TEXT NOT NULL,
            gemini_api_key TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
        c.execute("""CREATE TABLE IF NOT EXISTS vocabulary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            item_type TEXT NOT NULL,
            term TEXT NOT NULL,
            lemma TEXT NOT NULL,
            status TEXT NOT NULL,
            translation TEXT DEFAULT '',
            breakdown TEXT DEFAULT '',
            source TEXT DEFAULT 'Общее',
            language TEXT DEFAULT 'es',
            seen_count INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, lemma, language))""")
        c.execute("""CREATE TABLE IF NOT EXISTS contexts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vocab_id INTEGER NOT NULL,
            sentence TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (vocab_id) REFERENCES vocabulary(id) ON DELETE CASCADE)""")
        c.execute("""CREATE TABLE IF NOT EXISTS sources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            name TEXT NOT NULL,
            language TEXT DEFAULT 'es',
            UNIQUE(user_id, name))""")
        for ddl in (
            "ALTER TABLE vocabulary ADD COLUMN source TEXT DEFAULT 'Общее'",
            "ALTER TABLE vocabulary ADD COLUMN language TEXT DEFAULT 'es'",
            "ALTER TABLE users ADD COLUMN gemini_api_key TEXT",
            "ALTER TABLE users ADD COLUMN lara_access_key_id TEXT",
            "ALTER TABLE users ADD COLUMN lara_access_key_secret TEXT",
        ):
            try:
                c.execute(ddl)
            except sqlite3.OperationalError:
                pass  # column already exists
