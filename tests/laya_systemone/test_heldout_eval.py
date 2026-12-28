"""Check that held-out evaluation remains opt-in."""

from __future__ import annotations

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
PLAYBOOK = REPO_ROOT / "playbooks/llm-serving-gpu-engines.yml"


def _load_yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_serving_tag_does_not_select_the_heldout_component() -> None:
    plays = _load_yaml(PLAYBOOK)
    serving_play = next(play for play in plays if play.get("name") == "Configure the Laya classifier guest")
    heldout_play = next(play for play in plays if play.get("name") == "Score Laya models on held-out data")

    assert "laya_systemone" in serving_play["tags"]
    assert heldout_play["tags"] == ["never", "laya_systemone_heldout"]
    assert "laya_systemone" not in heldout_play["tags"]
    evaluation_entry = heldout_play["tasks"][0]
    assert evaluation_entry["ansible.builtin.include_role"]["tasks_from"] == "heldout-eval.yml"
    assert "laya_systemone_heldout" in evaluation_entry["ansible.builtin.include_role"]["apply"]["tags"]
    assert evaluation_entry["timeout"] == 30
    defaults_entry = heldout_play["pre_tasks"][0]
    assert defaults_entry["timeout"] == 30
