"""Check that engine roles own disjoint profiles and retain registry contracts."""

from __future__ import annotations

import json
from pathlib import Path

import jinja2
import yaml
from _collection_files import collection_file, role_dir

REPO_ROOT = Path(__file__).resolve().parents[2]
VLLM_ROOT = role_dir("vllm_serving")
LLAMACPP_ROOT = role_dir("llamacpp_serving")
LEGACY_ROOT = role_dir("llm_gpu_serving")
REGISTRY_FILES = (
    REPO_ROOT / "llm-models.d/60-gpu.yml",
    REPO_ROOT / "llm-models.d/61-gpu-sweeps.yml",
    REPO_ROOT / "llm-models.d/62-gpu-matrix.yml",
)
ARTIFACT_FILES = tuple(sorted((REPO_ROOT / "llm-models.d").glob("*artifacts*.yml")))


def _vllm_profiles() -> dict:
    core = yaml.safe_load((VLLM_ROOT / "defaults/main/10-profiles.yml").read_text(encoding="utf-8"))[
        "vllm_serving_profiles_core"
    ]
    families = yaml.safe_load(
        (VLLM_ROOT / "defaults/main/11-profile-families.yml").read_text(encoding="utf-8")
    )["vllm_serving_profiles_specialized"]
    return {**core, **families}


def _profiles() -> dict:
    vllm = _vllm_profiles()
    llamacpp = yaml.safe_load(
        (LLAMACPP_ROOT / "defaults/main/10-profiles.yml").read_text(encoding="utf-8")
    )["llamacpp_serving_profiles"]
    return {**vllm, **llamacpp}


def _artifacts() -> list[dict]:
    return [
        artifact
        for path in ARTIFACT_FILES
        for key, entries in yaml.safe_load(path.read_text(encoding="utf-8")).items()
        if key.startswith("_llm_model_artifacts") or key.endswith("_artifacts")
        for artifact in entries
    ]


def _catalog_model(model_name: str) -> dict:
    catalog_path = collection_file("dryvist/homelab/roles/llm_model_catalog/files/model-catalog.json")
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    matches = [
        model
        for model in catalog["llm_model_catalog_models"]
        if model["name"] == model_name
    ]
    assert len(matches) == 1, f"Expected one homelab-contracts catalog model named {model_name}."
    return matches[0]


def _registry_entries() -> list[dict]:
    return [
        entry
        for path in REGISTRY_FILES
        for key, entries in yaml.safe_load(path.read_text(encoding="utf-8")).items()
        if key.startswith("_llm_registry_gpu")
        for entry in entries
    ]


def _registry_profiles() -> dict:
    entries = _registry_entries()
    artifacts = _artifacts()
    by_id = {artifact["artifact_id"]: artifact for artifact in artifacts}
    return {
        entry["profile"]: {
            **entry,
            "artifact": by_id[entry["artifact_id"]],
            "upstream_model_id": by_id[entry["artifact_id"]]["hf_repo"],
            "served_model_ids": [
                entry["client_model_id"],
                by_id[entry["artifact_id"]]["hf_repo"],
                *[
                    by_id[artifact_id]["hf_repo"]
                    for artifact_id in entry.get("additional_served_model_artifact_ids", [])
                ],
            ],
        }
        for entry in entries
    }


def _comment_filter(text: str) -> str:
    return "\n".join(f"# {line}" if line else "#" for line in str(text).splitlines())


def _render(profile_name: str, profile: dict) -> str:
    is_vllm = profile["engine"] == "vllm"
    role_root = VLLM_ROOT if is_vllm else LLAMACPP_ROOT
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(role_root / "templates"),
        trim_blocks=True,
        lstrip_blocks=False,
        undefined=jinja2.StrictUndefined,
    )
    env.filters["comment"] = _comment_filter
    env.filters["mandatory"] = lambda value, message="": value
    env.filters["to_json"] = json.dumps
    env.filters["combine"] = lambda value, updates: {**value, **updates}
    resolved_profile = {
        **profile,
        "port": env.from_string(str(profile["port"])).render(
            nvidia_gpu_guest_api_port=10434,
            llm_gpu_serving_api_port=10434,
            llm_gpu_serving_co_resident_api_port=10435,
        ),
    }
    registry_model = _registry_profiles()[profile_name]
    common = {
        "ansible_managed": "Managed by Ansible",
        "ansible_facts": {"default_ipv4": {"address": "LISTEN_ADDRESS"}},
        "nvidia_gpu_guest_user": "llm-gpu-serving",
        "nvidia_gpu_guest_group": "llm-gpu-serving",
        "nvidia_gpu_guest_data_dir": "/var/lib/llm-gpu-serving",
        "nvidia_gpu_guest_model_cache_path": "/cache/models",
        "nvidia_gpu_guest_venv": "/opt/llm-gpu-serving/venv",
        "nvidia_gpu_guest_cuda_home": "/usr/local/cuda-X.Y",
        "nvidia_gpu_guest_hf_home": "HF_CACHE_HOME",
        "nvidia_gpu_guest_listen_host": "LISTEN_ADDRESS",
    }
    if is_vllm:
        template = "vllm-serving.service.j2"
        values = {
            **common,
            "vllm_serving_profile_name": profile_name,
            "vllm_serving_profile": resolved_profile,
            "vllm_serving_profile_registry_model": registry_model,
            "vllm_serving_profile_model_dir": f"/cache/models/{registry_model['artifact']['hf_repo']}",
            "nvidia_gpu_guest_artifacts_by_id": {
                artifact["artifact_id"]: artifact for artifact in _artifacts()
            },
        }
    else:
        template = "llamacpp-serving.service.j2"
        values = {
            **common,
            "llamacpp_serving_install_dir": "/opt/llm-gpu-serving/llama.cpp",
            "llamacpp_serving_server_bin": "/opt/llm-gpu-serving/llama.cpp/llama-server",
            "llamacpp_serving_profile_name": profile_name,
            "llamacpp_serving_profile": resolved_profile,
            "llamacpp_serving_profile_registry_model": registry_model,
            "llamacpp_serving_profile_model_dir": f"/cache/models/{registry_model['artifact']['hf_repo']}",
        }
    return env.get_template(template).render(**values)


def _exec_start(unit: str) -> str:
    start = unit.split("ExecStart=", maxsplit=1)[1].split("\n\n[Install]", maxsplit=1)[0]
    return start.replace("\\\n", " ").strip()


def test_enabled_profiles_have_registry_entries():
    profiles = _profiles()
    # Registry equality across every engine lives in test_sglang_profiles.py.
    assert {
        name for name, profile in profiles.items() if profile.get("enabled", True)
    } - {"max"} <= set(_registry_profiles())


def test_vllm_units_use_registered_model_paths_and_parser_overrides():
    profiles = _profiles()
    registry_profiles = _registry_profiles()
    for name, profile in profiles.items():
        if profile["engine"] != "vllm" or not profile.get("enabled", True):
            continue
        exec_start = _exec_start(_render(name, profile))
        registry_model_id = registry_profiles[name]["upstream_model_id"]
        artifact = registry_profiles[name]["artifact"]
        assert f"vllm serve /cache/models/{registry_model_id}" in exec_start
        assert f"--served-model-name {registry_model_id}" in exec_start
        if tool_parser := artifact.get("tool_call_parser"):
            assert f"--tool-call-parser {tool_parser}" in exec_start
        if reasoning_parser := artifact.get("reasoning_parser"):
            assert f"--reasoning-parser {reasoning_parser}" in exec_start
        if artifact.get("trust_remote_code"):
            assert "--trust-remote-code" in exec_start
        if plugin := artifact.get("reasoning_parser_plugin"):
            assert f"--reasoning-parser-plugin /cache/models/{registry_model_id}/{plugin}" in exec_start
