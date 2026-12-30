"""Check the small GPU profile: llama.cpp slots, the pinned GGUF artifact, and vLLM-only installs."""

from __future__ import annotations

from _inventory_contract import REPO_ROOT, _load
from test_engine_profiles import (
    _artifacts,
    _exec_start,
    _profiles,
    _registry_profiles,
    _render,
)


def test_small_profile_renders_the_pinned_gguf_with_llama_cpp():
    artifact = _registry_profiles()["small"]["artifact"]
    exec_start = _exec_start(_render("small", _profiles()["small"]))

    assert f"/cache/models/{artifact['hf_repo']}/{artifact['gguf_file']}" in exec_start
    for flag in ("--ctx-size 32768", "--parallel 4", "--n-gpu-layers 99", "--flash-attn on", "--jinja"):
        assert flag in exec_start
    assert "vllm serve" not in exec_start
    assert "--tool-call-parser" not in exec_start


def test_the_small_guest_selects_the_small_profile_and_its_own_cache():
    host_vars = _load(REPO_ROOT / "inventory/host_vars/llm-blackwell-7-96GB-small.yml")

    assert host_vars["llm_active_profile"] == "small"
    assert host_vars["llm_gpu_serving_model_cache_mount_path"] == "/var/lib/llm"


def test_small_artifact_is_the_pinned_gguf_and_the_nvfp4_artifact_is_benchmark_only():
    small_artifact = _registry_profiles()["small"]["artifact"]
    assert small_artifact["revision"] == "3885219b6810b007914f3a7950a8d1b469d598a5"
    assert small_artifact["include_globs"] == ["Qwen3.5-9B-Q4_K_M.gguf"]
    assert small_artifact["format"] == "GGUF"
    assert small_artifact["quantization"] == "Q4_K_M"
    assert small_artifact["gguf_file"] == "Qwen3.5-9B-Q4_K_M.gguf"
    assert small_artifact["serving_profile"] == "small"
    assert small_artifact["model_store"] is True
    assert small_artifact["model_store_profile"] == "small"
    assert small_artifact["model_store_size_bytes"] == 5680522464

    old_nvfp4 = next(
        artifact for artifact in _artifacts() if artifact["artifact_id"] == "qwen35-9b-nvfp4"
    )
    assert old_nvfp4["use"] == "benchmark-only"
    assert old_nvfp4["model_store"] is False
    assert "serving_profile" not in old_nvfp4


def test_k2_horizon_is_a_pinned_high_reasoning_trial_profile():
    entry = _registry_profiles()["small-k2-horizon"]
    artifact = entry["artifact"]
    assert entry["route_group"] == "small-trial-gpu"
    assert entry["api_port_key"] == "llm_fast_trial_api"
    assert entry["catalog_profile"] == entry["profile"]
    assert artifact["revision"] == "7a75dbda05e3d440351543131ff3f7fa5687e879"
    assert artifact["gguf_file"] == "K2-Horizon-7B-Q4_K_M.gguf"
    assert artifact["quantization"] == "Q4_K_M"
    assert artifact["model_store_size_bytes"] == 5592217984
