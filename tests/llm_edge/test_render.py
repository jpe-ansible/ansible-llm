import json
from pathlib import Path

import pytest
import yaml
from ansible.plugins.filter.core import FilterModule
from jinja2 import StrictUndefined
from jinja2.nativetypes import NativeEnvironment

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = yaml.safe_load((ROOT / "inventory/group_vars/llm_edge_group.yml").read_text())
CORE = yaml.safe_load((ROOT / "inventory/group_vars/all/00-core.yml").read_text())
PROFILE = yaml.safe_load((ROOT / "inventory/host_vars/llm-blackwell-7-96GB-medium.yml").read_text())["llm_active_profile"]
REGISTRY = yaml.safe_load((ROOT / "llm-models.d/60-gpu.yml").read_text())["_llm_registry_gpu"]


@pytest.fixture
def render():
    env = NativeEnvironment(undefined=StrictUndefined)
    env.filters.update(FilterModule().filters(), to_json=json.dumps)
    model = env.from_string(SETTINGS["llm_edge_model"]).render(
        llm_router_gpu_profile_registry=[{**entry, "upstream_model_id": "example/" + entry["profile"]} for entry in REGISTRY],
        groups={"llm_gpu_serving_vllm_container_group": ["gpu"]},
        hostvars={"gpu": {"llm_active_profile": PROFILE}},
    )
    context = {**CORE, **SETTINGS, "llm_edge_upstream_url": "http://192.0.2.30:8443/v1", "llm_edge_model": model}

    def _render(name):
        source = (ROOT / f"playbooks/templates/llm-edge/{name}.j2").read_text()
        return yaml.safe_load("".join(map(str, env.from_string(source).generate(context))))

    return _render


def test_only_the_router_opens_a_port_and_only_on_the_machine_itself(render):
    compose = render("compose.yaml")
    assert {name: service.get("ports") for name, service in compose["services"].items()} == {
        "litellm": ["127.0.0.1:4000:4000"], "db": None, "cloudflared": None,
    }
    assert compose["services"]["db"]["networks"] == ["back"] and compose["networks"]["back"]["internal"] is True


def test_model_entry_follows_the_active_profile_with_our_priority_and_answer_limit(render):
    entry = render("config.yaml")["model_list"][0]
    params = entry["litellm_params"]
    served = next(item for item in REGISTRY if item["profile"] == PROFILE)
    assert params["model"] == "hosted_vllm/example/" + PROFILE
    assert params["extra_body"] == {**served.get("extra_body", {}), "priority": 30}
    assert (params["timeout"], params["stream_timeout"]) == (
        CORE["ai_router_request_timeout_seconds"], CORE["ai_router_first_byte_timeout_seconds"])
    assert params["additional_drop_params"] == ["max_completion_tokens", "n", "cache_salt"]
    assert params["max_tokens"] == entry["model_info"]["max_output_tokens"] == entry["model_info"]["max_tokens"] == 16384


def test_prices_reach_the_router_as_numbers(render):
    params = render("config.yaml")["model_list"][0]["litellm_params"]
    assert (params["input_cost_per_token"], params["output_cost_per_token"]) == (1e-07, 4e-07)
