from __future__ import annotations

from copy import deepcopy
from functools import cache
from pathlib import Path

import jinja2
import jinja2.nativetypes
import yaml

GROUP_VARS = Path(__file__).resolve().parents[1] / "inventory/group_vars"
GROUP_VARS_ALL = GROUP_VARS / "all"


def _read_vars(paths) -> dict:
    values = {}
    for path in paths:
        values.update(yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.CSafeLoader) or {})
    return values


@cache
def _inventory(group: str | None = None) -> dict:
    if group is None:
        return _read_vars(sorted(GROUP_VARS_ALL.glob("*.yml")))
    return _read_vars([GROUP_VARS / f"{group}.yml"])


def load_group_vars_all(group_vars_dir: Path | None = None) -> dict:
    if group_vars_dir is not None:
        return _read_vars(sorted(group_vars_dir.glob("*.yml")))
    return deepcopy(_inventory())


def group_var(name: str, group: str | None = None):
    """A declared value as Ansible resolves it for a host in `group` (all when None).

    A value that references another variable is rendered against the merged
    declarations, so a guest label resolves through the lane label it names.
    """
    values = load_group_vars_all()
    if group is not None:
        values.update(deepcopy(_inventory(group)))
    value = values[name]
    if isinstance(value, str) and "{{" in value:
        env = jinja2.nativetypes.NativeEnvironment(undefined=jinja2.StrictUndefined)
        return env.from_string(value).render(**values)
    return value
