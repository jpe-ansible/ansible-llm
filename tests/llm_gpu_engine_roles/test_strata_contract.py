"""Contract for the pinned Strata GPU serving role."""

from __future__ import annotations

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
PLAYBOOK = REPO_ROOT / "playbooks/llm-serving-gpu-engines.yml"


def _load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_selected_strata_play_targets_one_gpu_guest_and_runs_before_router():
    plays = _load(PLAYBOOK)
    strata = next(play for play in plays if play.get("hosts") == "llm_gpu_serving_strata_group")

    assert strata["serial"] == 1
    assert strata["any_errors_fatal"] is True
    assert any(
        task.get("name") == "Require the Strata GPU serving host to be in nvidia_gpu_group"
        for task in strata["pre_tasks"]
    )
    assert any(
        task.get("ansible.builtin.include_role", {}).get("name") == "jpe_ansible.llm_serving.strata_serving"
        for task in _walk(strata["tasks"])
    )


def test_campaign_uses_the_served_model_id_and_preserves_the_model_store_shards():
    target = _load(REPO_ROOT / "playbooks/llm-model-campaign-target.yml")[0]
    probe = _load(REPO_ROOT / "playbooks/tasks/llm-model-campaign-endpoint-probe.yml")
    served_id = next(
        task for task in probe
        if task.get("name") == "Record the model ID exposed by the live endpoint"
    )
    assert served_id["ansible.builtin.set_fact"]["_llm_campaign_served_model_id"] == "{{ _llm_campaign_models_response.json.data[0].id }}"

    run_pass = _load(REPO_ROOT / "playbooks/tasks/llm-model-campaign-run-pass.yml")
    cache_sync = next(task for task in run_pass if task.get("name") == "Download only the selected registry artifact into the target cache")
    assert "engine not in ['mlx_lm', 'strata']" in cache_sync["when"]
    gguf_find = next(task for task in target["pre_tasks"] if task.get("name") == "Resolve a single GGUF file when the selected artifact is GGUF")
    assert gguf_find["when"] == "engine == 'llama_cpp' and _llm_campaign_model.format == 'GGUF'"


def _walk(tasks):
    for task in tasks:
        yield task
        for child_key in ("block", "rescue", "always"):
            yield from _walk(task.get(child_key, []))
