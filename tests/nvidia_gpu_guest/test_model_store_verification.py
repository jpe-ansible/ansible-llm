"""Replay local model-store checksums and sanitized target-file provenance."""

from __future__ import annotations

import fnmatch
import hashlib
import importlib.util
import json
import re

from test_model_store import LOCAL_VERIFIER, REPO_ROOT, _model_store

TARGET_FIXTURE = REPO_ROOT / "tests/llm_gpu_engine_roles/fixtures/pro6000-target"
_VERIFIER_SPEC = importlib.util.spec_from_file_location("verify_local_model_store", LOCAL_VERIFIER)
assert _VERIFIER_SPEC is not None and _VERIFIER_SPEC.loader is not None
_VERIFIER = importlib.util.module_from_spec(_VERIFIER_SPEC)
_VERIFIER_SPEC.loader.exec_module(_VERIFIER)


def _captured_target_files() -> dict[str, int]:
    listing = (TARGET_FIXTURE / "model-store-listing.txt").read_text(encoding="utf-8")
    lines = listing.splitlines()
    active_files = lines.index("active_files")
    return {
        filename: int(size_text.split()[0])
        for filename, size_text in (line.split("\t", maxsplit=1) for line in lines[active_files + 1 :])
    }


def _captured_target_repositories() -> set[str]:
    listing = (TARGET_FIXTURE / "model-store-listing.txt").read_text(encoding="utf-8")
    lines = listing.splitlines()
    active_files = lines.index("active_files")
    return {line.rstrip("/") for line in lines[1:active_files] if line.endswith("/")}


def _assert_public_fixture():
    readme = " ".join((TARGET_FIXTURE / "README.md").read_text(encoding="utf-8").split())
    assert "Captured on 2026-10-07 with read-only commands in the live GPU guest" in readme
    assert "nvidia-smi --query-gpu=name,driver_version,memory.total" in readme
    assert "relative model-store listing" in readme
    assert "systemctl cat llm-gpu-serving-qwen36-35b-a3b.service" in readme
    for removed_field in (
        "guest and node identifiers",
        "absolute model-cache mount root",
        "listener address",
        "serials",
        "secret fields",
    ):
        assert removed_field in readme

    public_fixture = "\n".join(
        path.read_text(encoding="utf-8")
        for path in TARGET_FIXTURE.iterdir()
        if path.is_file()
    )
    assert re.search(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", public_fixture) is None
    dotted_tokens = set(re.findall(r"\b(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}\b", public_fixture))
    allowed_dotted_tokens = set(_captured_target_files()) | {
        path.name for path in TARGET_FIXTURE.iterdir() if path.is_file()
    } | {
        "llm-gpu-serving-qwen36-35b-a3b.service",
        "memory.total",
        "multi-user.target",
        "network-online.target",
    }
    assert dotted_tokens <= allowed_dotted_tokens
    assert "LISTEN_ADDRESS" in public_fixture
    assert "{{ llm_gpu_serving_model_cache_path }}" in public_fixture


def test_read_only_verifier_uses_captured_listing_for_repo_file_and_checksum_guard(tmp_path, capsys):
    _assert_public_fixture()
    target_files = _captured_target_files()
    unit = (TARGET_FIXTURE / "rendered-qwen36-35b-a3b.service").read_text(encoding="utf-8")
    served_model = re.search(r"--served-model-name\s+(\S+)", unit)
    assert served_model is not None
    repo_id = served_model.group(1)
    assert repo_id in _captured_target_repositories()
    artifact = next(artifact for artifact in _model_store() if artifact["hf_repo"] == repo_id)
    relative_path = next(
        path
        for path in target_files
        if path == "model.safetensors.index.json"
        and any(fnmatch.fnmatchcase(path, pattern) for pattern in artifact["include_globs"])
    )
    captured_size = target_files[relative_path]
    assert captured_size == 214866

    root = tmp_path / "model-store" / repo_id
    file_path = root / relative_path
    file_path.parent.mkdir(parents=True)
    payload = b"{}\n" + b" " * (captured_size - 3)
    file_path.write_bytes(payload)
    etag = hashlib.sha1(f"blob {len(payload)}\0".encode() + payload).hexdigest()
    metadata_path = root / ".cache/huggingface/download" / f"{relative_path}.metadata"
    metadata_path.parent.mkdir(parents=True)
    metadata_path.write_text(f"{artifact['revision']}\n{etag}\n0\n", encoding="utf-8")
    arguments = [
        "--root",
        str(root),
        "--revision",
        artifact["revision"],
        "--include-globs",
        json.dumps(artifact["include_globs"]),
    ]

    assert _VERIFIER.main(arguments) == 0
    assert "Verified 1 pinned local model-store file(s)" in capsys.readouterr().out
    assert not (root / ".cache/huggingface/model-store-manifest.json").exists()

    metadata_path.write_text(f"{'0' * 40}\n{etag}\n0\n", encoding="utf-8")
    assert _VERIFIER.main(arguments) == 1
    assert "metadata revision differs" in capsys.readouterr().err
    metadata_path.write_text(f"{artifact['revision']}\n{etag}\n0\n", encoding="utf-8")

    no_match = [
        "--root",
        str(root),
        "--revision",
        artifact["revision"],
        "--include-globs",
        json.dumps([relative_path, "missing-*.json"]),
    ]
    assert _VERIFIER.main(no_match) == 1
    assert "no downloaded files: missing-*.json" in capsys.readouterr().err

    file_path.write_bytes(payload[:-1] + b"x")
    assert _VERIFIER.main(arguments) == 1
    assert "checksum differs" in capsys.readouterr().err
