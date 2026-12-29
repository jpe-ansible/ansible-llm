import json
from pathlib import Path

import pytest
import yaml
from jinja2 import Environment, StrictUndefined

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = yaml.safe_load((ROOT / "inventory/group_vars/llm_edge_group.yml").read_text())


@pytest.fixture
def render():
    env = Environment(undefined=StrictUndefined)
    env.filters["to_json"] = json.dumps
    context = {**SETTINGS, "llm_edge_upstream_url": "http://192.0.2.30:8443/v1"}
    return lambda name: yaml.safe_load(
        env.from_string((ROOT / f"playbooks/templates/llm-edge/{name}.j2").read_text()).render(context)
    )


def test_only_the_router_opens_a_port_and_only_on_the_machine_itself(render):
    compose = render("compose.yaml")
    assert {name: service.get("ports") for name, service in compose["services"].items()} == {
        "litellm": ["127.0.0.1:4000:4000"], "db": None, "cloudflared": None,
    }
    assert compose["services"]["db"]["networks"] == ["back"] and compose["networks"]["back"]["internal"] is True


def test_model_entry_keeps_our_priority_the_registry_default_and_the_answer_limit(render):
    registry = yaml.safe_load((ROOT / "llm-models.d/60-gpu.yml").read_text())["_llm_registry_gpu"]
    served = next(item for item in registry if item.get("artifact_id") == "qwen4-35b-a3b-fp8-vllm-container")
    entry = render("config.yaml")["model_list"][0]
    params = entry["litellm_params"]
    assert params["extra_body"] == {"priority": 30, **served["extra_body"]}
    assert params["additional_drop_params"] == ["max_completion_tokens", "n", "cache_salt"]
    assert params["max_tokens"] == entry["model_info"]["max_output_tokens"] == entry["model_info"]["max_tokens"] == 16384


def test_model_name_is_one_the_registry_serves():
    artifacts = yaml.safe_load((ROOT / "llm-models.d/73-gpu-artifacts-qwen4.yml").read_text())
    assert SETTINGS["llm_edge_upstream_model"] in {item["hf_repo"] for item in artifacts["_llm_model_artifacts_qwen4"]}
