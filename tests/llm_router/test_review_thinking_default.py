"""The callback applies low effort to the security lane and all its purpose aliases."""

import sys
import types
from unittest.mock import patch

from _collection_files import source_file
from test_lane_fallback_chains import load_registry

SOURCE = source_file("roles/llm_router/files/callbacks/ci_effort_pin.py")


@patch.dict(sys.modules)
def _load() -> dict:
    stub = types.ModuleType("litellm.integrations.custom_logger")
    setattr(stub, "CustomLogger", type("CustomLogger", (), {}))
    sys.modules.setdefault("litellm", types.ModuleType("litellm"))
    sys.modules.setdefault("litellm.integrations", types.ModuleType("litellm.integrations"))
    sys.modules["litellm.integrations.custom_logger"] = stub
    out: dict = {}
    exec(compile(SOURCE.read_text(), str(SOURCE), "exec"), out)  # noqa: S102 - our own file
    return out


def test_blocking_lane_and_aliases_match_the_low_effort_models():
    blocking = next(
        {lane, *aliases}
        for entry in load_registry()
        for lane, aliases in (entry.get("lane_purpose_aliases") or {}).items()
        if any(alias.startswith("security") for alias in aliases)
    )
    assert blocking == _load()["_LOW_EFFORT_MODELS"]
