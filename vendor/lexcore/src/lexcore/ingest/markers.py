"""Exception-marker detector.

Every carve-out in a provision becomes an ``exception_markers`` entry (SEMANTICS.md, "Corpus
provision").
The detector is deliberately recall-first: a false marker costs a reviewer one click, a missed
carve-out silently produces wrong verdicts.

Two layers:

1. **Clause markers.** Trigger phrases (``unless``, ``except``, ``other than``, ``subject to`` as a
   proviso, ``notwithstanding``/``despite``, ``provided that``/``only if``/``so long as``,
   ``save where``, ``does not apply``/``need not``/``is not required`` ...). Each marker spans from
   the trigger to the end of its clause. Triggers of the form "except as provided in <ref>" /
   "except for the purposes of <ref>" become ``cross_ref_exception`` when a cross-reference lies
   inside the clause. Detector v2 kinds: ``derogation`` ("by way of derogation from"),
   ``without_prejudice`` ("without prejudice to", "shall not be affected"), ``transitional``
   (before / until / on or after <date>, "may continue to", grandfathering), ``reasonable_belief``
   ("or the issuer reasonably believes", "believes on reasonable grounds", "in the exercise of
   reasonable care could not have known") and ``member_state_option`` ("Member States may decide
   not to apply ...").
2. **Provision markers** (kind ``exemption``, span = whole text): the provision's own purpose is an
   exemption, exclusion or safe harbour. Signals: an exemption-type heading the provision *owns*
   (a heading it does not share with its parent provision: FPO Part IV "Exempt communications" is
   marked once per article, at the article's top provision, not on every paragraph), a first
   sentence that disapplies something ("This section does not apply to ..."), language granting an
   exemption ("is exempt from", "safe harbor", "shall be deemed not to"), or a definition that
   excludes ("does not include"). Items listed under an excluding lead-in get one too
   (``core.propagate_exclusions``).

``marker_id`` is position-independent: ``m`` + 10 hex of sha256(provision id, normalised marker
text). If two markers of one provision share their text, the kind is mixed in; identical repeats
of the same kind get ``-2``, ``-3`` in text order. Re-ingesting unchanged text therefore yields the
same ids, and an edit elsewhere in the provision does not renumber the markers.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .normalize import normalize_ws, short_hash

MARKER_KINDS = (
    "unless",
    "except",
    "does_not_apply",
    "other_than",
    "subject_to",
    "notwithstanding",
    "provided_that",
    "save_where",
    "exemption",
    "cross_ref_exception",
    "derogation",
    "without_prejudice",
    "transitional",
    "reasonable_belief",
    "member_state_option",
)


@dataclass(frozen=True)
class RefHit:
    """A cross-reference found in a provision's text: char span and resolved provision ids."""

    start: int
    end: int
    ids: tuple[str, ...]


@dataclass
class _Trigger:
    kind: str
    start: int
    end: int  # end of the trigger phrase itself
    xref_family: bool = False  # "except as provided in ..." style: becomes cross_ref_exception
    meta: dict = field(default_factory=dict)


_I = re.IGNORECASE

# "except as (otherwise) provided in", "unless otherwise specified by", "save as provided by",
# "other than as permitted under" ... and "except for the purposes of", "except under".
_XREF_VERBS = (
    r"provided|permitted|specified|set\s+out|set\s+forth|described|required|stated|mentioned|"
    r"referred\s+to|authori[sz]ed|allowed|prescribed|contemplated|indicated|noted|defined|"
    r"specifically\s+provided|expressly\s+provided|otherwise\s+provided"
)
_XREF_BASE = {
    "except": "except",
    "unless": "unless",
    "save": "save_where",
    "other than": "other_than",
    "otherwise than": "other_than",
}

_MONTH = (
    r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
)
# "30 December 2024", "31st October 2004", "May 4, 2021"
_DATE = rf"(?:\d{{1,2}}(?:st|nd|rd|th)?\s+{_MONTH}\s+\d{{4}}|{_MONTH}\s+\d{{1,2}},\s+\d{{4}})"

# "subject to" is a proviso ("Subject to paragraph (2), ...", "may be sold subject to the
# requirements of this section"), not when it describes a status ("is subject to an order",
# "persons subject to the reporting requirements", "a marketing arrangement").
_SUBJECT_TO = re.compile(
    r"(?<!\bis\s)(?<!\bare\s)(?<!\bbe\s)(?<!\bnot\s)(?<!\bbeen\s)(?<!\bwas\s)(?<!\bwere\s)"
    r"(?<!\bbeing\s)(?<!\bbecomes\s)(?<!\bremain\s)(?<!\bremains\s)(?<!\balso\s)(?<!\balready\s)"
    r"\bsubject\s+to\b"
    r"(?!\s+(?:the\s+)?(?:periodic\s+)?reporting\s+requirements\b)"
    r"(?!\s+(?:an?|any|such|criminal|civil|supervision|authori[sz]ation|tax|income\s+tax|"
    r"(?:that|this|the|such)\s+(?:decision|order|measure|penalty|sanction|proceeding|arrangement))\b)",
    _I,
)

_PATTERNS: list[tuple[str, re.Pattern, bool]] = [
    # (kind, pattern, xref_family). Order = priority when trigger phrases overlap.
    (
        "cross_ref_exception",
        re.compile(
            r"\b(?P<base>except|unless|save|other\s+than|otherwise\s+than)\s+(?:as\s+|where\s+|to\s+the\s+extent\s+)?"
            r"(?:otherwise\s+)?(?:(?:expressly|specifically)\s+)?(?:" + _XREF_VERBS + r")\b"
            r"(?:\s+(?:in|by|under|for\s+in|for\s+by|pursuant\s+to|for))?",
            _I,
        ),
        True,
    ),
    (
        "cross_ref_exception",
        re.compile(
            r"\b(?P<base>except|other\s+than|save)\s+(?:in|under|for\s+the\s+purposes?\s+of|pursuant\s+to|"
            r"in\s+accordance\s+with|in\s+the\s+cases?\s+(?:referred\s+to|mentioned|specified)\s+in|"
            r"in\s+relation\s+to|with\s+respect\s+to)\b",
            _I,
        ),
        True,
    ),
    (
        "provided_that",
        re.compile(
            r"\bprovided\s*,?\s*(?:however|further|also|always|in\s+each\s+case|in\s+all\s+cases)?\s*,?\s*"
            r"that\b|\bprovided\s*,\s*however\b|"
            r"\bprovided\s+always\b|\bon\s+(?:the\s+)?condition\s+that\b|\bif\s+and\s+only\s+if\b|"
            r"\b(?:but\s+)?only\s+(?:if|where|when|to\s+the\s+extent|in\s+so\s+far\s+as|insofar\s+as|in\s+the\s+case|"
            r"in\s+respect\s+of|in\s+relation\s+to|with\s+respect\s+to|for\s+the\s+purposes?)\b|"
            r"\b(?:in\s+)?so\s+far\s+as\b|\binsofar\s+as\b|\bto\s+the\s+extent\s+(?:that|which)\b|"
            r"\bso\s+long\s+as\b|\bin\s+the\s+case\s+of\b(?=[^.;:,]{0,80}?\bonly\b)",
            _I,
        ),
        False,
    ),
    (
        "save_where",
        re.compile(
            r"\bsave\s+(?:where|that|as|in|for|to\s+the\s+extent|insofar|in\s+so\s+far|when|if|so\s+far)\b|"
            r"\bsaving\s+(?:for|of|provisions?)\b",
            _I,
        ),
        False,
    ),
    (
        "derogation",
        re.compile(
            r"\bby\s+way\s+of\s+derogation\b|\bin\s+derogation\s+(?:of|from)\b|"
            r"\bderogat(?:e|es|ing|ion)\s+from\b|\b(?:may|shall\s+not|can)\s+derogate\b",
            _I,
        ),
        False,
    ),
    (
        "notwithstanding",
        re.compile(
            r"\bnotwithstanding\b|\bregardless\s+of\b|\bprevail(?:s)?\s+over\b|"
            r"\bdespite\s+(?:anything|any\s+(?:other\s+)?(?:provision|rule|requirement)|the\s+provisions?\b|"
            r"(?:Articles?|sections?|paragraphs?|regulations?|rules?|subsections?|sub-paragraphs?)\b)",
            _I,
        ),
        False,
    ),
    # "Without prejudice to X," spans like a proviso; "shall not affect ..." like a disapplication
    ("without_prejudice", re.compile(r"\bwithout\s+prejudice\s+to\b", _I), False),
    (
        "without_prejudice",
        re.compile(
            r"\b(?:does|do|shall|should|will|would|is|are|must|may)\s+not\s+(?:be\s+)?"
            r"(?:affect|affects|affected|prejudice|prejudiced)\b",
            _I,
        ),
        False,
    ),
    ("subject_to", _SUBJECT_TO, False),
    (
        "subject_to",
        re.compile(r"\bas\s+modified\s+by\b", _I),
        False,
    ),
    (
        "member_state_option",
        re.compile(
            r"\bMember\s+States?\s+may\b(?=[^.;:]{0,200}?\b(?:not\s+to|exempt\w*|derogat\w*|waive\w*|"
            r"disappl\w*|simplified|instead\s+of|reduc\w*|lower|alternativ\w*|opt\s+out|"
            r"only\s+(?:upon|on|if|where|when|in))\b)"
        ),
        False,
    ),
    (
        "transitional",
        re.compile(
            r"\b(?:before|prior\s+to|until|till|on\s+or\s+(?:after|before)|after|(?:as\s+)?from|as\s+of|"
            r"between|(?<!currency\s)(?<!value\s)(?<!rate\s)(?<!price\s)(?<!signed\s)(?<!delivered\s)"
            r"(?<!adopted\s)(?<!published\s)(?<!done\s)on)\s+(?:the\s+)?" + _DATE + r"(?!\s+at\s)|"
            r"\b(?:may|shall)\s+continue\s+to\b|\bcontinues?\s+to\s+apply\b|"
            r"\bgrandfather\w*\b",
            _I,
        ),
        False,
    ),
    (
        "reasonable_belief",
        re.compile(
            r"\breasonabl[ye]\s+(?:believes?|believed|believing|belief)\b|"
            r"\bbelieves?\s+on\s+reasonable\s+grounds\b|\breasonable\s+grounds\s+(?:to\s+believe|for\s+believing)\b|"
            r"\b(?:in\s+the\s+exercise\s+of\s+reasonable\s+care,?\s+)?(?:could|should|would)\s+not\s+"
            r"(?:reasonably\s+)?have\s+known\b|\bin\s+the\s+exercise\s+of\s+reasonable\s+care\b|"
            r"\bknows,?\s+or\s+(?:reasonably\s+)?(?:ought|should)\b|\bhas\s+no\s+reason\s+to\s+believe\b",
            _I,
        ),
        False,
    ),
    ("unless", re.compile(r"\bunless\b", _I), False),
    (
        "does_not_apply",
        re.compile(
            r"\b(?:does|do|shall|will|did|would|should|may|must|need|can|is|are)\s+not\s+"
            r"(?:(?:\w+\s+){0,2}?)(?:apply|applies|extend\s+to|cover|prohibit|preclude|restrict|limit|prevent|"
            r"be\s+(?:required|deemed|construed|treated|regarded|considered|taken|subject|available|"
            r"applicable|counted|included|liable|obliged|prohibited|exercis(?:ed|able))|"
            r"(?:to\s+be\s+)?(?:required|applicable|available|deemed|construed|treated|regarded|considered|"
            r"taken|counted|liable|obliged|prohibited|subject\s+to(?!\s+(?:the\s+)?(?:periodic\s+)?reporting\s+"
            r"requirements|\s+statutory\s+disqualification|\s+(?:an?|any)\s))|constitute|require|requires|"
            r"mean|amount\s+to|fall\s+within)\b|"
            r"\bnot\s+(?:applicable|available)\b|\bnothing\s+in\b|\bneed\s+not\b|"
            r"\bbe\s+not\s+(?:considered|deemed|treated|regarded)\b|"
            r"\bnor\s+(?:does|do|shall|should|is|are|will|would|may|must|can)\b|\b(?:is|are)\s+not\s+relevant\b|"
            r"\bdisappl(?:y|ies|ied|ying|ication)\b|\bnon-?application\b|\bhas\s+no\s+(?:application|effect)\b|"
            r"\binapplicable\b|\bunavailab(?:le|ility)\b|\bno\s+exemption\b|\bceases?\s+to\s+apply\b|"
            r"\bappl(?:y|ies)\s+only\b|\bonly\s+appl(?:y|ies)\b|"
            r"\bno\s+(?:[\w-]+\s+){0,5}?(?:shall|will|is|are)\s+(?:be\s+)?(?:required|necessary|needed)\b",
            _I,
        ),
        False,
    ),
    (
        "except",
        re.compile(
            r"\bexcept(?:ing|ed)?\b|\bexceptions?\b|\bexclud(?:e|es|ed|ing)\b|\bexclusions?\b|\bexclusive\s+of\b|"
            r"\b(?:does|do|shall|should|will|is\s+not\s+to|are\s+not\s+to|must)\s+not\s+include\b|"
            r"\bbut\s+not\s+(?=(?:a|an|the|any|in|to|for|of|on|those|such|where|when|if|including|its|their|"
            r"his|her|other|all|by|under|with)\b)|"
            r"\bexempt(?:s|ed|ing)?\s+from\b|(?:(?<=\bis\s)(?<!\bwho\sis\s)|(?<=\bare\s)(?<!\bwho\sare\s)|(?<=\bbe\s)|(?<=\bbeen\s)|"
            r"(?<=\bbeing\s)|(?<=\bmay\s))exempt(?:ed)?\b|"
            r"\bexempts\b|\bexempting\b|\bsafe\s+harbou?rs?\b|\bcarve[- ]outs?\b",
            _I,
        ),
        False,
    ),
    (
        "other_than",
        re.compile(
            r"\bother\s+than\b|\botherwise\s+than\b|\bapart\s+from\b|\bnot\s+including\b", _I
        ),
        False,
    ),
    # contrastive "however" usually introduces an exception to what precedes it
    (
        "except",
        re.compile(
            r"\b(?:if|where|when)\s*,?\s*however\b|(?:^|[.;]\s+)however\b|,\s*however\s*,", _I
        ),
        False,
    ),
]

_ABBREV = re.compile(
    r"(?:\b(?:U\.S|U\.S\.C|e\.g|i\.e|No|Nos|Inc|Co|Corp|Ltd|seq|al|etc|v|vs|St|Mr|Ms|Mrs|Dr|Jr|Sec|Secs|Art|"
    r"para|paras|cf|approx|Pub|L|Stat|Reg|Regs|Fed|ibid|op|cit|viz|ss|s|art|arts|Ch|ch|pt|Pt|Sch|sch|"
    r"[A-Z])|\d)$"
)

_HEADING_EXEMPT = re.compile(
    r"\b(exempt\w*|exclusions?|excluded|exclud\w*|exceptions?|safe\s+harbou?rs?|non-?application|"
    r"disappl\w*|not\s+(?:to\s+)?apply|carve[- ]outs?|derogations?|out\s+of\s+scope|"
    r"scope\s+exclusions?|"
    r"unavailab\w*|relief|waivers?|deemed\s+not|not\s+(?:to\s+be\s+)?(?:deemed|treated|regarded)|"
    r"transactions?\s+not\s+involving)\b",
    _I,
)
_GRANTS_EXEMPTION = re.compile(
    r"\b(?:is|are|be|shall\s+be|will\s+be|been)\s+(?:\w+\s+)?exempt(?:ed)?\b(?!\s+persons?\b)|"
    r"\bexempt(?:ed)?\s+from\b|"
    r"\bsafe\s+harbou?r\b|\bshall\s+be\s+deemed\s+not\b|\bis\s+not\s+to\s+be\s+regarded\b|"
    r"\bdeemed\s+not\s+to\b|\bexemption\s+from\s+(?:the|section|registration)\b|\bis\s+excluded\b|"
    r"\bare\s+excluded\b|\bexcluded\s+from\b|"
    r"\bshall\s+be\s+deemed\s+to\s+(?:take|have\s+taken|satisfy|have\s+satisfied|comply|have\s+complied|"
    r"meet|have\s+met)\b",
    _I,
)
_DISAPPLY_FIRST_SENTENCE = re.compile(
    r"\b(?:do|does|shall|will|is|are|need)\s+not\s+(?:\w+\s+){0,2}?(?:apply|extend|be\s+required|required|"
    r"prohibit|have\s+effect|be\s+(?:available|deemed|treated|regarded|subject\s+to)|available|applicable)\b|"
    r"\bno\s+exemption\b|\bneed\s+not\b|\bnothing\s+in\b|\bbe\s+not\s+(?:considered|deemed|treated|regarded)\b|"
    r"\bdisappl\w*\b|\bappl(?:y|ies)\s+only\b|\bonly\s+appl(?:y|ies)\b",
    _I,
)
# A list lead-in that excludes or disapplies: its list items are the content of the carve-out.
EXCLUSION_LEAD_IN = re.compile(
    r"(?:\b(?:does|do|shall|will|is|are|must)\s+not\s+(?:\w+\s+){0,2}?(?:apply|include|includes|mean|cover|"
    r"fall\s+within|preclude|prohibit|be\s+(?:treated|regarded|deemed|counted|included|required)|required)|"
    r"\bneed\s+not\b|\bbe\s+not\s+(?:considered|deemed|treated|regarded)\b|"
    r"\bexclud\w*|"
    r"\bexempt\w*|\bnot\s+available)\b[^.]*(?:[:—–-]\s*$|—\s+(?:and|or)\s+which\b[^.]*\.?\s*$)|"
    # "except where the purchaser is:" (not "Except as provided, X is determined as follows:")
    r"\bexcept\b[^.,;]{0,80}[:—–-]\s*$",
    _I,
)
_DEFINITION_EXCLUDES = re.compile(
    r"\b(?:does|do|shall|will|must)\s+not\s+(?:include|mean|cover)\b|\bexclud(?:es|ing)\b|"
    r"\bbut\s+not\s+(?:a|an|the|any|including|those|such)\b|\bnot\s+including\b|\bis\s+not\s+to\s+include\b",
    _I,
)
# headings that introduce interpretation of exemptions rather than exemptions themselves
_HEADING_INTERPRETIVE = re.compile(r"\binterpretation\b|\bdefinitions?\b|\bapplication\b", _I)

_CLAUSE_OPENERS = re.compile(
    r"(?:^|[.;:!?—–]\s+|\(\w{1,6}\)\s*|\bBut\s+|\bHowever,\s+|\band\s+|\bor\s+|\bthat\s+)$", _I
)


def _top_level_stop(text: str, start: int, stops: str, *, comma_ok_after: int = 0) -> int:
    """Return the index of the first stop character at paren depth 0 at or after ``start``.

    A comma is a stop only after ``comma_ok_after`` and is skipped when it introduces a
    continuation of a reference list ("(a)(1), (2), or (3)").
    """
    depth = 0
    i = start
    n = len(text)
    while i < n:
        c = text[i]
        if c in "([":
            depth += 1
        elif c in ")]":
            if depth == 0 and ")" in stops:
                return i
            depth = max(0, depth - 1)
        elif depth == 0 and c in stops:
            if c == ",":
                if i < comma_ok_after:
                    i += 1
                    continue
                rest = text[i + 1 : i + 12]
                if re.match(r"\s*(?:(?:and|or)\s+)?(?:\(|§|\d)", rest):
                    i += 1
                    continue
                return i
            if c == ".":
                before = text[max(0, i - 8) : i]
                after = text[i + 1 : i + 3]
                if _ABBREV.search(before) or (after and not after[0].isspace()):
                    i += 1
                    continue
                return i
            return i
        i += 1
    return n


def _clause_end(text: str, trig: _Trigger) -> int:
    """End of the clause governed by a trigger (exclusive), trimmed of trailing spaces."""
    prefix = text[: trig.start]
    sentence_initial = bool(_CLAUSE_OPENERS.search(prefix)) or prefix.strip() == ""
    parenthetical = bool(re.search(r"[,(]\s*$", prefix))
    if trig.kind == "provided_that" and re.match(r"provided", text[trig.start :], _I):
        # "Provided, however, That ..." runs to the end of the sentence.
        end = _top_level_stop(text, trig.end, ".;")
    elif (
        sentence_initial
        and (trig.kind != "without_prejudice" or text[trig.start] in "Ww")
        and trig.kind
        in (
            "unless",
            "except",
            "subject_to",
            "notwithstanding",
            "derogation",
            "without_prejudice",
            "other_than",
            "save_where",
            "cross_ref_exception",
        )
    ):
        # "Except as provided in paragraph (c), a broker ..." -> clause ends at the comma.
        end = _top_level_stop(text, trig.end, ",;:.—", comma_ok_after=trig.end)
        if end >= len(text) or text[end] != ",":
            end = min(end, _top_level_stop(text, trig.end, ".;:"))
    elif parenthetical:
        end = _top_level_stop(text, trig.end, ",;:.)—")
    else:
        end = _top_level_stop(text, trig.end, ";:.—")
    while end > trig.start and text[end - 1].isspace():
        end -= 1
    return max(end, trig.end)


_RELATIVE_TO_WHICH = re.compile(r"\bto\s+which\b[^.;,]{0,80}$", _I)


def _descriptive_disapply(text: str, start: int, end: int) -> bool:
    """ "investments to which sub-paragraph (1) does not apply" names a class (descriptive), and
    "may (but need not) be" makes something optional; neither carves anything out."""
    return bool(_RELATIVE_TO_WHICH.search(text, max(0, start - 80), start)) or (
        text[end : end + 1] == ")"
        and re.search(r"\(\s*but\s+$", text[max(0, start - 8) : start]) is not None
    )


def _find_triggers(text: str) -> list[_Trigger]:
    found: list[_Trigger] = []
    taken: list[tuple[int, int]] = []
    for kind, pat, xref in _PATTERNS:
        for m in pat.finditer(text):
            s, e = m.span()
            if any(s < te and ts < e for ts, te in taken):
                continue
            if kind == "does_not_apply" and _descriptive_disapply(text, s, e):
                continue
            meta = {}
            if xref and m.groupdict().get("base"):
                meta["base"] = _XREF_BASE.get(
                    re.sub(r"\s+", " ", m.group("base").lower()), "except"
                )
            found.append(_Trigger(kind, s, e, xref, meta))
            taken.append((s, e))
    found.sort(key=lambda t: (t.start, t.end))
    return found


# v2 kinds: a trigger inside an earlier marker of the same kind belongs to that marker (the v1 kinds
# keep their historical behaviour so that existing marker ids do not change)
_NESTING_MERGED = frozenset(
    {"derogation", "without_prejudice", "transitional", "reasonable_belief", "member_state_option"}
)


def _first_sentence(text: str) -> str:
    end = _top_level_stop(text, 0, ".;:")
    return text[: end + 1]


def exemption_heading(headings: list[str], inherited: list[str] | None = None) -> str | None:
    """The first exemption-type heading this provision *owns* (None if none).

    A heading the provision shares with its parent provision (``inherited``) belongs to the parent:
    a Part, section or article that is an exemption is marked once, at its top provision, and its
    paragraphs only where their own text states a carve-out. ``inherited=None`` (no document
    context) treats every heading as owned."""
    inherited = inherited or []
    for h in headings:
        if not h or h in inherited:
            continue
        if _HEADING_EXEMPT.search(h) and not _HEADING_INTERPRETIVE.search(h):
            return h
    return None


def is_exemption_provision(
    text: str, kind: str, headings: list[str], inherited: list[str] | None = None
) -> list[str]:
    """Return the reasons a provision is an exemption/exclusion/safe harbour (empty if none)."""
    reasons: list[str] = []
    h = exemption_heading(headings, inherited)
    if h:
        reasons.append(f"heading: {h}")
    if text:
        first = _first_sentence(text)
        if any(
            not _descriptive_disapply(first, m.start(), m.end())
            for m in _DISAPPLY_FIRST_SENTENCE.finditer(first)
        ):
            reasons.append("first sentence disapplies")
        if _GRANTS_EXEMPTION.search(text):
            reasons.append("grants exemption")
        if kind == "definition" and _DEFINITION_EXCLUDES.search(text):
            reasons.append("definition excludes")
    return reasons


def _overlaps(a0: int, a1: int, b0: int, b1: int) -> bool:
    return (a0 < b1 and b0 < a1) or (a0 == a1 and b0 <= a0 <= b1)


def assign_marker_ids(provision_id: str, markers: list[dict]) -> None:
    """Fill ``marker_id`` in place; see module docstring for the stability rule."""
    by_text: dict[str, list[dict]] = {}
    for mk in markers:
        by_text.setdefault(normalize_ws(mk["text"]), []).append(mk)
    used: set[str] = set()
    for norm, group in by_text.items():
        if len(group) == 1:
            mid = "m" + short_hash(provision_id, norm)
            group[0]["marker_id"] = mid
            used.add(mid)
            continue
        counts: dict[str, int] = {}
        for mk in group:  # group is in text order
            n = counts.get(mk["kind"], 0) + 1
            counts[mk["kind"]] = n
            mid = "m" + short_hash(provision_id, norm, mk["kind"])
            if n > 1:
                mid = f"{mid}-{n}"
            mk["marker_id"] = mid
            used.add(mid)


def detect_markers(
    text: str,
    *,
    provision_id: str,
    kind: str = "rule",
    headings: list[str] | None = None,
    ref_hits: list[RefHit] | None = None,
    inherited_headings: list[str] | None = None,
) -> list[dict]:
    """Detect carve-outs in ``text`` (already whitespace-normalised). Returns marker dicts.

    ``headings`` are the provision's own and ancestor headings, nearest first;
    ``inherited_headings`` those of its parent provision (see :func:`exemption_heading`)."""
    headings = headings or []
    ref_hits = ref_hits or []
    markers: list[dict] = []

    for trig in _find_triggers(text):
        end = _clause_end(text, trig)
        if trig.kind in _NESTING_MERGED and any(
            m["kind"] == trig.kind and m["span"][0] <= trig.start < m["span"][1] for m in markers
        ):
            continue  # "before <date>, may continue ... until <date>": one carve-out, one marker
        refs_in = [h for h in ref_hits if _overlaps(trig.start, end, h.start, h.end)]
        mkind = trig.kind
        if trig.xref_family and not refs_in:
            mkind = trig.meta.get("base", "except")
        elif (
            mkind in ("except", "other_than", "save_where", "unless")
            and re.match(r"(?:except|other|otherwise|save|unless|apart)", text[trig.start :], _I)
            and any(trig.end <= h.start <= trig.end + 2 for h in refs_in)
        ):
            # "except paragraph 26", "other than Article 4(3)": the carve-out lives in the target
            mkind = "cross_ref_exception"
        refs: list[str] = []
        for h in refs_in:
            for rid in h.ids:
                if rid not in refs:
                    refs.append(rid)
        markers.append(
            {
                "marker_id": "",
                "kind": mkind,
                "span": [trig.start, end],
                "text": text[trig.start : end],
                "refs": refs,
            }
        )

    reasons = is_exemption_provision(text, kind, headings, inherited_headings)
    if reasons:
        refs = []
        for h in ref_hits:
            for rid in h.ids:
                if rid not in refs:
                    refs.append(rid)
        markers.append(
            {
                "marker_id": "",
                "kind": "exemption",
                "span": [0, len(text)],
                "text": text,
                "refs": refs,
            }
        )

    markers.sort(key=lambda m: (m["span"][0], -m["span"][1], m["kind"]))
    assign_marker_ids(provision_id, markers)
    return markers
