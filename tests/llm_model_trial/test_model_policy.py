"""Upstream age, deny-list, and controller policy-loading contracts."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import jinja2
import pytest
import yaml
from _collection_files import role_dir
from ansible.plugins.filter.core import FilterModule
from ansible_collections.jpe_ansible.llm_serving.plugins.filter.model_policy import (
    registry_policy_allowed,
)
from llm_gpu_engine_roles.test_engine_profiles import _registry_profiles


@pytest.mark.parametrize("case", ["old", "undated", "denied", "unknown", "no-dossier"])
def test_registry_projection_excludes_ineligible_models(case: str) -> None:
    fixtures = Path(__file__).parent / "fixtures"
    policy = json.loads((fixtures / "model-policy.json").read_text())
    policy["_dossier_root"] = str(fixtures / "ansible")
    model = _registry_profiles()["small"]
    policy["models"][0]["id"] = model["upstream_model_id"]
    valid_policy = deepcopy(policy)
    if case == "old":
        model["lifecycle"] = "old"
    elif case == "undated":
        policy["models"][0]["upstream_created"] = None
    elif case == "denied":
        policy["deny"] = [model["upstream_model_id"]]
    elif case == "unknown":
        policy["models"] = []
    else:
        policy["models"][0]["dossier"] = ""
    defaults = yaml.safe_load((role_dir("llm_router") / "defaults/main/20-registry.yml").read_text())
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    env.filters.update(FilterModule().filters())
    env.filters["jpe_ansible.llm_serving.llm_model_policy_allowed"] = registry_policy_allowed
    template = env.from_string(defaults["_llm_router_registry_enabled_source"])
    inputs = {
        "llm_router_model_registry": [model],
        "llm_model_trial_policy_data": policy,
        "llm_router_local_registry_tiers": ["local-large", model["tier"]],
        "llm_router_gpu_profiles_enabled": True,
        "llm_router_gpu_active_profiles": [model["profile"]],
        "groups": {"llm_gpu_group": ["host.example.com"]},
    }
    assert template.render(**inputs) == "[]"
    eligible = deepcopy(model)
    eligible.pop("lifecycle", None)
    inputs.update(llm_router_model_registry=[eligible],
                  llm_model_trial_policy_data=valid_policy)
    assert model["client_model_id"] in template.render(**inputs)
