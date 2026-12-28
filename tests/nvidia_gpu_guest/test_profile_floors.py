"""Check the per-profile serving floor schema against the shipped profiles and registry."""

from __future__ import annotations

import yaml
from _collection_files import role_dir
from llm_gpu_engine_roles.test_engine_profiles import _registry_entries

VLLM_CONTAINER_DEFAULTS = role_dir("vllm_container_serving") / "defaults/main/10-profiles.yml"
PROFILE_DEFAULTS = {
    **yaml.safe_load((role_dir("llm_gpu_serving") / "defaults/main/10-profiles.yml").read_text(encoding="utf-8"))["llm_profiles"],
    **yaml.safe_load((role_dir("vllm_serving") / "defaults/main/10-profiles.yml").read_text(encoding="utf-8"))["vllm_serving_profiles_core"],
    **yaml.safe_load((role_dir("vllm_serving") / "defaults/main/11-profile-families.yml").read_text(encoding="utf-8"))["vllm_serving_profiles_specialized"],
    **yaml.safe_load((role_dir("llamacpp_serving") / "defaults/main/10-profiles.yml").read_text(encoding="utf-8"))["llamacpp_serving_profiles"],
    **yaml.safe_load(VLLM_CONTAINER_DEFAULTS.read_text(encoding="utf-8"))["vllm_container_serving_profiles_core"],
}
FLOOR_FIELDS = {
    "concurrency",
    "input_len",
    "output_len",
    "min_tok_s_per_agent",
    "max_ttft_p90_ms",
    "evidence",
}


def _floor_complete(floor: object) -> bool:
    if not isinstance(floor, dict) or not FLOOR_FIELDS <= floor.keys():
        return False
    numeric = ("concurrency", "input_len", "output_len", "min_tok_s_per_agent", "max_ttft_p90_ms")
    return all(float(floor[key]) > 0 for key in numeric) and bool(str(floor["evidence"]).strip())


def test_a_servable_registry_entry_must_carry_a_complete_floor():
    profiles = PROFILE_DEFAULTS
    for entry in _registry_entries():
        if entry.get("servable") is True:
            assert _floor_complete(profiles[entry["profile"]].get("floor")), entry["profile"]
