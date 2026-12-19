# ruff: noqa: E501  (embedded generated-Lean templates / fixture prose)
"""Export a SPEC-format rule pack to a self-contained Lean 4 / Lake project.

    python -m carveout.lean.export <pack-dir> <out-dir> [--corpus DIR] [--build]

The project contains the static ``Lexcore`` library (lexcore's semantics and generic theorems,
vendored in ``vendor/lexcore``, proved once for all packs) and a
generated ``CarveoutPack`` library:

* ``CarveoutPack/Pack.lean``   facts (index aliases, typed enums, an ``Input`` structure), one ``Rule``
                            per pack rule with its citations as a docstring, and ``pack : Pack``;
* ``CarveoutPack/Checks.lean`` per-pack decidable checks ("lint as theorems");
* ``CarveoutPack/Audit.lean``  ``#print axioms`` for every per-pack theorem;
* ``CarveoutPack/LexcoreBridge.lean`` (only for a pack with a lexcore bridge): the pack's
  hand-written ``lean/LexcoreBridge.lean``, which imports a lexcore formalisation and proves the
  pack agrees with it (see ``bridge_file`` and docs/lexcore.md). The project then also gets the
  whole vendored lexcore library (corpus modules, observations, formalisations).

Certificates (``carveout.lean.certify``) import ``CarveoutPack.Pack`` (which imports ``Lexcore.Core``),
and ``CarveoutPack.LexcoreBridge`` when the pack has one.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import yaml

from . import packio
from .packio import CAll, CAny, CBool, CCmp, CEnumIn, CIntIn, CNot, Cond, CPack, Pack

LEAN_VERDICT = {
    "compliant": "compliant",
    "violation": "violation",
    "escalate": "escalate",
    "not_applicable": "notApplicable",
}


def sub_field(pack_id: str) -> str:
    """Name of the `Input` field carrying a delegated pack's verdict."""
    return lean_name(f"pack:{pack_id}")


def lexcore_dir() -> Path:
    """The vendored lexcore snapshot (``vendor/lexcore``): in a source checkout, or bundled in the
    wheel under ``carveout/_bundled/vendor/lexcore``."""
    here = Path(__file__).resolve()
    for cand in (
        here.parents[3] / "vendor" / "lexcore",
        here.parents[1] / "_bundled" / "vendor" / "lexcore",
    ):
        if (cand / "Lexcore" / "Core.lean").is_file():
            return cand
    raise FileNotFoundError("vendored lexcore Lean core not found (vendor/lexcore/Lexcore)")


# The static ``Lexcore`` library: lexcore's semantics and generic theorems, copied verbatim.
TEMPLATES = lexcore_dir()
STATIC_FILES = [
    "lean-toolchain",
    "Lexcore/Core.lean",
    "Lexcore/Theorems.lean",
    "Lexcore/Lits.lean",
    "Lexcore/Audit.lean",
]
# Root of the static library in a pack project (lexcore's own root module imports more).
LEXCORE_ROOT = "import Lexcore.Core\nimport Lexcore.Theorems\nimport Lexcore.Lits\n"

# A pack's lexcore bridge: ``packs/<id>/lean/LexcoreBridge.lean``, copied to
# ``CarveoutPack/LexcoreBridge.lean``. It must declare, in ``namespace CarveoutPack.LexcoreBridge``,
#   def lexcoreVerdict (ρ : Env) : Verdict           -- the lexcore model on the pack's input
#   theorem agrees (ρ : Env) (h : eval ρ pack.scope = .yes) :
#       ({ pack with requireApproved := false }).verdict ρ = lexcoreVerdict ρ
# Every certificate of the pack then also proves the lexcore verdict on its input through
# ``agrees`` (``carveout.lean.certify``).
BRIDGE_REL = Path("lean") / "LexcoreBridge.lean"
BRIDGE_NAMESPACE = "CarveoutPack.LexcoreBridge"
_BRIDGE_FORBIDDEN = ("sorry", "admit", "native_decide", "implemented_by", "extern")


def bridge_file(pack_dir: Path | str) -> Path | None:
    """The pack's lexcore bridge, if it has one."""
    f = Path(pack_dir) / BRIDGE_REL
    return f if f.is_file() else None


def bridge_theorems(src: str) -> list[str]:
    """Fully qualified names of the theorems a bridge declares (for the axiom audit). Checks the
    bridge's contract and that it has no escape hatches."""
    code = re.sub(r"/-.*?-/", "", src, flags=re.S)
    code = re.sub(r"--.*", "", code)
    for bad in _BRIDGE_FORBIDDEN:
        if re.search(rf"\b{bad}\b", code):
            raise packio.PackError(f"{BRIDGE_REL} uses {bad}")
    if re.search(r"^\s*axiom\s", code, flags=re.M):
        raise packio.PackError(f"{BRIDGE_REL} declares an axiom")
    if f"namespace {BRIDGE_NAMESPACE}" not in code:
        raise packio.PackError(f"{BRIDGE_REL} must use namespace {BRIDGE_NAMESPACE}")
    names = re.findall(r"^theorem\s+(\S+)", code, flags=re.M)
    for need in ("agrees",):
        if need not in names:
            raise packio.PackError(f"{BRIDGE_REL} must prove `{need}`")
    if not re.search(r"^def\s+lexcoreVerdict\b", code, flags=re.M):
        raise packio.PackError(f"{BRIDGE_REL} must define `lexcoreVerdict`")
    return [f"{BRIDGE_NAMESPACE}.{n}" for n in names]


def library_files() -> list[str]:
    """Every Lean file of the vendored lexcore library (relative paths), for bridged packs."""
    return sorted(
        p.relative_to(TEMPLATES).as_posix() for p in (TEMPLATES / "Lexcore").rglob("*.lean")
    )


LAKEFILE = """\
name = "carveout_pack"
defaultTargets = ["Lexcore", "CarveoutPack"]

[[lean_lib]]
name = "Lexcore"

[[lean_lib]]
name = "CarveoutPack"
"""

_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_']*$")
_KEYWORDS = {
    "at",
    "by",
    "do",
    "else",
    "end",
    "fun",
    "if",
    "in",
    "let",
    "match",
    "then",
    "with",
    "from",
    "have",
    "show",
    "def",
    "theorem",
    "namespace",
    "open",
    "import",
    "where",
    "structure",
    "inductive",
    "instance",
    "class",
    "example",
    "axiom",
    "mutual",
    "section",
    "variable",
    "universe",
    "deriving",
    "calc",
    "return",
    "for",
    "unless",
    "try",
    "catch",
    "finally",
    "break",
    "continue",
    "mut",
    "Type",
    "Prop",
    "Sort",
    "true",
    "false",
    "none",
    "some",
    "this",
    "abbrev",
    "opaque",
    "private",
    "protected",
    "partial",
    "noncomputable",
    "macro",
    "syntax",
    "notation",
    "local",
    "scoped",
    "set_option",
    "attribute",
    "export",
    "renaming",
    "hiding",
    "omit",
    "include",
    "termination_by",
    "decreasing_by",
    "nomatch",
    "nofun",
    "toNat",
    "mk",
}
# Every identifier-shaped token of Lean 4 v4.37.0 with `import Lean` (a superset of what the
# generated files import), from `Lean.Parser.getTokenTable`. A token cannot be a bare identifier
# (`def sorry`, `abbrev _` do not parse), so `lean_name` guillemet-quotes these too. Quoting a
# name that is not a token is harmless: `«x»` and `x` are the same name.
_LEAN_TOKEN_TEXT = """
    _ abbrev add_decl_doc assert_not_exists assert_not_imported at attribute aux_def axiom bif
    binder_predicate break builtin_cbv_simproc builtin_cbv_simproc_decl builtin_dsimproc
    builtin_dsimproc_decl builtin_grind_propagator builtin_initialize builtin_simproc
    builtin_simproc_decl by by_elab calc catch cbv_eval cbv_simproc cbv_simproc_decl class
    coinductive coinductive_fixpoint continue dbg_trace declare_bitwise_int_theorems
    declare_bitwise_uint_theorems declare_command_config_elab
    declare_command_config_elab_legacy declare_config_elab declare_config_elab_legacy
    declare_core_config_elab declare_decidable_int_quantifiers
    declare_decidable_uint_quantifiers declare_eval_bin declare_eval_bin_bitwise
    declare_eval_bin_bool_pred declare_int_theorems declare_simp_like_tactic
    declare_sint_simprocs declare_syntax_cat declare_term_config_elab declare_uint_simprocs
    declare_uint_theorems decreasing_by def def_eval_config_item deprecated_module
    deprecated_syntax deriving do docs_to_verso dsimproc dsimproc_decl elab elab_rules
    elab_stx_quot else end eval_prec eval_prio example exists export extends finally for forall
    from fun generalizing grind_annotated grind_pattern grind_propagator have haveI hiding idbg
    if import in include include_str inductive inductive_fixpoint inferInstanceAs infix infixl
    infixr init_grind_norm initialize init_quot instance leading_parser let let_delayed
    let_expr let_fun letI let_tmp local logNamedError logNamedErrorAt logNamedWarning
    logNamedWarningAt macro macro_rules match matches match_expr max_prec meta mod_cast
    monotonicity_by mut mutual namespace nat_lit nofun no_index nomatch noncomputable nonrec
    norm_cast_add_elim notation omit opaque open partial partial_fixpoint postfix prefix
    private Prop protected public recall recommended_spelling register_builtin_option
    register_error_explanation register_grind_attr register_label_attr register_linter_set
    register_option register_parser_alias register_simp_attr register_sym_dsimp
    register_sym_simp register_sym_simp_attr register_tactic_tag renaming repeat reprove return
    run_cmd run_elab run_meta scoped seal section set_library_suggestions set_option show
    show_panel_widgets show_term show_term_elab simproc simproc_decl sorry Sort StateRefT
    structure suffices syntax tactic_alt tactic_extension tactic_name tactic_tag termination_by
    test_extern then theorem throwError throwErrorAt throwNamedError throwNamedErrorAt
    trailing_parser try Type unif_hint universe unless unlock_limits unsafe unseal until using
    variable where while with with_annotate_term without_expected_type with_weak_namespace
"""
_LEAN_TOKENS = frozenset(_LEAN_TOKEN_TEXT.split())
_KEYWORDS |= _LEAN_TOKENS

# Names Lean itself declares next to the generated declarations, so a fact or enum value with one
# of these names would clash ("already declared"). Quoting does not help: `«rec»` is `rec`.
# `Input` (a structure with a field per fact): its constructor, recursors and `Input.toEnv`.
_RESERVED_FACTS = {
    "toEnv",
    "mk",
    "rec",
    "recOn",
    "casesOn",
    "ctorIdx",
    "noConfusion",
    "noConfusionType",
    "_sizeOf_1",
    "_sizeOf_inst",
}
# `V.<fact>` (an inductive with a constructor per enum value): its recursors and `toNat`.
_RESERVED_ENUM_VALUES = {
    "toNat",
    "ofNat",
    "ofNat_ctorIdx",
    "rec",
    "recOn",
    "casesOn",
    "ctorIdx",
    "ctorElim",
    "ctorElimType",
    "noConfusion",
    "noConfusionType",
    "_sizeOf_1",
    "_sizeOf_inst",
}


def _encodable(s: str) -> str:
    """``s``, or a clear error if it cannot be written to a UTF-8 Lean file (a lone surrogate,
    which YAML's ``"\\ud800"`` escape can produce)."""
    try:
        s.encode("utf-8")
    except UnicodeEncodeError as e:
        raise packio.PackError(
            f"{s!r} contains a lone surrogate (U+{ord(s[e.start]):04X}) and cannot be written "
            "to Lean source"
        ) from None
    return s


def lean_name(s: str) -> str:
    """A Lean name component for ``s`` (guillemet-quoted unless it is a plain identifier).

    ``«`` and ``»`` cannot occur inside a quoted name and become ``<`` and ``>``, so two names can
    map to one Lean name; ``check_lean_names`` rejects packs where that happens."""
    _encodable(s)
    if _IDENT.fullmatch(s) and s not in _KEYWORDS:
        return s
    return "«" + s.replace("«", "<").replace("»", ">") + "»"


# Lean reads `\r\n` in a source file as `\n`, so a raw CR would not survive a string literal.
# Every C0 control and DEL is written as an escape (`\xHH` is valid Lean for these).
_STR_ESCAPES = {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\t": "\\t", "\r": "\\r"}


def lean_str(s: str) -> str:
    """A Lean string literal whose value is exactly ``s``."""
    out = []
    for ch in _encodable(s):
        esc = _STR_ESCAPES.get(ch)
        if esc is None and (ord(ch) < 0x20 or ord(ch) == 0x7F):
            esc = f"\\x{ord(ch):02x}"
        out.append(esc or ch)
    return '"' + "".join(out) + '"'


def doc_text(s: str) -> str:
    """Make arbitrary text safe inside a Lean doc comment (block comments nest in Lean, so neither
    the opener ``/-`` nor the closer ``-/`` may survive)."""
    return _encodable(s).replace("-/", "- /").replace("/-", "/ -")


def comment_text(s: str) -> str:
    """Make arbitrary text safe on one ``--`` line comment: a newline would end the comment and
    turn the rest of the text into Lean code."""
    return _encodable(s).replace("\\", "\\\\").replace("\r", "\\r").replace("\n", "\\n")


def check_lean_names(p: Pack) -> None:
    """Reject a pack whose facts, enum values or rule ids would clash as Lean names."""

    def norm(s: str) -> str:  # Lean reads CRLF as LF, inside quoted names too
        return lean_name(s).replace("\r\n", "\n")

    def distinct(kind: str, names: list[str]) -> None:
        seen: dict[str, str] = {}
        for n in names:
            k = norm(n)
            if k in seen:
                raise packio.PackError(
                    f"{kind} {seen[k]!r} and {n!r} map to the same Lean name {lean_name(n)}"
                )
            seen[k] = n

    for f in p.facts:
        if f.name in _RESERVED_FACTS:
            raise packio.PackError(f"fact name {f.name!r} is reserved by the Lean exporter")
        for v in f.values:
            if v in _RESERVED_ENUM_VALUES:
                raise packio.PackError(
                    f"enum value {v!r} of fact {f.name!r} is reserved by the Lean exporter"
                )
        distinct(f"enum values of fact {f.name!r}:", list(f.values))
    # facts and delegated-pack verdicts share the fields of `Input`
    distinct("facts", [f.name for f in p.facts] + [f"pack:{sp}" for sp in p.subpacks])
    distinct("rule ids", [r.id for r in p.rules])


def lean_int(n: int) -> str:
    return f"({n})" if n < 0 else str(n)


# --- corpus (optional, for citation text and the marker lint) -----------------------------------


def load_corpus(corpus_dir: Path | None) -> dict[str, dict]:
    if corpus_dir is None:
        return {}
    out: dict[str, dict] = {}
    for p in sorted(Path(corpus_dir).rglob("*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                rec = json.loads(line)
                out[rec["id"]] = rec
    return out


# --- emission -----------------------------------------------------------------------------------


class Emitter:
    def __init__(self, pack: Pack):
        self.p = pack

    def fact(self, idx: int) -> str:
        return f"F.{lean_name(self.p.facts[idx].name)}"

    def enum_val(self, fidx: int, vidx: int) -> str:
        f = self.p.facts[fidx]
        return f"V.{lean_name(f.name)}.{lean_name(f.values[vidx])}.toNat"

    def cond(self, c: Cond) -> str:
        if isinstance(c, CBool):
            return f".bool {self.fact(c.fact)} {'true' if c.value else 'false'}"
        if isinstance(c, CEnumIn):
            vals = ", ".join(self.enum_val(c.fact, v) for v in c.values)
            return f".enumIn {self.fact(c.fact)} [{vals}]"
        if isinstance(c, CIntIn):
            return f".intIn {self.fact(c.fact)} [{', '.join(lean_int(v) for v in c.values)}]"
        if isinstance(c, CCmp):
            return f".cmp .{c.op} {self.fact(c.fact)} {lean_int(c.n)}"
        if isinstance(c, CNot):
            return f".not ({self.cond(c.c)})"
        if isinstance(c, (CAll, CAny)):
            kw = "all" if isinstance(c, CAll) else "any"
            return f".{kw} [{', '.join(self.cond(x) for x in c.cs)}]"
        if isinstance(c, CPack):
            return f".pack {c.pack} .{LEAN_VERDICT[c.verdict]}"
        raise TypeError(c)


def rule_name(r: packio.Rule) -> str:
    return f"R.{lean_name(r.id)}"


def _cite_doc(cite: str, corpus: dict[str, dict]) -> list[str]:
    rec = corpus.get(cite)
    if rec is None:
        return [f"* `{cite}`" + (" — *not found in corpus*" if corpus else "")]
    lines = [f"* `{cite}` — {rec.get('heading') or ''} (sha256 `{rec.get('sha256', '')[:16]}…`)"]
    text = rec.get("text") or ""
    if text:
        lines.append(f"  > {doc_text(' '.join(text.split()))}")
    elif rec.get("store_text") is False:
        lines.append("  > (text not redistributable; fetched at build time)")
    return lines


def emit_pack_lean(p: Pack, corpus: dict[str, dict]) -> str:
    em = Emitter(p)
    o: list[str] = []
    w = o.append
    w("import Lexcore.Core")
    w("")
    w(
        f"/-! # Pack `{doc_text(p.id)}` {doc_text(p.version)} — GENERATED by carveout.lean.export, do not edit"
    )
    w("")
    if p.title:
        w(doc_text(p.title))
        w("")
    w(f"Source digest (pack.yaml + rules/*.yaml): `sha256:{p.digest}`")
    w("-/")
    w("")
    w("namespace CarveoutPack")
    w("open Lexcore")
    w("")
    # facts
    w("/-! ## Facts (index aliases into `Env`) -/")
    w("namespace F")
    for f in p.facts:
        extra = f" ∈ {{{', '.join(f.values)}}}" if f.type == "enum" else ""
        d = f"`{f.name}` : {f.type}{extra}" + (f" — {f.doc}" if f.doc else "")
        w(f"/-- {doc_text(d)} -/")
        w(f"abbrev {lean_name(f.name)} : Nat := {f.index}")
    w("end F")
    w("")
    enums = [f for f in p.facts if f.type == "enum"]
    if enums:
        w("/-! ## Enum facts -/")
        w("namespace V")
        for f in enums:
            n = lean_name(f.name)
            w(f"inductive {n} where")
            for v in f.values:
                w(f"  | {lean_name(v)}")
            w("  deriving DecidableEq, Repr")
            w("")
            w(f"def {n}.toNat : {n} → Nat")
            for i, v in enumerate(f.values):
                w(f"  | .{lean_name(v)} => {i}")
            w("")
        w("end V")
        w("")
    w("def facts : List FactDecl := [")
    decls = []
    for f in p.facts:
        ty = {"bool": ".bool", "int": ".int"}.get(f.type, f"(.enum {len(f.values)})")
        decls.append(f"  ⟨{lean_str(f.name)}, {ty}⟩")
    w(",\n".join(decls))
    w("]")
    w("")
    # typed input
    w("/-- A typed (partial) input: `none` = unknown. Fields `pack:<id>` carry the verdict of a")
    w("delegated pack on the same input (proved by that pack's own certificate). -/")
    w("structure Input where")
    for f in p.facts:
        ty = {"bool": "Bool", "int": "Int"}.get(f.type, f"V.{lean_name(f.name)}")
        w(f"  {lean_name(f.name)} : Option {ty} := none")
    for sp in p.subpacks:
        w(f"  {sub_field(sp)} : Option Verdict := none")
    w("")
    w("def Input.toEnv (x : Input) : Env where")
    for kind, ty in (("bool", "bool"), ("enum", "enum"), ("int", "int")):
        fs = [f for f in p.facts if f.type == ty]
        if not fs:
            w(f"  {kind} _ := none")
            continue
        w(f"  {kind} f := match f with")
        for f in fs:
            val = f"x.{lean_name(f.name)}"
            if ty == "enum":
                val += f".map V.{lean_name(f.name)}.toNat"
            w(f"    | {f.index} => {val}")
        w("    | _ => none")
    if p.subpacks:
        w("  pack i := match i with")
        for i, sp in enumerate(p.subpacks):
            w(f"    | {i} => x.{sub_field(sp)}")
        w("    | _ => none")
    w("")
    # rules
    w("/-! ## Rules -/")
    w("namespace R")
    for r in p.rules:
        d = [f"**{r.title or r.id}** (`{r.id}`, status: {r.status}, from `{r.source_file}`)", ""]
        d.append("Cites:")
        for c in r.cites:
            d += _cite_doc(c, corpus)
        if r.exceptions:
            d += ["", "Exceptions:"]
            for e in r.exceptions:
                line = f"* `{e.id}` [{e.status}]"
                if e.cites:
                    line += " cites " + ", ".join(f"`{c}`" for c in e.cites)
                if e.raw_handles:
                    line += "; handles " + ", ".join(f"`{h}`" for h in e.raw_handles)
                if e.reason:
                    line += f" — {e.reason}"
                d.append(line)
        w("/-- " + doc_text("\n".join(d)) + " -/")
        w(f"def {lean_name(r.id)} : Rule where")
        w(f"  id := {lean_str(r.id)}")
        w(f"  title := {lean_str(r.title)}")
        w(f"  cites := [{', '.join(lean_str(c) for c in r.cites)}]")
        w(f"  status := .{r.status}")
        w(f"  applies := {em.cond(r.applies)}")
        w(f"  violated := {em.cond(r.violated)}")
        if not r.exceptions:
            w("  exceptions := []")
        else:
            w("  exceptions := [")
            items = []
            for e in r.exceptions:
                fields_ = [f"id := {lean_str(e.id)}", f"status := .{e.status}"]
                if e.when is not None:
                    fields_.append(f"«when» := some ({em.cond(e.when)})")
                if e.reason:
                    fields_.append(f"reason := {lean_str(e.reason)}")
                if e.cites:
                    fields_.append(f"cites := [{', '.join(lean_str(c) for c in e.cites)}]")
                if e.handles:
                    hs = ", ".join(f"({lean_str(a)}, {lean_str(b)})" for a, b in e.handles)
                    fields_.append(f"handles := [{hs}]")
                items.append("    { " + ",\n      ".join(fields_) + " }")
            w(",\n".join(items))
            w("  ]")
        w("")
    w("end R")
    w("")
    w(f"/-- The pack `{doc_text(p.id)}`. -/")
    w("def pack : Pack where")
    w(f"  id := {lean_str(p.id)}")
    w("  facts := facts")
    w(f"  scope := {em.cond(p.scope)}")
    w(f"  requireApproved := {'true' if p.require_approved else 'false'}")
    w(f"  rules := [{', '.join(rule_name(r) for r in p.rules)}]")
    if p.subpacks:
        w(f"  subpacks := [{', '.join(lean_str(x) for x in p.subpacks)}]")
    w("")
    w("end CarveoutPack")
    return "\n".join(o) + "\n"


@dataclass
class LintReport:
    exclusive_pairs: list[tuple[str, str]] = field(default_factory=list)
    dead_rules: list[str] = field(default_factory=list)
    escalate_only_rules: list[str] = field(default_factory=list)
    unhandled_markers: list[str] = field(default_factory=list)
    uncited_handles: list[str] = field(default_factory=list)
    theorems: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "exclusive_pairs": [list(p) for p in self.exclusive_pairs],
            "dead_rules": self.dead_rules,
            "escalate_only_rules": self.escalate_only_rules,
            "unhandled_markers": self.unhandled_markers,
            "uncited_handles": self.uncited_handles,
            "theorems": self.theorems,
        }


def emit_checks_lean(p: Pack, corpus: dict[str, dict]) -> tuple[str, LintReport]:
    rep = LintReport()
    o: list[str] = []
    w = o.append

    def thm(name: str, doc: str, stmt: str, proof: str) -> None:
        w(f"/-- {doc_text(doc)} -/")
        w(f"theorem {name} : {stmt} :=")
        w(f"  {proof}")
        w("")
        rep.theorems.append(f"CarveoutPack.Checks.{name}")

    w("import CarveoutPack.Pack")
    w("import Lexcore.Lits")
    w("")
    w(f"/-! # Per-pack checks for `{doc_text(p.id)}` — GENERATED, do not edit")
    w("")
    w("Every statement is closed by `decide` (kernel evaluation over the rule syntax) or by a")
    w("generic theorem from `Lexcore.Theorems` / `Lexcore.Lits` instantiated with a `decide`d side")
    w("condition. -/")
    w("")
    w("namespace CarveoutPack.Checks")
    w("open Lexcore CarveoutPack")
    w("")
    w("/-! ## Structure -/")
    w("")
    thm(
        "rules_cite",
        "No rule cites nothing.",
        "pack.rules.all (fun r => !r.cites.isEmpty) = true",
        "by decide +kernel",
    )
    thm(
        "rule_ids_nodup",
        "Rule ids are unique (findings are keyed by rule id).",
        "(pack.rules.map (·.id)).Nodup",
        "by decide +kernel",
    )
    thm(
        "exceptions_wf",
        "SPEC lint 4: every `encoded` exception has `when`; every `marked`/`excluded` one a reason.",
        "pack.rules.all (fun r => r.exceptions.all Exception.wf) = true",
        "by decide +kernel",
    )
    thm(
        "well_typed",
        "Scope and every condition type-check against the declared facts "
        "(bool/enum/int, enum values in range).",
        "(pack.scope.wt pack.schema && pack.rules.all (Rule.wt pack.schema)) = true",
        "by decide +kernel",
    )

    for r in p.rules:
        rep.uncited_handles += packio.handles_cited(r)
    if not rep.uncited_handles:
        thm(
            "handles_cited",
            "Every handled exception marker belongs to a provision cited by the rule or the exception.",
            "pack.rules.all (fun r => r.exceptions.all fun e => e.handles.all fun h => "
            "r.cites.contains h.1 || e.cites.contains h.1) = true",
            "by decide +kernel",
        )
    else:
        w("-- NOT PROVED (lint failure): handled markers on uncited provisions:")
        for b in rep.uncited_handles:
            w(f"--   {comment_text(b)}")
        w("")

    w("/-! ## Declared exception structure, per rule -/")
    w("")
    for i, r in enumerate(p.rules):
        statuses = ", ".join(f".{e.status}" for e in r.exceptions)
        thm(
            f"exceptions_{i}",
            f"`{r.id}`: exceptions are well-formed and have the declared statuses [{statuses}].",
            f"{rule_name(r)}.exceptions.all Exception.wf = true ∧ "
            f"{rule_name(r)}.exceptions.map (·.status) = [{statuses}]",
            "by decide +kernel",
        )

    if corpus:
        w("/-! ## SPEC lint 1: every exception marker of every cited provision is handled -/")
        w("")

        def all_cites(r: packio.Rule) -> list[str]:
            out = list(r.cites)
            for e in r.exceptions:
                out += [c for c in e.cites if c not in out]
            return out

        def used_facts(r: packio.Rule) -> set[str]:
            out: set[int] = set()

            def walk(c: Cond | None) -> None:
                if isinstance(c, (CBool, CEnumIn, CIntIn, CCmp)):
                    out.add(c.fact)
                elif isinstance(c, CNot):
                    walk(c.c)
                elif isinstance(c, (CAll, CAny)):
                    for x in c.cs:
                        walk(x)

            for c in (r.applies, r.violated, *(e.when for e in r.exceptions)):
                walk(c)
            return {p.facts[i].name for i in out}

        def fact_handled(r: packio.Rule) -> list[tuple[str, str]]:
            return sorted({h for f in used_facts(r) for h in p.fact_handles.get(f, ())})

        cited = sorted({c for r in p.rules for c in all_cites(r)})
        entries = []
        for c in cited:
            ms = [m["marker_id"] for m in (corpus.get(c, {}).get("exception_markers") or [])]
            entries.append(f"  ({lean_str(c)}, [{', '.join(lean_str(m) for m in ms)}])")
        w("/-- Exception markers of the cited corpus provisions (from the corpus JSONL). -/")
        w("def corpusMarkers : List (String × List String) := [")
        w(",\n".join(entries))
        w("]")
        w("")
        w("def markersOf (c : String) : List String :=")
        w("  ((corpusMarkers.find? (·.1 == c)).map (·.2)).getD []")
        w("")
        fh = [(r.id, fact_handled(r)) for r in p.rules if fact_handled(r)]
        w("/-- Markers accounted for by the definitions of the facts each rule uses (FactSpec")
        w("`handles`), by rule id. -/")
        w("def factHandled : List (String × List (String × String)) := [")
        w(
            ",\n".join(
                f"  ({lean_str(rid)}, [{', '.join(f'({lean_str(a)}, {lean_str(b)})' for a, b in hs)}])"
                for rid, hs in fh
            )
        )
        w("]")
        w("")
        w("def factHandledOf (r : String) : List (String × String) :=")
        w("  ((factHandled.find? (·.1 == r)).map (·.2)).getD []")
        w("")
        for r in p.rules:
            handled = {h for e in r.exceptions for h in e.handles} | set(fact_handled(r))
            for c in all_cites(r):
                for m in corpus.get(c, {}).get("exception_markers") or []:
                    if (c, m["marker_id"]) not in handled:
                        rep.unhandled_markers.append(f"{r.id}: {c}#{m['marker_id']}")
        if not rep.unhandled_markers:
            thm(
                "markers_handled",
                "SPEC lint 1: every exception marker of every provision a rule cites (its own "
                "cites and its exceptions' cites) is in some exception's `handles`, or in the "
                "`handles` of a fact the rule uses.",
                "pack.rules.all (fun r => (r.cites ++ r.exceptions.flatMap (·.cites)).all fun c => "
                "(markersOf c).all fun m => r.exceptions.any (fun e => e.handles.contains (c, m)) "
                "|| (factHandledOf r.id).contains (c, m)) = true",
                "by decide +kernel",
            )
        else:
            w("-- NOT PROVED (lint failure): unhandled exception markers:")
            for b in rep.unhandled_markers:
                w(f"--   {comment_text(b)}")
            w("")

    w("/-! ## Lint as theorems -/")
    w("")
    lits = [packio.rule_yes_lits(r) for r in p.rules]
    trivial = set()
    for i, r in enumerate(p.rules):
        if packio.has_pending_marked(r):
            trivial.add(i)
            rep.escalate_only_rules.append(r.id)
            marked = ", ".join(
                f"`{e.id}`" for e in r.exceptions if e.status == "marked" and e.when is None
            )
            thm(
                f"escalate_only_{i}",
                f"`{r.id}` has pending marked exception(s) without `when` {marked}: it can "
                "never report a violation, only escalate or pass.",
                f"∀ ρ : Env, {rule_name(r)}.fires ρ ≠ .yes",
                "fun _ => Rule.fires_ne_yes_of_hasPendingMarked (by decide +kernel)",
            )
        elif packio.lits_conflict(lits[i], lits[i]):
            trivial.add(i)
            rep.dead_rules.append(r.id)
            thm(
                f"dead_{i}",
                f"LINT: `{r.id}` can never fire `yes` (its own conditions conflict).",
                f"∀ ρ : Env, {rule_name(r)}.fires ρ ≠ .yes",
                f"Rule.never_yes_of_conflict {rule_name(r)} (by decide +kernel)",
            )
    for i, ri in enumerate(p.rules):
        for j in range(i + 1, len(p.rules)):
            if i in trivial or j in trivial:
                continue
            if packio.lits_conflict(lits[i], lits[j]):
                rj = p.rules[j]
                rep.exclusive_pairs.append((ri.id, rj.id))
                thm(
                    f"exclusive_{i}_{j}",
                    f"`{ri.id}` and `{rj.id}` are mutually exclusive by construction: "
                    "no input makes both fire `yes`.",
                    f"∀ ρ : Env, ¬ ({rule_name(ri)}.fires ρ = .yes ∧ {rule_name(rj)}.fires ρ = .yes)",
                    f"Rule.exclusive_of_conflict {rule_name(ri)} {rule_name(rj)} (by decide +kernel)",
                )

    w("end CarveoutPack.Checks")
    return "\n".join(o) + "\n", rep


def emit_audit_lean(rep: LintReport, bridged: bool = False) -> str:
    lines = ["import CarveoutPack.Checks"]
    if bridged:
        lines.append("import CarveoutPack.LexcoreBridge")
    lines += ["", "/-! Axiom audit of the per-pack checks. -/", ""]
    lines += [f"#print axioms {t}" for t in rep.theorems]
    return "\n".join(lines) + "\n"


# --- project writing ----------------------------------------------------------------------------


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return
    path.write_text(content, encoding="utf-8")


def exporter_hash() -> str:
    """Hash of the exporter itself (templates + emitter), so cached projects are rebuilt on change."""
    h = hashlib.sha256()
    for rel in STATIC_FILES:
        h.update((TEMPLATES / rel).read_bytes())
    h.update(LEXCORE_ROOT.encode())
    h.update(Path(__file__).read_bytes())
    return h.hexdigest()


def library_hash() -> str:
    """Hash of the whole vendored lexcore library (what a bridged project copies)."""
    h = hashlib.sha256()
    for rel in library_files():
        h.update(rel.encode() + b"\0" + (TEMPLATES / rel).read_bytes())
    return h.hexdigest()


def load_with_overrides(
    pack_dir: Path | str, status_overrides: dict[str, str] | None = None
) -> Pack:
    """Load a pack, apply rule-status overrides, and set ``digest`` to the project cache key."""
    p = packio.load_pack(pack_dir)
    ov = status_overrides or {}
    if ov:
        p.rules = [replace(r, status=ov.get(r.id, r.status)) for r in p.rules]
    key_parts: list[Any] = [p.digest, sorted(ov.items()), exporter_hash()]
    bridge = bridge_file(pack_dir)
    if bridge is not None:  # the bridge and the library it imports are part of the project
        key_parts += [hashlib.sha256(bridge.read_bytes()).hexdigest(), library_hash()]
    key = json.dumps(key_parts)
    p.digest = hashlib.sha256(key.encode()).hexdigest()
    return p


@dataclass
class ExportResult:
    out_dir: Path
    pack: Pack
    lint: LintReport


def export_pack(
    pack_dir: Path | str,
    out_dir: Path | str,
    corpus_dir: Path | str | None = None,
    strict: bool = True,
    status_overrides: dict[str, str] | None = None,
) -> ExportResult:
    """``status_overrides`` replaces declared rule statuses (e.g. ``carveout.engine.effective_status``,
    which demotes rules with stale citation hashes to draft)."""
    p = load_with_overrides(pack_dir, status_overrides)
    check_lean_names(p)
    errs = packio.structural_errors(p)
    if errs and strict:
        raise packio.PackError("pack fails structural checks:\n  " + "\n  ".join(errs))
    if corpus_dir:
        corpus = load_corpus(Path(corpus_dir))
    else:  # pack.yaml `corpus_roots`, relative to the pack directory
        corpus = {}
        head = yaml.safe_load((Path(pack_dir) / "pack.yaml").read_text(encoding="utf-8")) or {}
        for root in head.get("corpus_roots") or []:
            d = (Path(pack_dir) / root).resolve()
            if d.is_dir():
                corpus.update(load_corpus(d))
    bridge = bridge_file(pack_dir)
    bridge_src = bridge.read_text(encoding="utf-8") if bridge is not None else None
    bridge_thms = bridge_theorems(bridge_src) if bridge_src is not None else []
    if bridge_src is not None and p.subpacks:
        raise packio.PackError(f"{BRIDGE_REL}: a delegating pack cannot have a lexcore bridge")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for rel in library_files() if bridge_src is not None else STATIC_FILES[1:]:
        _write(out / rel, (TEMPLATES / rel).read_text(encoding="utf-8"))
    _write(out / STATIC_FILES[0], (TEMPLATES / STATIC_FILES[0]).read_text(encoding="utf-8"))
    _write(out / "Lexcore.lean", LEXCORE_ROOT)
    _write(out / "lakefile.toml", LAKEFILE)
    _write(out / ".gitignore", ".lake/\nCerts/\nDiff/\n")
    root = "import CarveoutPack.Pack\nimport CarveoutPack.Checks\n"
    if bridge_src is not None:
        root += "import CarveoutPack.LexcoreBridge\n"
        _write(out / "CarveoutPack/LexcoreBridge.lean", bridge_src)
    _write(out / "CarveoutPack.lean", root)
    _write(out / "CarveoutPack/Pack.lean", emit_pack_lean(p, corpus))
    checks, rep = emit_checks_lean(p, corpus)
    rep.theorems += bridge_thms
    _write(out / "CarveoutPack/Checks.lean", checks)
    _write(out / "CarveoutPack/Audit.lean", emit_audit_lean(rep, bridged=bridge_src is not None))
    _write(out / "lint.json", json.dumps(rep.as_dict(), indent=2) + "\n")
    _write(out / ".carveout-digest", p.digest + "\n")
    return ExportResult(out, p, rep)


# --- running Lean -------------------------------------------------------------------------------


def lake_bin() -> str:
    found = shutil.which("lake")
    if found:
        return found
    cand = Path.home() / ".elan" / "bin" / "lake"
    if cand.exists():
        return str(cand)
    raise FileNotFoundError("lake not found (install elan, or add ~/.elan/bin to PATH)")


def run_lake(
    project: Path, *args: str, timeout: float = 1800
) -> tuple[subprocess.CompletedProcess, float]:
    t0 = time.perf_counter()
    proc = subprocess.run(
        [lake_bin(), *args], cwd=project, capture_output=True, text=True, timeout=timeout
    )
    return proc, time.perf_counter() - t0


def build(project: Path, *targets: str) -> float:
    """``lake build [targets]``; returns wall seconds; raises on failure."""
    proc, dt = run_lake(Path(project), "build", *targets)
    if proc.returncode != 0:
        raise RuntimeError(f"lake build failed in {project}:\n{proc.stdout}\n{proc.stderr}")
    return dt


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="python -m carveout.lean.export", description=__doc__.split("\n")[0]
    )
    ap.add_argument("pack_dir", type=Path)
    ap.add_argument("out_dir", type=Path)
    ap.add_argument(
        "--corpus",
        type=Path,
        default=None,
        help="corpus dir (*.jsonl) for citation text and lint 1 (default: pack.yaml corpus_roots)",
    )
    ap.add_argument(
        "--build", action="store_true", help="run `lake build` on the generated project"
    )
    ap.add_argument(
        "--no-strict", action="store_true", help="export even if structural checks fail"
    )
    a = ap.parse_args(argv)
    try:
        res = export_pack(a.pack_dir, a.out_dir, a.corpus, strict=not a.no_strict)
    except packio.PackError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    summary: dict[str, Any] = {
        "out_dir": str(res.out_dir),
        "pack": res.pack.id,
        "rules": len(res.pack.rules),
        "lint": res.lint.as_dict(),
    }
    if a.build:
        try:
            summary["build_s"] = round(build(res.out_dir), 2)
        except RuntimeError as e:
            print(str(e), file=sys.stderr)
            return 1
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
