"""Per-agent keys protect owned agentgateway routes and staged MCP auth."""

from __future__ import annotations

from typing import Any

import yaml

from _group_vars import load_group_vars_all
from catalog_render import DEFAULTS_DIR, ENV, ROLE_DEFAULTS, TEMPLATE, derive_catalog

INVENTORY_VARS = load_group_vars_all()
FACADE_DEFAULTS = yaml.safe_load((DEFAULTS_DIR / "40-facade.yml").read_text())
HINDSIGHT_DEFAULTS = yaml.safe_load(
    (DEFAULTS_DIR / "20-hindsight-acl.yml").read_text()
)
TEMPLATE_SOURCE = TEMPLATE.read_text()


def _render_map(expression: str, **context: Any) -> dict[str, Any]:
    return yaml.safe_load(ENV.from_string(expression).render(**context))


def _render_callers(roster: dict[str, Any], registry: dict[str, Any] | None = None) -> dict[str, Any]:
    """`ai_callers` as inventory/group_vars/all derives it: registry plus roster."""
    # The test environment's strict undefined cannot evaluate `| default`, so an unloaded
    # registry is passed as empty, which is what the default yields in a play.
    return _render_map(INVENTORY_VARS["ai_callers"], ai_agents=roster, agent_callers_registry=registry or {})


def _render_key_fields(roster: dict[str, Any], registry: dict[str, Any] | None = None) -> dict[str, Any]:
    return _render_map(
        INVENTORY_VARS["ai_agent_gateway_key_fields"],
        ai_callers=_render_callers(roster, registry),
        agent_callers_registry=registry or {},
        ai_agent_gateway_key_field_overrides=INVENTORY_VARS[
            "ai_agent_gateway_key_field_overrides"
        ],
    )


def _render(
    agents: dict[str, Any] | None = None,
    owners: dict[str, str] | None = None,
    keys: dict[str, str] | None = None,
    extra: dict[str, Any] | None = None,
    template_source: str | None = None,
    registry: dict[str, Any] | None = None,
) -> str:
    roster = agents or {}
    key_fields = _render_key_fields(roster, registry)
    roster_keys = _render_map(
        ROLE_DEFAULTS["agentgateway_docker_roster_keys"],
        ai_agent_gateway_key_fields=key_fields,
        openbao_secrets_by_domain={"agentgateway-agent-keys": keys or {}},
    )
    callers = _render_callers(roster, registry)
    roster_tiers = _render_map(
        HINDSIGHT_DEFAULTS["agentgateway_docker_hindsight_roster_tiers"],
        agentgateway_docker_roster_keys=roster_keys,
        ai_callers=callers,
    )
    context = {
        "ansible_managed": "managed by test",
        "agentgateway_docker_admin_port": 15001,
        "agentgateway_docker_metrics_port": 15002,
        "agentgateway_docker_otlp_endpoint": "http://host.example.com:4318",
        "agentgateway_docker_trace_sampling": "true",
        "agentgateway_docker_proxy_port": 15000,
        "agentgateway_docker_mcp_route_auth_mode": ROLE_DEFAULTS["agentgateway_docker_mcp_route_auth_mode"],
        "agentgateway_docker_a2a_caller_key_expression": ROLE_DEFAULTS[
            "agentgateway_docker_a2a_caller_key_expression"
        ],
        "agentgateway_docker_mcp_targets": [
            {
                "name": "splunk",
                "host": "https://host.example.com/services/mcp",
                "tls_insecure": True,
                "duet": False,
            },
            {
                "name": "context7",
                "host": "https://host.example.com/mcp",
                "tls_insecure": False,
            },
        ],
        "agentgateway_docker_qdrant_mcp_enabled": True,
        "agentgateway_docker_qdrant_memory_mcp_api_key": "example-memory-key",
        "agentgateway_docker_qdrant_mcp_port": 8000,
        "agentgateway_docker_docs_mcp_enabled": True,
        "agentgateway_docker_qdrant_api_key": "example-docs-key",
        "agentgateway_docker_docs_mcp_port": 8001,
        "agentgateway_docker_vikunja_mcp_enabled": True,
        "agentgateway_docker_vikunja_read_token": "example-vikunja-token",
        "agentgateway_docker_vikunja_mcp_port": 8002,
        # Claude Duet route off, so the pinned baseline is unchanged; the active
        # render is tested in test_duet_route.py.
        "agentgateway_docker_duet_active": False,
        "agentgateway_docker_vikunja_clerk_enabled": False,
        "agentgateway_docker_vikunja_clerk_api_token": "",
        "agentgateway_docker_vikunja_clerk_http_token": "",
        "agentgateway_docker_vikunja_clerk_port": 8004,
        "agentgateway_docker_vikunja_clerk_allowed_host": "mcp-vikunja-clerk:8004",
        "agentgateway_docker_nautobot_mcp_enabled": True,
        "agentgateway_docker_nautobot_read_token": "example-nautobot-token",
        "agentgateway_docker_nautobot_mcp_port": 8003,
        "agentgateway_docker_nautobot_openapi_enabled": False,
        "agentgateway_docker_a2a_targets": [
            {
                "name": "langgraph",
                "path_prefix": "/a2a/test/",
                "host": "http://host.example.com:5000",
            }
        ],
        "ai_agents": roster,
        "ai_agent_owner": owners or {},
        "agentgateway_docker_roster_keys": roster_keys,
        "ai_callers": callers,
        "agentgateway_docker_a2a_allowed_tier": INVENTORY_VARS["agentgateway_docker_a2a_allowed_tier"],
        "agentgateway_docker_dify_mcp_targets": [],
        "agentgateway_docker_board_clerk_a2a_targets": [],
        "agentgateway_docker_roster_a2a_targets": [],
        "agentgateway_docker_proxied_mcp_targets": [],
        "agentgateway_docker_signed_webhook_routes": [],
        "agentgateway_docker_hindsight_roster_tiers": roster_tiers,
        **FACADE_DEFAULTS,
        # Keep generic authorization fixtures independent of the role's live
        # facade default; its enabled-by-default case is tested separately.
        "agentgateway_docker_facade_enabled": False,
        "agentgateway_docker_facade_callers": [],
        **(extra or {}),
    }
    if "agentgateway_docker_agent_roster" not in context:
        context["agentgateway_docker_agent_roster"] = yaml.safe_load(
            ENV.from_string(ROLE_DEFAULTS["agentgateway_docker_agent_roster"]).render(**context)
        )
    derive_catalog(context)
    return ENV.from_string(TEMPLATE_SOURCE if template_source is None else template_source).render(**context)


def _routes(rendered: str) -> list[dict[str, Any]]:
    config = yaml.safe_load(rendered)
    assert isinstance(config, dict)
    return config["binds"][0]["listeners"][0]["routes"]


def _route_for_path(routes: list[dict[str, Any]], path: str) -> dict[str, Any]:
    return next(route for route in routes if route["matches"][0]["path"].get("exact") == path)
