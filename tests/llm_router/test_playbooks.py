"""Every test_*.yml beside this file is a playbook with its own asserts; pytest runs each of them."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
FIXTURE_ENV = {
    "ANSIBLE_SHOW_TASK_PATH_ON_FAILURE": "true",
    "LLM_LARGE_BEARER_TOKEN": "placeholder",
    "LLM_ROUTER_MASTER_KEY": "placeholder",
    "PROXMOX_SUBDOMAIN": "pve.example.test",
}


@pytest.mark.parametrize("playbook", sorted(HERE.glob("test_*.yml")), ids=lambda path: path.stem)
def test_playbook(playbook):
    run = subprocess.run(
        ["ansible-playbook", "-c", "local", "-i", "localhost,", "-e", f"@{REPO_ROOT}/tests/collection_paths.yml", str(playbook)],
        check=False,
        capture_output=True,
        text=True,
        timeout=300,
        cwd=REPO_ROOT,
        env={**os.environ, **FIXTURE_ENV, "PWD": str(REPO_ROOT)},
    )
    failure = run.stdout.partition("\nPLAY RECAP")[0].rsplit("\nTASK [", 1)[-1]
    assert run.returncode == 0, failure[:3000] + run.stderr[-2000:]
