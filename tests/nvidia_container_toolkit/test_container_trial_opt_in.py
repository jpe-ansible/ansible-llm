"""The container-trial opt-in refuses the live medium guest."""

from __future__ import annotations

from pathlib import Path

import jinja2
import yaml

ROOT = Path(__file__).resolve().parents[2]
GUARD = ROOT / "inventory/load_tofu/refuse_container_trial_live_guest.yml"
TRIAL_TAG = "llm-container-trial"
LIVE_MEDIUM = "llm-blackwell-7-96GB-medium"


def _load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _environment() -> jinja2.Environment:
    environment = jinja2.Environment()
    environment.filters["intersect"] = lambda left, right: [item for item in left if item in set(right)]
    return environment


def _guard_passes(key: str, value: dict) -> bool:
    assertion = next(task for task in _load(GUARD) if "ansible.builtin.assert" in task)
    refused = assertion["vars"]["_container_trial_refused_guests"]
    environment = _environment()
    return all(
        environment.compile_expression(expression)(
            item={"key": key, "value": value},
            _container_trial_refused_guests=refused,
        )
        for expression in assertion["ansible.builtin.assert"]["that"]
    )


def test_guard_refuses_the_live_medium_guest_carrying_the_trial_tag():
    assert not _guard_passes(LIVE_MEDIUM, {"hostname": LIVE_MEDIUM, "tags": [TRIAL_TAG]})


def test_guard_refuses_the_medium_hostname_under_any_inventory_key():
    assert not _guard_passes("alias", {"hostname": LIVE_MEDIUM, "tags": [TRIAL_TAG]})


def test_guard_allows_the_intended_small_guest_and_untagged_medium_guest():
    small = "llm-blackwell-7-96GB-small"
    assert _guard_passes(small, {"hostname": small, "tags": [TRIAL_TAG]})
    assert _guard_passes(LIVE_MEDIUM, {"hostname": LIVE_MEDIUM, "tags": ["nvidia-gpu"]})


def test_guard_is_loaded_before_any_host_is_added():
    names = [task["name"] for task in _load(ROOT / "inventory/load_tofu.yml")[0]["tasks"]]
    guard = names.index("Refuse the live medium GPU guest in the container-trial opt-in")
    assert guard < names.index("Add the containers this repository works with")
