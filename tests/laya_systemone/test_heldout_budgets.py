"""Time budgets for the held-out evaluation play."""

from __future__ import annotations

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
PLAYBOOK = REPO_ROOT / "playbooks/llm-serving-gpu-engines.yml"


def _load_yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _walk(tasks: list[dict]):
    for task in tasks:
        yield task
        for section in ("block", "rescue", "always"):
            nested = task.get(section)
            if isinstance(nested, list):
                yield from _walk(nested)


def test_heldout_path_timeouts_meet_measured_task_floors() -> None:
    heldout_play = next(
        play for play in _load_yaml(PLAYBOOK) if play.get("name") == "Score Laya models on held-out data"
    )
    for task in _walk(heldout_play["pre_tasks"] + heldout_play["tasks"]):
        if "timeout" in task:
            assert task["timeout"] >= 30, task.get("name")
