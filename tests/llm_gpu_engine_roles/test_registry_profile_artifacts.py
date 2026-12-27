"""Validate artifact registration as the source for GPU profile metadata."""

import re

import yaml
from test_engine_profiles import (
    LEGACY_ROOT,
    _artifacts,
    _catalog_model,
    _registry_entries,
    _registry_profiles,
)
from test_sglang_profiles import _all_profiles


def test_artifact_registry_is_the_only_source_for_model_files_and_quantization():
    artifacts = _artifacts()
    artifact_ids = [artifact["artifact_id"] for artifact in artifacts]
    assert len(artifact_ids) == len(set(artifact_ids))

    required = {
        "artifact_id",
        "hf_repo",
        "include_globs",
        "format",
        "quantization",
        "engines",
        "use",
    }
    assert all(required <= artifact.keys() for artifact in artifacts)
    assert all(artifact["include_globs"] for artifact in artifacts)
    assert all(artifact["use"] in {"serving", "benchmark-only"} for artifact in artifacts)

    campaign_artifacts = [artifact for artifact in artifacts if "model_size" in artifact]
    assert all(artifact["model_task"] for artifact in campaign_artifacts)
    assert all(artifact["model_task_source"] in {"model_card", "inferred"} for artifact in campaign_artifacts)
    assert all("model_task" not in artifact or "model_task_source" in artifact for artifact in artifacts)

    registry_entries = _registry_entries()
    assert all("artifact_id" in entry for entry in registry_entries)
    assert all(
        not {"hf_repo", "include_globs", "format", "quantization"} & entry.keys()
        for entry in registry_entries
    )
    assert all(
        not {"quant", "gguf_file"} & profile.keys() for profile in _all_profiles().values()
    )

    profiles = _registry_profiles()
    assert profiles["small"]["artifact_id"] == "qwen35-9b-q4-k-m"
    assert all(
        model["artifact"]["use"] == "serving"
        for name, model in profiles.items()
        if name != "max"
    )
    assert profiles["max"]["enabled"] is False
    assert profiles["max"]["servable"] is False
    assert profiles["max"]["artifact"]["artifact_id"] == "flash-next-iq3-s"
    q6 = next(item for item in artifacts if item["artifact_id"] == "qwen4-35b-a3b-ud-q6-k-xl")
    assert q6["engines"] == ["llama_cpp"]
    assert q6["format"] == "GGUF"
    assert profiles["max"]["artifact"]["use"] == "benchmark-only"
    assert profiles["small"]["artifact"]["engines"] == ["llama_cpp"]
    primary = profiles["qwen4-35b-a3b-fp8-vllm-container"]
    assert primary["artifact_id"] == "qwen4-35b-a3b-fp8-vllm-container"
    assert primary["artifact"]["format"] == "safetensors"
    assert primary["artifact"]["engines"] == ["vllm_container"]


def test_flash_next_backup_artifact_has_no_serving_profile():
    defaults = yaml.safe_load(
        (LEGACY_ROOT / "defaults/main/10-profiles.yml").read_text(encoding="utf-8")
    )
    profile_name = "flash-next-small-128k-8"
    profile = defaults["llm_profiles"][profile_name]
    artifact = next(
        artifact
        for artifact in _artifacts()
        if artifact["artifact_id"] == "flash-next-unsloth-gguf"
    )

    assert profile["enabled"] is False
    assert profile_name not in _registry_profiles()
    assert "serving_profile" not in artifact
    assert artifact["use"] == "benchmark-only"
    gpu_max = _registry_profiles()["max"]
    assert gpu_max["enabled"] is False
    assert gpu_max["servable"] is False
    assert gpu_max["artifact"]["artifact_id"] == "flash-next-iq3-s"
    assert "serving_profile" not in gpu_max["artifact"]
    assert re.fullmatch(r"[0-9a-f]{40}", artifact["revision"])


def test_best_liked_mid_flash_next_quant_is_revision_pinned():
    artifact = next(
        artifact
        for artifact in _artifacts()
        if artifact["artifact_id"] == "flash-next-unsloth-ud-q3-k-xl"
    )

    assert artifact["quantization"] == "UD-Q3_K_XL"
    assert artifact["include_globs"] == ["UD-Q3_K_XL/*"]
    assert re.fullmatch(r"[0-9a-f]{40}", artifact["revision"])
    assert artifact["use"] == "benchmark-only"


def test_qwen4_gguf_quants_and_embedded_mtp_head_are_pinned_with_q6_serving():
    artifacts = {artifact["artifact_id"]: artifact for artifact in _artifacts()}
    quantizations = {
        "qwen4-35b-a3b-ud-q3-k-xl": ("UD-Q3_K_XL", ["UD-Q3_K_XL/*"]),
        "qwen4-35b-a3b-ud-q4-k-xl": ("UD-Q4_K_XL", ["UD-Q4_K_XL/*"]),
        "qwen4-35b-a3b-ud-q5-k-xl": ("UD-Q5_K_XL", ["UD-Q5_K_XL/*"]),
        "qwen4-35b-a3b-ud-q6-k-xl": (
            "UD-Q6_K_XL",
            ["UD-Q6_K_XL/*", "mmproj-F16.gguf"],
        ),
        "qwen4-35b-a3b-q8-0": ("Q8_0", ["Q8_0/*"]),
    }
    revision = "85a51187d937d87d799be9a10fa30732ee31432c"

    for artifact_id, (quantization, include_globs) in quantizations.items():
        artifact = artifacts[artifact_id]
        assert artifact["revision"] == revision
        assert artifact["include_globs"] == include_globs
        assert artifact["format"] == "GGUF"
        assert artifact["quantization"] == quantization
        assert artifact["engines"] == ["llama_cpp"]
        assert artifact["use"] == (
            "serving" if artifact_id == "qwen4-35b-a3b-ud-q6-k-xl" else "benchmark-only"
        )

    q6 = artifacts["qwen4-35b-a3b-ud-q6-k-xl"]
    assert q6["model_store_size_bytes"] == 52211487008
    assert q6["gpu_resident_size_bytes"] == 30450999392
    assert q6["gguf_file"] == "UD-Q6_K_XL/Qwen4-35B-A3B-UD-Q6_K_XL-00001-of-00002.gguf"
    assert q6["mmproj_file"] == "mmproj-F16.gguf"
    assert q6["required_artifact_ids"] == ["qwen4-35b-a3b-mmproj-f16"]

    assert "qwen4-35b-a3b-mtp-q8-0" not in artifacts
    qwen4_artifacts = {
        artifact_id: artifact
        for artifact_id, artifact in artifacts.items()
        if artifact_id.startswith("qwen4-35b-a3b-")
    }
    assert all(
        "MTP/mtp-" not in selector
        for artifact in qwen4_artifacts.values()
        for selector in artifact.get("include_globs", [])
    )
    sidecars = ["qwen4-35b-a3b-mmproj-f16"]
    assert len({artifacts[a]["hf_repo"] for a in [*quantizations, *sidecars]}) == 1
    assert artifacts["qwen4-35b-a3b-ud-q4-k-xl"]["required_artifact_ids"] == [
        "qwen4-35b-a3b-mmproj-f16"
    ]
    assert artifacts["qwen4-35b-a3b-mmproj-f16"]["include_globs"] == ["mmproj-F16.gguf"]


def test_qwen4_medium_profile_matches_catalog_limits():
    profiles = yaml.safe_load(
        (LEGACY_ROOT / "defaults/main/10-profiles.yml").read_text(encoding="utf-8")
    )["llm_profiles"]
    profile = profiles["qwen4-35b-a3b-ud-q6-k-xl"]
    selected_model = _registry_profiles()["qwen4-35b-a3b-fp8-vllm-container"]
    catalog_model = _catalog_model(selected_model["client_model_id"])
    assert profile["max_model_len"] == catalog_model["context_window"]
    assert profile["max_num_seqs"] == catalog_model["max_parallel_requests"]
