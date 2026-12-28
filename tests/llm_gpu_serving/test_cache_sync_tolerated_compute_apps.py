"""A model download tolerates only the GPU processes its caller names."""

from __future__ import annotations

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_llama_cpp_play_tolerates_its_server() -> None:
    plays = yaml.safe_load((REPO_ROOT / "playbooks/llm-serving-llama-cpp.yml").read_text(encoding="utf-8"))
    play = next(item for item in plays if item["hosts"] == "llm_vllm_group")
    block = next(item for item in play["tasks"] if "co-resident" in item["name"])["block"]
    include = next(step for step in block if "ansible.builtin.include_role" in step)

    assert include["vars"]["llm_gpu_serving_cache_sync_tolerated_compute_apps"] == ["llama-server"]
