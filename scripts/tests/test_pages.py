"""Publish only to isolated local bare Git repositories during tests."""

import json
import subprocess
from http.server import ThreadingHTTPServer
from threading import Thread

import httpx
import pytest

from deploy import preview
from deploy.pages import BRANCH, MANIFEST, check_name, collect, git, publish


@pytest.fixture
def source(tmp_path, monkeypatch):
    for name in subprocess.check_output(
        ["git", "rev-parse", "--local-env-vars"], text=True
    ).splitlines():
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "config"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    git(tmp_path, "init", "-q", "--bare", "remote.git")
    git(tmp_path, "init", "-q", "--initial-branch=main", "source")
    root = tmp_path / "source"
    git(root, "config", "user.email", "fixture@example.invalid")
    git(root, "config", "user.name", "Local fixture")
    git(root, "remote", "add", "origin", str(tmp_path / "remote.git"))
    git(root, "commit", "--allow-empty", "-m", "Source")
    return root


def test_two_releases_keep_history_and_unmanaged_files(source):
    commit = git(source, "rev-parse", "HEAD")
    first = publish(source, {"index.html": b"one", "old.js": b"old"}, commit)
    assert first == publish(source, {"index.html": b"one", "old.js": b"old"}, commit)
    git(source, "switch", "-q", "--detach", first)
    (source / "CNAME").write_bytes(b"local.example")
    git(source, "add", "CNAME")
    git(source, "commit", "-m", "Site owner adds custom domain")
    operator = git(source, "rev-parse", "HEAD")
    git(source, "push", "origin", f"HEAD:{BRANCH}")
    git(source, "switch", "-q", "main")
    (source / "unpublished.md").write_text("local change")
    git(source, "add", "unpublished.md")
    before = git(source, "status", "--porcelain")
    second = publish(source, {"index.html": b"two", "new.js": b"new"}, commit)
    assert git(source, "status", "--porcelain") == before
    assert git(source, "rev-parse", "HEAD") == commit
    assert git(source, "rev-parse", second + "^") == operator
    assert git(source, "show", f"{second}:index.html") == "two"
    assert git(source, "show", f"{second}:CNAME") == "local.example"
    assert git(source, "ls-tree", second, "--", "old.js") == ""
    assert set(json.loads(git(source, "show", f"{second}:{MANIFEST}"))["files"]) == {
        "index.html",
        "new.js",
    }


def test_unmanaged_conflict_is_never_overwritten(source):
    (source / "index.html").write_text("retained")
    git(source, "add", "index.html")
    git(source, "commit", "-m", "Third-party page")
    git(source, "push", "origin", f"HEAD:{BRANCH}")
    head = git(source, "rev-parse", "HEAD")
    with pytest.raises(ValueError, match="Unmanaged"):
        publish(source, {"index.html": b"two"}, head)
    assert git(source, "ls-remote", "origin", BRANCH).split()[0] == head


def test_manually_modified_build_output_is_retained(source):
    commit = git(source, "rev-parse", "HEAD")
    first = publish(source, {"index.html": b"one"}, commit)
    git(source, "switch", "-q", "--detach", first)
    (source / "index.html").write_bytes(b"operator changes")
    git(source, "add", "index.html")
    git(source, "commit", "-m", "Operator modifies site")
    git(source, "push", "origin", f"HEAD:{BRANCH}")
    operator = git(source, "rev-parse", "HEAD")
    git(source, "switch", "-q", "main")
    with pytest.raises(ValueError, match="Modified file"):
        publish(source, {"index.html": b"two"}, commit)
    assert git(source, "ls-remote", "origin", BRANCH).split()[0] == operator


def test_collect_requires_current_catalogue(tmp_path):
    (tmp_path / "index.html").write_bytes(b'<script src="/autotwin-l5/main.js"></script>')
    (tmp_path / "generated").mkdir()
    (tmp_path / "generated/index.json").write_text('[{"id": "example"}]')
    with pytest.raises(ValueError, match="Missing or stale"):
        collect(tmp_path)
    (tmp_path / "generated/example.json").write_bytes(b"{}")
    assert collect(tmp_path)[".nojekyll"] == b""
    (tmp_path / "generated/obsolete.json").write_bytes(b"{}")
    with pytest.raises(ValueError, match="Missing or stale"):
        collect(tmp_path)


@pytest.mark.parametrize(
    "name", [".env", "assets/.env.json", "../leak.txt", "C:/outside.js", "x.py"]
)
def test_decline_private_or_unsafe_assets(name):
    with pytest.raises(ValueError):
        check_name(name)


def test_local_preview_at_production_prefix(tmp_path, monkeypatch):
    dist = tmp_path / "dist"
    dist.mkdir()
    (tmp_path / "outside.txt").write_text("private")
    (dist / "index.html").write_text("site")
    (dist / "app.js").write_text("void 0")
    monkeypatch.setattr(preview, "DIST", dist)
    with ThreadingHTTPServer(("127.0.0.1", 0), preview.Preview) as server:
        thread = Thread(target=server.serve_forever, args=(0.01,), daemon=True)
        thread.start()
        try:
            with httpx.Client(
                base_url=f"http://127.0.0.1:{server.server_port}", trust_env=False
            ) as client:
                assert client.get("/autotwin-l5/").text == "site"
                script = client.head("/autotwin-l5/app.js?v=1")
                assert (
                    script.status_code == 200
                    and script.headers["content-type"] == "text/javascript"
                )
                assert client.get("/app.js").status_code == 404
                assert client.get("/autotwin-l5/%2e%2e/outside.txt").status_code == 404
        finally:
            server.shutdown()
            thread.join()
