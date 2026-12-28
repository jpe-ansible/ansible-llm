"""The Ada small lane selects MiMo and resolves both speech GGUFs."""

from __future__ import annotations

import ast
from pathlib import Path

import jinja2
import yaml
from _collection_files import source_file

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load(path: str):
    return yaml.safe_load((source_file(path)).read_text(encoding="utf-8"))


def _artifacts() -> list[dict]:
    paths = sorted((REPO_ROOT / "llm-models.d").glob("*artifacts*.yml"))
    return [
        artifact
        for path in paths
        for key, entries in yaml.safe_load(path.read_text(encoding="utf-8")).items()
        if key.startswith("_llm_model_artifacts") or key.endswith("_artifacts")
        for artifact in entries
    ]


def _registry_entries() -> list[dict]:
    paths = [REPO_ROOT / f"llm-models.d/{name}" for name in ("60-gpu.yml", "61-gpu-sweeps.yml", "62-gpu-matrix.yml")]
    return [
        entry
        for path in paths
        for key, entries in yaml.safe_load(path.read_text(encoding="utf-8")).items()
        if key.startswith("_llm_registry_gpu")
        for entry in entries
    ]


def _combine(left: dict, right: dict, recursive: bool = False) -> dict:
    combined = dict(left)
    for key, value in right.items():
        if recursive and isinstance(combined.get(key), dict) and isinstance(value, dict):
            combined[key] = _combine(combined[key], value, recursive=True)
        else:
            combined[key] = value
    return combined


def _jinja() -> jinja2.Environment:
    env = jinja2.Environment()
    env.filters["combine"] = _combine
    # The registry index renders `enabled | default(true) | bool` on co-resident routes.
    env.filters["bool"] = bool
    return env


def _loaded_profiles(co_resident_route_overrides=None) -> dict:
    """Render the role's registry index for the Ada embed host.

    co_resident_route_overrides None renders the host's own inventory override;
    pass a dict ({} for none) to render the catalog's declared routes.
    """
    tasks = _load("roles/llm_gpu_serving/tasks/load-registry.yml")
    index = next(task for task in tasks if task.get("name") == "Index serving profiles with their model artifacts")
    profiles = _load("roles/llm_gpu_serving/defaults/main/10-profiles.yml")["llm_profiles"]
    host = _load("inventory/host_vars/llm-ada-lovelace-6X-16GB-embed.yml")
    profiles = _combine(profiles, host["llm_gpu_serving_profile_overrides"], recursive=True)
    artifacts = _artifacts()
    artifact_ids = {item["artifact_id"]: item for item in artifacts}
    registry = [
        item for item in _registry_entries()
        if item["profile"] in {"small", "speech"}
    ]
    if co_resident_route_overrides is None:
        co_resident_route_overrides = host.get("llm_gpu_serving_co_resident_route_overrides", {})
    result = _jinja().from_string(
        index["ansible.builtin.set_fact"]["llm_gpu_serving_registry_by_profile"]
    ).render(
        llm_gpu_serving_registry_profiles=registry,
        llm_gpu_serving_profiles=profiles,
        llm_gpu_serving_profile_artifact_overrides=host["llm_gpu_serving_profile_artifact_overrides"],
        llm_gpu_serving_co_resident_route_overrides=co_resident_route_overrides,
        llm_gpu_serving_artifacts_by_id=artifact_ids,
        llm_gpu_serving_model_cache_path="/var/lib/llm/models",
    )
    resolved = ast.literal_eval(result)
    return _combine(profiles, resolved, recursive=True)


def test_ada_small_profile_selects_the_pinned_mimo_gguf():
    host = _load("inventory/host_vars/llm-ada-lovelace-6X-16GB-embed.yml")
    profiles = _loaded_profiles()
    small = profiles["small"]
    artifact = small["artifact"]

    assert host["llm_active_profile"] == "small"
    assert host["llm_router_gpu_member"] is False
    assert host["llm_gpu_serving_profile_overrides"]["small"] == {
        "max_model_len": 4096,
        "max_num_seqs": 2,
    }
    assert host["llm_gpu_serving_profile_artifact_overrides"]["small"] == "mimo-9b-q4-k-m"
    assert (small["max_model_len"], small["max_num_seqs"]) == (4096, 2)
    assert artifact["artifact_id"] == "mimo-9b-q4-k-m"
    assert artifact["revision"] == "4371da10c84fb26da3592d4cf312d24aa82b7b65"
    assert artifact["gguf_file"] == "MiMo-V2.6-Distill-Qwen-9B-Q4_K_M.gguf"
    assert artifact["sha256"] == "4bca6f18c73f72270c7a20c2ea2bea581de8246e318714277120369d34048c81"
    assert artifact["model_store_size_bytes"] == 5841049120
    assert artifact["serving_profile"] == "small"
    assert artifact["engines"] == ["llama_cpp"]


def test_nvidia_llama_cpp_play_converges_co_resident_speech_only_when_selected():
    plays = _load("playbooks/llm-serving-llama-cpp.yml")
    play = next(item for item in plays if item["hosts"] == "llm_vllm_group")
    task = next(item for item in play["tasks"] if "co-resident" in item["name"])
    includes = [step["ansible.builtin.include_role"] for step in task["block"] if "ansible.builtin.include_role" in step]

    assert task["when"] == "llm_gpu_serving_co_resident_profiles | default([]) | length > 0"
    assert includes == [{"name": "jpe_ansible.llm_serving.llm_gpu_serving", "tasks_from": "co-resident.yml"}]
    assert task["rescue"][0]["vars"]["_isolated_play_name"] == "llm_gpu_serving_co_resident"


def test_speech_uses_the_fast_api_port_key():
    host = _load("inventory/host_vars/llm-ada-lovelace-6X-16GB-embed.yml")

    assert host["llm_gpu_serving_api_port_key"] == "llm_fast_api"
