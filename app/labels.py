import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "labels.db"


def _conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init_db():
    with _conn() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS labels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                keywords TEXT NOT NULL DEFAULT '',
                created_by TEXT NOT NULL DEFAULT 'helper',
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)


def create_label(name: str, description: str, keywords: str = "",
                 created_by: str = "helper") -> int:
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO labels (name, description, keywords, created_by) "
            "VALUES (?, ?, ?, ?)",
            (name.strip(), description.strip(), keywords.strip().lower(), created_by),
        )
        return cur.lastrowid


def update_label(label_id: int, name: str, description: str,
                 keywords: str = "") -> bool:
    with _conn() as c:
        cur = c.execute(
            "UPDATE labels SET name=?, description=?, keywords=?, "
            "updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (name.strip(), description.strip(), keywords.strip().lower(), label_id),
        )
        return cur.rowcount > 0


def delete_label(label_id: int) -> bool:
    with _conn() as c:
        cur = c.execute("DELETE FROM labels WHERE id=?", (label_id,))
        return cur.rowcount > 0


def list_labels() -> list[dict]:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM labels ORDER BY updated_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]


def find_label(visible_text: str) -> dict | None:
    """Image se padhe gaye text me kisi saved label ka keyword mile to wo label."""
    text = visible_text.lower()
    for lab in list_labels():
        words = [w for w in lab["keywords"].split(",") if w.strip()]
        words.append(lab["name"].lower())
        if any(w.strip() and w.strip() in text for w in words):
            return {**lab, "source": "saved_label"}
    return None