"""The secret paths the gateway's vector store readers need are declared here."""

from __future__ import annotations

import yaml

from _collection_files import source_file

DOMAIN_FILE = source_file("inventory/group_vars/all/openbao_secrets/10-domains-identities.yml")
LOCAL_LLM_PATHS = next(
    domain["paths"]
    for domain in yaml.safe_load(DOMAIN_FILE.read_text())["_openbao_secrets_static_domains_identities"]
    if domain["name"] == "local-llm"
)


def test_the_one_secret_field_is_fetched_exactly_once() -> None:
    paths = [p if isinstance(p, str) else p.get("path") for p in LOCAL_LLM_PATHS]
    assert paths.count("ai/qdrant") == 1


def test_memory_mcp_secret_path_is_optional_until_published() -> None:
    scoped_paths = [p for p in LOCAL_LLM_PATHS if isinstance(p, dict) and p.get("path") == "ai/mcp/qdrant"]
    assert scoped_paths == [{"path": "ai/mcp/qdrant", "optional": True}]
