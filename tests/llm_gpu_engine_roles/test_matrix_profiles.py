"""Check requested speculative, context, and sampling profile dimensions."""

from pathlib import Path

import yaml
from _collection_files import role_dir
from test_engine_profiles import _artifacts, _vllm_profiles

ROOT = Path(__file__).resolve().parents[2]
VLLM_PROFILES = _vllm_profiles()
GPU_MATRIX = yaml.safe_load((ROOT / "llm-models.d/62-gpu-matrix.yml").read_text())[
    "_llm_registry_gpu_matrix"
]


def test_flash_next_profiles_have_no_route():
    assert all(entry["artifact_id"] not in {"flash-next-unsloth-gguf", "flash-next-nvfp4-radixark"}
               for entry in GPU_MATRIX)


def test_matrix_profiles_stay_within_the_registered_artifact_context():
    artifacts = {artifact["artifact_id"]: artifact for artifact in _artifacts()}
    llama_profiles = yaml.safe_load(
        (role_dir("llamacpp_serving") / "defaults/main/10-profiles.yml").read_text()
    )["llamacpp_serving_profiles"]
    legacy_profiles = yaml.safe_load(
        (role_dir("llm_gpu_serving") / "defaults/main/10-profiles.yml").read_text()
    )["llm_profiles"]

    for entry in GPU_MATRIX:
        artifact = artifacts[entry["artifact_id"]]
        if "catalog_profile" in entry:
            assert legacy_profiles[entry["profile"]]["max_model_len"] <= artifact["context_window_tokens"]
        else:
            assert entry["context_window"] + entry["max_output_tokens"] <= artifact["context_window_tokens"]
        for profiles in (VLLM_PROFILES, llama_profiles, legacy_profiles):
            if entry["profile"] in profiles:
                assert profiles[entry["profile"]]["max_model_len"] <= artifact["context_window_tokens"]


def test_radixark_flash_next_artifact_is_pinned_for_sglang_without_a_route():
    artifact = next(
        artifact
        for artifact in _artifacts()
        if artifact["artifact_id"] == "flash-next-nvfp4-radixark"
    )

    assert artifact["revision"] == "7b719225242aacd3dbd3f9407468c2ee9a9d2594"
    assert artifact["engines"] == ["sglang"]
    assert artifact["use"] == "benchmark-only"
    assert "serving_profile" not in artifact
    assert all(profile["artifact_id"] != artifact["artifact_id"] for profile in GPU_MATRIX)
