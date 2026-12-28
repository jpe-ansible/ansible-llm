"""Proxied remote MCP servers: gateway-held backend credential, fixed caller, tool allow-list."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
import yaml

from catalog_render import ENV

ROOT = Path(__file__).resolve().parents[2]
GROUP_VARS = ROOT / "inventory/group_vars/agentgateway_group.yml"
INBOUND = "i" * 40
TARGET = {
    "name": "example-mcp",
    "host": "https://host.example.com/mcp",
    "backend_token": "example-backend-credential",
    "inbound_token": INBOUND,
    "allowed_tools": ["search", "get_item"],
}


def _group_var(
    env: dict[str, str], secrets: dict[str, str], roster_keys: dict[str, str] | None = None
) -> list[dict[str, Any]]:
    expression = yaml.safe_load(GROUP_VARS.read_text())["agentgateway_docker_proxied_mcp_targets"]
    rendered = ENV.from_string(expression).render(
        lookup=lambda kind, key: env.get(key, ""),
        bao_local_llm_secrets=secrets,
        agentgateway_docker_roster_keys=roster_keys or {},
    )
    return yaml.safe_load(rendered)


@pytest.mark.parametrize(
    ("roster_keys", "expected"), [({"agent-a": INBOUND}, [(INBOUND, False)]), ({}, [])]
)
def test_group_var_gives_a_named_agents_server_its_key_and_keeps_it_off_duet(
    roster_keys: dict[str, str], expected: list[tuple[str, bool]]
) -> None:
    item = {**TARGET, "backend_token_field": "EXAMPLE_BACKEND", "inbound_agent": "agent-a"}
    del item["backend_token"], item["inbound_token"]
    env = {"AGENTGATEWAY_PROXIED_MCP_TARGETS": json.dumps([item])}
    targets = _group_var(env, {"EXAMPLE_BACKEND": "bao-backend"}, roster_keys)
    assert [(target["inbound_token"], target.get("duet", True)) for target in targets] == expected


def test_group_var_is_empty_without_the_env_key() -> None:
    assert _group_var({}, {}) == []


def test_group_var_resolves_fields_and_skips_unseeded_items() -> None:
    items = [
        {
            "name": "example-mcp",
            "host": "https://host.example.com/mcp",
            "allowed_tools": ["search"],
            "backend_token_field": "EXAMPLE_BACKEND",
            "inbound_token_field": "EXAMPLE_INBOUND",
        },
        {
            "name": "unseeded-mcp",
            "host": "https://host.example.com/mcp",
            "allowed_tools": ["search"],
            "backend_token_field": "MISSING_BACKEND",
            "inbound_token_field": "MISSING_INBOUND",
        },
    ]
    env = {"AGENTGATEWAY_PROXIED_MCP_TARGETS": json.dumps(items), "EXAMPLE_INBOUND": INBOUND}
    targets = _group_var(env, {"EXAMPLE_BACKEND": "bao-backend"})
    assert targets == [
        {
            "name": "example-mcp",
            "host": "https://host.example.com/mcp",
            "allowed_tools": ["search"],
            "backend_token": "bao-backend",
            "inbound_token": INBOUND,
        }
    ]
