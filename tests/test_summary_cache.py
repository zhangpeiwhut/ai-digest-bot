from pathlib import Path
import tempfile

from src.db import get_conn, init_db, save_summary, get_summary


def test_summary_cache():
    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "app.db"
        conn = get_conn(db_path)
        init_db(conn)
        save_summary(conn, "h1", "m", "v1", "hello")
        assert get_summary(conn, "h1", "m", "v1") == "hello"
