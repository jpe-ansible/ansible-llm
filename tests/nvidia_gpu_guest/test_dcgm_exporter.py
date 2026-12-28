from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def _load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_site_installs_dcgm_on_every_nvidia_guest():
    playbook = _load(ROOT / "playbooks/llm-serving-gpu-engines.yml")
    play = next(
        play
        for play in playbook
        if play.get("name") == "Configure DCGM on every NVIDIA guest"
    )

    assert play["hosts"] == "nvidia_gpu_group"
    assert play["gather_facts"] is False
    converge = play["tasks"][0]
    assert converge["name"] == "Converge the DCGM exporter on every NVIDIA guest"
    tasks = converge["block"]
    assert [task["name"] for task in tasks] == [
        "Gather facts for the DCGM exporter",
        "Load APT proxy settings for the DCGM exporter",
        "Install the host-matched NVIDIA userspace for the DCGM exporter",
        "Install the DCGM exporter",
    ]
    assert [task.get("ansible.builtin.include_role") for task in tasks[1:]] == [
        {"name": "jpe_ansible.llm_serving.llamacpp_release", "tasks_from": "prepare.yml"},
        {"name": "jpe_ansible.llm_serving.nvidia_gpu_guest", "tasks_from": "install-nvidia-userspace.yml"},
        {"name": "jpe_ansible.llm_serving.nvidia_gpu_guest", "tasks_from": "install-dcgm-exporter.yml"},
    ]
    # Serving-group membership does not prove a serving role ran (an empty model list skips it).
    assert "when" not in converge
    assert "vars" not in play
    assert converge["rescue"][0]["ansible.builtin.include_tasks"] == (
        "tasks/record_isolated_failure.yml"
    )
    assert not any("cuda-toolkit" in str(task) or "cache-sync.yml" in str(task) for task in tasks)
