"""What the gateway's vector store readers take from it."""

from __future__ import annotations

import yaml

from _collection_files import role_dir, source_file
from catalog_render import ROLE_DEFAULTS

ROLE = role_dir("jacobpevans.llm_router.agentgateway_docker")
GATEWAY_COMPOSE = ROLE / "templates/docker-compose.yml.j2"
CATALOG = ROLE / "defaults/main/18-mcp-catalog.yml"
DOMAIN_FILE = source_file(
    "inventory/group_vars/all/openbao_secrets/10-domains-identities.yml"
)
DOMAINS = yaml.safe_load(DOMAIN_FILE.read_text())
assert isinstance(DOMAINS, dict), f"{DOMAIN_FILE} is not a mapping"
LOCAL_LLM_PATHS = next(
    domain["paths"]
    for domain in DOMAINS["_openbao_secrets_static_domains_identities"]
    if domain["name"] == "local-llm"
)


def test_key_consumer_reads_the_one_secret_field() -> None:
    expression = ROLE_DEFAULTS["agentgateway_docker_qdrant_api_key"]
    assert isinstance(expression, str)
    expression = expression.replace('"', "'")
    assert "bao_local_llm_secrets" in expression
    assert "['QDRANT_API_KEY']" in expression
    assert "lookup(" not in expression


def test_the_one_secret_field_is_fetched_exactly_once() -> None:
    paths = [p if isinstance(p, str) else p.get("path") for p in LOCAL_LLM_PATHS]
    assert paths.count("ai/qdrant") == 1


def test_memory_mcp_secret_path_is_optional_until_published() -> None:
    scoped_paths = [
        p
        for p in LOCAL_LLM_PATHS
        if isinstance(p, dict) and p.get("path") == "ai/mcp/qdrant"
    ]
    assert scoped_paths == [{"path": "ai/mcp/qdrant", "optional": True}]


def test_memory_sidecar_writes_the_trusted_collection() -> None:
    assert ROLE_DEFAULTS["agentgateway_docker_qdrant_mcp_collection"] == "agent_memories"
    expression = ROLE_DEFAULTS["agentgateway_docker_qdrant_memory_mcp_api_key"]
    assert "qdrant_docker_memory_mcp_jwt" in expression
    assert "QDRANT_MEMORY_MCP_JWT" in expression
    assert "QDRANT_API_KEY" not in expression
    compose = GATEWAY_COMPOSE.read_text()
    assert (
        'QDRANT_API_KEY: "{{ agentgateway_docker_qdrant_memory_mcp_api_key }}"'
        in compose
    )
    assert 'QDRANT_READ_ONLY: "true"' not in compose
    assert "agentgateway_docker_qdrant_memory_mcp_api_key | length > 0" in CATALOG.read_text()


def test_shared_sidecar_cache_exists_for_either_qdrant_consumer() -> None:
    volume_gate = (
        GATEWAY_COMPOSE.read_text().rsplit("{% if", 1)[-1].split("{% endif %}", 1)[0]
    )
    assert "agentgateway_docker_qdrant_memory_mcp_api_key | length > 0" in volume_gate
    assert "agentgateway_docker_qdrant_api_key | length > 0" in volume_gate
    assert "volumes:\n  mcp_qdrant_cache:" in volume_gate
