"""Exercise model-store seed coverage against the declared artifact catalog."""

import subprocess
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ["--extra-vars", f"llm_gpu_serving_registry_dir={REPO_ROOT}/llm-models.d"]


@pytest.mark.parametrize(("missing_profile", "expected_rc"), [(None, 0), ("small", 2)])
def test_seed_coverage_accepts_the_catalog_and_rejects_a_missing_profile(tmp_path, missing_profile, expected_rc):
    seed = yaml.safe_load((REPO_ROOT / "playbooks/llm-model-store-seed.yml").read_text())[1]
    tasks = seed["pre_tasks"][3:]
    if missing_profile:
        # Drop the profile from the catalog itself. The declared profile set is
        # not derived from the catalog, so the seed coverage assert must reject it.
        tasks.insert(2, {
            "name": "Remove one profile from the artifact catalog",
            "ansible.builtin.set_fact": {
                "llm_gpu_serving_model_artifacts": (
                    "{{ llm_gpu_serving_model_artifacts | selectattr('model_store_profile', 'defined')"
                    " | rejectattr('model_store_profile', 'equalto', '"
                    + missing_profile + "') | list }}"
                ),
            },
        })

    playbook = tmp_path / "seed-coverage.yml"
    playbook.write_text(yaml.safe_dump([{
        "name": "Verify the real seed coverage tasks without downloads",
        "hosts": "localhost",
        "gather_facts": False,
        "tasks": tasks,
    }], sort_keys=False))
    result = subprocess.run(
        ["ansible-playbook", "-i", "localhost,", "-c", "local", *REGISTRY, str(playbook)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == expected_rc, result.stdout + result.stderr
    if missing_profile:
        assert "all declared model-store profiles" in result.stdout


def _include_roles(node):
    if isinstance(node, dict):
        if "ansible.builtin.include_role" in node:
            yield node["ansible.builtin.include_role"]
        for value in node.values():
            yield from _include_roles(value)
    elif isinstance(node, list):
        for item in node:
            yield from _include_roles(item)


def test_seed_filter_selects_only_the_requested_registered_artifact(tmp_path):
    seed = yaml.safe_load((REPO_ROOT / "playbooks/llm-model-store-seed.yml").read_text())[1]
    tasks = seed["pre_tasks"][3:]
    plays = []
    for selected, benchmark in [
        (["nemotron-bolt-24gb-gguf"], False),
        (["qwen4-35b-a3b-ud-q4-k-xl", "qwen4-35b-a3b-mmproj-f16"], True),
    ]:
        checks = ["llm_model_store_seed_artifacts | map(attribute='artifact_id') | list == llm_model_store_seed_artifact_ids"]
        if benchmark:
            checks.append("llm_model_store_seed_artifacts | selectattr('use', 'equalto', 'benchmark-only') | list | length == 2")
        plays.append({
            "name": "Verify filtered seed selection without downloads",
            "hosts": "localhost",
            "gather_facts": False,
            "vars": {"llm_model_store_seed_artifact_ids": selected},
            "tasks": [*tasks, {"ansible.builtin.assert": {"that": checks}}],
        })
    playbook = tmp_path / "seed-filter.yml"
    playbook.write_text(yaml.safe_dump(plays, sort_keys=False))
    result = subprocess.run(
        ["ansible-playbook", "-i", "localhost,", "-c", "local", *REGISTRY, str(playbook)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize(
    "playbook",
    ["playbooks/llm-model-store-seed.yml", "playbooks/tasks/llm-model-campaign-run-pass.yml"],
)
def test_model_store_callers_use_the_maintained_guest_role(playbook: str) -> None:
    document = yaml.safe_load((REPO_ROOT / playbook).read_text(encoding="utf-8"))
    store_includes = [
        include
        for include in _include_roles(document)
        if include.get("tasks_from") in {"cache-sync.yml", "verify-model-store-origin-repo.yml"}
    ]

    assert store_includes, playbook
    assert {include["name"] for include in store_includes} == {"jpe_ansible.llm_serving.nvidia_gpu_guest"}
