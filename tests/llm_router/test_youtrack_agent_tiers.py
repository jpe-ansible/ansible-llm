"""YouTrack account tiers use router-only, gated int-zone token leaves."""

from __future__ import annotations

from pathlib import Path

import yaml

from _collection_files import source_file


REPO_ROOT = Path(__file__).resolve().parents[2]


def _yaml(path: str) -> dict:
    return yaml.safe_load((source_file(path)).read_text(encoding="utf-8"))


def test_youtrack_int_leaves_are_individually_on() -> None:
    core = _yaml("inventory/group_vars/all/04-youtrack-agent-tiers.yml")
    identities = _yaml("inventory/group_vars/all/openbao_secrets/10-domains-identities.yml")
    domains = {
        domain["name"]: domain
        for domain in identities["_openbao_secrets_static_domains_identities"]
    }
    expected = {
        "youtrack-clerk-write": (
            "youtrack/youtrack-clerk/rw",
            "llm_router_youtrack_clerk_write_tier_enabled",
        ),
        "youtrack-eval-write": (
            "youtrack/youtrack-eval/rw",
            "llm_router_youtrack_eval_write_tier_enabled",
        ),
    }
    for tier_id, (path, flag) in expected.items():
        domain_name = f"app-agent-{tier_id}"
        assert core[flag] is True
        [leaf] = domains[domain_name]["paths"]
        assert leaf == {
            "mount": "int",
            "path": path,
            "optional": True,
            "enabled": f"{{{{ {flag} | default(false) | bool }}}}",
        }
