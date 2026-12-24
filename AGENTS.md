# AI Agents Configuration

## Repository scope

This repository deploys the model servers and the model router: playbooks, a
thin inventory, our values and the model registry `llm-models.d/`. Roles live in
collections, the inventory loader in `dryvist.homelab.inventory_resolve`. Copy
neither into this repository.

## Inventory and environment

- Resolve managed hosts from the published inventory; do not add static hosts.
- Keep a value here only when it differs from the role's default.
- Never commit secret values, addresses, domains, or private topology.

## Model registry

- Every model name, alias, tier and enabled or servable state is written once, in
  `llm-models.d/`. Roles, tests and playbooks derive it;
  `tests/llm_router/test_registry_retype_scan.py` fails on a copy.
- An alias is declared in `stable_aliases` on the registry entry it points at.
  Registering an alias as its own `model_list` deployment entry is not allowed: the
  copy drifts from the real backend. One physical entry per backend.
- The `llm-models.d/` registry is the sole source for consumer-facing names,
  aliases, tiers, and persistent enabled/servable profiles. A single-run trial
  endpoint with no router route, alias, tier, persistent profile, or consumer
  selection may use model identity resolved at runtime; trial facts are stored
  only in benchmark results. Promotion to consumer serving requires a registry
  record.

## Ansible changes

- In `requirements.yml`, our own collections follow their floating major tag and all others have an exact version.
- Name roles and filters by their full collection name.
- Preserve behavior unless a task explicitly authorizes a change.
- Do not add custom scripts or weaken lint, hooks, or tests.

## Validation

Run the checks in `README.md` from the Nix development shell and report each result separately.
