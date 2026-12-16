"""The guided tour behind ``carveout demo`` and the web UI's Tour page.

Every step is a real check on a bundled pack with facts from :mod:`carveout.data` (copies of the
packs' own scenarios and examples), so the demo, the UI and the tests show the same thing. Each
step states the verdict it must produce; ``tests/test_tour.py`` runs them all.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from importlib import resources
from typing import Any

import yaml

DATA = "carveout.data"


def data_text(name: str) -> str:
    return resources.files(DATA).joinpath(name).read_text(encoding="utf-8")


def load_data(name: str) -> dict[str, Any]:
    return yaml.safe_load(data_text(name)) or {}


@dataclass(frozen=True)
class Step:
    id: str
    title: str
    pack: str
    facts_file: str
    expect: str
    story: str
    why: str
    require_approved: bool = False
    set: dict[str, Any] = field(default_factory=dict)
    drop: tuple[str, ...] = ()
    capability: str = "check"
    cite: str | None = None  # the provision the demo prints in full

    def facts(self) -> dict[str, Any]:
        f = load_data(self.facts_file)
        for k in self.drop:
            f.pop(k, None)
        f.update(self.set)
        return f

    def command(self) -> str:
        cmd = f"carveout check {self.pack} --facts <facts>"
        return cmd if self.require_approved else cmd + " --no-require-approved"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "pack": self.pack,
            "expect": self.expect,
            "story": self.story,
            "why": self.why,
            "require_approved": self.require_approved,
            "capability": self.capability,
            "cite": self.cite,
            "changes": {"set": dict(self.set), "drop": list(self.drop)},
            "facts": self.facts(),
        }


UK = "uk-crypto-promotion.yaml"

STEPS: list[Step] = [
    Step(
        id="violation",
        title="Violation: an unauthorised UK crypto promotion",
        pack="uk-financial-promotion",
        facts_file=UK,
        expect="violation",
        story=(
            "A UK firm that is not FCA-authorised emails UK retail investors an invitation to buy "
            "a qualifying cryptoasset. Nobody authorised approved it, and no Financial Promotion "
            "Order exemption applies."
        ),
        why=(
            "The s21 rule applies (an invitation to engage in investment activity, in the course "
            "of business), is violated (no authorised communicator or approver), and every "
            "encoded exemption is definitely false. YES and YES and NOT NO is YES: the rule fires."
        ),
    ),
    Step(
        id="escalate-unknown",
        title="Escalate: one fact unknown",
        pack="uk-financial-promotion",
        facts_file=UK,
        drop=("fpo.a73za.by_registered_person",),
        expect="escalate",
        story=(
            "The same promotion, but nobody knows whether the firm is an MLR-registered "
            "cryptoasset business (FPO art 73ZA)."
        ),
        why=(
            "An absent fact is unknown; there are no defaults. The art 73ZA exemption is now "
            "unknown, so 'NOT any exception' is unknown and YES AND UNKNOWN is UNKNOWN (strong "
            "Kleene). An unknown rule escalates and names the facts it needs; it is never "
            "compliant."
        ),
    ),
    Step(
        id="escalate-marked",
        title="Escalate: a carve-out that is known but not yet encoded",
        pack="uk-financial-promotion",
        facts_file=UK,
        set={"fpo.unencoded_exemption_claimed": True},
        expect="escalate",
        story=(
            "The same promotion, but the firm says it relies on an FPO exemption that the pack "
            "marks and does not encode yet (journalists, art 20, for example)."
        ),
        why=(
            "A 'marked' exception counts as unknown wherever its 'when' can be true, so the rule "
            "cannot be cleared or convicted. The finding lists the marked exceptions a human must "
            "check."
        ),
        capability="carve-outs",
    ),
    Step(
        id="compliant",
        title="Compliant: the communicator is authorised",
        pack="uk-financial-promotion",
        facts_file=UK,
        set={"communicator.is_authorised": True},
        expect="compliant",
        story="The same promotion, sent by an FCA-authorised firm (s21(2)(a)).",
        why=(
            "The s21(2)(a) gateway is an encoded exception whose condition is now YES, so "
            "'NOT any exception' is NO and the rule cannot fire. No rule fires or is unknown."
        ),
    ),
    Step(
        id="require-approved",
        title="Escalate: the default refuses draft rules",
        pack="uk-financial-promotion",
        facts_file=UK,
        set={"communicator.is_authorised": True},
        require_approved=True,
        expect="escalate",
        story="The compliant case again, with the default --require-approved.",
        why=(
            "Every rule in the bundled packs is draft and no lawyer has reviewed them. By default "
            "an applicable rule that is not approved forces escalate: a draft rule that did not "
            "fire cannot vouch for compliance. --no-require-approved lets draft rules decide."
        ),
        capability="decision-record",
    ),
    Step(
        id="not-applicable",
        title="Not applicable: outside the pack's scope",
        pack="uk-crypto-promotions",
        facts_file="uk-crypto-not-applicable.yaml",
        expect="not_applicable",
        story="A UK promotion for a listed security, checked against the cryptoasset pack.",
        why=(
            "The pack's scope (UK-targeted AND a qualifying cryptoasset) is NO, so the pack says "
            "nothing about this action. not_applicable is not compliant: it exits 5, not 0."
        ),
    ),
    Step(
        id="delegation",
        title="Delegation: one pack asks another",
        pack="uk-crypto-promotions",
        facts_file="uk-crypto-delegation.yaml",
        expect="violation",
        story=(
            "An MLR-registered crypto exchange promotes to UK retail clients while in breach of "
            "an FCA s137S direction. The cryptoasset pack's unauthorised-communicator rule asks "
            "uk-financial-promotion for its s21 verdict on the same facts."
        ),
        why=(
            "uk.perg.8.37.unauthorised_communicator is excused only if uk-financial-promotion is "
            "definitely compliant. Art 73ZA(2) takes the exemption away, s21 is breached, so the "
            "delegated verdict is violation and the rule fires. The record carries the delegated "
            "decision and its own decision id. (This pack's FCA Handbook citations are still a "
            "paraphrase fixture until verbatim FCA ingestion lands: issue #29.)"
        ),
        capability="delegation",
    ),
    Step(
        id="eu-mica",
        title="EU: a MiCA marketing communication",
        pack="eu-mica-crypto",
        facts_file="eu-mica-promotion.yaml",
        expect="violation",
        story=(
            "An EU public offer of a crypto-asset whose marketing communication does not say that "
            "the white paper is published (MiCA Art 7(1)(d)). Cited against EUR-Lex text."
        ),
        why="Art 7(1)(d) applies and is violated, and no carve-out applies.",
        cite="eurlex:32023R1114:art7(1)(d)",
    ),
    Step(
        id="us-rule-144",
        title="US: a Rule 144 resale",
        pack="us-rule-144",
        facts_file="rule-144-resale.yaml",
        expect="violation",
        story=(
            "A non-affiliate resells restricted shares of a reporting issuer after five months; "
            "17 CFR 230.144(d)(1) needs six. Cited against eCFR text."
        ),
        why="The holding-period rule applies and five is less than six.",
        cite="ecfr:17-CFR-230.144(d)(1)(i)",
    ),
]


def step(step_id: str) -> Step:
    for s in STEPS:
        if s.id == step_id:
            return s
    raise KeyError(f"no tour step {step_id!r}")
