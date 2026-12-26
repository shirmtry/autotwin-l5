"""Build and verify locally. Publish the resulting Pages tree only with --push."""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BRANCH = "refs/heads/gh-pages"
MANIFEST = "autotwin-build.json"
ASSET_TYPES = {
    ".css",
    ".html",
    ".ico",
    ".jpeg",
    ".jpg",
    ".js",
    ".json",
    ".png",
    ".svg",
    ".txt",
    ".webp",
    ".webmanifest",
    ".woff",
    ".woff2",
}


def git(root: Path, *args: str, index: Path | None = None, data: bytes = b"") -> str:
    env = os.environ.copy()
    if index:
        env["GIT_INDEX_FILE"] = str(index)
    return subprocess.check_output(["git", *args], cwd=root, input=data, env=env).decode().strip()


def check_name(name: str) -> None:
    if name == ".nojekyll":
        return
    path = PurePosixPath(name)
    if (
        path.suffix.lower() not in ASSET_TYPES
        or not re.fullmatch(r"[A-Za-z0-9_@+-][A-Za-z0-9_.@+/-]*", name)
        or path.as_posix() != name
        or any(part.startswith(".") for part in path.parts)
        or name.lower() == MANIFEST
    ):
        raise ValueError(f"Unexpected public asset name: {name}")


def collect(dist: Path) -> dict[str, bytes]:
    """Only stage a project-site build and its current validated catalogue."""
    if dist.is_symlink():
        raise ValueError("Refusing a symlinked web/dist")
    files = {".nojekyll": b""}
    for path in sorted(dist.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Symlink in web build: {path}")
        if path.is_file():
            name = path.relative_to(dist).as_posix()
            check_name(name)
            files[name] = path.read_bytes()
    if b"/autotwin-l5/" not in files.get("index.html", b""):
        raise ValueError("Build web/dist/index.html with the /autotwin-l5/ base path")
    catalogue = "generated/index.json"
    vehicles = json.loads(files.get(catalogue, b"[]"))
    if not vehicles:
        raise ValueError("Refusing to publish an empty vehicle catalogue")
    expected = {catalogue, *(f"generated/{item['id']}.json" for item in vehicles)}
    actual = {name for name in files if name.startswith("generated/")}
    if expected != actual - {"generated/simulation.json"}:
        raise ValueError(f"Missing or stale generated files: {sorted(actual ^ expected)}")
    return files


def previous(root: Path) -> tuple[str, dict[str, str]]:
    refs = git(root, "ls-remote", "--heads", "origin", BRANCH)
    if not refs:
        return "", {}
    parent = refs.split()[0]
    git(root, "fetch", "--no-tags", "--no-write-fetch-head", "origin", BRANCH)
    if not git(root, "ls-tree", parent, "--", MANIFEST):
        return parent, {}
    metadata = json.loads(git(root, "show", f"{parent}:{MANIFEST}"))
    if (
        not isinstance(metadata, dict)
        or metadata.get("format") != 1
        or not isinstance(metadata.get("files"), dict)
    ):
        raise ValueError(f"Unrecognized {MANIFEST} in gh-pages")
    return parent, metadata["files"]


def verify_ownership(
    root: Path, parent: str, managed: dict[str, str], files: dict[str, bytes]
) -> None:
    """Stop if an operator has changed a managed file or owns a colliding path."""
    existing = {}
    for line in git(root, "ls-tree", "-rz", parent).split("\0"):
        if line:
            metadata, name = line.split("\t", 1)
            existing[name] = metadata.split()[2]
    for name, digest in managed.items():
        check_name(name)
        if existing.get(name) != digest:
            raise ValueError(f"Modified file in gh-pages: {name}")
    for name in existing.keys() - managed.keys() - {MANIFEST}:
        if any(
            new == name or name.startswith(new + "/") or new.startswith(name + "/")
            for new in [*files, MANIFEST]
        ):
            raise ValueError(f"Unmanaged file in gh-pages: {name}")


def publish(root: Path, files: dict[str, bytes], source: str) -> str:
    """Create a normal child commit in a temporary index. Never switch the user's branch."""
    for name in files:
        check_name(name)
    parent, managed = previous(root)
    if parent:
        verify_ownership(root, parent, managed, files)
    with TemporaryDirectory(prefix="autotwin-pages-") as temporary:
        index = Path(temporary) / "index"
        git(root, "read-tree", parent or "--empty", index=index)
        blobs = {
            name: git(root, "hash-object", "-w", "--stdin", data=b) for name, b in files.items()
        }
        manifest = {"format": 1, "source": source, "files": blobs}
        raw = (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode()
        blobs[MANIFEST] = git(root, "hash-object", "-w", "--stdin", data=raw)
        # Drop obsolete build outputs only from this temporary index.
        updates = [f"0 {'0' * len(source)}\t{name}\0" for name in managed.keys() - files.keys()]
        updates.extend(f"100644 {oid}\t{name}\0" for name, oid in blobs.items())
        git(root, "update-index", "-z", "--index-info", index=index, data="".join(updates).encode())
        tree = git(root, "write-tree", index=index)
    if parent and tree == git(root, "rev-parse", parent + "^{tree}"):
        print("The published tree is already current.")
        return parent
    parents = ["-p", parent] if parent else []
    commit = git(
        root, "commit-tree", tree, *parents, "-m", f"Publish static site from {source[:12]}"
    )
    git(root, "push", "origin", f"{commit}:{BRANCH}")
    return commit


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--push", action="store_true", help="Push the checked files to origin/gh-pages"
    )
    args = parser.parse_args()
    source = git(ROOT, "rev-parse", "HEAD")
    if args.push and git(ROOT, "status", "--porcelain"):
        raise RuntimeError("Commit source changes before publishing")
    subprocess.run([sys.executable, "scripts/check.py"], cwd=ROOT, check=True)
    files = collect(ROOT / "web/dist")
    print(f"Validated {len(files)} files for gh-pages from {source[:12]}", flush=True)
    if args.push:
        if source != git(ROOT, "rev-parse", "HEAD") or git(ROOT, "status", "--porcelain"):
            raise RuntimeError("Commit source changes and run the build again before publishing")
        print(f"Published gh-pages commit {publish(ROOT, files, source)}")
    else:
        print("Dry run completed locally. Pass --push to publish.")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
    except (OSError, RuntimeError, ValueError) as error:
        sys.exit(f"Deployment failed: {error}")
