"""Resumable SQLite snapshots and time-travel replay."""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Checkpoint:
    run_id: str
    step: int
    state: dict
    label: str = ""
    created_at: float = 0.0

    def to_dict(self):
        return {
            "run_id": self.run_id,
            "step": self.step,
            "state": self.state,
            "label": self.label,
            "created_at": self.created_at,
        }


class CheckpointStore:
    def __init__(self, path=":memory:"):
        self.path = str(path)
        self._lock = threading.Lock()
        self._memory = None
        if self.path == ":memory:":
            self._memory = sqlite3.connect(self.path, check_same_thread=False)
            self._memory.row_factory = sqlite3.Row
        conn = self._conn()
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS checkpoints (
                run_id TEXT NOT NULL,
                step INTEGER NOT NULL,
                state TEXT NOT NULL,
                label TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL,
                PRIMARY KEY(run_id, step)
            )
            """
        )
        conn.commit()
        if self._memory is None:
            conn.close()

    def _conn(self):
        if self._memory is not None:
            return self._memory
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def save(self, run_id, step, state, label=""):
        with self._lock, self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO checkpoints("
                "run_id,step,state,label,created_at"
                ") VALUES(?,?,?,?,?)",
                (run_id, int(step), json.dumps(state, default=str), label, time.time()),
            )
            conn.commit()
        return self.get(run_id, step)

    def get(self, run_id, step=None):
        with self._conn() as conn:
            if step is None:
                row = conn.execute(
                    "SELECT * FROM checkpoints WHERE run_id=? ORDER BY step DESC LIMIT 1", (run_id,)
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT * FROM checkpoints WHERE run_id=? AND step=?", (run_id, int(step))
                ).fetchone()
        if row is None:
            return None
        return Checkpoint(
            row["run_id"], row["step"], json.loads(row["state"]), row["label"], row["created_at"]
        )

    def list_steps(self, run_id):
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT step,label,created_at FROM checkpoints WHERE run_id=? ORDER BY step",
                (run_id,),
            ).fetchall()
        return [
            {"step": r["step"], "label": r["label"], "created_at": r["created_at"]} for r in rows
        ]

    def resume(self, run_id):
        checkpoint = self.get(run_id)
        return checkpoint.state if checkpoint else None

    def replay_from(self, run_id, step, handler):
        checkpoint = self.get(run_id, step)
        if checkpoint is None:
            raise KeyError(f"no checkpoint {run_id}@{step}")
        state = dict(checkpoint.state)
        handler(state)
        return state


class CheckpointedRun:
    def __init__(self, store, run_id, state=None):
        self.store = store
        self.run_id = run_id
        self.state = dict(state or {})
        self.step = 0
        latest = store.get(run_id)
        if latest and state is None:
            self.state = dict(latest.state)
            self.step = latest.step

    def advance(self, mutator, label=""):
        mutator(self.state)
        self.step += 1
        return self.store.save(self.run_id, self.step, self.state, label)

    def snapshot(self, label=""):
        return self.store.save(self.run_id, self.step, self.state, label)


def example_run(store, run_id):
    run = CheckpointedRun(store, run_id, {"count": 0})

    def inc(state):
        state["count"] += 1

    run.advance(inc, "increment")
    run.advance(inc, "increment")
    return run
