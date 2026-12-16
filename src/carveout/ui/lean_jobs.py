"""Lean certification as background jobs for the web UI.

``carveout certify`` exports the pack to a cached Lake project (``~/.cache/carveout/lean``, or
``$CARVEOUT_LEAN_CACHE``), builds it once, and then has the Lean kernel check one small
certificate per decision. The first build of a pack can take minutes; later certificates take
about a second. Jobs run one at a time on a worker thread and report their stage.
"""

from __future__ import annotations

import itertools
import threading
import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..safety import public_error, scrub

HOW_TO_ENABLE = [
    "Install elan, the Lean toolchain manager: "
    "curl https://elan.lean-lang.org/elan-init.sh -sSf | sh",
    "Make sure `lake` is on PATH (elan installs it in .elan/bin in your home directory and "
    "fetches the pinned toolchain, "
    "leanprover/lean4:v4.36.0, on first use).",
    "Restart `carveout ui`, or run `carveout certify <pack> --facts facts.yaml` in a terminal.",
]


def lean_status() -> dict[str, Any]:
    from ..lean import export

    try:
        export.lake_bin()
        available = True
    except FileNotFoundError:
        available = False
    return {"available": available, "how_to_enable": HOW_TO_ENABLE}


@dataclass
class Job:
    id: str
    pack: str
    state: str = "queued"  # queued | exporting | building | checking | done | error
    stage: str = "queued"
    started: float = field(default_factory=time.time)
    finished: float | None = None
    result: dict[str, Any] | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return scrub(
            {
                "id": self.id,
                "pack": self.pack,
                "state": self.state,
                "stage": self.stage,
                "elapsed_s": round((self.finished or time.time()) - self.started, 1),
                "result": self.result,
                "error": self.error,
            }
        )


_jobs: dict[str, Job] = {}
_ids = itertools.count(1)
_run_lock = threading.Lock()
_jobs_lock = threading.Lock()


def get_job(job_id: str) -> Job | None:
    with _jobs_lock:
        return _jobs.get(job_id)


def start_certify(pack_id: str, facts: dict[str, Any], require_approved: bool) -> Job:
    from ..dsl import load_pack
    from ..engine import check
    from ..safety import resolve_pack_id

    pack_dir = resolve_pack_id(pack_id)
    pack = load_pack(pack_dir)
    decision = check(pack, facts, require_approved=require_approved)  # validates facts now
    job = Job(id=str(next(_ids)), pack=pack_id)
    with _jobs_lock:
        _jobs[job.id] = job
    t = threading.Thread(
        target=_run, args=(job, pack_dir, pack, facts, require_approved, decision), daemon=True
    )
    t.start()
    return job


def _run(job: Job, pack_dir: Path, pack: Any, facts: dict, require_approved: bool, d: Any) -> None:
    from ..engine import effective_statuses
    from ..lean import certify as lean_certify

    with _run_lock:
        try:
            overrides = effective_statuses(pack)
            job.state = "building"
            job.stage = (
                "exporting the pack to Lean and building it (the first build of a pack can take "
                "a few minutes; later certificates take about a second)"
            )
            lean_certify.ensure_project(pack_dir, None, overrides)
            job.state = "checking"
            job.stage = "the Lean kernel is checking the certificate"
            exp = {
                "verdict": d.verdict.value,
                "findings": [{"rule": f.rule, "kind": f.kind} for f in d.findings],
                "unapproved_rules": list(d.unapproved_rules),
            }
            res = lean_certify.certify(
                pack_dir,
                facts,
                exp,
                require_approved=require_approved,
                status_overrides=overrides,
            )
            out = res.as_dict()
            out["cert_file"] = Path(out["cert_file"]).name
            out["decision_id"] = d.decision_id
            out["command"] = f"carveout certify {pack.pack} --facts facts.yaml" + (
                "" if require_approved else " --no-require-approved"
            )
            try:
                out["certificate_source"] = Path(res.cert_file).read_text(encoding="utf-8")
            except OSError:
                out["certificate_source"] = None
            job.result = out
            job.state = job.stage = "done"
        except Exception as e:  # report, never crash the server
            job.error = public_error(e)
            job.state = job.stage = "error"
            traceback.print_exc()
        finally:
            job.finished = time.time()
