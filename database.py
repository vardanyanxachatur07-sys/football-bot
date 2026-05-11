import sqlite3
from config import DATABASE_FILE


def get_connection():
    conn = sqlite3.connect(DATABASE_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def create_tables():
    """Создаёт таблицы в базе данных при первом запуске."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY,
            user_id     INTEGER UNIQUE NOT NULL,
            created_at  TEXT DEFAULT (datetime('now'))
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS matches (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id         INTEGER NOT NULL,
            team1           TEXT NOT NULL,
            team2           TEXT NOT NULL,
            match_dt        TEXT NOT NULL,
            remind_dt       TEXT NOT NULL,
            remind_minutes  INTEGER NOT NULL,
            created_at      TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    """)

    conn.commit()
    conn.close()


def init_user(user_id: int):
    """Регистрирует пользователя если он ещё не зарегистрирован."""
    conn = get_connection()
    conn.execute(
        "INSERT OR IGNORE INTO users (user_id) VALUES (?)",
        (user_id,)
    )
    conn.commit()
    conn.close()


def add_match(user_id: int, team1: str, team2: str,
              match_dt: str, remind_dt: str, remind_minutes: int) -> int:
    """Добавляет матч в базу данных и возвращает его ID."""
    conn = get_connection()
    cursor = conn.execute(
        """INSERT INTO matches (user_id, team1, team2, match_dt, remind_dt, remind_minutes)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (user_id, team1, team2, match_dt, remind_dt, remind_minutes)
    )
    match_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return match_id


def get_user_matches(user_id: int) -> list:
    """Возвращает все матчи пользователя."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM matches WHERE user_id = ? ORDER BY match_dt ASC",
        (user_id,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_match_by_id(match_id: int, user_id: int):
    """Возвращает матч по ID (только если он принадлежит пользователю)."""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM matches WHERE id = ? AND user_id = ?",
        (match_id, user_id)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def delete_match(match_id: int, user_id: int):
    """Удаляет матч по ID."""
    conn = get_connection()
    conn.execute(
        "DELETE FROM matches WHERE id = ? AND user_id = ?",
        (match_id, user_id)
    )
    conn.commit()
    conn.close()


def get_all_future_matches(now_iso: str) -> list:
    """Возвращает все будущие матчи (для восстановления напоминаний после перезапуска)."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM matches WHERE remind_dt > ? ORDER BY remind_dt ASC",
        (now_iso,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]
