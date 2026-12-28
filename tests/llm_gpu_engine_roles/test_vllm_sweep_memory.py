"""Keep the prepared vLLM sweep under the card's memory budget."""

from __future__ import annotations

from math import floor
from pathlib import Path

import yaml
from test_engine_profiles import _artifacts, _vllm_profiles

REPO_ROOT = Path(__file__).resolve().parents[2]
REGISTRY_FILES = (
    REPO_ROOT / "llm-models.d/60-gpu.yml",
    REPO_ROOT / "llm-models.d/61-gpu-sweeps.yml",
    REPO_ROOT / "llm-models.d/62-gpu-matrix.yml",
)
GIB = 2**30
GPU_MEMORY_GIB = 96
HOST_MEMORY_RESERVE_GIB = 64
# Expected non-default serving args of the repo's active vLLM profile
# (flash-next-64k-8-fp8-mtp), taken from its definition in
# roles/vllm_serving/defaults/main/10-profiles.yml.


def test_candidate_profiles_fit_the_96_gib_memory_screen_and_stay_inactive():
    profiles = _vllm_profiles()
    entries = [
        entry
        for path in REGISTRY_FILES
        for key, values in yaml.safe_load(path.read_text(encoding="utf-8")).items()
        if key.startswith("_llm_registry_gpu")
        for entry in values
    ]
    artifacts = _artifacts()
    artifacts_by_id = {artifact["artifact_id"]: artifact for artifact in artifacts}
    entries_by_profile = {entry["profile"]: entry for entry in entries}
    candidate_profiles = {
        name for name, profile in profiles.items() if "memory_screen_reserve_gib" in profile
    }

    assert candidate_profiles

    for name in candidate_profiles:
        profile = profiles[name]
        if name not in entries_by_profile:
            assert profile.get("enabled", True) is False
            continue
        entry = entries_by_profile[name]
        artifact = artifacts_by_id[entry["artifact_id"]]
        assert entry["enabled"] is False
        assert entry["servable"] is False
        assert entry["max_parallel_requests"] == (
            64
            if entry["client_model_id"].startswith("gpu-sweep-")
            else profile["max_num_seqs"]
        )
        assert entry["context_window"] + entry["max_output_tokens"] == profile["max_model_len"]

        gpu_resident_size = artifact.get("gpu_resident_size_bytes", artifact["model_store_size_bytes"])
        gpu_resident_size += sum(
            artifacts_by_id[artifact_id]["model_store_size_bytes"]
            for artifact_id in entry.get("required_artifact_ids", [])
        )
        dtype_scale = 0.5 if profile["kv_cache_dtype"] == "fp8" else 1.0
        assert profile["kv_cache_dtype"] in {"auto", "fp8"}
        required_tokens = profile["max_model_len"]
        if profile.get("memory_screen_prompt_lengths"):
            required_tokens = (
                max(profile["memory_screen_prompt_lengths"])
                + profile["memory_screen_output_tokens"]
            ) * profile["max_num_seqs"]
        elif (
            name.startswith(("flash-next-262k-", "nemotron-lightning-1m-"))
            or "mtp" in name
            or name in {"nemotron-lightning-256k-8-fp8", "nemotron-super-vl-64k-8"}
        ):
            required_tokens *= profile["max_num_seqs"]
        total_kv_gib = (
            artifact["kv_cache_bytes_per_token_bf16"]
            * required_tokens
            * dtype_scale
            / GIB
        )
        kv_offloading_gib = profile.get("kv_offloading_size", 0)
        gpu_kv_gib = max(0, total_kv_gib - kv_offloading_gib)
        pool_token_capacity = floor(
            (GPU_MEMORY_GIB * profile["gpu_memory_utilization"]
             - gpu_resident_size / GIB
             - profile["memory_screen_reserve_gib"]
             + kv_offloading_gib)
            * GIB
            / (artifact["kv_cache_bytes_per_token_bf16"] * dtype_scale)
        )
        checkpoint_gib = gpu_resident_size / GIB
        reserve_gib = profile["memory_screen_reserve_gib"]
        estimated_gib = checkpoint_gib + gpu_kv_gib + reserve_gib
        budget_gib = GPU_MEMORY_GIB * profile["gpu_memory_utilization"]
        assert required_tokens <= pool_token_capacity, (
            name, required_tokens, pool_token_capacity
        )
        assert estimated_gib <= budget_gib, (name, estimated_gib, budget_gib, pool_token_capacity)
        if kv_offloading_gib:
            ple_bytes = artifact["model_store_size_bytes"] - artifact.get(
                "gpu_resident_size_bytes", artifact["model_store_size_bytes"]
            )
            assert (ple_bytes / GIB) + kv_offloading_gib <= HOST_MEMORY_RESERVE_GIB


def test_sweep_artifact_sizes_match_the_hugging_face_reads():
    artifacts = [
        artifact
        for artifact in _artifacts()
        if artifact["artifact_id"] in {
            "qwen36-35b-a3b-nvfp4",
            "nemotron-super-120b-a12b-nvfp4",
            "muse-glimmer-30b-nvfp4",
            "nemotron-lightning-30b-a3b-nvfp4",
            "flash-next-nvfp4-nvidia",
        }
    ]
    by_id = {artifact["artifact_id"]: artifact for artifact in artifacts}
    assert {
        artifact_id: by_id[artifact_id]["model_store_size_bytes"]
        for artifact_id in (
            "qwen36-35b-a3b-nvfp4",
            "nemotron-super-120b-a12b-nvfp4",
            "muse-glimmer-30b-nvfp4",
            "nemotron-lightning-30b-a3b-nvfp4",
            "flash-next-nvfp4-nvidia",
        )
    } == {
        "qwen36-35b-a3b-nvfp4": 23462477857,
        "nemotron-super-120b-a12b-nvfp4": 80365684262,
        "muse-glimmer-30b-nvfp4": 24698226650,
        "nemotron-lightning-30b-a3b-nvfp4": 21583785438,
        "flash-next-nvfp4-nvidia": 132734506847,
    }
