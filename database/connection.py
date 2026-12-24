"""SQLite database connection and session helpers."""
import sqlite3
from contextlib import contextmanager

from config import DB_PATH


def get_sqlite_connection() -> sqlite3.Connection:
    """Return a configured SQLite connection safe for read-only serverless hosts."""
    try:
        conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True, check_same_thread=False)
    except sqlite3.OperationalError:
        conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def db_transaction():
    """Context manager for safe SQLite transactions."""
    conn = get_sqlite_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_sqlalchemy_engine():
    """Return SQLAlchemy engine for SportIQ SQLite database."""
    from sqlalchemy import create_engine
    return create_engine(f"sqlite:///{DB_PATH}", future=True)
