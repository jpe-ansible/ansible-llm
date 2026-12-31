"""The key swap against a small stand-in for the router's key API."""

import hashlib
import json
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

TASKS = Path(__file__).resolve().parents[2] / "playbooks/tasks/swap_router_key.yml"
OLD, NEW = "sk-old-0123456789abc", "sk-new-0123456789abc"
SETTINGS = {"models": ["a"], "max_budget": 1.0, "metadata": {"tags": ["&zdr"]}, "object_permission": {"mcp_servers": []}}


def record(alias, value):
    token = hashlib.sha256(value.encode()).hexdigest()
    return {**SETTINGS, "key_alias": alias, "token": token, "expires": None, "blocked": None, "rpm_limit": None}


@pytest.fixture
def router():
    class Handler(BaseHTTPRequestHandler):
        keys, posts, refuse_create, url = [], [], False, ""

        def answer(self, status, body):
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def do_GET(self):
            alias = parse_qs(urlparse(self.path).query)["key_alias"][0]
            self.answer(200, {"keys": [k for k in self.keys if k["key_alias"] == alias]})

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            self.posts.append((self.path, body))
            if self.path == "/key/update":
                next(k for k in self.keys if k["token"] == body["key"])["key_alias"] = body["key_alias"]
            elif self.path == "/key/generate":
                if self.refuse_create:
                    return self.answer(500, {})
                self.keys.append({**record(body["key_alias"], body["key"]), "models": body["models"]})
            else:
                self.keys[:] = [k for k in self.keys if k["key_alias"] not in body["key_aliases"]]
            self.answer(200, {})

        def log_message(self, format, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    Handler.url = f"http://127.0.0.1:{server.server_port}"
    yield Handler
    server.shutdown()


def swap(router, tmp_path, value=NEW, *args):
    play = tmp_path / "play.yml"
    play.write_text(json.dumps([{"hosts": "localhost", "gather_facts": False, "tasks": [{"import_tasks": str(TASKS)}]}]))
    inputs = {"router_key_api": router.url, "router_key_master": "m", "router_key_alias": "probe", "router_key_value": value}
    return subprocess.run(
        ["ansible-playbook", "-i", "localhost,", "-c", "local", "-e", json.dumps(inputs), *args, str(play)],
        capture_output=True, text=True, timeout=60,
    )


def aliases(router):
    return {k["key_alias"]: k["token"] for k in router.keys}


def test_new_key_takes_over_the_settings_and_a_second_run_changes_nothing(router, tmp_path):
    router.keys = [record("probe", OLD)]
    router.posts = []
    run = swap(router, tmp_path)
    assert run.returncode == 0, run.stdout
    assert aliases(router) == {"probe": record("probe", NEW)["token"]}
    created = dict(router.posts)["/key/generate"]
    assert created == {**SETTINGS, "key": NEW, "key_alias": "probe"}
    assert NEW not in run.stdout

    router.posts = []
    assert swap(router, tmp_path).returncode == 0
    assert [path for path, _ in router.posts] == ["/key/delete"]


def test_old_key_survives_a_failed_create_and_the_next_run_finishes(router, tmp_path):
    router.keys = [record("probe", OLD)]
    router.refuse_create = True
    assert swap(router, tmp_path).returncode != 0
    assert aliases(router) == {"probe-retired": record("probe", OLD)["token"]}

    router.refuse_create = False
    assert swap(router, tmp_path).returncode == 0
    assert aliases(router) == {"probe": record("probe", NEW)["token"]}


def test_kept_old_key_works_until_a_second_run_deletes_it(router, tmp_path):
    router.keys = [record("probe", OLD)]
    keep = ["-e", '{"router_key_keep_old": true}']
    both = {"probe": record("probe", NEW)["token"], "probe-retired": record("probe", OLD)["token"]}
    for _ in range(2):
        assert swap(router, tmp_path, NEW, *keep).returncode == 0
        assert aliases(router) == both
    assert swap(router, tmp_path, "sk-third-0123456789abc").returncode != 0
    assert aliases(router) == both
    assert swap(router, tmp_path).returncode == 0
    assert aliases(router) == {"probe": both["probe"]}


@pytest.mark.parametrize("live, value, args", [
    ([], NEW, []),
    ([record("probe", OLD)], "no-prefix-0123456789", []),
    ([{**record("probe", OLD), "expires": "2027-01-01"}], NEW, []),
    ([{**record("probe", OLD), "permissions": {"a": True}}], NEW, []),
    ([record("probe", OLD)], NEW, ["--check"]),
])
def test_nothing_is_written_when_refused_or_checked(router, tmp_path, live, value, args):
    router.keys, router.posts = list(live), []
    assert (swap(router, tmp_path, value, *args).returncode == 0) == bool(args)
    assert router.posts == []
