"""Local gate tests run without remote services or a vehicle."""

import json
import subprocess
from unittest.mock import Mock

import httpx
import pytest

from scripts import check, install_hooks


def test_check_keeps_paired_validation_and_runs_generators(tmp_path, monkeypatch):
    reference = tmp_path / "data/reference"
    for section in ("mechanical", "electrical"):
        folder = reference / section
        folder.mkdir(parents=True)
        (folder / "generate.py").touch()
    commands = []
    monkeypatch.setattr(check, "ROOT", tmp_path)
    monkeypatch.setattr(check, "run", lambda *args: commands.append(args[2:]))
    check.check_data()
    assert commands == [
        ("data.reference.mechanical.generate", "--check"),
        ("data.reference.electrical.generate", "--check"),
        ("tools.build", "--minimum", "1"),
    ]


def test_smoke_rejects_different_api_inventory(tmp_path, monkeypatch):
    monkeypatch.setattr(check, "GENERATED", tmp_path)
    (tmp_path / "index.json").write_text(json.dumps([{"id": "ref-sedan"}]))

    def respond(request):
        return httpx.Response(200, json={"ok": True} if request.url.path == "/health" else [])

    process = Mock()
    process.poll.return_value = None
    with httpx.Client(
        transport=httpx.MockTransport(respond), base_url="http://localhost"
    ) as client:
        with pytest.raises(RuntimeError, match="catalogue"):
            check.request_api(client, process)


def test_hook_installs_locally_and_preserves_customizations(tmp_path, monkeypatch):
    for key in ("GIT_DIR", "GIT_INDEX_FILE", "GIT_WORK_TREE", "GIT_COMMON_DIR"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "isolated.gitconfig"))
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    hook = install_hooks.install(tmp_path)
    assert hook == tmp_path / ".git/hooks/pre-push"
    assert b"uv run python scripts/check.py" in hook.read_bytes()
    assert hook == install_hooks.install(tmp_path)
    hook.write_text("existing hook")
    with pytest.raises(RuntimeError, match="Preserving"):
        install_hooks.install(tmp_path)
    assert hook.read_text() == "existing hook"
