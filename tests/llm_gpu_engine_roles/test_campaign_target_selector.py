"""Contract for the medium vLLM campaign target group and its single-alias check."""

from __future__ import annotations

from _inventory_contract import REPO_ROOT, _load


def _task(tasks, name):
    return next(task for task in tasks if task.get("name") == name)


def test_only_the_campaign_requires_exactly_one_medium_vllm_alias():
    loader = _load(REPO_ROOT / "inventory/load_tofu/add_llm_groups.yml")
    campaign = _load(REPO_ROOT / "playbooks/llm-model-campaign.yml")
    target_assert = _task(
        campaign[0]["tasks"], "Require one inventory alias when the medium vLLM campaign selector is used"
    )["ansible.builtin.assert"]

    assert "groups['llm_campaign_medium_vllm_target'] | length == 1" in target_assert["that"][0]
    assert "exactly one inventory" in target_assert["fail_msg"]
    assert not any("ansible.builtin.assert" in task and "llm_campaign_medium_vllm_target" in str(task) for task in loader)
