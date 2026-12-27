"""Every test_*.yml beside this file is a playbook with its own asserts; pytest runs each of them."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
FIXTURE_ENV = {
    "ANSIBLE_CACHE_PLUGIN": "memory",
    "ANSIBLE_INVENTORY_ENABLED": "host_list,yaml",
    "ANSIBLE_SHOW_TASK_PATH_ON_FAILURE": "true",
    "LLM_LARGE_BEARER_TOKEN": "placeholder",
    "LLM_ROUTER_MASTER_KEY": "placeholder",
    "PROXMOX_SUBDOMAIN": "pve.example.test",
}


def run_playbook(playbook, *options, stdin=None, **settings):
    run = subprocess.run(
        [
            "ansible-playbook", "-c", "local", "-i", "localhost,",
            "-e", f"@{REPO_ROOT}/tests/collection_paths.yml", *options, str(playbook),
        ],
        check=False,
        capture_output=True,
        text=True,
        input=stdin,
        timeout=300,
        cwd=REPO_ROOT,
        env={**os.environ, **FIXTURE_ENV, **settings, "PWD": str(REPO_ROOT)},
    )
    failure = run.stdout.partition("\nPLAY RECAP")[0].rsplit("\nTASK [", 1)[-1]
    assert run.returncode == 0, failure[:3000] + run.stderr[-2000:]
    return run.stdout


@pytest.fixture(scope="session")
def registry():
    """Each worker projects the offline registry once. Each play receives a fresh copy."""
    output = run_playbook(
        HERE / "registry_fixture.yml",
        ANSIBLE_STDOUT_CALLBACK="ansible.posix.jsonl",
        ANSIBLE_JSON_INDENT="0",
        ANSIBLE_SHOW_CUSTOM_STATS="true",
    )
    stats = next(line for line in output.splitlines() if line.startswith("{") and '"global_custom_stats":' in line)
    return json.loads(stats)["global_custom_stats"]["registry"]


@pytest.mark.parametrize("playbook", sorted(HERE.glob("test_*.yml")), ids=lambda path: path.stem)
def test_playbook(playbook, registry):
    run_playbook(playbook, "-e", "@/dev/stdin", stdin=registry)
