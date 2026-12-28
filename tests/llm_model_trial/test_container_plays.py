from __future__ import annotations

from pathlib import Path

import jinja2
import yaml

ROOT = Path(__file__).resolve().parents[2]
MODE = "hostvars['localhost'].llm_model_trial_container_settings.container_mode | bool"
BASELINE_HOSTS = "{{ llm_model_trial_inventory_group | default('llm_gpu_group') }}"


def test_playbook_runs_prestage_suspend_serve_and_restore_plays_in_order() -> None:
    plays = yaml.safe_load((ROOT / "playbooks/llm-model-trial.yml").read_text())
    assert plays[0]["ansible.builtin.import_playbook"] == "../inventory/load_tofu.yml"
    assert [play.get("hosts") for play in plays[1:]] == [
        "localhost",
        "llm_model_trial_candidate_group",
        BASELINE_HOSTS,
        "llm_model_trial_candidate_group",
        BASELINE_HOSTS,
    ]
    for play in plays[2:]:
        assert play["any_errors_fatal"] is True


def test_candidate_group_is_populated_on_localhost_from_the_preflight_host() -> None:
    localhost = yaml.safe_load((ROOT / "playbooks/llm-model-trial.yml").read_text())[1]
    add_host = next(task for task in localhost["tasks"] if "ansible.builtin.add_host" in task)
    assert add_host["ansible.builtin.add_host"]["groups"] == "llm_model_trial_candidate_group"
    assert "llm_model_trial_candidate_host" in add_host["ansible.builtin.add_host"]["name"]


def test_controller_preflight_and_candidate_placement_run_under_the_trial_tag() -> None:
    localhost = yaml.safe_load((ROOT / "playbooks/llm-model-trial.yml").read_text())[1]
    preflight = next(task for task in localhost["tasks"] if "ansible.builtin.include_role" in task)
    add_host = next(task for task in localhost["tasks"] if "ansible.builtin.add_host" in task)
    assert preflight["tags"] == ["llm_model_trial"]
    assert preflight["ansible.builtin.include_role"]["apply"]["tags"] == ["llm_model_trial"]
    assert add_host["tags"] == ["llm_model_trial"]


def test_default_and_container_candidate_flows_are_mutually_exclusive() -> None:
    plays = yaml.safe_load((ROOT / "playbooks/llm-model-trial.yml").read_text())
    candidate = plays[4]
    default_task, container_task = candidate["tasks"]
    assert default_task["ansible.builtin.include_role"]["tasks_from"] == "serve.yml"
    assert default_task["when"] == f"not ({MODE})"
    assert container_task["ansible.builtin.include_role"]["tasks_from"] == "serve-container.yml"
    assert container_task["when"] == MODE


def test_live_guest_plays_run_only_in_container_mode() -> None:
    plays = yaml.safe_load((ROOT / "playbooks/llm-model-trial.yml").read_text())
    for play in (plays[3], plays[5]):
        task = play["tasks"][0]
        assert task["when"] == MODE
        assert play["hosts"] == BASELINE_HOSTS


def test_container_files_download_on_the_target_before_the_baseline_stops() -> None:
    plays = yaml.safe_load((ROOT / "playbooks/llm-model-trial.yml").read_text())
    prestage = plays[2]
    task = prestage["tasks"][0]
    assert prestage["hosts"] == "llm_model_trial_candidate_group"
    assert prestage["any_errors_fatal"] is True
    assert task["ansible.builtin.include_role"]["tasks_from"] == "prestage-container.yml"
    assert task["when"] == [
        MODE,
        "hostvars['localhost'].llm_model_trial_container_settings.separate_guest | bool",
    ]


def _baseline_assert(groups: dict, baseline: str | None) -> bool:
    localhost = yaml.safe_load((ROOT / "playbooks/llm-model-trial.yml").read_text())[1]
    check = next(t for t in localhost["tasks"] if t.get("name") == "Require exactly one baseline GPU host in the inventory")
    expression = " ".join(check["ansible.builtin.assert"]["that"][0].split())
    context = {"groups": groups}
    if baseline is not None:
        context["llm_model_trial_inventory_group"] = baseline
    return jinja2.Environment().compile_expression(expression)(**context)


def test_baseline_assert_accepts_one_host_and_rejects_a_shared_group() -> None:
    groups = {"all": ["gpu-live", "gpu-other", "gpu-trial"], "llm_gpu_group": ["gpu-live", "gpu-other"]}
    assert _baseline_assert(groups, None) is False
    assert _baseline_assert(groups, "gpu-live") is True
    assert _baseline_assert(groups, "no-such-host") is False
    assert _baseline_assert({"all": ["gpu-live"], "llm_gpu_group": ["gpu-live"]}, None) is True
