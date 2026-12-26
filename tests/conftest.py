"""Build the real catalogue once in isolated output paths, never touching the active site."""

import json
from dataclasses import dataclass
from pathlib import Path

import pytest

from tools.build import build

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Catalogue:
    source: Path
    public: Path
    database: Path
    index: list[dict]
    documents: dict[str, dict]


@pytest.fixture(scope="session")
def catalogue(tmp_path_factory: pytest.TempPathFactory) -> Catalogue:
    folder = tmp_path_factory.mktemp("paired data")
    source = ROOT / "data"
    public = folder / "static"
    db = folder / "catalogue.sqlite"
    build(data=source, output=public, db=db, minimum=1)
    index = json.loads((public / "index.json").read_bytes())
    docs = {v["id"]: json.loads((public / (v["id"] + ".json")).read_bytes()) for v in index}
    return Catalogue(source, public, db, index, docs)
