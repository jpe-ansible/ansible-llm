"""The router's Crawl4AI entry exposes only the page-to-markdown tool."""

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_router_crawl4ai_entry_allows_only_md() -> None:
    allowed = yaml.safe_load(
        (REPO_ROOT / "inventory/group_vars/all/03-mcp-tools.yml").read_text()
    )["crawl4ai_mcp_allowed_tools"]
    assert allowed == ["md"]
