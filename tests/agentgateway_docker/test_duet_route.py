"""The inventory loads the AgentMail key without a feature switch."""

import yaml

from catalog_render import REPO_ROOT


def test_agentmail_key_is_fetched_with_no_switch() -> None:
    domains = yaml.safe_load(
        (REPO_ROOT / "inventory/group_vars/all/openbao_secrets/10-domains.yml").read_text()
    )["_openbao_secrets_static_domains_fleet"]
    apps = next(domain for domain in domains if domain["name"] == "apps")

    assert {"mount": "admin", "path": "ext-ai/agentmail/main/management", "optional": True} in apps["paths"]
