import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .config import DB_PATH
from .utils import dumps, loads, ensure_dir


def get_conn(db_path: Path = DB_PATH):
    ensure_dir(db_path.parent)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS subscribers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            timezone TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1,
            settings_json TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS deliveries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subscriber_id INTEGER NOT NULL,
            channel_type TEXT NOT NULL,
            channel_config_json TEXT,
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            url TEXT NOT NULL,
            url_hash TEXT NOT NULL,
            title TEXT NOT NULL,
            published_at TEXT,
            content_json TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS digests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subscriber_id INTEGER NOT NULL,
            run_at TEXT NOT NULL,
            period TEXT NOT NULL,
            markdown_path TEXT NOT NULL,
            message_text TEXT,
            stats_json TEXT
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS sent_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            digest_id INTEGER NOT NULL,
            delivery_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            error TEXT,
            sent_at TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS summaries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url_hash TEXT NOT NULL,
            model TEXT NOT NULL,
            prompt_version TEXT NOT NULL,
            summary_text TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute("CREATE INDEX IF NOT EXISTS idx_items_url_hash ON items(url_hash)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_summaries_cache ON summaries(url_hash, model, prompt_version)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_deliveries_subscriber ON deliveries(subscriber_id)")
    conn.commit()


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


def add_subscriber(conn, name, timezone, active=1, settings=None):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO subscribers (name, timezone, active, settings_json, created_at) VALUES (?, ?, ?, ?, ?)",
        (name, timezone, int(active), dumps(settings or {}), _now_iso()),
    )
    conn.commit()
    return cur.lastrowid


def add_delivery(conn, subscriber_id, channel_type, config, active=1):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO deliveries (subscriber_id, channel_type, channel_config_json, active, created_at) VALUES (?, ?, ?, ?, ?)",
        (subscriber_id, channel_type, dumps(config or {}), int(active), _now_iso()),
    )
    conn.commit()
    return cur.lastrowid


def list_subscribers(conn, active_only=False):
    cur = conn.cursor()
    if active_only:
        cur.execute("SELECT * FROM subscribers WHERE active=1 ORDER BY id")
    else:
        cur.execute("SELECT * FROM subscribers ORDER BY id")
    return cur.fetchall()


def list_deliveries(conn, subscriber_id=None, active_only=False):
    cur = conn.cursor()
    params = []
    sql = "SELECT * FROM deliveries"
    clauses = []
    if subscriber_id is not None:
        clauses.append("subscriber_id=?")
        params.append(subscriber_id)
    if active_only:
        clauses.append("active=1")
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY id"
    cur.execute(sql, params)
    return cur.fetchall()


def get_subscriber(conn, subscriber_id):
    cur = conn.cursor()
    cur.execute("SELECT * FROM subscribers WHERE id=?", (subscriber_id,))
    return cur.fetchone()


def get_delivery(conn, delivery_id):
    cur = conn.cursor()
    cur.execute("SELECT * FROM deliveries WHERE id=?", (delivery_id,))
    return cur.fetchone()


def insert_item_if_new(conn, item):
    cur = conn.cursor()
    cur.execute("SELECT id FROM items WHERE url_hash=?", (item["url_hash"],))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(
        "INSERT INTO items (source, url, url_hash, title, published_at, content_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            item.get("source"),
            item.get("url"),
            item.get("url_hash"),
            item.get("title"),
            item.get("published_at"),
            dumps(item.get("content_json") or {}),
            _now_iso(),
        ),
    )
    conn.commit()
    return cur.lastrowid


def insert_digest(conn, subscriber_id, run_at, period, markdown_path, message_text, stats):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO digests (subscriber_id, run_at, period, markdown_path, message_text, stats_json) VALUES (?, ?, ?, ?, ?, ?)",
        (
            subscriber_id,
            run_at,
            period,
            markdown_path,
            message_text,
            dumps(stats or {}),
        ),
    )
    conn.commit()
    return cur.lastrowid


def update_digest(conn, digest_id, message_text=None, stats=None):
    fields = []
    params = []
    if message_text is not None:
        fields.append("message_text=?")
        params.append(message_text)
    if stats is not None:
        fields.append("stats_json=?")
        params.append(dumps(stats))
    if not fields:
        return
    params.append(digest_id)
    cur = conn.cursor()
    cur.execute(f"UPDATE digests SET {', '.join(fields)} WHERE id=?", params)
    conn.commit()


def log_sent(conn, digest_id, delivery_id, status, error=None):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO sent_log (digest_id, delivery_id, status, error, sent_at) VALUES (?, ?, ?, ?, ?)",
        (digest_id, delivery_id, status, error, _now_iso()),
    )
    conn.commit()


def get_summary(conn, url_hash, model, prompt_version):
    cur = conn.cursor()
    cur.execute(
        "SELECT summary_text FROM summaries WHERE url_hash=? AND model=? AND prompt_version=?",
        (url_hash, model, prompt_version),
    )
    row = cur.fetchone()
    return row[0] if row else None


def save_summary(conn, url_hash, model, prompt_version, summary_text):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO summaries (url_hash, model, prompt_version, summary_text, created_at) VALUES (?, ?, ?, ?, ?)",
        (url_hash, model, prompt_version, summary_text, _now_iso()),
    )
    conn.commit()


def update_delivery_config(conn, delivery_id, new_config):
    cur = conn.cursor()
    cur.execute(
        "UPDATE deliveries SET channel_config_json=? WHERE id=?",
        (dumps(new_config), delivery_id),
    )
    conn.commit()
