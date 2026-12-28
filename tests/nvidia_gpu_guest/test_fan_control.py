from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def _load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_fan_control_is_opted_in_only_for_gpu_serving_guests():
    gpu_group = _load(ROOT / "inventory/group_vars/llm_gpu_group.yml")

    assert gpu_group["nvidia_gpu_guest_fan_control_enabled"] is True
