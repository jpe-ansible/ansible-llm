"""Check pinned model-store contracts and cache safety across both engine roles."""

from __future__ import annotations

from pathlib import Path

import yaml
from _collection_files import role_dir
from llm_gpu_engine_roles.test_engine_profiles import _artifacts

REPO_ROOT = Path(__file__).resolve().parents[2]
SHARED_ROOT = role_dir("nvidia_gpu_guest")
LOCAL_VERIFIER = SHARED_ROOT / "files/verify-local-model-store.py"


def _model_store() -> list[dict]:
    return [artifact for artifact in _artifacts() if artifact.get("model_store") is True]


def test_model_store_registry_pins_every_artifact_and_covers_each_profile():
    model_store = _model_store()
    assert model_store
    assert {artifact["model_store_profile"] for artifact in model_store} == {
        "small",
        "small-k2-horizon",
        "qwen36-35b-a3b",
        "qwen4-35b-a3b-fp8-vllm-container",
        "max",
        "muse-glimmer-30b",
        "nemotron-lightning-30b-a3b",
        "nemotron-super-vl-64k-8",
        "nemotron-bolt-64k-16",
        "moe1-qwen36-n14-s1",
        "speech",
    }
    assert sum(artifact["model_store_size_bytes"] for artifact in model_store) == 798_829_126_350
    assert all(len(artifact["revision"]) == 40 for artifact in model_store)
    assert all(set(artifact["revision"]) <= set("0123456789abcdef") for artifact in model_store)
    assert {
        "flash-next-nvfp4-nvidia",
        "flash-next-iq3-s",
    } <= {artifact["artifact_id"] for artifact in model_store if artifact.get("model_size")}
    model_store_ids = {artifact["artifact_id"] for artifact in model_store}
    assert "qwen4-35b-a3b-ud-q6-k-xl" in model_store_ids
    assert "qwen4-35b-a3b-fp8-vllm-container" in model_store_ids
    assert "qwen35-9b-q4-k-m" in model_store_ids
    assert {
        "mimo-9b-q4-k-m",
        "qwen3-asr-1-7b-q8-0",
        "ming-3-0-tts-0-5b-q8-0",
    } <= model_store_ids
    assert "k2-horizon-7b-q4-k-m" in model_store_ids
    assert "qwen35-9b-nvfp4" not in model_store_ids
    assert {"bge-m3-q8-0", "bge-reranker-v2-m3-q8-0"} <= model_store_ids
    repositories = {artifact["hf_repo"] for artifact in model_store}
    for repository in repositories:
        entries = [artifact for artifact in model_store if artifact["hf_repo"] == repository]
        assert len({artifact["revision"] for artifact in entries}) == 1
        selectors = [selector for artifact in entries for selector in artifact["include_globs"]]
        assert len(selectors) == len(set(selectors))
        if len(entries) > 1:
            assert all(not any(character in selector for character in "*?[") for selector in selectors)

    assert any(artifact["format"] == "GGUF" and "llama_cpp" in artifact["engines"] for artifact in model_store)
    assert any(artifact["format"] == "safetensors" and "vllm" in artifact["engines"] for artifact in model_store)
    assert any(artifact["format"] == "MLX" and "mlx_lm" in artifact["engines"] for artifact in model_store)
    assert any(artifact["format"] == "GGUF" and artifact.get("gguf_draft_file") for artifact in model_store)
    assert any(
        artifact.get("model_task") == "image-text-to-text"
        and artifact.get("model_size") == "size-large"
        and "vllm" in artifact["engines"]
        for artifact in model_store
    )


def test_model_store_seed_targets_the_writer_and_loops_over_selected_artifacts():
    seed_plays = yaml.safe_load((REPO_ROOT / "playbooks/llm-model-store-seed.yml").read_text(encoding="utf-8"))
    assert seed_plays[0]["ansible.builtin.import_playbook"] == "../inventory/load_tofu.yml"
    seed_playbook = seed_plays[1]
    assert seed_playbook["hosts"] == "llm_model_store_writer_group"
    assert "llm_model_store_seed_artifacts" in seed_playbook["tasks"][0]["loop"]
