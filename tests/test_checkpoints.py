from agent_checkpoint_sqlite import CheckpointedRun, CheckpointStore
from agent_checkpoint_sqlite.cli import main


def test_save_resume_latest():
    store = CheckpointStore()
    store.save("r1", 1, {"count": 1}, "start")
    store.save("r1", 2, {"count": 2}, "next")
    assert store.resume("r1") == {"count": 2}
    assert store.get("r1", 1).label == "start"
    assert [s["step"] for s in store.list_steps("r1")] == [1, 2]


def test_checkpointed_run_resumes():
    store = CheckpointStore()

    def inc(state):
        state["count"] = state.get("count", 0) + 1

    run = CheckpointedRun(store, "r1", {"count": 0})
    run.advance(inc)
    run.advance(inc)
    resumed = CheckpointedRun(store, "r1")
    assert resumed.state == {"count": 2}
    assert resumed.step == 2


def test_replay_from_step():
    store = CheckpointStore()
    store.save("r1", 1, {"count": 1})
    store.save("r1", 2, {"count": 2})
    state = store.replay_from("r1", 1, lambda s: s.update({"count": s["count"] + 10}))
    assert state == {"count": 11}


def test_cli_demo(tmp_path, capsys):
    assert main(["demo", "--db", str(tmp_path / "c.db"), "--run-id", "r1"]) == 0
    assert '"count": 2' in capsys.readouterr().out
