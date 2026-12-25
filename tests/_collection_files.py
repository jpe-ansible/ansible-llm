"""Find roles and files of this repository and of the installed collections."""

from __future__ import annotations

from functools import cache
from pathlib import Path

from ansible import constants

REPO_ROOT = Path(__file__).resolve().parents[1]
INSTALL_HINT = "Run `ansible-galaxy install -r requirements.yml`."


@cache
def collection_file(pattern: str) -> Path:
    """Return the first match of `<namespace>/<collection>/<path>` in Ansible's collection search path."""
    roots = [Path(root) / "ansible_collections" for root in constants.COLLECTIONS_PATHS]
    found = next((path for root in roots for path in sorted(root.glob(pattern))), None)
    if found is None:
        raise LookupError(f"{pattern} is in none of {', '.join(map(str, roots))}. {INSTALL_HINT}")
    return found


@cache
def role_dir(name: str) -> Path:
    """Return a role's folder: this repository first, then the installed collections. Takes a short or a full name."""
    local = REPO_ROOT / "roles" / name
    if local.is_dir():
        return local
    *collection, role = name.split(".")
    return collection_file(f"{'/'.join(collection) or '*/*'}/roles/{role}")


def source_file(path: str | Path) -> Path:
    """Return a file named from the top: `roles/<role>/<path>` lies in the role's folder, the rest in this repository."""
    top, *rest = Path(path).parts
    return role_dir(rest[0]).joinpath(*rest[1:]) if top == "roles" else REPO_ROOT / path


def source_files(root: Path, pattern: str) -> list[tuple[Path, str]]:
    """Every file a pattern names from the top, with its name. `roles/...` lies in the collections this repository runs."""
    if root != REPO_ROOT or not pattern.startswith("roles/"):
        return [(path, path.relative_to(root).as_posix()) for path in sorted(root.glob(pattern))]
    tops = [role_dir(name).parents[1] for name in ("llm_router", "llm_gpu_serving")]
    return [(path, path.relative_to(top).as_posix()) for top in tops for path in sorted(top.glob(pattern))]
