"""One cache for every Tavily call: SQLite, shared by all threads, with an age limit per kind of call.

Two runs asking the same thing at once share one fetch instead of paying twice.
"""
import json
import sqlite3
import threading
import time

from . import config

_lock = threading.Lock()
_pending = {}  # key -> lock held while that key is being fetched
_db = None


def _conn():
    global _db
    if _db is None:
        config.CACHE_DIR.mkdir(exist_ok=True)
        _db = sqlite3.connect(config.CACHE_DIR / "tavily.sqlite", check_same_thread=False)
        _db.execute("CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, value TEXT NOT NULL, saved REAL NOT NULL)")
    return _db


def _get(key, hours):
    with _lock:
        row = _conn().execute("SELECT value, saved FROM cache WHERE key = ?", (key,)).fetchone()
    if row and time.time() - row[1] < hours * 3600:
        return json.loads(row[0])
    return None


def _put(key, value):
    with _lock:
        _conn().execute("INSERT OR REPLACE INTO cache VALUES (?, ?, ?)", (key, json.dumps(value), time.time()))
        _conn().commit()


def cached(kind, key, fetch, fresh=False):
    """Return (value, was_cached). fetch() runs on a miss, or always when fresh; empty results aren't saved."""
    key = f"{kind}|{key}"
    hours = config.CACHE_HOURS[kind]
    if not fresh and (hit := _get(key, hours)) is not None:
        return hit, True
    with _lock:
        pending = _pending.setdefault(key, threading.Lock())
    with pending:
        if not fresh and (hit := _get(key, hours)) is not None:  # another thread just fetched it
            return hit, True
        value = fetch()
        if value:
            _put(key, value)
        return value, False
