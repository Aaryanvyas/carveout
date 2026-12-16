"""Fixtures for the Lean exporter tests.

Run:  uv run --with pyyaml --with pytest pytest tests/lean
Lean tests are skipped when `lake` is not available (install elan; ~/.elan/bin is searched too).
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

FIXTURES = Path(__file__).parent / "fixtures"
CORPUS = FIXTURES / "corpus"
PACKS = ["synthetic", "uk-crypto-promotions", "no-approval"]

TIMINGS: dict[str, object] = {}


def _have_lake() -> bool:
    return shutil.which("lake") is not None or (Path.home() / ".elan" / "bin" / "lake").exists()


@pytest.fixture(scope="session")
def timings() -> dict[str, object]:
    return TIMINGS


@pytest.fixture(scope="session")
def built_projects(tmp_path_factory) -> dict[str, Path]:
    """Export every fixture pack and `lake build` it (clean build), recording wall times."""
    if not _have_lake():
        pytest.skip("lake (Lean 4) not installed")
    from carveout.lean import export

    base = tmp_path_factory.mktemp("lean-projects")
    out: dict[str, Path] = {}
    for name in PACKS:
        corpus = CORPUS if name == "uk-crypto-promotions" else None
        t0 = time.perf_counter()
        res = export.export_pack(FIXTURES / name, base / name, corpus)
        export_s = time.perf_counter() - t0
        build_s = export.build(res.out_dir)
        TIMINGS[f"clean_build[{name}]"] = {
            "export_s": round(export_s, 3),
            "lake_build_s": round(build_s, 2),
        }
        out[name] = res.out_dir
    return out


def pytest_terminal_summary(terminalreporter):
    if TIMINGS:
        terminalreporter.write_sep("-", "carveout.lean timings")
        for k, v in TIMINGS.items():
            terminalreporter.write_line(f"{k}: {json.dumps(v)}")
        dest = os.environ.get("CARVEOUT_LEAN_TIMINGS")
        if dest:
            Path(dest).write_text(json.dumps(TIMINGS, indent=2))
