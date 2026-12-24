"""Selector-driven serving and router inventory projection contracts."""

from __future__ import annotations

import jinja2

from _group_vars import load_group_vars_all
from _inventory_contract import (
    GPU_ENGINE_PLAYBOOK,
    REPO_ROOT,
    SITE_PLAYBOOK,
    _load,
    _walk,
)

from _collection_files import role_dir


def test_site_reaches_the_serving_playbook_without_a_tag_filter():
    imports = [play for play in _load(SITE_PLAYBOOK) if play.get("ansible.builtin.import_playbook") == "llm-serving.yml"]

    assert len(imports) == 1
    assert "tags" not in imports[0]


def test_each_engine_profile_and_router_alias_follow_the_single_tofu_selector():
    all_vars = load_group_vars_all()
    profiles_by_engine = all_vars["llm_gpu_active_profiles_by_engine"]
    assert profiles_by_engine["llama_cpp"] == "qwen4-35b-a3b-ud-q6-k-xl"
    llama_cpp_group = _load(
        REPO_ROOT / "inventory/group_vars/llm_gpu_serving_llama_cpp_group.yml"
    )
    assert llama_cpp_group["llm_active_profile"] == "nemotron-bolt-64k-16"
    generic_profiles = _load(
        role_dir("llm_gpu_serving") / "defaults/main/10-profiles.yml"
    )["llm_profiles"]
    flash_next = generic_profiles["flash-next-small-128k-8"]
    bolt_64k = generic_profiles["nemotron-bolt-64k-16"]
    bolt_256k = generic_profiles["nemotron-bolt-256k-24"]
    assert (bolt_64k["max_model_len"], bolt_64k["max_num_seqs"]) == (65536, 16)
    assert (bolt_256k["max_model_len"], bolt_256k["max_num_seqs"]) == (200000, 24)
    for profile in (bolt_64k, bolt_256k):
        assert {
            key: profile[key]
            for key in ("engine", "flash_attention", "gpu_layers", "kv_cache_dtype")
        } == {
            key: flash_next[key]
            for key in ("engine", "flash_attention", "gpu_layers", "kv_cache_dtype")
        }
    assert profiles_by_engine["vllm"] == "flash-next-64k-8-fp8-mtp"
    assert profiles_by_engine["vllm_container"] == "qwen4-35b-a3b-fp8-vllm-container"
    sglang_profiles = _load(role_dir("sglang_serving") / "defaults/main/10-profiles.yml")[
        "sglang_serving_profiles"
    ]
    assert sglang_profiles[profiles_by_engine["sglang"]]["engine"] == "sglang"

    template = jinja2.Environment().from_string(all_vars["llm_active_profile"])

    def profile(engine: str | None, present_engines: set[str]) -> str:
        data = {} if engine is None else {"llm_gpu_engine": engine}
        hostvars = {"localhost": {"tofu_data": data}}
        groups = {f"llm_gpu_engine_{name}_group": [name] for name in present_engines}
        return template.render(
            hostvars=hostvars,
            groups=groups,
            llm_gpu_active_profiles_by_engine=profiles_by_engine,
        )

    all_engines = {"llama_cpp", "vllm", "sglang", "strata"}
    assert profile("llama_cpp", all_engines) == "qwen4-35b-a3b-ud-q6-k-xl"
    assert profile("vllm", all_engines) == "flash-next-64k-8-fp8-mtp"
    assert profile("sglang", all_engines) == profiles_by_engine["sglang"]
    assert profile("strata", all_engines) == profiles_by_engine["vllm"]
    # Preserve the legacy profile if the selected engine guest is absent.
    assert profile("sglang", {"llama_cpp", "vllm"}) == profiles_by_engine["vllm"]
    assert profile(None, set()) == profiles_by_engine["vllm"]


def test_shared_llama_cpp_profiles_use_the_shared_serving_role_and_selector():
    plays = _load(GPU_ENGINE_PLAYBOOK)
    llamacpp_play = next(
        play for play in plays
        if play.get("hosts") == "llm_gpu_serving_llama_cpp_group"
    )
    tasks = llamacpp_play["tasks"]
    shared = next(
        task for task in tasks
        if task["name"] == "Converge shared llama.cpp profiles through the selector"
    )
    specialized = next(
        task for task in tasks
        if task["name"].startswith("Converge llamacpp_serving")
    )

    shared_roles = [
        task["ansible.builtin.include_role"]
        for task in shared["block"]
        if "ansible.builtin.include_role" in task
    ]
    assert shared_roles == [
        {"name": "jpe_ansible.llm_serving.llama_cpp", "tasks_from": "retire-legacy-llama-swap.yml"},
        {"name": "jpe_ansible.llm_serving.llm_gpu_serving"},
    ]
    legacy_main = _load(role_dir("llama_cpp") / "tasks/main.yml")
    assert any(
        task.get("ansible.builtin.include_tasks") == "retire-legacy-llama-swap.yml"
        for task in legacy_main
    )
    shared_profiles = "llm_gpu_shared_llamacpp_profiles"
    assert llamacpp_play["vars"][shared_profiles] == [
        "nemotron-bolt-64k-16",
        "nemotron-bolt-256k-24",
        "qwen4-35b-a3b-ud-q6-k-xl",
        "moe1-qwen36-n14-s1",
        "moe1-qwen36-n16-s2",
        "moe1-bolt-n38-s1",
        "moe1-bolt-n40-s2",
    ]
    assert shared["when"] == f"llm_active_profile in {shared_profiles}"
    assert specialized["when"] == f"llm_active_profile not in {shared_profiles}"


def test_medium_gpu_host_selects_qwen4_vllm_container_without_a_co_resident_profile():
    host_vars = _load(REPO_ROOT / "inventory/host_vars/llm-blackwell-7-96GB-medium.yml")

    assert host_vars["llm_active_profile"] == "qwen4-35b-a3b-fp8-vllm-container"
    assert host_vars["llm_lane"] == "medium"
    assert "llm_gpu_serving_co_resident_profiles" not in host_vars


def test_shared_llamacpp_group_uses_inventory_cache_or_existing_root_cache():
    group_vars = _load(REPO_ROOT / "inventory/group_vars/llm_gpu_serving_llama_cpp_group.yml")
    cache_path = group_vars["llm_gpu_serving_model_cache_mount_path"]
    template = jinja2.Environment().from_string(cache_path)

    assert template.render(container_models_cache_mount_path="") == "/var/cache"
    assert template.render(container_models_cache_mount_path="/mnt/model-cache") == "/mnt/model-cache"


def test_qwen131k_routes_only_unassigned_vllm_tagged_guests_to_llama_cpp_profile():
    profile_tasks = _load(REPO_ROOT / "inventory/load_tofu/add_profile_guest_groups.yml")
    add_host = next(
        task["ansible.builtin.add_host"]
        for task in _walk(profile_tasks)
        if "ansible.builtin.add_host" in task
    )
    conditions = next(task["when"] for task in _walk(profile_tasks) if "ansible.builtin.add_host" in task)
    environment = jinja2.Environment()

    def selected(tags: list[str], identity: str | None, profile: str, controller: str = "qwen4-35b-a3b-ud-q6-k-xl") -> bool:
        # The task runs on localhost: `controller` is localhost's own profile and must
        # never decide a guest's group; only the guest's hostvars entry may.
        context = {
            "item": {"key": "fixture", "value": {"tags": tags, "llm_gpu_engine_identity": identity}},
            "hostvars": {"fixture": {"llm_active_profile": profile}},
            "llm_active_profile": controller,
        }
        return all(environment.compile_expression(condition)(context) for condition in conditions)

    assert add_host["groups"] == "llm_gpu_serving_llama_cpp_group"
    assert selected(["nvidia-gpu", "llm-vllm"], "", "qwen4-35b-a3b-ud-q6-k-xl")
    assert selected(["nvidia-gpu", "llm-vllm"], None, "qwen4-35b-a3b-ud-q6-k-xl")
    assert not selected(["nvidia-gpu", "llm-vllm"], "vllm", "qwen4-35b-a3b-ud-q6-k-xl")
    assert not selected(["nvidia-gpu", "llm-vllm"], "", "")
    assert not selected(["nvidia-gpu", "llm-vllm"], "", "", controller="qwen4-35b-a3b-ud-q6-k-xl")
