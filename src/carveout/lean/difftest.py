# ruff: noqa: E501  (embedded generated-Lean templates / fixture prose)
"""Differential test: the Lean model (``Carveout.Pack.decision``) vs the Python SPEC reference.

    python -m carveout.lean.difftest <pack-dir> [--n 2000] [--seed 0] [--kernel 100] [--project DIR]

Generates N random three-valued environments (each fact unknown with a per-environment probability,
integer facts drawn around the thresholds the pack mentions, scope-excluded environments thinned), evaluates them with
``carveout.lean.reference`` and with the exported Lean pack (``#eval``, via the Lean interpreter),
and compares verdicts, finding lists and ``unapproved_rules``. ``--engine`` adds ``carveout.engine``
as a third party. The first ``--kernel`` cases are additionally checked by
the Lean *kernel* (``decide +kernel`` over the list of cases), i.e. the same evaluation that
certificates rely on.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path
from typing import Any

from . import export, packio
from .certify import VERDICTS, ensure_project
from .export import lean_int, lean_str
from .packio import CAll, CAny, CCmp, CIntIn, CNot, Cond
from .reference import RefPack


def _int_constants(c: Cond | None, acc: dict[int, set[int]]) -> None:
    if c is None:
        return
    if isinstance(c, CCmp):
        acc.setdefault(c.fact, set()).update({c.n - 1, c.n, c.n + 1})
    elif isinstance(c, CIntIn):
        for v in c.values:
            acc.setdefault(c.fact, set()).update({v - 1, v, v + 1})
    elif isinstance(c, CNot):
        _int_constants(c.c, acc)
    elif isinstance(c, (CAll, CAny)):
        for x in c.cs:
            _int_constants(x, acc)


def _fact_pool(pack: packio.Pack, seen: set[str] | None = None):
    """(fact, int constants) for the pack's facts and, transitively, its delegated packs'."""
    from .reference import _find_pack

    seen = seen if seen is not None else set()
    if pack.id in seen:
        return []
    seen.add(pack.id)
    consts: dict[int, set[int]] = {}
    _int_constants(pack.scope, consts)
    for r in pack.rules:
        for c in (r.applies, r.violated, *(e.when for e in r.exceptions)):
            _int_constants(c, consts)
    out = [(f, sorted(consts.get(f.index, set()))) for f in pack.facts]
    names = {f.name for f in pack.facts}
    for sp in pack.subpacks:
        sub = packio.load_pack(_find_pack(sp, Path(pack.path)))
        out += [x for x in _fact_pool(sub, seen) if x[0].name not in names]
        names |= {f.name for f in sub.facts}
    return out


def random_envs(
    pack: packio.Pack, n: int, seed: int = 0, p_unknown: float | None = None, accept=None
) -> list[dict[str, Any]]:
    """N random environments over the pack's facts and those of the packs it delegates to.
    Each environment draws its own unknown-rate from {0, 0.1, 0.25, 0.5} unless ``p_unknown``
    is given; ``accept(env) -> float`` is an optional acceptance probability (used to thin out
    environments the pack scope rules out)."""
    pool = _fact_pool(pack)
    rng = random.Random(seed)
    envs: list[dict[str, Any]] = []
    while len(envs) < n:
        env: dict[str, Any] = {}
        pu = p_unknown if p_unknown is not None else rng.choice((0.0, 0.1, 0.25, 0.5))
        for f, consts in pool:
            if rng.random() < pu:
                continue
            if f.type == "bool":
                env[f.name] = rng.random() < 0.5
            elif f.type == "enum":
                env[f.name] = rng.choice(f.values)
            else:
                env[f.name] = (
                    rng.choice(consts) if consts and rng.random() < 0.8 else rng.randint(-10, 2000)
                )
        if accept is not None and rng.random() >= accept(env):
            continue
        envs.append(env)
    return envs


VERDICT_INDEX = {"compliant": 0, "violation": 1, "escalate": 2, "not_applicable": 3}


def env_line(pack: packio.Pack, env: dict[str, Any], subs: dict[str, str] | None = None) -> str:
    """One environment for the Lean driver; facts of delegated packs are not part of the
    parent's `Env` (their effect arrives as the sub-verdicts ``subs``)."""
    toks = []
    for name, v in env.items():
        f = pack.by_name.get(name)
        if f is None:
            continue
        if f.type == "bool":
            toks.append(f"b{f.index}={1 if v else 0}")
        elif f.type == "enum":
            toks.append(f"e{f.index}={f.values.index(v)}")
        else:
            toks.append(f"i{f.index}={v}")
    for sp, verdict in (subs or {}).items():
        toks.append(f"p{pack.subpacks.index(sp)}={VERDICT_INDEX[verdict]}")
    return ";".join(toks)


def env_lean(pack: packio.Pack, env: dict[str, Any], subs: dict[str, str] | None = None) -> str:
    bs, es, is_ = [], [], []
    for name, v in env.items():
        f = pack.by_name.get(name)
        if f is None:
            continue
        if f.type == "bool":
            bs.append(f"({f.index}, {'true' if v else 'false'})")
        elif f.type == "enum":
            es.append(f"({f.index}, {f.values.index(v)})")
        else:
            is_.append(f"({f.index}, {lean_int(v)})")
    ps = [f"({pack.subpacks.index(sp)}, .{VERDICTS[v]})" for sp, v in (subs or {}).items()]
    return f"Env.ofLists [{', '.join(bs)}] [{', '.join(es)}] [{', '.join(is_)}] [{', '.join(ps)}]"


def decision_lean(d: dict[str, Any]) -> str:
    fs = ", ".join(f"({lean_str(f['rule'])}, .{f['kind']})" for f in d["findings"])
    us = ", ".join(lean_str(r) for r in d["unapproved_rules"])
    return f"{{ verdict := .{VERDICTS[d['verdict']]}, findings := [{fs}], unapproved := [{us}] }}"


def render(d: dict[str, Any]) -> str:
    """Python twin of `Carveout.Decision.render`."""
    return (
        d["verdict"]
        + "|"
        + ",".join(f"{f['rule']}={f['kind']}" for f in d["findings"])
        + "|"
        + ",".join(d["unapproved_rules"])
    )


def _pk(require_approved: bool | None) -> str:
    if require_approved is None:
        return "pack"
    return f"{{ pack with requireApproved := {'true' if require_approved else 'false'} }}"


EVAL_SRC = """import CarveoutPack.Pack
open Carveout CarveoutPack

/-! Differential test driver — GENERATED. Reads `Diff/envs.txt`, prints one rendered decision per line. -/

def parseEnv (line : String) : Env := Id.run do
  let mut bs : List (Nat × Bool) := []
  let mut es : List (Nat × Nat) := []
  let mut is : List (Nat × Int) := []
  let mut ps : List (Nat × Verdict) := []
  for tok in line.splitOn ";" do
    match tok.toList with
    | c :: rest =>
      let (k, v) := rest.span (· != '=')
      let idx := (String.ofList k).toNat!
      let v := String.ofList (v.drop 1)
      if c == 'b' then bs := (idx, v == "1") :: bs
      else if c == 'e' then es := (idx, v.toNat!) :: es
      else if c == 'i' then is := (idx, v.toInt!) :: is
      else if c == 'p' then
        let w : Verdict := match v.toNat! with
          | 0 => .compliant | 1 => .violation | 3 => .notApplicable | _ => .escalate
        ps := (idx, w) :: ps
    | [] => pure ()
  return Env.ofLists bs es is ps

def pk : Pack := PK

#eval show IO Unit from do
  let s ← IO.FS.readFile "Diff/envs.txt"
  for line in s.splitOn "\\n" do
    if line == "END" then break
    IO.println ("@@" ++ (pk.decision (parseEnv line)).render)
"""


def lean_decisions(
    project: Path,
    pack: packio.Pack,
    envs: list[dict[str, Any]],
    require_approved: bool | None,
    subs: list[dict[str, str]] | None = None,
) -> tuple[list[str], float]:
    """Rendered Lean decisions for ``envs`` (via the Lean interpreter); ``subs`` are the
    delegated packs' verdicts per environment (inputs to the Lean model)."""
    diff = project / "Diff"
    diff.mkdir(exist_ok=True)
    subs = subs or [{} for _ in envs]
    lines = [env_line(pack, e, s) for e, s in zip(envs, subs, strict=True)]
    (diff / "envs.txt").write_text("\n".join(lines) + "\nEND\n")
    (diff / "Eval.lean").write_text(EVAL_SRC.replace("PK", _pk(require_approved)))
    proc, eval_s = export.run_lake(project, "env", "lean", "Diff/Eval.lean")
    if proc.returncode != 0:
        raise RuntimeError(f"Lean differential driver failed:\n{proc.stdout}\n{proc.stderr}")
    got = [ln[2:] for ln in proc.stdout.splitlines() if ln.startswith("@@")]
    if len(got) != len(envs):
        raise RuntimeError(
            f"expected {len(envs)} Lean results, got {len(got)}:\n{proc.stdout[-2000:]}"
        )
    return got, eval_s


def run_difftest(
    pack_dir: Path | str,
    n: int = 2000,
    seed: int = 0,
    kernel: int = 100,
    project: Path | None = None,
    p_unknown: float | None = None,
    require_approved: bool | None = None,
) -> dict[str, Any]:
    pack_dir = Path(pack_dir)
    project, pack, build_s = ensure_project(pack_dir, project)
    ref = RefPack(pack_dir)
    # keep only ~20% of the environments that the scope rules out, so most exercise the rules
    envs = random_envs(
        pack,
        n,
        seed,
        p_unknown,
        accept=lambda e: 0.2 if ref.decide(e)["verdict"] == "not_applicable" else 1.0,
    )
    expected = [ref.decide(e, require_approved) for e in envs]
    subs = [d.get("sub_verdicts", {}) for d in expected]
    got, eval_s = lean_decisions(project, pack, envs, require_approved, subs)
    mismatches = [
        {"env": env, "reference": render(exp), "lean": g}
        for env, exp, g in zip(envs, expected, got, strict=True)
        if render(exp) != g
    ]

    verdicts: dict[str, int] = {}
    for e in expected:
        verdicts[e["verdict"]] = verdicts.get(e["verdict"], 0) + 1

    result: dict[str, Any] = {
        "pack": pack.id,
        "n": n,
        "seed": seed,
        "require_approved": require_approved,
        "mismatches": len(mismatches),
        "examples": mismatches[:5],
        "verdict_counts": verdicts,
        "build_s": round(build_s, 2),
        "lean_eval_s": round(eval_s, 2),
    }
    if kernel:
        k = min(kernel, n)
        cases = ",\n  ".join(
            f"({env_lean(pack, e, d.get('sub_verdicts'))}, {decision_lean(d)})"
            for e, d in zip(envs[:k], expected[:k], strict=True)
        )
        src = (
            "import CarveoutPack.Pack\nopen Carveout CarveoutPack\n\n"
            "/-! Kernel-checked differential cases — GENERATED. -/\n\n"
            f"def pk : Pack := {_pk(require_approved)}\n\n"
            f"def cases : List (Env × Decision) := [\n  {cases}]\n\n"
            "theorem kernel_agrees : cases.all (fun c => decide (pk.decision c.1 = c.2)) = true := by\n"
            "  decide +kernel\n\n#print axioms kernel_agrees\n"
        )
        (project / "Diff" / "Kernel.lean").write_text(src)
        proc, ks = export.run_lake(project, "env", "lean", "Diff/Kernel.lean")
        out = proc.stdout + proc.stderr
        result["kernel_cases"] = k
        result["kernel_ok"] = proc.returncode == 0 and "sorryAx" not in out
        result["kernel_s"] = round(ks, 2)
        if not result["kernel_ok"]:
            result["kernel_output"] = out[-3000:]
    return result


def engine_render(dec: Any) -> str:
    return render(
        {
            "verdict": dec.verdict.value,
            "findings": [{"rule": f.rule, "kind": f.kind} for f in dec.findings],
            "unapproved_rules": list(dec.unapproved_rules),
        }
    )


def run_engine_difftest(
    pack_dir: Path | str,
    n: int = 2000,
    seed: int = 0,
    project: Path | None = None,
    require_approved: bool = True,
) -> dict[str, Any]:
    """Three-way: ``carveout.engine.check`` vs the Lean model vs the reference evaluator.

    Rule statuses are the engine's *effective* statuses (stale citation hashes demote to draft);
    the Lean project is exported with those as overrides. ``check`` runs with ``validate=False``:
    the verdict semantics do not depend on lint."""
    from carveout import dsl, engine  # the core engine (optional dependency of this module)

    pack_dir = Path(pack_dir)
    epack = dsl.load_pack(pack_dir)
    eff = engine.effective_statuses(epack)
    project, pack, build_s = ensure_project(pack_dir, project, eff)
    ref = RefPack(pack_dir)
    envs = random_envs(
        pack,
        n,
        seed,
        None,
        accept=lambda e: 0.2 if ref.decide(e)["verdict"] == "not_applicable" else 1.0,
    )
    eng = [
        engine_render(engine.check(epack, e, require_approved=require_approved, validate=False))
        for e in envs
    ]
    refd = [ref.decide(e, require_approved, eff) for e in envs]
    refr = [render(d) for d in refd]
    got, eval_s = lean_decisions(
        project, pack, envs, require_approved, [d.get("sub_verdicts", {}) for d in refd]
    )
    bad = [
        {"env": e, "engine": a, "lean": b, "reference": c}
        for e, a, b, c in zip(envs, eng, got, refr, strict=True)
        if not (a == b == c)
    ]
    verdicts: dict[str, int] = {}
    for line in eng:
        v = line.split("|", 1)[0]
        verdicts[v] = verdicts.get(v, 0) + 1
    return {
        "pack": pack.id,
        "n": n,
        "seed": seed,
        "require_approved": require_approved,
        "effective_statuses": sorted(set(eff.values())),
        "mismatches": len(bad),
        "examples": bad[:5],
        "verdict_counts": verdicts,
        "build_s": round(build_s, 2),
        "lean_eval_s": round(eval_s, 2),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="python -m carveout.lean.difftest", description=__doc__.split("\n")[0]
    )
    ap.add_argument("pack_dir", type=Path)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--kernel", type=int, default=100)
    ap.add_argument(
        "--p-unknown",
        type=float,
        default=None,
        help="fixed unknown-rate (default: mixed 0/0.1/0.25/0.5 per environment)",
    )
    ap.add_argument("--project", type=Path, default=None)
    ap.add_argument(
        "--no-require-approved", dest="require_approved", action="store_false", default=None
    )
    ap.add_argument(
        "--engine",
        action="store_true",
        help="three-way test against carveout.engine (needs the core package)",
    )
    a = ap.parse_args(argv)
    t0 = time.perf_counter()
    if a.engine:
        req = True if a.require_approved is None else a.require_approved
        res = run_engine_difftest(a.pack_dir, a.n, a.seed, a.project, req)
    else:
        res = run_difftest(
            a.pack_dir, a.n, a.seed, a.kernel, a.project, a.p_unknown, a.require_approved
        )
    res["total_s"] = round(time.perf_counter() - t0, 2)
    print(json.dumps(res, indent=2, default=str))
    return 0 if res["mismatches"] == 0 and res.get("kernel_ok", True) else 1


if __name__ == "__main__":
    sys.exit(main())
