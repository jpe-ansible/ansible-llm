"""Render and profile contract tests for the vllm_container_serving role."""

from __future__ import annotations

import json
import runpy
from pathlib import Path

import jinja2
import yaml
from _collection_files import role_dir
from test_engine_profiles import _registry_profiles

REPO_ROOT = Path(__file__).resolve().parents[2]
ROLE_ROOT = role_dir("vllm_container_serving")


def _load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _render_default_profile(port: int = 8000) -> str:
    engine_defaults = _load_yaml(ROLE_ROOT / "defaults/main/00-engine.yml")
    profiles_defaults = _load_yaml(ROLE_ROOT / "defaults/main/10-profiles.yml")
    families_defaults = _load_yaml(ROLE_ROOT / "defaults/main/11-profile-families.yml")

    env = jinja2.Environment(keep_trailing_newline=True, trim_blocks=True)
    env.filters["to_json"] = lambda val, **kw: json.dumps(val, **kw)
    env.filters["combine"] = lambda value, updates: {**value, **updates}
    width = runpy.run_path(str(ROLE_ROOT.parents[1] / "plugins/filter/parallel_width.py"))
    env.filters["jpe_ansible.llm_serving.llm_parallel_width"] = width["parallel_width"]

    context = {
        **engine_defaults,
        **profiles_defaults,
        **families_defaults,
        "ansible_facts": {"default_ipv4": {"address": "LISTEN_ADDRESS"}},
        "container_models_cache_mount_path": "/var/cache",
        "tofu_data": {"constants": {"service_ports": {"llm_fast_api": port}}},
        "llm_active_profile": "qwen4-35b-a3b-fp8-vllm-container",
        "llm_gpu_active_profiles_by_engine": {
            "vllm_container": "qwen4-35b-a3b-fp8-vllm-container"
        },
        "nvidia_gpu_guest_registry_by_profile": _registry_profiles(),
    }

    # Resolve Jinja2 expressions in defaults iteratively.
    def resolve(value):
        if isinstance(value, str) and "{{" in value:
            stripped = value.strip()
            if stripped.startswith("{{") and stripped.endswith("}}") and stripped.count("{{") == 1:
                return env.compile_expression(stripped[2:-2].strip())(context)
            return env.from_string(value).render(context)
        if isinstance(value, dict):
            return {k: resolve(v) for k, v in value.items()}
        if isinstance(value, list):
            return [resolve(v) for v in value]
        return value

    context["vllm_container_serving_active_profile"] = resolve(
        context["vllm_container_serving_active_profile"]
    )
    for _ in range(3):
        for key in list(context):
            context[key] = resolve(context[key])

    profile = context["vllm_container_serving_profiles_core"]["qwen4-35b-a3b-fp8-vllm-container"]
    template = env.from_string((ROLE_ROOT / "templates/vllm-container.container.j2").read_text(encoding="utf-8"))
    return template.render(vllm_container_serving_profile=profile)


def test_inventory_selects_only_unassigned_guests_for_the_container_profile() -> None:
    tasks = _load_yaml(REPO_ROOT / "inventory/load_tofu/add_profile_guest_groups.yml")
    task = next(
        item
        for item in tasks
        if item.get("ansible.builtin.add_host", {}).get("groups")
        == "llm_gpu_serving_vllm_container_group"
    )
    environment = jinja2.Environment()

    def selected(tags: list[str], identity: str | None, profile: str) -> bool:
        context = {
            "item": {"key": "fixture", "value": {"tags": tags, "llm_gpu_engine_identity": identity}},
            "hostvars": {"fixture": {"llm_active_profile": profile}},
        }
        return all(environment.compile_expression(condition)(context) for condition in task["when"])

    active = "qwen4-35b-a3b-fp8-vllm-container"
    assert selected(["nvidia-gpu", "llm-vllm"], "", active)
    assert not selected(["nvidia-gpu", "llm-vllm"], "", "qwen4-35b-a3b-ud-q6-k-xl")
    assert not selected(["nvidia-gpu", "llm-vllm"], "vllm", active)


def test_quadlet_uses_registered_model_directory_and_served_names() -> None:
    port = 8000
    registry_profile = _registry_profiles()["qwen4-35b-a3b-fp8-vllm-container"]
    model_dir = f"/var/cache/models/{registry_profile['upstream_model_id']}"
    rendered = _render_default_profile(port=port)
    served_model_names = " ".join(registry_profile["served_model_ids"])

    assert "Description=vLLM serving qwen4-35b-a3b" in rendered
    assert f"Volume={model_dir}:/model:ro" in rendered
    assert f"--served-model-name {served_model_names} " in rendered
