# Ansible LLM

Deploys model servers and the model router in front of them. This repository
holds the playbooks, a thin inventory, our values and the model registry. The
roles come from collections.

## What it deploys

| App | Role | Tag |
| --- | --- | --- |
| LiteLLM, the router | `jacobpevans.llm_router.llm_router` | `llm_router` |
| llama.cpp and vLLM on GPU guests | `jpe_ansible.llm_serving.llm_gpu_serving` | `llm_gpu_serving` |
| llama.cpp on smaller guests | `jpe_ansible.llm_serving.llama_cpp` | `llama_cpp` |
| Laya, the text classifier | `jpe_ansible.llm_serving.laya_systemone` | `laya_systemone` |
| agentgateway, in front of tools, agents and memory | `jacobpevans.llm_router.agentgateway_docker` | `agentgateway_docker` |
| LiteLLM edge endpoint | Docker Compose | `llm-edge` |
| Open WebUI, the chat page | `jacobpevans.llm_router.open_webui` | `open_webui` |

## Layout

- `playbooks/site.yml`: every play of the group. One app: `--tags <tag>`.
- `playbooks/upgrade.yml`: package upgrade of the router and Redis guests, one after another; not part of `site.yml`.
- `playbooks/llm-router-key-swap.yml`: puts the stored value of one router key live without a router converge; not part of `site.yml`.
- `llm-models.d/`: the model registry, the only place for a model name, an alias or a tier.
- `inventory/`: which groups of guests belong here, and our values in `group_vars/` and `host_vars/`.
- `requirements.yml`: the collections and their versions.

## Installation

Install the collections in the Nix development shell:

```sh
nix develop --command ansible-galaxy collection install -r requirements.yml -p .ansible/collections
```

## Usage

Semaphore runs this repository with the templates `llm-llama-cpp`,
`llm-gpu-serving` and `llm-router`. For a dry run, start the template with
`--check --diff`. From a shell:

```sh
nix develop --command ansible-playbook playbooks/site.yml --tags llm_router --limit llm_router_group,localhost --check --diff
```

`inventory/load_tofu.yml` adds the hosts at the start of each run, so every
`--limit` includes `localhost`.

## Runtime environment variable names

- `BAO_ADDR`
- `BAO_CACERT`
- `BAO_TOKEN`
- `PROXMOX_SSH_KEY_PATH`
- `PROXMOX_SUBDOMAIN`
- `TOFU_INVENTORY_PATH`
- `TOFU_INVENTORY_S3_URI`

## Validate

```sh
export ANSIBLE_COLLECTIONS_PATH="$PWD/.ansible/collections"
TOFU_INVENTORY_PATH="$PWD/tests/fixtures/inventory.json" ansible-playbook tests/verify_inventory.yml
TOFU_INVENTORY_PATH="$PWD/tests/fixtures/inventory-engines.json" ansible-playbook tests/verify_engine_groups.yml
uv run --no-project --with-requirements requirements-test.txt python -m pytest -n auto tests
pre-commit run --all-files
```

## Change it

Open a pull request against `main`. A change to a role belongs in its
collection, a change to a value or a model belongs here.
