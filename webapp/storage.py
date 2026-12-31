import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).parent / "skillforge.db"


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS generations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                requirement TEXT NOT NULL,
                prompt TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                plugin BLOB,
                report TEXT
            )
        """)


def create_generation(name, requirement, prompt):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute("""
            INSERT INTO generations
            (name, requirement, prompt, status, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (
            name,
            requirement,
            prompt,
            "pending",
            datetime.now().isoformat(timespec="seconds")
        ))

        return cursor.lastrowid


def list_generations():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT id, name, status, created_at
            FROM generations
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def get_generation(generation_id):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        row = conn.execute("""
            SELECT * FROM generations
            WHERE id = ?
        """, (generation_id,)).fetchone()

        return dict(row) if row else None


def save_result(generation_id, plugin, report):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            UPDATE generations
            SET plugin = ?, report = ?, status = ?
            WHERE id = ?
        """, (
            plugin,
            report,
            "imported",
            generation_id
        ))