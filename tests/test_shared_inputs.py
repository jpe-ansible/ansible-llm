"""Shared parsing and compilation must leave each caller's inputs independent."""

import pytest
from jinja2 import UndefinedError

from _group_vars import load_group_vars_all
from _role_render import defaults_of, render


@pytest.mark.parametrize("load, key", [
    (load_group_vars_all, "llm_router_agent_local_only"),
    (lambda: defaults_of("llm_router"), "llm_router_guardrails"),
], ids=["inventory", "role"])
def test_mutating_a_nested_list_cannot_change_the_next_read(load, key):
    values = load()[key]
    original = values.copy()
    values.clear()
    assert load()[key] == original


def test_rewriting_a_fixture_changes_the_next_read(tmp_path):
    path = tmp_path / "vars.yml"
    for value in (1, 2):
        path.write_text(f"version: {value}\n")
        assert load_group_vars_all(tmp_path) == {"version": value}


def test_compiled_template_uses_only_the_current_context_and_undefined_policy():
    text = "{{ item }}"
    assert render(text, {"item": "first"}) == "first"
    assert render(text, {"item": "second"}) == "second"
    assert render(text, {}, lenient=True) == ""
    with pytest.raises(UndefinedError):
        render(text, {})
