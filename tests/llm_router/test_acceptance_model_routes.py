"""The selected weak model must be a servable registry alias."""

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


def _registry_aliases() -> dict[str, dict]:
    aliases = {}
    for path in sorted((REPO_ROOT / "llm-models.d").glob("*.yml")):
        for entries in (yaml.safe_load(path.read_text()) or {}).values():
            for entry in entries if isinstance(entries, list) else []:
                for alias in entry.get("stable_aliases") or []:
                    aliases[alias] = entry
    return aliases


def test_inventory_weak_alias_is_a_servable_registry_alias():
    inventory = yaml.safe_load(
        (REPO_ROOT / "inventory/group_vars/all/00-core.yml").read_text()
    )
    weak_alias = inventory["llm_router_acceptance_weak_model"]
    entry = _registry_aliases().get(weak_alias)

    assert entry is not None, f"{weak_alias} is not in any registry stable_aliases"
    assert entry.get("servable") is True
    assert not entry.get("embedding", False)
