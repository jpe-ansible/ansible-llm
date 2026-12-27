"""Check the llama_cpp engine path: GGUF profiles render a llama-server unit from profile and registry fields."""

from __future__ import annotations

import fnmatch

from llm_gpu_engine_roles.test_engine_profiles import (
    _artifacts,
    _exec_start,
    _profiles,
    _registry_entries,
    _registry_profiles,
    _render,
)


def _llama_profiles() -> dict:
    return {name: profile for name, profile in _profiles().items() if profile["engine"] == "llama_cpp"}


def test_every_registered_gguf_profile_renders_a_llama_server_command_from_profile_and_registry_fields():
    profiles = _llama_profiles()
    registered = _registry_profiles()
    registry_profiles = registered.keys() & profiles.keys()
    assert registry_profiles == {"small", "max", "glm-flash"}
    for name in registry_profiles:
        profile = profiles[name]
        unit = _render(name, profile)
        exec_start = _exec_start(unit)
        registry = registered[name]
        artifact = registry["artifact"]
        assert f"--model /cache/models/{artifact['hf_repo']}/{artifact['gguf_file']}" in exec_start
        assert f"--alias {registry['upstream_model_id']}" in exec_start


def test_flash_next_backup_keeps_its_artifact_metadata_without_a_serving_route():
    artifact = next(
        artifact
        for artifact in _artifacts()
        if artifact["artifact_id"] == "flash-next-unsloth-gguf"
    )
    entries = _registry_entries()

    assert artifact["format"] == "GGUF"
    assert artifact["gguf_draft_file"].endswith(".gguf")
    assert artifact["use"] == "benchmark-only"
    assert "serving_profile" not in artifact
    assert all(entry["profile"] != "flash-next-gguf" for entry in entries)


def test_each_served_gguf_artifact_names_one_literal_file_its_selector_downloads():
    registry_profiles = _registry_profiles()
    for name, profile in _llama_profiles().items():
        if not profile["enabled"] or name not in registry_profiles:
            continue
        registry = registry_profiles[name]
        if not registry["enabled"] or not registry["servable"]:
            continue
        artifact = registry["artifact"]
        assert artifact["format"] == "GGUF"
        assert "llama_cpp" in artifact["engines"]
        assert artifact["use"] == "serving"
        gguf_file = artifact["gguf_file"]
        assert gguf_file.endswith(".gguf")
        assert not any(character in gguf_file for character in "*?[")
        assert any(fnmatch.fnmatch(gguf_file, glob) for glob in artifact["include_globs"])


def test_registry_enables_only_serving_and_catalog_entries():
    entries = _registry_entries()
    for entry in entries:
        if entry["profile"] == "qwen4-35b-a3b-fp8-vllm-container":
            assert entry["enabled"] is True
            assert entry["servable"] is True
            continue
        if entry["profile"].startswith("nemotron-bolt-"):
            assert entry["enabled"] is True
            assert entry["servable"] is False
            assert entry["catalog_profile"] == entry["profile"]
            assert entry["lifecycle"] == "current"
            continue
        assert entry["enabled"] is False
        assert entry["servable"] is False
