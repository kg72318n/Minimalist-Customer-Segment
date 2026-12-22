"""SQLite record of the pitch: when it was sent, replies, and the actions they created."""
import os
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from pitch.plays import PLAYS, due

DEFAULT_DB = Path(__file__).resolve().parents[1] / "logs" / "pitch.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS replies (id INTEGER PRIMARY KEY, day TEXT, text TEXT, outcome TEXT, draft TEXT);
CREATE TABLE IF NOT EXISTS actions (id INTEGER PRIMARY KEY, reply_id INTEGER, title TEXT, owner TEXT,
    due TEXT, done_when TEXT, status TEXT DEFAULT 'open');
CREATE TABLE IF NOT EXISTS gaps (id INTEGER PRIMARY KEY, day TEXT, gap TEXT, action TEXT, metric TEXT,
    decision TEXT, result TEXT DEFAULT '');
"""
ADDS_TO_PLAN = {"request_info", "unclear"}  # questions do not cancel agreed work


class Store:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path or os.getenv("PITCH_DB") or DEFAULT_DB)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:  # commit, or roll back on error
                yield db
        finally:
            db.close()

    def _get(self, key: str) -> str | None:
        with self._db() as db:
            row = db.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else None

    def _set(self, key: str, value: str) -> None:
        with self._db() as db:
            db.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (key, value))

    @property
    def sent(self) -> date | None:
        value = self._get("sent")
        return date.fromisoformat(value) if value else None

    def mark_sent(self, day: date) -> None:
        self._set("sent", day.isoformat())
        self._set("follow_ups", "0")

    @property
    def follow_ups(self) -> int:
        return int(self._get("follow_ups") or 0)

    def follow_up_done(self) -> None:
        self._set("follow_ups", str(self.follow_ups + 1))

    @property
    def stopped(self) -> bool:
        return any(r["outcome"] == "stop_contact" for r in self.replies())

    def replies(self) -> list[dict]:
        with self._db() as db:
            return [dict(r) for r in db.execute("SELECT * FROM replies ORDER BY id DESC")]

    def record(self, outcome: str, text: str, draft: str, day: date) -> int:
        """Save a reply and create its actions. Returns the number of actions created."""
        if self.stopped:
            raise PermissionError("Minimalist asked us to stop. Outreach is closed.")
        steps = PLAYS[outcome].steps
        with self._db() as db:
            if outcome not in ADDS_TO_PLAN:
                db.execute("UPDATE actions SET status = 'replaced' WHERE status = 'open'")
            reply_id = db.execute("INSERT INTO replies (day, text, outcome, draft) VALUES (?, ?, ?, ?)",
                                  (day.isoformat(), text, outcome, draft)).lastrowid
            db.executemany(
                "INSERT INTO actions (reply_id, title, owner, due, done_when) VALUES (?, ?, ?, ?, ?)",
                [(reply_id, s.title, s.owner, due(day, s).isoformat(), s.done_when) for s in steps])
        return len(steps)

    def actions(self) -> list[dict]:
        with self._db() as db:
            return [dict(r) for r in db.execute(
                "SELECT * FROM actions WHERE status != 'replaced' ORDER BY status = 'done', due, id")]

    def set_done(self, action_id: int, done: bool) -> None:
        with self._db() as db:
            db.execute("UPDATE actions SET status = ? WHERE id = ?", ("done" if done else "open", action_id))

    def decide_gap(self, day: date, gap: str, action: str, metric: str, decision: str) -> None:
        with self._db() as db:
            db.execute("INSERT INTO gaps (day, gap, action, metric, decision) VALUES (?, ?, ?, ?, ?)",
                       (day.isoformat(), gap, action, metric, decision))

    def gap_decisions(self) -> list[dict]:
        with self._db() as db:
            return [dict(r) for r in db.execute("SELECT * FROM gaps ORDER BY id DESC")]

    def gap_result(self, gap_id: int, result: str) -> None:
        with self._db() as db:
            db.execute("UPDATE gaps SET result = ? WHERE id = ?", (result, gap_id))

    def reset(self) -> None:
        with self._db() as db:
            for table in ("meta", "replies", "actions"):
                db.execute(f"DELETE FROM {table}")
