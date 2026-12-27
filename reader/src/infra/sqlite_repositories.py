from src.domain.entities import User
from src.domain.ports import UserRepository, VocabularyRepository
from src.infra.db import session


class SqliteUserRepository(UserRepository):
    def __init__(self, db_path: str):
        self._db = db_path

    def get_by_username(self, username: str) -> User | None:
        with session(self._db) as conn:
            r = conn.execute("SELECT id, username, hashed_password, gemini_api_key FROM users WHERE username=?", (username,)).fetchone()
        if not r:
            return None
        return User(id=r["id"], username=r["username"], hashed_password=r["hashed_password"],
                    gemini_api_key=r["gemini_api_key"])

    def create(self, username: str, hashed_password: str) -> None:
        with session(self._db) as conn:
            conn.execute("INSERT INTO users (username, hashed_password) VALUES (?, ?)",
                         (username, hashed_password))

    def set_api_key(self, username: str, api_key: str) -> None:
        with session(self._db) as conn:
            conn.execute("UPDATE users SET gemini_api_key=? WHERE username=?",
                         (api_key.strip(), username))

    def get_api_key(self, username: str) -> str | None:
        with session(self._db) as conn:
            r = conn.execute("SELECT gemini_api_key FROM users WHERE username=?",
                             (username,)).fetchone()
        return (r["gemini_api_key"] or None) if r else None

    def set_lara_credentials(self, username: str, key_id: str, key_secret: str) -> None:
        with session(self._db) as conn:
            conn.execute("UPDATE users SET lara_access_key_id=?, lara_access_key_secret=? WHERE username=?",
                         (key_id.strip(), key_secret.strip(), username))

    def clear_lara_credentials(self, username: str) -> None:
        with session(self._db) as conn:
            conn.execute("UPDATE users SET lara_access_key_id=NULL, lara_access_key_secret=NULL WHERE username=?",
                         (username,))

    def get_lara_credentials(self, username: str) -> tuple[str, str] | None:
        with session(self._db) as conn:
            r = conn.execute("SELECT lara_access_key_id, lara_access_key_secret FROM users WHERE username=?",
                             (username,)).fetchone()
        if r and r["lara_access_key_id"] and r["lara_access_key_secret"]:
            return r["lara_access_key_id"], r["lara_access_key_secret"]
        return None


class SqliteVocabularyRepository(VocabularyRepository):
    def __init__(self, db_path: str):
        self._db = db_path

    def save_or_update(self, user_id, item_type, term, lemma, sentence, status,
                       translation="", breakdown="", source="Общее", language="es") -> int:
        with session(self._db) as conn:
            row = conn.execute(
                "SELECT id, seen_count FROM vocabulary WHERE user_id=? AND lemma=? AND language=?",
                (user_id, lemma, language)).fetchone()
            if row:
                vocab_id = row["id"]
                conn.execute(
                    """UPDATE vocabulary SET seen_count=?, status=?,
                       translation=COALESCE(NULLIF(?, ''), translation),
                       breakdown=COALESCE(NULLIF(?, ''), breakdown), source=? WHERE id=?""",
                    (row["seen_count"] + 1, status, translation, breakdown, source, vocab_id))
            else:
                cur = conn.execute(
                    """INSERT INTO vocabulary (user_id, item_type, term, lemma, status,
                       translation, breakdown, source, language) VALUES (?,?,?,?,?,?,?,?,?)""",
                    (user_id, item_type, term, lemma, status, translation, breakdown, source, language))
                vocab_id = cur.lastrowid
            if sentence:
                conn.execute("INSERT INTO contexts (vocab_id, sentence) VALUES (?, ?)",
                             (vocab_id, sentence))
        return vocab_id

    def get_user_dict(self, user_id, language="es") -> dict:
        with session(self._db) as conn:
            rows = conn.execute(
                """SELECT id, lemma, status, translation, breakdown, seen_count
                   FROM vocabulary WHERE user_id=? AND language=?""", (user_id, language)).fetchall()
        return {r["lemma"]: {"id": r["id"], "status": r["status"], "translation": r["translation"],
                             "breakdown": r["breakdown"], "seen_count": r["seen_count"]} for r in rows}

    def list_items(self, user_id, language=None, source=None, search=None,
                   limit=20, offset=0) -> dict:
        where, params = ["user_id=?"], [user_id]
        if language and language != "all":
            where.append("language=?")
            params.append(language)
        if source and source != "all":
            where.append("source=?")
            params.append(source)
        if search:
            where.append("(lemma LIKE ? OR term LIKE ? OR translation LIKE ?)")
            params += [f"%{search}%"] * 3
        clause = " AND ".join(where)
        with session(self._db) as conn:
            total = conn.execute(f"SELECT COUNT(*) FROM vocabulary WHERE {clause}", params).fetchone()[0]
            rows = conn.execute(
                f"SELECT * FROM vocabulary WHERE {clause} ORDER BY created_at DESC LIMIT ? OFFSET ?",
                params + [limit, offset]).fetchall()
            items = []
            for r in rows:
                ctx = conn.execute("SELECT sentence FROM contexts WHERE vocab_id=?", (r["id"],)).fetchall()
                items.append({
                    "id": r["id"], "item_type": r["item_type"], "term": r["term"], "lemma": r["lemma"],
                    "status": r["status"], "translation": r["translation"], "breakdown": r["breakdown"],
                    "source": r["source"], "language": r["language"], "seen_count": r["seen_count"],
                    "contexts": [c["sentence"] for c in ctx]})
            srcs = conn.execute(
                "SELECT DISTINCT source FROM vocabulary WHERE user_id=? AND source != ''",
                (user_id,)).fetchall()
        return {"total": total, "items": items, "has_more": offset + len(items) < total,
                "sources": [s["source"] for s in srcs]}

    def update_status(self, user_id, item_id, status) -> bool:
        with session(self._db) as conn:
            cur = conn.execute("UPDATE vocabulary SET status=? WHERE id=? AND user_id=?",
                               (status, item_id, user_id))
            return cur.rowcount > 0

    def update_item_source(self, user_id, item_id, source) -> bool:
        with session(self._db) as conn:
            cur = conn.execute("UPDATE vocabulary SET source=? WHERE id=? AND user_id=?",
                               (source, item_id, user_id))
            return cur.rowcount > 0

    def delete(self, user_id, item_id) -> bool:
        with session(self._db) as conn:
            owned = conn.execute("SELECT 1 FROM vocabulary WHERE id=? AND user_id=?",
                                 (item_id, user_id)).fetchone()
            if not owned:
                return False
            conn.execute("DELETE FROM contexts WHERE vocab_id=?", (item_id,))
            conn.execute("DELETE FROM vocabulary WHERE id=?", (item_id,))
            return True

    def append_context_if_exists(self, user_id, lemma, sentence, language="es") -> bool:
        with session(self._db) as conn:
            row = conn.execute(
                "SELECT id FROM vocabulary WHERE user_id=? AND lemma=? AND language=?",
                (user_id, lemma, language)).fetchone()
            if not row:
                return False
            conn.execute("UPDATE vocabulary SET seen_count=seen_count+1 WHERE id=?", (row["id"],))
            if sentence:
                conn.execute("INSERT INTO contexts (vocab_id, sentence) VALUES (?, ?)",
                             (row["id"], sentence))
            return True

    def get_sources(self, user_id) -> list[str]:
        with session(self._db) as conn:
            rows = conn.execute(
                """SELECT source AS name FROM vocabulary WHERE user_id=? AND source != ''
                   UNION SELECT name FROM sources WHERE user_id=? ORDER BY name ASC""",
                (user_id, user_id)).fetchall()
        return [r["name"] for r in rows]

    def list_sources_detailed(self, user_id) -> list[dict]:
        with session(self._db) as conn:
            counts = {}
            langs = {}
            for r in conn.execute(
                    """SELECT source, language, COUNT(*) AS n FROM vocabulary
                       WHERE user_id=? AND source != '' GROUP BY source, language""",
                    (user_id,)).fetchall():
                counts[r["source"]] = counts.get(r["source"], 0) + r["n"]
                if r["n"] > langs.get(r["source"], ("", 0))[1]:
                    langs[r["source"]] = (r["language"], r["n"])
            declared = {r["name"]: r["language"] for r in conn.execute(
                "SELECT name, language FROM sources WHERE user_id=?", (user_id,)).fetchall()}
        names = set(counts) | set(declared)
        names.add("Общее")
        out = []
        for n in names:
            lang = declared.get(n) or (langs[n][0] if n in langs else None)
            out.append({"name": n, "language": None if n == "Общее" else lang,
                        "words": counts.get(n, 0)})
        out.sort(key=lambda x: (x["name"] == "Общее", x["name"].lower()))
        return out

    def create_source(self, user_id, name, language) -> None:
        with session(self._db) as conn:
            conn.execute("INSERT OR IGNORE INTO sources (user_id, name, language) VALUES (?,?,?)",
                         (user_id, name, language))

    def rename_source(self, user_id, old, new) -> None:
        with session(self._db) as conn:
            conn.execute("UPDATE vocabulary SET source=? WHERE user_id=? AND source=?",
                         (new, user_id, old))
            cur = conn.execute("UPDATE sources SET name=? WHERE user_id=? AND name=?",
                               (new, user_id, old))
            if cur.rowcount == 0:
                lang = conn.execute(
                    "SELECT language FROM vocabulary WHERE user_id=? AND source=? "
                    "GROUP BY language ORDER BY COUNT(*) DESC LIMIT 1",
                    (user_id, new)).fetchone()
                conn.execute("INSERT OR IGNORE INTO sources (user_id, name, language) VALUES (?,?,?)",
                             (user_id, new, lang["language"] if lang else "es"))

    def delete_source(self, user_id, name) -> None:
        with session(self._db) as conn:
            conn.execute("UPDATE vocabulary SET source='Общее' WHERE user_id=? AND source=?",
                         (user_id, name))
            conn.execute("DELETE FROM sources WHERE user_id=? AND name=?", (user_id, name))
