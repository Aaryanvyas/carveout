"""Fuzz the Lean exporter's escaping of ids, docs and strings (issue #48).

Pack text (ids, titles, docs, enum values, reasons, citations) is written into Lean source. Odd
input must never break out of a comment, a string literal or a quoted name: the exporter either
rejects it with a clear ``PackError`` or emits Lean in which the text is inert.

The property tests need no Lean. They check the escaping functions against a small model of the
Lean lexer (nested ``/- -/`` comments, ``--`` line comments, string literals, ``«»`` names) and
check that a pack full of adversarial text exports to the same token skeleton as the same pack
with plain names. ``test_adversarial_pack_builds`` (skipped without ``lake``) builds one
adversarial pack with Lean and reads every string back out of the kernel.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pytest
import yaml
from hypothesis import HealthCheck, assume, given, settings
from hypothesis import strategies as st

from carveout.lean import export, packio
from carveout.lean.export import (
    _IDENT,
    _LEAN_TOKENS,
    comment_text,
    doc_text,
    export_pack,
    lean_name,
    lean_str,
)

# --- a model of the parts of the Lean lexer the exporter relies on ------------------------------

_LEAN_ESCAPES = {"\\": "\\", '"': '"', "n": "\n", "t": "\t", "r": "\r"}


def decode_lean_str(body: str) -> str:
    """The value of a Lean string literal body (between the quotes), for the escapes the
    exporter emits. Raw line breaks and control characters are not allowed: Lean would read a
    raw CRLF as LF."""
    out, i = [], 0
    while i < len(body):
        c = body[i]
        assert c != '"', f"unescaped quote in {body!r}"
        assert not (ord(c) < 0x20 or ord(c) == 0x7F), f"raw control {c!r} in {body!r}"
        if c == "\\":
            e = body[i + 1]
            if e == "x":
                out.append(chr(int(body[i + 2 : i + 4], 16)))
                i += 4
                continue
            assert e in _LEAN_ESCAPES, f"unknown escape \\{e} in {body!r}"
            out.append(_LEAN_ESCAPES[e])
            i += 2
            continue
        out.append(c)
        i += 1
    return "".join(out)


def lex(src: str) -> tuple[str, list[str], list[str]]:
    """``(skeleton, strings, names)``: the source with comments removed, every string literal
    replaced by ``STR`` and every ``«»`` name by ``NAME``, whitespace runs collapsed; plus the
    decoded string literals and the quoted names, in order. Fails on an unterminated comment,
    string or name. Like Lean, it first reads CRLF as LF."""
    src = src.replace("\r\n", "\n")
    sk: list[str] = []
    strings: list[str] = []
    names: list[str] = []
    i, n = 0, len(src)
    while i < n:
        if src.startswith("--", i):
            j = src.find("\n", i)
            i = n if j < 0 else j
        elif src.startswith("/-", i):  # block and doc comments nest in Lean
            depth, i = 1, i + 2
            while depth:
                assert i < n, "unterminated block comment"
                if src.startswith("/-", i):
                    depth, i = depth + 1, i + 2
                elif src.startswith("-/", i):
                    depth, i = depth - 1, i + 2
                else:
                    i += 1
        elif src[i] == '"':
            j = i + 1
            while src[j] != '"':
                assert j < n, "unterminated string"
                j += 2 if src[j] == "\\" else 1
            strings.append(decode_lean_str(src[i + 1 : j]))
            sk.append("STR")
            i = j + 1
        elif src[i] == "«":
            j = src.find("»", i)
            assert j > 0, "unterminated quoted name"
            names.append(src[i + 1 : j])
            sk.append("NAME")
            i = j + 1
        elif src[i].isspace():
            if sk and sk[-1] != " ":
                sk.append(" ")
            i += 1
        else:
            sk.append(src[i])
            i += 1
    return "".join(sk), strings, names


# --- adversarial text ---------------------------------------------------------------------------

FRAGMENTS = [
    '"',
    "\\",
    "\\n",
    "\\x41",
    "-/",
    "/-",
    "--",
    "/--",
    "/-!",
    "-/-",
    "/-/",
    "\n",
    "\r",
    "\r\n",
    "\t",
    "\x00",
    "\x1b",
    "\x7f",
    "\x85",
    "\u2028",
    "«",
    "»",
    "`",
    "'",
    "#",
    ":",
    ".",
    " ",
    "{",
    "}",
    "s!",
    "é",
    "λ",
    "∀",
    "😀",
    "\u202e",
    "\ufeff",
    "def",
    "end",
    "sorry",
    "theorem evil : False := sorry",
    "#eval",
    "_",
    "where",
    "x",
]

text = st.lists(
    st.one_of(
        st.sampled_from(FRAGMENTS),
        st.text(st.characters(exclude_categories=("Cs",)), max_size=3),
    ),
    max_size=8,
).map("".join)

PROPS = settings(max_examples=300, deadline=None)


# --- the escaping functions ---------------------------------------------------------------------


@PROPS
@given(text)
def test_lean_str_round_trips(s):
    lit = lean_str(s)
    sk, strings, _ = lex(lit)
    assert sk == "STR" and strings == [s]


@PROPS
@given(text)
def test_doc_comment_cannot_end_early(s):
    d = doc_text(s)
    assert "-/" not in d and "/-" not in d
    if "-/" not in s and "/-" not in s:
        assert d == s  # ordinary text is untouched
    for opener in ("/-- ", "/-! "):
        sk, _, _ = lex(f"{opener}{d} -/\ndef x : Nat := 1\n")
        assert sk == "def x : Nat := 1 "


@PROPS
@given(text)
def test_line_comment_stays_on_one_line(s):
    c = comment_text(s)
    assert "\n" not in c and "\r" not in c
    sk, _, _ = lex(f"--   {c}\ndef x : Nat := 1\n")
    assert sk == "def x : Nat := 1 "
    # reversible: the comment still says exactly what the text was
    unescape = {"\\": "\\", "n": "\n", "r": "\r"}
    assert re.sub(r"\\(.)", lambda m: unescape[m.group(1)], c, flags=re.S) == s


@PROPS
@given(text)
def test_lean_name_is_plain_or_quoted(s):
    n = lean_name(s)
    if n.startswith("«"):
        inner = n[1:-1]
        assert n.endswith("»") and "«" not in inner and "»" not in inner
        if "«" not in s and "»" not in s:
            assert inner == s  # injective on names without guillemets
        sk, _, names = lex(f"def {n} : Nat := 1")
        # Lean reads CRLF as LF in a quoted name; check_lean_names catches the clashes
        assert sk == "def NAME : Nat := 1" and names == [inner.replace("\r\n", "\n")]
    else:
        assert n == s and _IDENT.fullmatch(s) and s not in _LEAN_TOKENS


# --- whole packs --------------------------------------------------------------------------------


def pack_spec(n: dict) -> tuple[dict, list[dict]]:
    """pack.yaml and rules for the names in ``n`` (adversarial or plain): every place the exporter
    writes pack text (Pack.lean docs and strings, Checks.lean docs and line comments)."""
    head = {
        "pack": n["pack"],
        "version": n["version"],
        "title": n["title"],
        "facts": {
            n["flag"]: {"type": "bool", "doc": n["doc"]},
            n["kind"]: {"type": "enum", "values": n["values"], "doc": n["doc"]},
            n["amount"]: {"type": "int"},
        },
    }
    rules = [
        {
            "id": n["rule"],
            "title": n["rule_title"],
            "status": "draft",
            "cites": [n["cite"]],
            "applies": {"any": [n["flag"], {"pack": [n["sub"], "violation"]}]},
            "violated": {"all": [{"in": [n["kind"], n["values"]]}, {"ge": [n["amount"], 1]}]},
            "exceptions": [
                {
                    "id": n["exc"],
                    "status": "marked",
                    "reason": n["reason"],
                    "cites": [n["cite"]],
                    # not cited by the rule: written to Checks.lean as a `--` line comment
                    "handles": [f"{n['prov']}#{n['marker']}"],
                },
                {"id": n["exc2"], "status": "encoded", "when": {"not": n["flag"]}},
            ],
        },
        {"id": n["rule2"], "title": n["rule_title"], "cites": [n["cite"]], "violated": n["flag"]},
    ]
    return head, rules


def write_and_export(tmp: Path, head: dict, rules: list[dict]) -> tuple[packio.Pack, dict]:
    (tmp / "rules").mkdir(parents=True)
    (tmp / "pack.yaml").write_text(yaml.safe_dump(head, sort_keys=False), encoding="utf-8")
    (tmp / "rules" / "r.yaml").write_text(yaml.safe_dump(rules, sort_keys=False), encoding="utf-8")
    p = packio.load_pack(tmp)
    res = export_pack(tmp, tmp / "lean", strict=False)
    files = ("CarveoutPack/Pack.lean", "CarveoutPack/Checks.lean", "CarveoutPack/Audit.lean")
    out = {}
    for f in files:  # newline="": keep a raw CR, as Lean sees it
        with open(res.out_dir / f, encoding="utf-8", newline="") as fh:
            out[f] = fh.read()
    return p, out


# Names are made non-identifiers ("x." prefix) so they are always «»-quoted and the skeletons of
# the adversarial and the plain export line up token for token; plain identifiers and keywords
# are covered by test_lean_name_is_plain_or_quoted and the Lean build below.
name = text.map(lambda s: "x." + s)
marker = name.filter(lambda s: "#" not in s)
NAME_KEYS = ("flag", "kind", "amount", "rule", "rule2", "exc", "exc2", "sub")
TEXT_KEYS = ("pack", "version", "title", "doc", "rule_title", "reason", "cite", "prov")


@settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(
    names=st.lists(name, min_size=len(NAME_KEYS), max_size=len(NAME_KEYS), unique=True),
    values=st.lists(name, min_size=1, max_size=4, unique=True),
    texts=st.lists(text.filter(str.strip), min_size=len(TEXT_KEYS), max_size=len(TEXT_KEYS)),
    marker=marker,
)
def test_adversarial_pack_exports_inert(tmp_path_factory, names, values, texts, marker):
    adv = {**dict(zip(NAME_KEYS, names, strict=True)), **dict(zip(TEXT_KEYS, texts, strict=True))}
    adv.update(values=values, marker=marker)
    assume(adv["prov"] != adv["cite"])  # keep the handle uncited, as in the plain pack
    plain = {k: f"x.{k}" for k in (*NAME_KEYS, *TEXT_KEYS, "marker")}
    plain["values"] = [f"x.v{i}" for i in range(len(values))]

    head, rules = pack_spec(adv)
    try:
        p, out = write_and_export(tmp_path_factory.mktemp("adv"), head, rules)
    except packio.PackError as e:
        # the only acceptable rejection: two names that Lean would read as one
        assert "map to the same Lean name" in str(e), e
        return
    # YAML kept the text exactly, so the exporter saw what we generated
    assert p.id == adv["pack"] and [f.name for f in p.facts] == [
        adv["flag"],
        adv["kind"],
        adv["amount"],
    ]
    assert p.facts[1].values == tuple(values) and p.rules[0].exceptions[0].reason == (
        adv["reason"].strip()
    )
    _, ref = write_and_export(tmp_path_factory.mktemp("plain"), *pack_spec(plain))

    for f, src in out.items():
        sk, strings, quoted = lex(src)
        ref_sk, _, _ = lex(ref[f])
        assert sk == ref_sk, f"{f}: adversarial text changed the Lean structure"
        if f.endswith("Pack.lean"):
            want = {adv["pack"], adv["sub"], adv["cite"], adv["rule_title"], *names}
            want |= {adv["reason"].strip(), adv["prov"], adv["marker"]}
            assert want <= set(strings), want - set(strings)
            for v in values:
                assert lean_name(v)[1:-1].replace("\r\n", "\n") in quoted


# --- regressions for the bugs the fuzzing found -------------------------------------------------


def test_lean_str_escapes_carriage_return_and_controls():
    # Lean reads a raw CRLF in a source file as LF, so "a\r\nb" used to come back as "a\nb"
    assert lean_str("a\r\nb") == '"a\\r\\nb"'
    assert lean_str("\x00\x1b\x7f") == '"\\x00\\x1b\\x7f"'
    assert lean_str('q"\\\t\n') == '"q\\"\\\\\\t\\n"'
    assert lean_str("é😀\u2028") == '"é😀\u2028"'  # printable non-ASCII stays as is


def test_lean_name_trailing_newline_is_quoted():
    # `re.match(r"^...$")` accepts a trailing newline, so "flag\n" used to be written bare
    assert lean_name("flag\n") == "«flag\n»"


@pytest.mark.parametrize("tok", ["sorry", "_", "suffices", "using", "forall", "public", "meta"])
def test_lean_tokens_are_quoted(tok):
    # tokens missing from the old keyword list were written bare (`abbrev sorry : Nat` fails)
    assert lean_name(tok) == f"«{tok}»"


def test_line_comment_injection(tmp_path):
    # an uncited handle is reported in Checks.lean as `--   <rule>/<exc>: <handle>`; a newline
    # in the rule id used to end the comment and put the rest of the id into the Lean file
    evil = "r\ntheorem evil : False := sorry"
    head = {"pack": "t", "facts": {"a": {"type": "bool"}}}
    rules = [
        {
            "id": evil,
            "cites": ["c"],
            "violated": "a",
            "exceptions": [
                {"id": "e\n#eval 1", "status": "marked", "reason": "r", "handles": ["p\nq#m"]}
            ],
        }
    ]
    _, out = write_and_export(tmp_path, head, rules)
    checks = out["CarveoutPack/Checks.lean"]
    code, _, _ = lex(checks)  # comments and docs removed
    assert "evil" not in code and "#eval" not in code and "q#m" not in code
    assert "--   r\\ntheorem evil : False := sorry/e\\n#eval 1: p\\nq#m" in checks


def test_lone_surrogate_is_rejected(tmp_path):
    # YAML's "\ud800" escape gives a string that cannot be written as UTF-8
    (tmp_path / "rules").mkdir()
    (tmp_path / "pack.yaml").write_text('pack: t\ntitle: "bad \\ud800"\nfacts: {a: {type: bool}}\n')
    (tmp_path / "rules" / "r.yaml").write_text("- {id: r, cites: [c], violated: a}\n")
    with pytest.raises(packio.PackError, match="lone surrogate"):
        export_pack(tmp_path, tmp_path / "lean")


@pytest.mark.parametrize(
    "facts, rules, match",
    [
        # «» cannot hold « or », which become < and >: these were one Lean name
        ({"a«b»": {"type": "bool"}, "a<b>": {"type": "bool"}}, [], "same Lean name"),
        # Lean reads CRLF as LF inside quoted names too
        ({"a\r\nb": {"type": "bool"}, "a\nb": {"type": "bool"}}, [], "same Lean name"),
        # a fact and a delegated pack's verdict share the fields of `Input`
        ({"pack:s": {"type": "bool"}}, [{"pack": ["s", "violation"]}], "same Lean name"),
        ({"rec": {"type": "bool"}}, [], "reserved"),
        ({"k": {"type": "enum", "values": ["toNat", "b"]}}, [], "reserved"),
        ({"k": {"type": "enum", "values": ["rec", "b"]}}, [], "reserved"),
        ({"k": {"type": "enum", "values": ["a«", "a<"]}}, [], "same Lean name"),
    ],
)
def test_clashing_lean_names_are_rejected(tmp_path, facts, rules, match):
    head = {"pack": "t", "facts": {"a": {"type": "bool"}, **facts}}
    violated = {"any": ["a", *rules]}
    with pytest.raises(packio.PackError, match=match):
        write_and_export(tmp_path, head, [{"id": "r", "cites": ["c"], "violated": violated}])


def test_clashing_rule_ids_are_rejected(tmp_path):
    head = {"pack": "t", "facts": {"a": {"type": "bool"}}}
    rules = [{"id": i, "cites": ["c"], "violated": "a"} for i in ("r«", "r<")]
    with pytest.raises(packio.PackError, match=r"rule ids .* same Lean name"):
        write_and_export(tmp_path, head, rules)


# --- Lean: one adversarial pack builds and every string survives ---------------------------------

ADVERSARIAL = {
    "pack": 'adv-/ "pack"\n',
    "version": "1.0 -/ /-",
    "title": '/- title "q" \\ -/\r\nsecond line',
    "flag": "sorry",
    "kind": "end",
    "amount": "line\r\nbreak",
    "values": ["-/", "/-", 'a"b\\c', "x\ny", "using", "é😀", "_", "\x00\x7f"],
    "doc": "doc -/ def evil := 1 /-",
    "rule": "theorem evil : False := sorry\n-/ /-",
    "rule2": "_",
    "rule_title": 'T -/ "quote" \\ \x00 \x7f \u2028 \t end',
    "cite": 'c-/"\\',
    "exc": "e\n#eval 1",
    "exc2": "«e2»",
    "reason": "-/ close /- open \r\n#print axioms",
    "sub": 'sub/-"',
    "prov": "uncited\nprov",
    "marker": "m-/",
}

READ_BACK = """import CarveoutPack.Pack
open Lexcore CarveoutPack

def allStrings : List String :=
  [pack.id] ++ pack.facts.map (·.name) ++ pack.subpacks ++ pack.rules.flatMap fun r =>
    [r.id, r.title] ++ r.cites ++ r.exceptions.flatMap fun e =>
      [e.id, e.reason] ++ e.cites ++ e.handles.flatMap fun h => [h.1, h.2]

#eval show IO Unit from do
  for s in allStrings do
    IO.println s!"CPS {s.toList.map Char.toNat}"
"""


@pytest.mark.skipif(
    shutil.which("lake") is None and not (Path.home() / ".elan" / "bin" / "lake").exists(),
    reason="lake (Lean 4) not installed",
)
def test_adversarial_pack_builds(tmp_path):
    p, _ = write_and_export(tmp_path, *pack_spec(ADVERSARIAL))
    project = tmp_path / "lean"
    export.build(project)
    # every pack string, read back from the Lean definitions, is exactly what the pack says
    (project / "ReadBack.lean").write_text(READ_BACK, encoding="utf-8")
    proc, _ = export.run_lake(project, "env", "lean", "ReadBack.lean")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    got = [
        "".join(map(chr, json.loads(line[4:])))
        for line in proc.stdout.splitlines()
        if line.startswith("CPS ")
    ]
    want = [p.id, *(f.name for f in p.facts), *p.subpacks]
    for r in p.rules:
        want += [r.id, r.title, *r.cites]
        for e in r.exceptions:
            want += [e.id, e.reason, *e.cites, *(x for h in e.handles for x in h)]
    assert got == want
    # nothing the pack text says became a declaration: the audit lists only generated theorems
    proc, _ = export.run_lake(project, "env", "lean", "CarveoutPack/Audit.lean")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "sorryAx" not in proc.stdout and "evil" not in proc.stdout
