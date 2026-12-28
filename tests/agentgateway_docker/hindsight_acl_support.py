"""Shared constants and helpers for the /hindsight bank ACL tests."""

from __future__ import annotations

from typing import Any

from test_authz_render import HINDSIGHT_DEFAULTS, ROLE_DEFAULTS, _render, _render_callers, _render_key_fields, _render_map


def _hindsight_context(
    agents: dict[str, Any], keys: dict[str, str], registry: dict[str, Any]
) -> dict[str, Any]:
    callers = _render_callers(agents, registry)
    key_fields = _render_key_fields(agents, registry)
    roster_keys = _render_map(
        ROLE_DEFAULTS["agentgateway_docker_roster_keys"],
        ai_agent_gateway_key_fields=key_fields,
        openbao_secrets_by_domain={"agentgateway-agent-keys": keys},
    )
    context: dict[str, Any] = {
        name: value
        for name, value in HINDSIGHT_DEFAULTS.items()
        if name not in {f"agentgateway_docker_hindsight_{key}" for key in ("roster_tiers", "agent_banks")}
        and name not in ("agentgateway_docker_hindsight_host", "agentgateway_docker_hindsight_api_key")
    }
    context["agentgateway_docker_hindsight_host"] = "host.example.com"
    context["agentgateway_docker_hindsight_api_key"] = "example-hindsight-tenant-key"
    context["agentgateway_docker_hindsight_enabled"] = True
    context["agentgateway_docker_hindsight_roster_tiers"] = _render_map(
        HINDSIGHT_DEFAULTS["agentgateway_docker_hindsight_roster_tiers"],
        agentgateway_docker_roster_keys=roster_keys,
        ai_callers=callers,
    )
    context["agentgateway_docker_hindsight_agent_banks"] = _render_map(
        HINDSIGHT_DEFAULTS["agentgateway_docker_hindsight_agent_banks"],
        **context,
    )
    return context


def _render_hindsight(**kwargs: Any) -> str:
    return _render(**kwargs, extra=_hindsight_context(**kwargs))
