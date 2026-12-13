"""CLI for agent-checkpoint-sqlite."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import CheckpointStore, example_run


def build_parser():
    p = argparse.ArgumentParser(
        prog="agent-checkpoint-sqlite",
        description="SQLite agent checkpoints with resume and replay.",
    )
    sub = p.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo", help="run a two-step checkpointed example")
    demo.add_argument("--db", type=Path, default=Path("checkpoints.db"))
    demo.add_argument("--run-id", default="demo-run")
    lst = sub.add_parser("list", help="list checkpoints for a run")
    lst.add_argument("--db", type=Path, default=Path("checkpoints.db"))
    lst.add_argument("--run-id", required=True)
    resume = sub.add_parser("resume", help="print the latest state for a run")
    resume.add_argument("--db", type=Path, default=Path("checkpoints.db"))
    resume.add_argument("--run-id", required=True)
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        store = CheckpointStore(args.db)
        if args.command == "demo":
            run = example_run(store, args.run_id)
            print(json.dumps({"run_id": args.run_id, "step": run.step, "state": run.state}))
            return 0
        if args.command == "list":
            print(json.dumps(store.list_steps(args.run_id)))
            return 0
        state = store.resume(args.run_id)
        if state is None:
            print(f"error: no checkpoints for {args.run_id}", file=sys.stderr)
            return 1
        print(json.dumps(state))
        return 0
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
