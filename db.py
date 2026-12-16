import sqlite3
from contextlib import contextmanager

from config import DB_PATH


@contextmanager
def _conn():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()


def init_db():
    with _conn() as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS notified_etfs (
                isin        TEXT PRIMARY KEY,
                short_code  TEXT,
                name        TEXT,
                listing_date TEXT,
                notified_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                chat_id    TEXT PRIMARY KEY,
                username   TEXT,
                joined_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                active     INTEGER DEFAULT 1
            )
            """
        )


# ── 신규 상장 중복 방지 ────────────────────────────────

def is_notified(isin: str) -> bool:
    with _conn() as con:
        row = con.execute(
            "SELECT 1 FROM notified_etfs WHERE isin = ?", (isin,)
        ).fetchone()
    return row is not None


def mark_notified(isin: str, short_code: str, name: str, listing_date: str):
    with _conn() as con:
        con.execute(
            """
            INSERT OR IGNORE INTO notified_etfs (isin, short_code, name, listing_date)
            VALUES (?, ?, ?, ?)
            """,
            (isin, short_code, name, listing_date),
        )


# ── 다중 사용자 관리 ──────────────────────────────────

def register_user(chat_id: str, username: str):
    with _conn() as con:
        con.execute(
            "INSERT OR IGNORE INTO users (chat_id, username) VALUES (?, ?)",
            (chat_id, username),
        )
        con.execute(
            "UPDATE users SET active = 1 WHERE chat_id = ?",
            (chat_id,),
        )


def deactivate_user(chat_id: str):
    with _conn() as con:
        con.execute(
            "UPDATE users SET active = 0 WHERE chat_id = ?",
            (chat_id,),
        )


def get_all_users() -> list[str]:
    with _conn() as con:
        rows = con.execute(
            "SELECT chat_id FROM users WHERE active = 1"
        ).fetchall()
    return [row["chat_id"] for row in rows]


def user_count() -> int:
    with _conn() as con:
        row = con.execute(
            "SELECT COUNT(*) FROM users WHERE active = 1"
        ).fetchone()
    return row[0]
