"""Regenerate the fixture corpus under tests/fixtures/corpus/.

These provisions are PARAPHRASES copied from an earlier prototype's regulations data
({uk_fca,eu_mica,us_sec}.json), not verbatim regulatory text. Every line is flagged
``"licence": "fixture-paraphrase"``. Exception markers were detected by hand from the
paraphrased text. The ingestion pipeline will replace these with verbatim provisions in
``corpus/``; provision ids and article numbers here are inherited from the old pack and have
NOT been checked against the official sources.

Run: ``uv run python tests/fixtures/build_corpus.py``
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "corpus"
# The FCA Handbook paraphrases are not test-only: pack uk-crypto-promotions cites them until a
# Handbook export can be ingested into lexcore (hash-only), so they live with the pack.
PACK_PARAPHRASE = (
    Path(__file__).resolve().parents[2] / "packs" / "uk-crypto-promotions" / "paraphrase"
)
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from carveout.corpus import ExceptionMarker, Provision, write_jsonl  # noqa: E402
from carveout.provenance import text_sha256  # noqa: E402

AS_OF = "2026-01-15"  # "version" of the old regulations JSON
NOTE = (
    "Paraphrase from an earlier prototype ({file}, {legacy}); not verbatim. "
    "Replace with ingested text."
)

# (doc file, source, doc, id, path, kind, heading, legacy id, text, markers, refs)
# markers: (marker_id, kind, exact substring of text, refs)
UK = "uk_fca.json"
EU = "eu_mica.json"
US = "us_sec.json"

# fmt: off
PROVISIONS = [
    # ------------------------------------------------------------------ UK
    ("fca-handbook/COBS-4", "fca-handbook", "COBS 4", "fca:COBS 4.5A.3R", ["4.5A.3R"], "rule",
     "Fair, clear and not misleading", UK, "FCA_COBS_4_5A_3R",
     "All financial promotions communicated to a UK client must be fair, clear and not "
     "misleading, present a balanced view of risks and benefits, and use language and structures "
     "the intended audience can reasonably understand without specialist knowledge.", [], []),
    ("fca-handbook/COBS-4", "fca-handbook", "COBS 4", "fca:COBS 4.12.4R", ["4.12.4R"], "rule",
     "Restricted Mass Market Investment classification", UK, "FCA_COBS_4_12_4R",
     "Qualifying cryptoassets are classified as Restricted Mass Market Investments (RMMI). "
     "Direct-offer financial promotions of RMMI to retail clients are restricted to clients "
     "categorised as Certified High Net Worth, Certified Sophisticated, Self-Certified "
     "Sophisticated, or Restricted Investor. Promotions to uncategorised retail clients are "
     "prohibited.", [], []),
    ("fca-handbook/COBS-4", "fca-handbook", "COBS 4", "fca:COBS 4.12.4R(2)", ["4.12.4R", "(2)"],
     "rule", "Restricted Investor 10% net-assets cap", UK, "FCA_COBS_4_12_RESTRICTED_CAP",
     "A Restricted Investor must self-certify that they will not invest more than 10% of their "
     "net investible assets in Restricted Mass Market Investments in the twelve months following "
     "certification. Firms must not approve investments that breach this cap on the basis of "
     "declared assets.", [], []),
    ("fca-handbook/COBS-4", "fca-handbook", "COBS 4", "fca:COBS 4.12A.13R", ["4.12A.13R"], "rule",
     "Standardised risk warning for Restricted Mass Market Investments", UK, "FCA_COBS_4_12A_13R",
     "A direct-offer financial promotion for a Restricted Mass Market Investment must include a "
     "prescribed risk warning prominently and at the start of the communication. The warning "
     "must clearly state that the investment is high risk and that the investor is unlikely to "
     "be protected if something goes wrong.", [], []),
    ("fca-handbook/COBS-4", "fca-handbook", "COBS 4", "fca:COBS 4.12A.21R", ["4.12A.21R"], "rule",
     "Personalised risk warning", UK, "FCA_COBS_4_12A_21R",
     "A firm must present a personalised risk warning naming the retail client before that "
     "client may proceed with a first investment in a qualifying cryptoasset. The client must "
     "positively acknowledge the warning before progressing.", [], []),
    ("fca-handbook/COBS-4", "fca-handbook", "COBS 4", "fca:COBS 4.12A.22R", ["4.12A.22R"], "rule",
     "Ban on incentives to invest", UK, "FCA_COBS_4_12A_22R",
     "A firm must not communicate or approve a financial promotion for a qualifying cryptoasset "
     "that includes a monetary or non-monetary incentive contingent on investing — including "
     "sign-up bonuses, refer-a-friend rewards conditional on the friend investing, or "
     "new-customer credits.", [], []),
    ("fca-handbook/COBS-4", "fca-handbook", "COBS 4", "fca:COBS 4.12B", ["4.12B"], "rule",
     "Appropriateness assessment", UK, "FCA_COBS_4_12B_R",
     "Before a retail client invests in a Restricted Mass Market Investment a firm must assess, "
     "on a case-by-case basis, whether the client has the necessary knowledge and experience to "
     "understand the risks. The firm must not progress the investment where the assessment has "
     "not been completed or where the client fails it.", [], []),
    ("fca-handbook/COBS-22", "fca-handbook", "COBS 22", "fca:COBS 22.6.2R", ["22.6.2R"], "rule",
     "24-hour cooling-off for first-time RMMI investors", UK, "FCA_COBS_22_6_2R",
     "Where a retail client has not previously invested in a Restricted Mass Market Investment "
     "with the firm, a cooling-off period of at least 24 hours must elapse from when the "
     "personalised risk warning is presented before the firm progresses the investment.", [], []),
    ("fca-handbook/COBS-22", "fca-handbook", "COBS 22", "fca:COBS 22.6.5R", ["22.6.5R"], "rule",
     "Annual re-categorisation", UK, "FCA_COBS_22_6_5R",
     "Client categorisation as Certified High Net Worth, Certified Sophisticated, or "
     "Self-Certified Sophisticated is valid for a maximum of twelve months. The firm must "
     "complete fresh categorisation before approving further direct-offer promotions to the "
     "client beyond expiry.", [], []),
    ("fca-handbook/SYSC-6", "fca-handbook", "SYSC 6", "fca:SYSC 6.1.1R", ["6.1.1R"], "rule",
     "Compliance function and approval records", UK, "FCA_SYSC_6_1_1R",
     "A firm must maintain adequate policies and procedures designed to detect any risk of "
     "failure to comply with regulatory obligations. Records of every approved financial "
     "promotion, including the basis of the appropriateness assessment and the categorisation "
     "evidence, must be retained for at least five years.", [], []),
    ("fca-handbook/SUP-10C", "fca-handbook", "SUP 10C", "fca:SUP 10C SMF16", ["10C", "SMF16"],
     "rule", "Senior Manager attribution for compliance oversight", UK, "FCA_SMCR_SMF16",
     "An individual holding the SMF16 Compliance Oversight function is accountable for ensuring "
     "the firm's financial promotions framework remains compliant with the cryptoasset regime. "
     "Each approved promotion must be traceable to the SMF16 holder responsible at the time of "
     "approval.", [], []),
    ("fca-handbook/PERG-8", "fca-handbook", "PERG 8", "fca:PERG 8.37", ["8.37"], "guidance",
     "Cryptoasset financial promotion gateway", UK, "FCA_PERG_8_37",
     "A communication is a cryptoasset financial promotion if it is an invitation or inducement "
     "to engage in a controlled activity in relation to a qualifying cryptoasset and is "
     "communicated in the course of business. Such communications must be made or approved by "
     "an authorised person, registered cryptoasset business under MLRs, or fall under an "
     "exemption (e.g. high-net-worth individuals, sophisticated investors, or section 21(5) FSMA "
     "exclusions).",
     [("m1", "exemption",
       "fall under an exemption (e.g. high-net-worth individuals, sophisticated investors, or "
       "section 21(5) FSMA exclusions)", ["legislation-uk:FSMA 2000 s21"]),
      ("m2", "exemption", "registered cryptoasset business under MLRs", [])],
     ["legislation-uk:FSMA 2000 s21"]),
    ("legislation-uk/FSMA-2000", "legislation-uk", "Financial Services and Markets Act 2000",
     "legislation-uk:FSMA 2000 s21", ["s21"], "rule",
     "Territorial scope of UK financial promotion regime", UK, "FCA_TERRITORIAL_SCOPE",
     "The UK financial promotion regime applies to communications made to persons in the UK, "
     "regardless of where the communicator is based. A firm communicating from outside the UK "
     "must satisfy the regime when targeting UK clients.", [], []),
    # ------------------------------------------------------------------ EU
    ("eurlex/MiCA", "eurlex", "Regulation (EU) 2023/1114 (MiCA)", "eurlex:MiCA Art 2", ["Art 2"],
     "rule", "Territorial scope of MiCA marketing rules", EU, "MICA_TERRITORIAL_SCOPE",
     "MiCA applies to natural and legal persons engaged in the offer to the public, admission to "
     "trading, or provision of services in relation to crypto-assets in the Union. Marketing "
     "targeting EU residents brings the activity within scope regardless of where the firm is "
     "established.", [], []),
    ("eurlex/MiCA", "eurlex", "Regulation (EU) 2023/1114 (MiCA)", "eurlex:MiCA Art 6", ["Art 6"],
     "rule", "White paper required for crypto-asset offers and admission to trading", EU,
     "MICA_ART_6",
     "An offer to the public of a crypto-asset other than an asset-referenced token or e-money "
     "token, or admission to trading, requires a published crypto-asset white paper notified to "
     "the home Member State competent authority. Promotions referring to such an offer must "
     "reference and link to the white paper.",
     [("m1", "other_than", "other than an asset-referenced token or e-money token", [])], []),
    ("eurlex/MiCA", "eurlex", "Regulation (EU) 2023/1114 (MiCA)", "eurlex:MiCA Art 7", ["Art 7"],
     "rule", "Marketing communications: identifiable, fair, clear, not misleading", EU,
     "MICA_ART_7",
     "Marketing communications relating to an offer to the public of a crypto-asset must be "
     "clearly identifiable as such, be fair, clear and not misleading, and contain information "
     "consistent with the white paper. They must include a statement that a white paper has "
     "been published and where it can be obtained.", [], []),
    ("eurlex/MiCA", "eurlex", "Regulation (EU) 2023/1114 (MiCA)", "eurlex:MiCA Art 8", ["Art 8"],
     "rule", "Notification of marketing communications to NCA", EU, "MICA_ART_8",
     "Issuers must notify their home Member State competent authority of marketing "
     "communications relating to an offer to the public, on request. Communications must not be "
     "disseminated before the white paper is published and notified, except for those forming "
     "part of a public offer made simultaneously to non-EU jurisdictions.",
     [("m1", "except",
       "except for those forming part of a public offer made simultaneously to non-EU "
       "jurisdictions", [])], []),
    ("eurlex/MiCA", "eurlex", "Regulation (EU) 2023/1114 (MiCA)", "eurlex:MiCA Art 53",
     ["Art 53"], "rule", "Risk disclosure for asset-referenced tokens", EU, "MICA_ART_53",
     "Issuers of asset-referenced tokens must include a risk warning in marketing communications "
     "stating that the value of the token may fluctuate, that it is not covered by "
     "deposit-guarantee or investor-compensation schemes, and that the holder may be unable to "
     "redeem the token at par.", [], []),
    ("eurlex/MiCA", "eurlex", "Regulation (EU) 2023/1114 (MiCA)", "eurlex:MiCA Art 60",
     ["Art 60"], "rule", "Authorisation requirement for CASPs", EU, "MICA_ART_60_AUTHORISATION",
     "A person must not provide crypto-asset services in the Union on a professional basis "
     "unless authorised as a CASP by the competent authority of a Member State. Marketing of "
     "services by an unauthorised entity is prohibited.",
     [("m1", "unless", "unless authorised as a CASP by the competent authority of a Member State",
       [])], []),
    ("eurlex/MiCA", "eurlex", "Regulation (EU) 2023/1114 (MiCA)", "eurlex:MiCA Art 67",
     ["Art 67"], "rule", "Information provided to clients", EU, "MICA_ART_67",
     "A CASP must provide clients with comprehensive information on the CASP, the services, the "
     "crypto-assets, the risks, the costs and associated charges, and the safeguarding "
     "arrangements, in good time before the client is bound by a contract or agreement.", [], []),
    ("eurlex/MiCA", "eurlex", "Regulation (EU) 2023/1114 (MiCA)", "eurlex:MiCA Art 72",
     ["Art 72"], "rule", "Suitability and appropriateness of advice and portfolio management", EU,
     "MICA_ART_72_RETAIL",
     "When providing advice on crypto-assets or portfolio management, a CASP must obtain "
     "information about the client's knowledge, experience, financial situation including "
     "ability to bear losses, and investment objectives, and assess whether the service or "
     "crypto-asset is suitable. Where unsuitable, the CASP must not provide that service or "
     "crypto-asset to that client.", [], []),
    # ------------------------------------------------------------------ US
    ("uscode/15-USC-77", "uscode", "15 U.S.C. 77 (Securities Act of 1933)", "uscode:15-USC-77e",
     ["77e"], "rule", "Registration of securities offerings (Securities Act §5)", US, "SEC_SECT_5",
     "It is unlawful to offer or sell a security in interstate commerce unless a registration "
     "statement is in effect, or an exemption applies. Marketing of a token classified as a "
     "security to US persons without registration or exemption is prohibited.",
     [("m1", "unless", "unless a registration statement is in effect", []),
      ("m2", "exemption", "or an exemption applies", [])], []),
    ("uscode/15-USC-77", "uscode", "15 U.S.C. 77 (Securities Act of 1933)",
     "uscode:15-USC-77q(b)", ["77q", "(b)"], "rule",
     "Anti-touting: paid promotion disclosure (Securities Act §17(b))", US, "SEC_SECT_17B",
     "It is unlawful to publish or circulate any communication describing a security for "
     "consideration received from an issuer, underwriter or dealer without fully disclosing the "
     "receipt of such consideration and its amount. Any influencer-style promotion of a token "
     "classified as a security must include a clear, conspicuous disclosure of compensation.",
     [], []),
    ("ecfr/17-CFR-230", "ecfr", "17 CFR 230.506", "ecfr:17-CFR-230.506(c)", ["230.506", "(c)"],
     "rule", "Rule 506(c): general solicitation with verified accredited investors", US,
     "SEC_REG_D_506C",
     "An offering may use general solicitation if all purchasers are accredited investors and "
     "the issuer takes reasonable steps to verify accredited status. Self-certification alone is "
     "insufficient — verification through documentary evidence (income, net worth, professional "
     "certifications) is required.", [], []),
    ("ecfr/17-CFR-240", "ecfr", "17 CFR 240.15l-1", "ecfr:17-CFR-240.15l-1", ["240.15l-1"],
     "rule", "Regulation Best Interest: broker-dealer recommendations", US, "SEC_REG_BI",
     "A broker-dealer making a recommendation to a retail customer concerning a securities "
     "transaction must act in the best interest of the customer at the time of the "
     "recommendation, without placing the firm's interests ahead of the customer's. This "
     "obligation applies to recommendations of cryptoasset securities.", [], []),
    ("ecfr/17-CFR-240", "ecfr", "17 CFR 240.17a-14", "ecfr:17-CFR-240.17a-14", ["240.17a-14"],
     "rule", "Customer Relationship Summary disclosure (Form CRS)", US, "SEC_FORM_CRS",
     "Broker-dealers and investment advisers serving retail investors must deliver Form CRS at "
     "the start of the relationship, summarising services, fees, conflicts of interest, and "
     "disciplinary history in plain English. CRS delivery is a precondition for engaging in "
     "security-related promotion to a retail US person.", [], []),
    ("ecfr/17-CFR-275", "ecfr", "17 CFR 275.206(4)-1", "ecfr:17-CFR-275.206(4)-1",
     ["275.206(4)-1"], "rule", "Investment Adviser Marketing Rule", US, "SEC_INVADV_206_4_1",
     "An investment adviser's marketing communications must not include untrue statements, omit "
     "material facts that make statements misleading, or imply approval by the SEC. Performance "
     "advertising must satisfy specific presentation, time-period and net-of-fees requirements; "
     "testimonials require contemporaneous disclosures.", [], []),
]
# fmt: on


def build() -> dict[str, list[Provision]]:
    files: dict[str, list[Provision]] = {}
    for (
        docfile,
        source,
        doc,
        pid,
        path,
        kind,
        heading,
        legacy_file,
        legacy,
        text,
        markers,
        refs,
    ) in PROVISIONS:
        ms = []
        for mid, mkind, mtext, mrefs in markers:
            start = text.index(mtext)
            ms.append(
                ExceptionMarker(
                    marker_id=mid,
                    kind=mkind,
                    span=(start, start + len(mtext)),
                    text=mtext,
                    refs=mrefs,
                )
            )
        prov = Provision(
            id=pid,
            source=source,
            doc=doc,
            path=path,
            kind=kind,
            heading=heading,
            text=text,
            sha256=text_sha256(text),
            source_url=None,
            as_of=AS_OF,
            retrieved_at=None,
            licence="fixture-paraphrase",
            store_text=True,
            exception_markers=ms,
            refs=refs,
            fixture_note=NOTE.format(file=legacy_file, legacy=legacy),
        )
        files.setdefault(docfile, []).append(prov)
    return files


def main() -> None:
    for docfile, provs in build().items():
        root = PACK_PARAPHRASE if docfile.startswith("fca-handbook/") else ROOT
        write_jsonl(root / f"{docfile}.jsonl", provs)
        print(f"wrote {root / docfile}.jsonl ({len(provs)} provisions)")


if __name__ == "__main__":
    main()
