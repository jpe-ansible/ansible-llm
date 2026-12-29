import asyncio
import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

POLICY = Path(__file__).resolve().parents[2] / "playbooks/files/llm-edge/edge_policy.py"


@pytest.fixture
def send(monkeypatch):
    logger = ModuleType("litellm.integrations.custom_logger")
    logger.CustomLogger = object
    for name in ("litellm", "litellm.integrations"):
        monkeypatch.setitem(sys.modules, name, ModuleType(name))
    monkeypatch.setitem(sys.modules, logger.__name__, logger)
    spec = importlib.util.spec_from_file_location("edge_policy", POLICY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return lambda body: asyncio.run(module.edge_policy.async_pre_call_hook(None, None, body, "completion"))


def test_client_extra_body_is_dropped_and_the_rest_kept(send):
    body = {"model": "default", "messages": [], "max_tokens": 7}
    assert send({**body, "extra_body": {"priority": -5}}) == body


@pytest.mark.parametrize("value", ["100000", 0, -1, 1.5, True, None])
def test_max_tokens_that_is_not_a_whole_number_above_0_is_dropped(send, value):
    assert send({"model": "default", "max_tokens": value}) == {"model": "default"}
