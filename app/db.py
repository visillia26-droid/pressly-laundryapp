from contextlib import contextmanager
from datetime import datetime
import sqlite3
import pymysql
from pymysql.cursors import DictCursor
from flask import current_app, g

_DATETIME_COLS = {"created_at", "updated_at", "pickup_schedule", "weighed_at", "completed_at", "verified_at"}


def _parse_sqlite_row(row):
    if row is None:
        return None
    d = dict(row)
    for col in _DATETIME_COLS:
        val = d.get(col)
        if isinstance(val, str) and val:
            try:
                d[col] = datetime.fromisoformat(val.replace("Z", ""))
            except ValueError:
                pass
    return d


class _SQLiteCursorWrapper:
    def __init__(self, cur):
        self._cur = cur

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self._cur.close()

    def execute(self, sql, params=None):
        q = sql.replace("%s", "?").replace("NOW()", "CURRENT_TIMESTAMP")
        self._cur.execute(q, params or ())
        return self._cur.rowcount

    def fetchall(self):
        return [_parse_sqlite_row(r) for r in self._cur.fetchall()]

    def fetchone(self):
        return _parse_sqlite_row(self._cur.fetchone())

    @property
    def lastrowid(self):
        return self._cur.lastrowid


class _SQLiteConnWrapper:
    def __init__(self, raw_conn):
        self._conn = raw_conn
        self.open = True

    def cursor(self):
        return _SQLiteCursorWrapper(self._conn.cursor())

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        if self.open:
            self._conn.close()
            self.open = False


def _resolve_engine():
    engine = current_app.config.get("DB_ENGINE", "mysql")
    if engine in ("mysql", "sqlite"):
        return engine
    # "auto": probe MySQL briefly, fallback to SQLite
    cached = current_app.config.get("_RESOLVED_DB_ENGINE")
    if cached:
        return cached
    try:
        probe = pymysql.connect(
            host=current_app.config["DB_HOST"],
            port=current_app.config["DB_PORT"],
            user=current_app.config["DB_USER"],
            password=current_app.config["DB_PASSWORD"],
            database=current_app.config["DB_NAME"],
            connect_timeout=1,
        )
        probe.close()
        resolved = "mysql"
    except Exception:
        resolved = "sqlite"
    current_app.config["_RESOLVED_DB_ENGINE"] = resolved
    return resolved


def is_sqlite():
    return _resolve_engine() == "sqlite"


def _open_sqlite(autocommit=True):
    from app.sqlite_init import init_sqlite_db
    db_path = current_app.config["SQLITE_PATH"]
    if not current_app.config.get("_SQLITE_INITIALIZED"):
        init_sqlite_db(db_path)
        current_app.config["_SQLITE_INITIALIZED"] = True
    raw = sqlite3.connect(db_path, isolation_level=None if autocommit else "")
    raw.row_factory = sqlite3.Row
    raw.execute("PRAGMA foreign_keys = ON;")
    return _SQLiteConnWrapper(raw)


def get_connection():
    """Return a request-scoped DB connection (MySQL or SQLite fallback)."""
    conn = getattr(g, "_db_conn", None)
    if conn is not None and conn.open:
        return conn
    if is_sqlite():
        conn = _open_sqlite(autocommit=True)
    else:
        conn = pymysql.connect(
            host=current_app.config["DB_HOST"],
            port=current_app.config["DB_PORT"],
            user=current_app.config["DB_USER"],
            password=current_app.config["DB_PASSWORD"],
            database=current_app.config["DB_NAME"],
            charset="utf8mb4",
            cursorclass=DictCursor,
            autocommit=True,
        )
    g._db_conn = conn
    return conn


def close_connection(exception=None):
    """Close the request-scoped DB connection at teardown."""
    conn = g.pop("_db_conn", None)
    if conn is not None and conn.open:
        conn.close()


@contextmanager
def transaction():
    """Context manager for atomic SQL transactions (auto-commit/rollback)."""
    if is_sqlite():
        conn = _open_sqlite(autocommit=False)
    else:
        conn = pymysql.connect(
            host=current_app.config["DB_HOST"],
            port=current_app.config["DB_PORT"],
            user=current_app.config["DB_USER"],
            password=current_app.config["DB_PASSWORD"],
            database=current_app.config["DB_NAME"],
            charset="utf8mb4",
            cursorclass=DictCursor,
            autocommit=False,
        )
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def query_all(sql, params=None, conn=None):
    """Execute a SELECT query with parameterized inputs and return all rows."""
    target = conn if conn is not None else get_connection()
    with target.cursor() as cur:
        cur.execute(sql, params or ())
        return cur.fetchall()


def query_one(sql, params=None, conn=None):
    """Execute a SELECT query with parameterized inputs and return a single row."""
    target = conn if conn is not None else get_connection()
    with target.cursor() as cur:
        cur.execute(sql, params or ())
        return cur.fetchone()


def execute(sql, params=None, conn=None):
    """Execute INSERT/UPDATE/DELETE and return (lastrowid, rowcount)."""
    target = conn if conn is not None else get_connection()
    with target.cursor() as cur:
        rowcount = cur.execute(sql, params or ())
        return cur.lastrowid, rowcount
