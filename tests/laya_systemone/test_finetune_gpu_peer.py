"""Contracts for freeing a shared GPU peer during Laya fine-tuning."""

from __future__ import annotations

from pathlib import Path

import jinja2
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]

CLASSIFY_HOST_VARS_PATH = REPO_ROOT / "inventory/host_vars/llm-ada-lovelace-6X-16GB-classify.yml"
PEER_HOST_VARS_PATH = REPO_ROOT / "inventory/host_vars/llm-ada-lovelace-6X-16GB-embed.yml"


def test_peer_unit_is_llama_server_and_health_url_uses_the_tofu_port() -> None:
    classify = yaml.safe_load(CLASSIFY_HOST_VARS_PATH.read_text())
    peer = yaml.safe_load(PEER_HOST_VARS_PATH.read_text())
    peer_host = classify["laya_systemone_finetune_gpu_peer_host"]
    assert peer_host == "llm-ada-lovelace-6X-16GB-embed"

    environment = jinja2.Environment()
    context = {
        "laya_systemone_finetune_gpu_peer_host": peer_host,
        "hostvars": {peer_host: {**peer, "ansible_facts": {"default_ipv4": {"address": "192.0.2.10"}}}},
        "tofu_data": {"constants": {"service_ports": {"llm_fast_api": 12345}}},
    }
    unit = classify["laya_systemone_finetune_gpu_peer_unit"]
    health_url = environment.from_string(
        classify["laya_systemone_finetune_gpu_peer_health_url"]
    ).render(**context)

    assert unit == "llama-server.service"
    # The peer's llama.cpp server binds every address on the light lane port (llama-server.service.j2).
    assert health_url == "http://192.0.2.10:12345/v1/models"
    assert "nvidia_gpu_guest_listen_host" in classify["laya_systemone_finetune_gpu_peer_health_url"]
    assert "tofu_data.constants.service_ports.llm_fast_api" in classify["laya_systemone_finetune_gpu_peer_health_url"]
