# agent-checkpoint-sqlite

Resumable SQLite state snapshots and time-travel replay for multi-step agent runs.
A Python package for agentic AI systems and MCP servers that runs locally, with a test suite designed to pass completely offline.

## Problem

Long agent runs crash mid-flight. This store snapshots state per step in SQLite so runs can resume from the latest or replay from any historical step.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Run the checkpoint demo:

```bash
agent-checkpoint-sqlite demo --db checkpoints.db --run-id demo-run
agent-checkpoint-sqlite resume --db checkpoints.db --run-id demo-run
```

3. Resume in code:

```python
run = CheckpointedRun(store, "demo-run")
print(run.state, run.step)
```

## Architecture

Checkpoints are keyed by `(run_id, step)` with JSON state, label, and timestamp. `CheckpointedRun.advance` mutates a copy-in-memory state and persists it. `replay_from` loads a historical snapshot and applies a handler without overwriting history.

## Usage

```python
from agent_checkpoint_sqlite import CheckpointStore

store = CheckpointStore("checkpoints.db")
store.save("run-1", 3, {"plan": ["search", "write"]}, "planned")
```

CLI commands: `demo`, `list --run-id ID`, and `resume --run-id ID`.

## License

Apache-2.0. See [LICENSE](LICENSE).
