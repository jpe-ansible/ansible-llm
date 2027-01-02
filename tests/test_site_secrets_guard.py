"""A run of the guest baseline alone reads no secrets."""

from pathlib import Path

import yaml

SITE = Path(__file__).resolve().parents[1] / "playbooks/site.yml"
GUARD = "ansible_run_tags | difference(['baseline']) | length > 0"


def test_baseline_only_run_skips_the_secret_reads():
    plays = yaml.safe_load(SITE.read_text(encoding="utf-8"))
    tasks = next(p for p in plays if p.get("name") == "Read each domain's secrets from OpenBao")["tasks"]
    for task in tasks:
        when = task["when"]
        assert GUARD == (when if isinstance(when, str) else when[0]), task["name"]
