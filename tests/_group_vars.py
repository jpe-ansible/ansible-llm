from __future__ import annotations

from copy import deepcopy
from functools import cache
from pathlib import Path

import jinja2
import jinja2.nativetypes
import yaml

GROUP_VARS = Path(__file__).resolve().parents[1] / "inventory/group_vars"
GROUP_VARS_ALL = GROUP_VARS / "all"


@cache
def _declared_file(path: Path) -> dict:
    return yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.CSafeLoader) or {}


@cache
def _declared(directory: Path) -> dict:
    return {key: value for path in sorted(directory.glob("*.yml")) for key, value in _declared_file(path).items()}


def load_group_vars_all(group_vars_dir: Path | None = None) -> dict:
    return deepcopy(_declared(GROUP_VARS_ALL if group_vars_dir is None else group_vars_dir))


def group_var(name: str, group: str | None = None):
    """A declared value as Ansible resolves it for a host in `group` (all when None).

    A value that references another variable is rendered against the merged
    declarations, so a guest label resolves through the lane label it names.
    """
    values = load_group_vars_all()
    if group is not None:
        values.update(deepcopy(_declared_file(GROUP_VARS / f"{group}.yml")))
    value = values[name]
    if isinstance(value, str) and "{{" in value:
        env = jinja2.nativetypes.NativeEnvironment(undefined=jinja2.StrictUndefined)
        return env.from_string(value).render(**values)
    return value
