from pathlib import Path

import yaml
from _collection_files import role_dir
from jinja2 import Environment

ROOT = Path(__file__).resolve().parents[2]
ROLE = role_dir("nvidia_gpu_guest")


def _load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_host_power_limit_renders_in_unit():
    host = _load(ROOT / "inventory/host_vars/llm-blackwell-7-96GB-medium.yml")
    unit = (ROLE / "templates/nvidia-gpu-power-limit.service.j2").read_text(encoding="utf-8")
    assert "ExecStart=/usr/bin/nvidia-smi -pl 325" in Environment().from_string(unit).render(**host)


def test_serving_playbook_applies_power_limit_on_every_nvidia_guest():
    plays = _load(ROOT / "playbooks/llm-serving-gpu-engines.yml")
    play = next(p for p in plays if p["hosts"] == "nvidia_gpu_group")
    include = next(
        t["ansible.builtin.include_role"] for t in play["tasks"]
        if t.get("ansible.builtin.include_role", {}).get("tasks_from") == "install-power-limit.yml"
    )
    assert include["name"] == "jpe_ansible.llm_serving.nvidia_gpu_guest"
