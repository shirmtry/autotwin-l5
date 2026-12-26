"""Run all available local verification stages on Windows or POSIX."""

import argparse
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
GENERATED = WEB / "public/generated"
PYTHON = sys.executable


def run(*command: str, cwd: Path = ROOT) -> None:
    print(f"\n>>> {subprocess.list2cmdline(command)}", flush=True)
    subprocess.run(command, cwd=cwd, check=True)


def skipped(stage: str, reason: str) -> None:
    print(f"SKIPPED {stage} ({reason})", flush=True)


def npm_command() -> tuple[str, ...]:
    """Bypass Windows shell profile side effects if Node bundles npm."""
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if npm is None:
        raise RuntimeError("Install Node.js and npm to check web/")
    if os.name == "nt" and (node := shutil.which("node.exe")):
        for folder in (Path(npm).parent, Path(node).parent):
            cli = folder / "node_modules/npm/bin/npm-cli.js"
            if cli.is_file():
                return node, str(cli)
    return (npm,)


def check_web(fast: bool) -> None:
    manifest = WEB / "package.json"
    if not manifest.exists() and not (WEB / "src").exists():
        skipped("web", "web/package.json not present yet")
        return
    scripts = json.loads(manifest.read_text(encoding="utf-8"))["scripts"]
    npm = npm_command()
    if not (WEB / "package-lock.json").is_file():
        raise RuntimeError("Commit web/package-lock.json for reproducible installs")
    if not fast or not (WEB / "node_modules").is_dir():
        run(*npm, "ci", "--no-audit", "--no-fund", cwd=WEB)
    for script in ("lint", "test"):
        if script in scripts:
            run(*npm, "run", script, cwd=WEB)
    if fast:
        skipped("web type check and production build", "--fast")
        return
    run(*npm, "run", "typecheck", cwd=WEB)
    run(*npm, "run", "build", cwd=WEB)
    if not (WEB / "dist/index.html").is_file():
        raise RuntimeError("Missing web/dist/index.html after build")
    if (WEB / "dist/generated/index.json").read_bytes() != (GENERATED / "index.json").read_bytes():
        raise RuntimeError("Production catalogue differs from validated inventory")


def check_data() -> None:
    if not any((ROOT / path).exists() for path in ("schema", "tools", "data")):
        skipped("validation and SQLite", "schema and builder not present yet")
        return
    for section in ("mechanical", "electrical"):
        if (ROOT / f"data/reference/{section}/generate.py").is_file():
            run(PYTHON, "-m", f"data.reference.{section}.generate", "--check")
        else:
            skipped(f"{section} regeneration check", "generator not present yet")
    # Even --fast must catch a changed record colliding with an untouched
    # identity or a deletion leaving the other half of a linked pair orphaned.
    minimum = int((ROOT / "data/reference").is_dir())
    run(PYTHON, "-m", "tools.build", "--minimum", str(minimum))


def check_simulation(fast: bool) -> None:
    if fast or not (ROOT / "autonomy").is_dir():
        skipped("simulation", "--fast" if fast else "autonomy/ not present yet")
        return
    run(PYTHON, "-m", "autonomy", "--vehicle", "ref-sedan", "--scenario", "pedestrian")
    report = GENERATED / "simulation.json"
    run(PYTHON, "-m", "autonomy", "--all", "--output", str(report))
    if not json.loads(report.read_text(encoding="utf-8")):
        raise RuntimeError("Empty simulation report")


def request_api(client: httpx.Client, process: subprocess.Popen[bytes]) -> None:
    deadline = time.monotonic() + 20
    while True:
        if process.poll() is not None:
            raise RuntimeError(f"API exited during startup ({process.returncode})")
        try:
            health = client.get("/health").raise_for_status().json()
            break
        except httpx.ConnectError:
            if time.monotonic() >= deadline:
                raise RuntimeError("Timed out starting the local API") from None
            time.sleep(0.1)
    if not health or not isinstance(health, dict):
        raise RuntimeError("Expected a JSON object at /health")
    vehicles = client.get("/vehicles").raise_for_status().json()
    expected = json.loads((GENERATED / "index.json").read_text(encoding="utf-8"))
    if not isinstance(vehicles, list) or {v["id"] for v in vehicles} != {v["id"] for v in expected}:
        raise RuntimeError("/vehicles does not match the validated catalogue")
    print(f"API GET /health and /vehicles OK ({len(vehicles)} vehicles)", flush=True)


def check_api(fast: bool) -> None:
    if fast or not (ROOT / "api").is_dir():
        skipped("API smoke", "--fast" if fast else "api/ not present yet")
        return
    host = "127.0.0.1"
    with socket.socket() as sock:
        sock.bind((host, 0))
        port = sock.getsockname()[1]
    command = [PYTHON, "-m", "uvicorn", "api.main:app", "--host", host, "--port", str(port)]
    with subprocess.Popen(command, cwd=ROOT, stdin=subprocess.DEVNULL) as process:
        try:
            with httpx.Client(base_url=f"http://{host}:{port}", trust_env=False) as client:
                request_api(client, process)
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fast", action="store_true", help="Lint, unit tests and all linked data")
    fast = parser.parse_args().fast
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    os.environ["PYTHONUTF8"] = "1"
    run(PYTHON, "-m", "ruff", "check", ".")
    run(PYTHON, "-m", "ruff", "format", "--check", ".")
    if fast:
        skipped("Python type check", "--fast")
    else:
        run(PYTHON, "-m", "mypy", ".")
    check_data()
    run(PYTHON, "-m", "pytest", "-q")
    check_simulation(fast)
    check_web(fast)
    check_api(fast)
    print(f"\nLocal {'fast' if fast else 'full'} checks passed for the stages above.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
    except (OSError, RuntimeError, httpx.HTTPError, ValueError) as error:
        sys.exit(f"Check failed: {error}")
