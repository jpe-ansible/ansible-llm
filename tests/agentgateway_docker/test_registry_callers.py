"""Gateway-enabled registry callers get keys and tier banks beside roster agents.

`ai_callers` merges the released harness registry with the agent roster. A registry
caller gets a key field, a tier and a bank by default, while one with
`gateway_key: false` gets no gateway surfaces. A roster agent keeps its own tier,
including when a registry is supplied.
"""

from __future__ import annotations

import hashlib

import jinja2
import pytest
from hindsight_acl_support import _hindsight_context, _render_hindsight
from test_authz_render import (
    ROLE_DEFAULTS,
    _render,
    _render_callers,
    _render_key_fields,
    _render_map,
    _routes,
)

REGISTRY = {
    "example-harness-trusted": {"trust_tier": "trusted"},
    "example-harness-untrusted": {"trust_tier": "untrusted"},
}
REGISTRY_KEYS = {
    "example_harness_trusted_agentgateway_key": "example-key-registry-trusted",
    "example_harness_untrusted_agentgateway_key": "example-key-registry-untrusted",
}
ROSTER = {"example-roster-agent": {"trust_tier": "untrusted"}}
ROSTER_KEYS = {"example_roster_agent_agentgateway_key": "example-key-roster"}


def test_registry_callers_and_roster_agents_merge_into_one_map() -> None:
    assert _render_callers(ROSTER, REGISTRY) == {**REGISTRY, "example-roster-agent": {"trust_tier": "untrusted"}}
    # No registry loaded: the roster alone, and nothing at all when both are empty.
    assert _render_callers(ROSTER) == {"example-roster-agent": {"trust_tier": "untrusted"}}
    assert _render_callers({}) == {}


def test_registry_caller_gets_a_key_field_a_tier_and_a_bank() -> None:
    assert _render_key_fields(ROSTER, REGISTRY) == {
        "example-harness-trusted": "example_harness_trusted_agentgateway_key",
        "example-harness-untrusted": "example_harness_untrusted_agentgateway_key",
        "example-roster-agent": "example_roster_agent_agentgateway_key",
    }
    keys = {**REGISTRY_KEYS, **ROSTER_KEYS}
    context = _hindsight_context(agents=ROSTER, keys=keys, registry=REGISTRY)
    assert context["agentgateway_docker_hindsight_roster_tiers"] == {
        "example-harness-trusted": "trusted",
        "example-harness-untrusted": "untrusted",
        "example-roster-agent": "untrusted",
    }
    assert context["agentgateway_docker_hindsight_agent_banks"] == {
        "example-harness-trusted": "example-harness-trusted-trusted",
        "example-harness-untrusted": "example-harness-untrusted-untrusted",
        "example-roster-agent": "example-roster-agent-untrusted",
    }


def test_agent_evals_uses_its_declared_key_and_the_standard_trusted_a2a_allowlist() -> None:
    registry = {**REGISTRY, "agent-evals": {"trust_tier": "trusted"}}
    keys = {
        **REGISTRY_KEYS,
        **ROSTER_KEYS,
        "AGENTGATEWAY_AGENT_EVALS_RW_API_KEY": "example-key-agent-evals",
    }
    key_fields = _render_key_fields(ROSTER, registry)
    roster_keys = _render_map(
        ROLE_DEFAULTS["agentgateway_docker_roster_keys"],
        ai_agent_gateway_key_fields=key_fields,
        openbao_secrets_by_domain={"agentgateway-agent-keys": keys},
    )
    a2a_targets = [
        {"name": name, "path_prefix": f"/a2a/{name}/", "host": "host.example.com:8000"}
        for name in ("hermes", "langgraph")
    ]
    rendered = _render(
        ROSTER,
        keys=keys,
        registry=registry,
        extra={"agentgateway_docker_a2a_targets": a2a_targets},
    )
    a2a_routes = [route for route in _routes(rendered) if "a2a" in route.get("policies", {})]
    hermes = next(
        route for route in a2a_routes
        if route["matches"][0]["path"].get("pathPrefix") == "/a2a/hermes/"
    )
    langgraph = next(
        route for route in a2a_routes
        if route["matches"][0]["path"].get("pathPrefix") == "/a2a/langgraph/"
    )
    baseline_rendered = _render(
        ROSTER,
        keys={**REGISTRY_KEYS, **ROSTER_KEYS},
        registry=REGISTRY,
        extra={"agentgateway_docker_a2a_targets": a2a_targets},
    )
    baseline_hermes = next(
        route for route in _routes(baseline_rendered)
        if route["matches"][0]["path"].get("pathPrefix") == "/a2a/hermes/"
    )
    legacy_key_records = [
        entry for entry in hermes["policies"]["apiKey"]["keys"]
        if entry["metadata"]["agent"] != "agent-evals"
    ]

    assert key_fields["agent-evals"] == "AGENTGATEWAY_AGENT_EVALS_RW_API_KEY"
    assert roster_keys["agent-evals"] == "example-key-agent-evals"
    assert legacy_key_records == baseline_hermes["policies"]["apiKey"]["keys"]
    assert {
        "keyHash": "sha256:" + hashlib.sha256(b"example-key-agent-evals").hexdigest(),
        "metadata": {"agent": "agent-evals", "tier": "trusted"},
    } in hermes["policies"]["apiKey"]["keys"]
    assert hermes["policies"]["authorization"]["rules"] == [
        {"allow": 'apiKey.agent in ["example-harness-trusted", "agent-evals"]'}
    ]
    assert langgraph["policies"]["authorization"]["rules"] == [
        {
            "allow": (
                'apiKey.agent in ["example-harness-trusted", "example-harness-untrusted", '
                '"agent-evals", "example-roster-agent"]'
            )
        }
    ]


@pytest.mark.parametrize(
    "name, attributes",
    [
        ("example-public", {"trust_tier": "public"}),
        ("example-duet", {"trust_tier": "trusted", "consumer_class": "interactive", "app_logins": True}),
    ],
)
def test_registry_caller_without_gateway_key_gets_no_gateway_objects(name, attributes) -> None:
    registry = {name: {**attributes, "gateway_key": False}}
    supplied_keys = {name.replace("-", "_") + "_agentgateway_key": "example-key"}
    assert _render_callers(ROSTER, registry)[name] == {"trust_tier": attributes["trust_tier"]}
    key_fields = _render_key_fields(ROSTER, registry)
    roster_keys = _render_map(
        ROLE_DEFAULTS["agentgateway_docker_roster_keys"],
        ai_agent_gateway_key_fields=key_fields,
        openbao_secrets_by_domain={"agentgateway-agent-keys": supplied_keys},
    )
    assert name not in key_fields
    assert name not in roster_keys
    context = _hindsight_context(agents=ROSTER, keys=supplied_keys, registry=registry)
    assert name not in context["agentgateway_docker_hindsight_agent_banks"]
    rendered = _render_hindsight(agents=ROSTER, keys=supplied_keys, registry=registry)
    assert name not in rendered
    routes = [route for route in _routes(rendered) if route["matches"][0]["path"].get("pathPrefix", "").startswith("/a2a/")]
    assert routes
    assert all(name not in route["policies"]["authorization"]["rules"][0]["allow"] for route in routes)


def test_registry_gateway_key_true_or_absent_keeps_key_fields() -> None:
    registry = {
        "example-enabled": {"trust_tier": "trusted", "gateway_key": True},
        "example-default": {"trust_tier": "trusted"},
    }

    assert _render_key_fields({}, registry) == {
        "example-enabled": "example_enabled_agentgateway_key",
        "example-default": "example_default_agentgateway_key",
    }


def test_registry_gateway_key_that_is_not_a_boolean_fails_closed() -> None:
    registry = {"example-string": {"trust_tier": "public", "gateway_key": "false"}}

    with pytest.raises(jinja2.exceptions.UndefinedError, match="gateway_key must be a boolean"):
        _render_key_fields({}, registry)


def test_roster_agent_keeps_its_own_tier_beside_the_registry() -> None:
    callers = _render_callers({"example-roster-agent": {"trust_tier": "trusted"}}, REGISTRY)
    assert callers["example-roster-agent"] == {"trust_tier": "trusted"}
    # A roster agent with no tier carries an empty one, which yields no bank.
    assert _render_callers({"example-roster-agent": {}}, REGISTRY)["example-roster-agent"] == {"trust_tier": ""}
