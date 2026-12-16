# ruff: noqa: E501  (embedded generated-Lean templates / fixture prose)
import hashlib
import json
import sys
from pathlib import Path

out = Path(sys.argv[1])
NOTE = "Paraphrased test fixture, not FCA Handbook text."
P = [
    (
        "fca:COBS 4.12.4R",
        "COBS-4",
        ["4.12.4R"],
        "Restricted mass market investments",
        "Qualifying cryptoassets are Restricted Mass Market Investments. Direct-offer financial promotions of RMMI to retail clients are restricted to clients categorised as certified high net worth, certified sophisticated, self-certified sophisticated or restricted investors. Promotions to uncategorised retail clients are prohibited.",
        [],
    ),
    (
        "fca:COBS 4.12.4R(2)",
        "COBS-4",
        ["4.12.4R", "(2)"],
        "Restricted investor cap",
        "A restricted investor must certify that they will not invest more than 10% of their net investible assets in Restricted Mass Market Investments in the twelve months following certification.",
        [],
    ),
    (
        "fca:COBS 4.12A.5R",
        "COBS-4",
        ["4.12A.5R"],
        "Application to retail clients",
        "The rules in this section apply to financial promotions communicated to retail clients; they do not apply to promotions communicated only to professional clients or eligible counterparties.",
        [],
    ),
    (
        "fca:COBS 4.12A.13R",
        "COBS-4",
        ["4.12A.13R"],
        "Risk warning",
        "Unless the promotion is communicated only to professional clients or eligible counterparties, a direct-offer financial promotion for a qualifying cryptoasset must include the prescribed risk warning prominently at the start of the communication. This does not apply to a communication made to a person outside the United Kingdom.",
        [
            (
                "m1",
                "unless",
                "Unless the promotion is communicated only to professional clients or eligible counterparties",
            ),
            (
                "m2",
                "does_not_apply",
                "This does not apply to a communication made to a person outside the United Kingdom",
            ),
        ],
    ),
    (
        "fca:COBS 4.12A.21R",
        "COBS-4",
        ["4.12A.21R"],
        "Personalised risk warning",
        "A firm must present a personalised risk warning to a retail client before that client first invests in a qualifying cryptoasset, and the client must positively acknowledge it.",
        [],
    ),
    (
        "fca:COBS 4.12A.22R",
        "COBS-4",
        ["4.12A.22R"],
        "Ban on incentives to invest",
        "A firm must not communicate or approve a financial promotion for a qualifying cryptoasset that offers a monetary or non-monetary incentive to invest.",
        [],
    ),
    (
        "fca:COBS 4.12B",
        "COBS-4",
        ["4.12B"],
        "Appropriateness",
        "Before a retail client invests in a Restricted Mass Market Investment a firm must assess whether the client has the knowledge and experience to understand the risks, and must not progress the investment where the assessment is not completed or is failed.",
        [],
    ),
    (
        "fca:COBS 22.6.2R",
        "COBS-22",
        ["22.6.2R"],
        "Cooling-off period",
        "Where a retail client has not previously invested in a Restricted Mass Market Investment with the firm, at least 24 hours must elapse after the personalised risk warning before the firm progresses the investment.",
        [],
    ),
    (
        "fca:COBS 22.6.5R",
        "COBS-22",
        ["22.6.5R"],
        "Validity of categorisation",
        "A certified high net worth, certified sophisticated or self-certified sophisticated categorisation is valid for at most twelve months.",
        [],
    ),
    (
        "fca:PERG 8.37",
        "PERG-8",
        ["8.37"],
        "Cryptoasset financial promotions",
        "A cryptoasset financial promotion must be made or approved by an authorised person or a registered cryptoasset business, or fall under an exemption in the Financial Promotion Order.",
        [("m1", "exemption", "or fall under an exemption in the Financial Promotion Order")],
    ),
]
files = {}
for pid, doc, path, heading, text, markers in P:
    norm = " ".join(text.split())
    ms = []
    for mid, kind, mt in markers:
        i = text.index(mt)
        ms.append(
            {"marker_id": mid, "kind": kind, "span": [i, i + len(mt)], "text": mt, "refs": []}
        )
    rec = {
        "id": pid,
        "source": "fca-handbook",
        "doc": doc.replace("-", " "),
        "path": path,
        "kind": "rule",
        "heading": heading,
        "text": text,
        "sha256": hashlib.sha256(norm.encode()).hexdigest(),
        "source_url": "https://example.invalid/fixture",
        "as_of": "2026-12-01",
        "retrieved_at": "2026-12-14T00:00:00Z",
        "licence": "fixture",
        "store_text": True,
        "exception_markers": ms,
        "refs": [],
        "note": NOTE,
    }
    files.setdefault(doc, []).append(json.dumps(rec, ensure_ascii=False))
for doc, lines in files.items():
    (out / f"{doc}.jsonl").write_text("\n".join(lines) + "\n")
