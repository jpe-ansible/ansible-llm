"""Read a role's defaults and render its templates with Ansible's filters."""

from __future__ import annotations

import re
from typing import Any

import yaml
from ansible.plugins.filter import core, mathstuff
from jinja2 import ChainableUndefined, Environment, StrictUndefined

from _collection_files import role_dir


_CONCAT_RE = re.compile(r"^\{\{\s*([\w\s+]+?)\s*\}\}$")


def resolve_list_concat(merged: dict) -> dict:
    """Resolve each whole-value `{{ a + b + c }}` whose parts are all lists."""
    for key, value in list(merged.items()):
        if not isinstance(value, str):
            continue
        match = _CONCAT_RE.match(value)
        if not match:
            continue
        parts = [p.strip() for p in match.group(1).split("+")]
        if all(p in merged and isinstance(merged[p], list) for p in parts):
            resolved: list = []
            for p in parts:
                resolved.extend(merged[p])
            merged[key] = resolved
    return merged


def defaults_of(role: str) -> dict[str, Any]:
    """A role's declared defaults as data, from defaults/main.yml or main/*.yml.

    Read, never rendered: a value that needs a lookup or hostvars stays a Jinja
    string, and a test that depends on it overrides it explicitly.
    """
    base = role_dir(role) / "defaults"
    if (base / "main.yml").exists():
        return yaml.safe_load((base / "main.yml").read_text()) or {}
    merged: dict[str, Any] = {}
    for part in sorted((base / "main").glob("*.yml")):
        merged.update(yaml.safe_load(part.read_text()) or {})
    return resolve_list_concat(merged)


def render(text: str, context: dict[str, Any], *, lenient: bool = False) -> str:
    """Render a Jinja template with Ansible's filter plugins.

    Strict by default, so a template that reads a variable the test did not
    supply fails here instead of rendering as an empty string. Lenient is for
    whole-file consumers, where unrelated variables are not what is under test.
    """
    env = Environment(
        autoescape=False,
        keep_trailing_newline=True,
        undefined=ChainableUndefined if lenient else StrictUndefined,
    )
    env.filters.update(mathstuff.FilterModule().filters() | core.FilterModule().filters())
    return env.from_string(text).render(**context)
