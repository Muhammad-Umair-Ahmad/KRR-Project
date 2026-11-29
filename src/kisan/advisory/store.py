"""Local SQLite sessions; no farm context is held in the shared KG singleton."""
from __future__ import annotations

import json
import secrets
import sqlite3
from pathlib import Path

from kisan.advisory.context import FarmContext
from kisan.common import ROOT


class SessionStore:
    def __init__(self, path=None):
        self.path = Path(path or ROOT / ".runtime/advisory.sqlite3")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY, context TEXT NOT NULL, pending_intent TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
                CREATE TABLE IF NOT EXISTS turns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
                    question TEXT NOT NULL, result TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            ''')

    def connect(self):
        db = sqlite3.connect(self.path, timeout=15)
        db.execute("PRAGMA foreign_keys = ON")
        return db

    def create(self, context=None):
        ctx = FarmContext.from_dict(context)
        sid = secrets.token_urlsafe(24)
        with self.connect() as db:
            db.execute("INSERT INTO sessions(id,context) VALUES (?,?)", (sid, json.dumps(ctx.to_dict())))
        return sid, ctx

    def get(self, sid):
        if not isinstance(sid, str) or not 20 <= len(sid) <= 80:
            raise KeyError("Unknown session")
        with self.connect() as db:
            row = db.execute("SELECT context,pending_intent FROM sessions WHERE id=?", (sid,)).fetchone()
        if row is None:
            raise KeyError("Unknown session")
        return FarmContext.from_dict(json.loads(row[0])), row[1]

    def update(self, sid, patch, pending=None):
        ctx, old_pending = self.get(sid)
        ctx = ctx.update(patch)
        with self.connect() as db:
            db.execute("UPDATE sessions SET context=?, pending_intent=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                       (json.dumps(ctx.to_dict()), old_pending if pending is None else pending, sid))
        return ctx

    def add_turn(self, sid, question, result):
        self.get(sid)
        with self.connect() as db:
            row = db.execute("INSERT INTO turns(session_id,question,result) VALUES (?,?,?)",
                             (sid, question, json.dumps(result)))
            return row.lastrowid

    def history(self, sid, limit=20):
        self.get(sid)
        with self.connect() as db:
            rows = db.execute("SELECT id,question,result,created_at FROM turns WHERE session_id=? ORDER BY id DESC LIMIT ?",
                              (sid, limit)).fetchall()
        return [{"turn_id": r[0], "question": r[1], "result": json.loads(r[2]), "created_at": r[3]} for r in reversed(rows)]

    def delete(self, sid):
        self.get(sid)
        with self.connect() as db:
            db.execute("DELETE FROM sessions WHERE id=?", (sid,))
