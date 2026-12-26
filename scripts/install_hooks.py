"""Install only the repository pre-push hook, preserving custom hooks."""

import subprocess
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parent / "hooks/pre-push"


def install(root: Path) -> Path:
    custom = subprocess.run(
        ["git", "config", "--get", "core.hooksPath"], cwd=root, capture_output=True
    )
    if custom.returncode != 1:
        raise RuntimeError("Custom hook path detected. Chain scripts/hooks/pre-push manually.")
    directory = subprocess.check_output(
        ["git", "rev-parse", "--git-path", "hooks"], cwd=root, text=True
    ).strip()
    target = root / directory / "pre-push"
    contents = SOURCE.read_bytes().replace(b"\r\n", b"\n")
    if target.is_symlink() or (target.exists() and target.read_bytes() != contents):
        raise RuntimeError(f"Preserving existing hook at {target}. Chain {SOURCE} manually.")
    target.parent.mkdir(exist_ok=True)
    if not target.exists():
        with target.open("xb") as output:
            output.write(contents)
    target.chmod(0o755)
    return target


if __name__ == "__main__":
    try:
        print(f"Installed {install(SOURCE.parents[2])}")
    except RuntimeError as error:
        sys.exit(str(error))
