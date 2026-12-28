"""The database preflight is available only through its explicit play tag."""

from __future__ import annotations

from pathlib import Path

import yaml

from _collection_files import role_dir

REPO_ROOT = Path(__file__).resolve().parents[2]
PLAYBOOK = REPO_ROOT / "playbooks/llm-router-db-preflight.yml"
SITE = REPO_ROOT / "playbooks/site.yml"
TASK_FILE = role_dir("llm_router") / "tasks/db-preflight.yml"


def _load(path: Path) -> list:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _preflight_play() -> dict:
    plays = [p for p in _load(PLAYBOOK) if "llm_router_db_preflight" in (p.get("tags") or [])]
    assert len(plays) == 1, "expected exactly one play tagged llm_router_db_preflight"
    return plays[0]


def test_play_is_tagged_never_and_selected_only_by_its_own_tag():
    assert PLAYBOOK.is_file(), PLAYBOOK
    assert TASK_FILE.is_file(), TASK_FILE
    play = _preflight_play()
    assert "never" in play["tags"], "a converge must never run the preflight"
    assert "llm_router_db_preflight" in play["tags"]


def test_play_targets_the_router_group():
    assert _preflight_play()["hosts"] == "llm_router_group"


def test_site_imports_the_playbook():
    imports = [p.get("ansible.builtin.import_playbook") for p in _load(SITE)]
    assert "llm-router-db-preflight.yml" in imports
