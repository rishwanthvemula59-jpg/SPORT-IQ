"""SQLite database connection and session helpers."""
import sqlite3
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from config import DB_PATH


def get_sqlite_connection() -> sqlite3.Connection:
    """Return a configured SQLite connection with foreign keys enabled."""
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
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
    return create_engine(f"sqlite:///{DB_PATH}", future=True)


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=get_sqlalchemy_engine())
