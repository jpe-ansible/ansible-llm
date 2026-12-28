"""The current GPU guest keeps its profile-switch role until replacement cutover."""

from __future__ import annotations

import subprocess
from pathlib import Path

import yaml
from ansible.inventory.manager import InventoryManager
from ansible.parsing.dataloader import DataLoader

REPO_ROOT = Path(__file__).resolve().parents[2]
SERVING_PLAYBOOK = REPO_ROOT / "playbooks/llm-serving.yml"
LLAMACPP_PLAYBOOK = REPO_ROOT / "playbooks/llm-serving-llama-cpp.yml"
GPU_ENGINE_PLAYBOOK = REPO_ROOT / "playbooks/llm-serving-gpu-engines.yml"


def _load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _legacy_play() -> dict:
    plays = [
        play
        for play in _serving_plays()
        if play.get("hosts", "").split(":", maxsplit=1)[0] == "llm_gpu_legacy_group"
    ]
    assert len(plays) == 1
    return plays[0]


def _serving_plays() -> list[dict]:
    plays = []
    for play in _load(SERVING_PLAYBOOK):
        imported = play.get("import_playbook", play.get("ansible.builtin.import_playbook"))
        if imported == LLAMACPP_PLAYBOOK.name:
            plays.extend(_load(LLAMACPP_PLAYBOOK))
        elif imported == GPU_ENGINE_PLAYBOOK.name:
            plays.extend(_load(GPU_ENGINE_PLAYBOOK))
        else:
            plays.append(play)
    return plays


def _walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for item in node:
            yield from _walk(item)


def test_legacy_profile_switch_role_targets_only_the_legacy_nvidia_group():
    play = _legacy_play()
    roles = [
        task["ansible.builtin.include_role"]["name"]
        for task in _walk(play["tasks"])
        if "ansible.builtin.include_role" in task
    ]

    assert play["serial"] == 1
    assert "llm_gpu_serving" in play["tags"]
    assert roles == ["jpe_ansible.llm_serving.llm_gpu_serving"]


def test_legacy_play_leaves_out_the_guests_that_another_play_serves(tmp_path):
    inventory = tmp_path / "inventory.yml"
    inventory.write_text(yaml.safe_dump({"all": {"children": {
        "llm_gpu_legacy_group": {"hosts": {"profile-guest": {}, "llama-cpp-guest": {}, "container-guest": {}}},
        "llm_vllm_group": {"hosts": {"llama-cpp-guest": {}}},
        "llm_gpu_serving_vllm_container_group": {"hosts": {"container-guest": {}}},
    }}}), encoding="utf-8")
    manager = InventoryManager(loader=DataLoader(), sources=[str(inventory)])

    assert [host.name for host in manager.get_hosts(_legacy_play()["hosts"])] == ["profile-guest"]


def test_legacy_and_replacement_engine_plays_precede_the_router_pool():
    hosts = [play.get("hosts", "").split(":", maxsplit=1)[0] for play in _serving_plays()]
    router = hosts.index("llm_router_group")

    assert hosts.index("llm_gpu_legacy_group") < router
    assert hosts.index("llm_gpu_serving_llama_cpp_group") < router
    assert hosts.index("llm_gpu_serving_vllm_group") < router


def test_legacy_play_does_not_override_the_shared_engine_profile_selector():
    text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (SERVING_PLAYBOOK, LLAMACPP_PLAYBOOK, GPU_ENGINE_PLAYBOOK)
    )

    assert "llm_active_profile" not in _legacy_play().get("vars", {})
    assert "llm_gpu_serving_model_cache_mount_path" not in text
    assert "llm_gpu_serving_model_origin_mount_path" not in text


def test_shared_long_context_profile_skips_the_legacy_model_play():
    play = next(play for play in _serving_plays() if play.get("hosts") == "llm_vllm_group")
    converge = next(task for task in play["tasks"] if task.get("block"))

    assert converge["when"] == [
        "llm_active_profile != 'qwen4-35b-a3b-ud-q6-k-xl'",
        "llama_cpp_models | length > 0",
    ]


def test_primary_host_contract_uses_the_registered_artifact():
    result = subprocess.run(
        ["ansible-playbook", "-i", "localhost,", "-c", "local", "-e", "@tests/collection_paths.yml",
         "tests/llm_gpu_legacy/test_render_host_contract.yml"],
        cwd=REPO_ROOT, capture_output=True, text=True, timeout=120, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
