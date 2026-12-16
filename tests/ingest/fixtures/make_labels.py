# ruff: noqa: E501
"""Build tests/ingest/fixtures/labels.jsonl from hand labels (decided by reading each text).

Each entry: provision id -> (exemption?, [(kind, anchor), ...], note). Anchors are the trigger
phrase (or, for long clauses, the clause) exactly as it appears; occurrence 1 unless given as
(kind, anchor, n).

Labelling rule (v2; v1 entries were relabelled to it, see V1_OVERRIDES):

* clause carve-out: any phrase that narrows, disapplies, overrides, preserves against, or conditions
  the application of this or another provision: unless, except / with the exception of / does not
  include, other than, subject to (as a proviso, not descriptively), notwithstanding / despite,
  by way of derogation from, without prejudice to / shall not be affected, provided that / only if /
  so long as / so far as relevant, save, does not apply / is not required / need not / shall not be
  subject to, Member State options to disapply or relax, transitional and grandfathering clauses tied
  to a date (before / until / on or after <date>, may continue to, shall apply from <date>), and
  reasonable-belief / knowledge qualifiers ("or the issuer reasonably believes", "believes on
  reasonable grounds", "in the exercise of reasonable care could not have known"). Not carve-outs:
  ordinary conditions ("If the issuer is ..."), alternatives, deadlines ("by 30 June 2025"),
  descriptive "subject to" / "exempt" / "exemption", warning wording, and a reasonable-basis
  standard that is itself the obligation.
* exemption (provision level): the provision itself states an exemption, exclusion, safe harbour
  or disapplication as its operative content; or it is the top provision carrying an exemption
  heading (section / article); or it is listed under a lead-in that excludes or disapplies ("does
  not apply to any communication which—", "does not include:", "No exemption ... shall be available
  ...:"), at any depth. Conditions, definitions and other paragraphs of an exemption article or
  section are not exemption provisions by inheritance; recitals never are.

Splits: dev (v1 tuning set + v2 purposive), tune (40% of the v2 random sample A),
heldout_v1 (v1 held-out), heldout_a (60% of sample A: scored once against the frozen v2.0
detector, then used for tuning v2.1, so no longer held out), heldout_b (sample B: scored once
against frozen v2.1, then used for tuning v2.2), heldout (sample C, 150 provisions drawn after
v2.2 was frozen and scored once; see draw_sample.py).
"""

import glob
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from draw_sample import draw, draw_b, draw_c, labelled_before_b, v1_ids

ROOT = str(__import__("pathlib").Path(__file__).resolve().parents[3])
L = {
    # --- random sample (seed 20261214), eCFR ---
    "ecfr:17-CFR-230.506(d)(1)(ii)": (
        True,
        [],
        "Rule 506 safe harbour; 'subject to any order' is not a carve-out",
    ),
    "ecfr:17-CFR-230.144(g)": (True, [], "Rule 144 safe harbour; 'deemed to include' expands"),
    "ecfr:17-CFR-230.501(a)": (False, [], ""),
    "ecfr:17-CFR-230.506(c)(2)(ii)(C)": (True, [], "Rule 506 safe harbour"),
    "ecfr:17-CFR-240.15l-1(b)": (False, [("unless", "Unless otherwise provided")], ""),
    "ecfr:17-CFR-230.144(d)(3)(ix)(B)": (True, [], "Rule 144 safe harbour"),
    "ecfr:17-CFR-230.144(a)(3)(ii)": (
        True,
        [],
        "Rule 144; 'subject to the resale limitations' is descriptive",
    ),
    "ecfr:17-CFR-275.206(4)-1(e)(15)": (False, [], ""),
    "ecfr:17-CFR-230.506(c)(2)(ii)(D)": (True, [], "Rule 506 safe harbour"),
    "ecfr:17-CFR-230.144(f)(2)(ii)": (
        True,
        [("other_than", "other than the broker or dealer")],
        "",
    ),
    "ecfr:17-CFR-275.206(4)-1(d)(2)": (
        False,
        [
            ("other_than", "other than any private fund"),
            ("unless", "unless the advertisement"),
            ("except", "except that"),
        ],
        "",
    ),
    "ecfr:17-CFR-230.506(c)(2)(i)": (True, [], "Rule 506 safe harbour"),
    "ecfr:17-CFR-275.206(4)-1(e)(8)(ii)(A)(2)": (
        True,
        [],
        "condition of an exclusion from 'hypothetical performance' "
        "((e)(8)(ii) 'does not include:')",
    ),
    "ecfr:17-CFR-275.206(4)-1(d)(1)": (
        False,
        [("unless", "unless the advertisement also presents")],
        "",
    ),
    "ecfr:17-CFR-240.15l-1(a)(2)(iii)": (False, [], ""),
    "ecfr:17-CFR-230.506(d)(1)(iv)(C)": (True, [], "Rule 506"),
    "ecfr:17-CFR-230.506(d)(1)(iv)(A)": (True, [], "Rule 506"),
    "ecfr:17-CFR-275.206(4)-1(e)(4)(vi)": (
        True,
        [("cross_ref_exception", "does not include an event described in paragraphs")],
        "definition that excludes",
    ),
    "ecfr:17-CFR-275.206(4)-1(e)(4)(vi)(A)": (True, [], "content of an exclusion"),
    "ecfr:17-CFR-275.206(4)-1(d)(6)(iii)": (
        False,
        [("provided_that", "Provided that"), ("does_not_apply", "need not comply")],
        "",
    ),
    # --- random sample, legislation.gov.uk ---
    "legislation-uk:uksi/2005/1529/article/3(1)(c)": (
        False,
        [],
        "'subject to a marketing arrangement' is descriptive",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/10A(2)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/73B(1)(c)(i)": (True, [], "FPO exemption article"),
    "legislation-uk:uksi/2005/1529/article/37(2)(b)(ii)": (True, [], "FPO exemption article"),
    "legislation-uk:uksi/2005/1529/article/12(4)(b)": (True, [], "FPO exemption article"),
    "legislation-uk:uksi/2005/1529/article/32(3)(b)": (
        True,
        [],
        "warning wording ('may not apply') is content, not a carve-out",
    ),
    "legislation-uk:uksi/2005/1529/article/19(1)(b)": (True, [], "FPO exemption article"),
    "legislation-uk:uksi/2005/1529/article/37(4)(b)": (True, [], "FPO exemption article"),
    "legislation-uk:uksi/2005/1529/article/2(1)[def:units]": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/4/paragraph/21(c)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/10B(1A)(a)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/26F(3)(e)(ii)(ac)": (
        True,
        [],
        "item of the 26F(3) exclusion from 'qualifying cryptoasset'",
    ),
    "legislation-uk:uksi/2005/1529/article/12(1)(a)": (True, [], "FPO exemption article"),
    "legislation-uk:uksi/2005/1529/article/46A(1)(b)": (True, [], "FPO exemption article"),
    "legislation-uk:uksi/2005/1529/schedule/4/paragraph/11": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/42(1)(d)": (True, [], "FPO exemption article"),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/15A(2)(d)(i)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/28[def:contractually-based-investment]": (
        False,
        [("provided_that", "so far as relevant")],
        "'so far as relevant' narrows a limb",
    ),
    "legislation-uk:uksi/2005/1529/article/19(5)(d)": (True, [], "FPO exemption article"),
    "legislation-uk:uksi/2005/1529/article/59(7)(b)": (
        True,
        [],
        "repealed text (dots); FPO exemption article",
    ),
    # --- random sample, EUR-Lex ---
    "eurlex:32023R1114:art79(1)(d)": (False, [], ""),
    "eurlex:32023R1114:art130(1)(f)": (False, [], ""),
    "eurlex:32023R1114:art111(5)(j)": (False, [], ""),
    "eurlex:32023R1114:art138(2)": (False, [], ""),
    "eurlex:32023R1114:art34(5)(j)": (False, [], ""),
    "eurlex:32023R1114:art25(1)(e)": (False, [], ""),
    "eurlex:32023R1114:art120(1)(a)": (False, [], ""),
    "eurlex:32023R1114:art48(1)": (
        False,
        [
            ("unless", "unless that person is the issuer"),
            ("notwithstanding", "Notwithstanding the first subparagraph"),
        ],
        "",
    ),
    "eurlex:32023R1114:art3(1)(23)": (False, [], ""),
    "eurlex:32023R1114:art51(1)(d)": (False, [], ""),
    "eurlex:32023R1114:art63(13)": (False, [], ""),
    "eurlex:32023R1114:art32(5)(b)": (False, [], ""),
    "eurlex:32023R1114:art124(7)": (False, [], ""),
    "eurlex:32023R1114:art128": (
        False,
        [("other_than", "other than those covered by this Regulation")],
        "",
    ),
    "eurlex:32023R1114:art111(5)(e)": (False, [], ""),
    "eurlex:32023R1114:art59(8)": (False, [], ""),
    "eurlex:32023R1114:art113(2)(c)": (False, [], ""),
    "eurlex:32023R1114:art23(1)(a)": (False, [], ""),
    "eurlex:32023R1114:art23(1)": (False, [], ""),
    "eurlex:32023R1114:art30(2)": (False, [], ""),
    # --- purposive sample: provisions a reviewer would expect to carry carve-outs ---
    "ecfr:17-CFR-275.206(4)-1(b)(4)(i)": (
        True,
        [("does_not_apply", "is not required to comply with")],
        "",
    ),
    "ecfr:17-CFR-275.206(4)-1(b)(4)(iii)": (
        True,
        [("does_not_apply", "is not required to comply with")],
        "",
    ),
    "ecfr:17-CFR-240.15c3-5(d)(1)": (
        True,
        [("notwithstanding", "Notwithstanding the foregoing"), ("provided_that", "provided that")],
        "relief allowing allocation of controls",
    ),
    "ecfr:17-CFR-240.15c3-5(f)": (True, [("except", "may exempt from")], "exemptive authority"),
    "ecfr:17-CFR-230.501(a)(5)(i)": (
        False,
        [("cross_ref_exception", "Except as provided in paragraph (a)(5)(ii)")],
        "",
    ),
    "ecfr:17-CFR-230.501(a)(5)(ii)": (
        True,
        [
            ("does_not_apply", "will not apply to any calculation"),
            ("provided_that", "provided that"),
        ],
        "",
    ),
    "ecfr:17-CFR-230.501(e)(2)": (
        False,
        [
            ("except", "If, however,"),
            ("cross_ref_exception", "except to the extent provided in paragraph (e)(1)"),
        ],
        "'If, however,' introduces an exception",
    ),
    "ecfr:17-CFR-230.501(h)": (False, [("except", "except that in the case of a proceeding")], ""),
    "ecfr:17-CFR-230.144(f)(3)": (True, [("does_not_apply", "shall not apply to")], ""),
    "ecfr:17-CFR-230.144(i)(2)": (
        True,
        [
            ("notwithstanding", "Notwithstanding paragraph (i)(1)"),
            ("other_than", "other than Form 8-K reports"),
            ("subject_to", "subject to the requirements of this section"),
        ],
        "",
    ),
    "ecfr:17-CFR-230.506(d)(2)(ii)": (
        True,
        [("subject_to", "without prejudice to any other action")],
        "waiver of disqualification",
    ),
    "ecfr:17-CFR-230.506(a)": (True, [], "safe harbour by deeming"),
    "legislation-uk:ukpga/2000/8/section/21(2)": (
        True,
        [("does_not_apply", "does not apply if")],
        "",
    ),
    "legislation-uk:ukpga/2000/8/section/21(3)": (
        True,
        [("provided_that", "applies only if")],
        "territorial limitation",
    ),
    "legislation-uk:uksi/2005/1529/article/12(1)": (
        True,
        [
            ("subject_to", "Subject to paragraphs (2), (7) and (8)"),
            ("does_not_apply", "does not apply to any communication"),
        ],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/48(1)": (
        True,
        [("does_not_apply", "does not apply to any communication")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/50A(1)": (
        True,
        [],
        "definition inside FPO exemption article",
    ),
    "legislation-uk:uksi/2005/1529/article/62(1)": (
        True,
        [("does_not_apply", "does not apply to any communication")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/19(7)": (
        True,
        [("does_not_apply", "does not apply to any communication")],
        "",
    ),
    "eurlex:32023R1114:art2(4)": (
        True,
        [("does_not_apply", "does not apply to crypto-assets")],
        "",
    ),
    "eurlex:32023R1114:art4(2)": (
        True,
        [
            ("does_not_apply", "shall not apply to any of the following"),
            ("other_than", "other than asset-referenced tokens"),
        ],
        "",
    ),
    "eurlex:32023R1114:art4(5)": (
        True,
        [
            ("does_not_apply", "is not required for providing custody"),
            ("except", "exempt pursuant to paragraph 3"),
            ("unless", "unless:"),
        ],
        "",
    ),
    "eurlex:32023R1114:art16(2)": (True, [("does_not_apply", "shall not apply where")], ""),
    "eurlex:32023R1114:art143(1)": (
        True,
        [("does_not_apply", "shall not apply to offers")],
        "transitional disapplication",
    ),
}

# Held-out sample (seed 777), labelled after the detector was frozen; never used for tuning.
HELDOUT = {
    "ecfr:17-CFR-230.144(e)(1)(ii)": (
        True,
        [],
        "Rule 144; 'or if no such notice is required' is an alternative",
    ),
    "ecfr:17-CFR-275.206(4)-1(a)(1)": (False, [], ""),
    "ecfr:17-CFR-230.501(d)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(7)": (False, [], ""),
    "ecfr:17-CFR-230.144(f)(2)(i)": (True, [], "Rule 144"),
    "ecfr:17-CFR-230.501(a)(8)[note-1]": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(1)(ii)": (
        True,
        [("except", "but does not include"), ("provided_that", "provided that")],
        "definition that excludes",
    ),
    "ecfr:17-CFR-240.15l-1(b)(1)(ii)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(14)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(4)(ii)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/73ZA(2)(a)": (True, [], "FPO exemption article"),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/23(4A)": (
        False,
        [("subject_to", "Subject to sub-paragraph (4B)")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/55(3)(b)": (True, [], "FPO exemption article"),
    "legislation-uk:uksi/2005/1529/article/20A(1)(b)(ii)": (True, [], "FPO exemption article"),
    "legislation-uk:uksi/2005/1529/article/20(3)(c)": (True, [], "FPO exemption article"),
    "legislation-uk:uksi/2005/1529/article/15(1)": (
        True,
        [("does_not_apply", "does not apply to any communication")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/67(1)(a)": (True, [], "FPO exemption article"),
    "legislation-uk:uksi/2005/1529/article/19(4)(a)": (
        True,
        [],
        "'available only to such persons' is the wording of the indication",
    ),
    "legislation-uk:ukpga/2000/8/section/21(2)(b)": (
        True,
        [],
        "item of 'subsection (1) does not apply if—'",
    ),
    "legislation-uk:uksi/2005/1529/schedule/4/paragraph/3(3)": (False, [], ""),
    "eurlex:32023R1114:art113(2)(b)": (False, [], ""),
    "eurlex:32023R1114:art63(10)(a)": (False, [], ""),
    "eurlex:32023R1114:art55": (
        False,
        [
            ("notwithstanding", "By way of derogation from Article 46(2)"),
            ("notwithstanding", "By way of derogation from Article 47(3)"),
        ],
        "",
    ),
    "eurlex:32023R1114:art117(5)": (False, [], ""),
    "eurlex:32023R1114:art51(1)(a)": (False, [], ""),
    "eurlex:32023R1114:art17(8)": (False, [], ""),
    "eurlex:32023R1114:art124(8)": (False, [], ""),
    "eurlex:32023R1114:art131(2)(b)": (False, [], ""),
    "eurlex:32023R1114:art36(10)(d)": (False, [], ""),
    "eurlex:32023R1114:art60(7)(i)": (False, [], ""),
}


# v2 random sample (draw_sample.py, seed 20261215): labelled text-only, before detector output
V2 = {
    "ecfr:17-CFR-230.144(b)(2)": (
        True,
        [],
        "grants the safe harbour ('shall be deemed not to be an underwriter')",
    ),
    "ecfr:17-CFR-230.144(c)(1)": (
        False,
        [],
        "'subject to the reporting requirements' is descriptive",
    ),
    "ecfr:17-CFR-230.144(d)(1)(ii)": (False, [], ""),
    "ecfr:17-CFR-230.144(d)(2)(ii)": (
        True,
        [("other_than", "other than the securities purchased")],
        "item under 'shall not be deemed full payment ... unless'",
    ),
    "ecfr:17-CFR-230.144(d)(3)(iii)": (
        False,
        [
            ("other_than", "other than the payment of further consideration"),
            ("does_not_apply", "shall not be deemed to be the payment"),
        ],
        "",
    ),
    "ecfr:17-CFR-230.144(d)(3)(iv)": (
        False,
        [("except", "except that if the securities were pledged")],
        "",
    ),
    "ecfr:17-CFR-230.144(d)(3)(ix)(A)": (False, [], ""),
    "ecfr:17-CFR-230.144(d)(3)(x)[note-2]": (
        False,
        [("provided_that", "so long as the full purchase price")],
        "",
    ),
    "ecfr:17-CFR-230.144(e)(3)": (False, [], ""),
    "ecfr:17-CFR-230.144(e)(3)(iv)": (
        False,
        [],
        "'or within one year if' is an alternative period",
    ),
    "ecfr:17-CFR-230.144(e)(3)(vii)(B)": (
        True,
        [],
        "item of 'need not be included'; 'an exemption provided by Regulation A' is descriptive",
    ),
    "ecfr:17-CFR-230.144(f)(1)": (False, [], ""),
    "ecfr:17-CFR-230.144(f)(1)(i)": (False, [], ""),
    "ecfr:17-CFR-230.144(f)(1)[note]": (False, [], ""),
    "ecfr:17-CFR-230.144(g)(2)": (False, [], ""),
    "ecfr:17-CFR-230.144(h)(2)": (False, [], ""),
    "ecfr:17-CFR-230.144(i)(1)": (
        True,
        [("does_not_apply", "is not available for the resale")],
        "",
    ),
    "ecfr:17-CFR-230.501(a)(5)(ii)(A)": (
        True,
        [("transitional", "on July 20, 2010")],
        "grandfathered right; item under 'will not apply ... provided that:'",
    ),
    "ecfr:17-CFR-230.501(a)(5)[note-1]": (
        False,
        [
            ("does_not_apply", "need not be held jointly"),
            ("does_not_apply", "does not require that the securities"),
        ],
        "",
    ),
    "ecfr:17-CFR-230.501(a)(9)[note-1]": (False, [], ""),
    "ecfr:17-CFR-230.501(c)": (False, [], "valuation rules, alternatives not carve-outs"),
    "ecfr:17-CFR-230.501[note-1]": (False, [], ""),
    "ecfr:17-CFR-230.506(c)(2)(ii)": (
        True,
        [("provided_that", "provided, however, that the issuer does not have knowledge")],
        "non-exclusive verification safe harbour ('shall be deemed to take reasonable steps')",
    ),
    "ecfr:17-CFR-230.506(c)(2)(ii)(B)(2)": (False, [], ""),
    "ecfr:17-CFR-230.506(c)(2)(ii)(E)": (
        False,
        [("provided_that", "so long as the issuer is not aware")],
        "",
    ),
    "ecfr:17-CFR-230.506(d)(1)": (
        True,
        [("does_not_apply", "No exemption under this section shall be available")],
        "disqualification of the exemption",
    ),
    "ecfr:17-CFR-230.506(d)(1)(iii)(A)": (
        True,
        [],
        "item under 'No exemption ... shall be available'",
    ),
    "ecfr:17-CFR-230.506(d)(2)(iv)": (
        True,
        [("reasonable_belief", "in the exercise of reasonable care, could not have known")],
        "item under '(d)(1) shall not apply:'",
    ),
    "ecfr:17-CFR-230.506(e)[instruction]": (False, [("unless", "unless it has made")], ""),
    "ecfr:17-CFR-240.15c3-5(c)(1)": (False, [], ""),
    "ecfr:17-CFR-240.15c3-5(c)(2)(iii)": (False, [], ""),
    "ecfr:17-CFR-240.15l-1(a)(2)(ii)(A)": (
        False,
        [],
        "'reasonable basis to believe' is the obligation itself",
    ),
    "ecfr:17-CFR-240.15l-1(a)(2)(ii)(B)": (False, [], ""),
    "ecfr:17-CFR-240.15l-1(a)(2)(ii)(C)": (False, [], ""),
    "ecfr:17-CFR-240.15l-1(a)(2)(iii)(C)(1)": (False, [], ""),
    "ecfr:17-CFR-240.15l-1(a)(2)(iii)(C)(2)": (False, [], ""),
    "ecfr:17-CFR-240.15l-1(b)(1)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(a)(3)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(b)(2)(i)": (
        False,
        [],
        "'reasonable basis for believing' is the obligation itself",
    ),
    "ecfr:17-CFR-275.206(4)-1(b)(3)": (
        False,
        [
            ("reasonable_belief", "in the exercise of reasonable care should know"),
            (
                "transitional",
                "This paragraph shall not disqualify any person for any matter(s) that occurred prior to May 4, 2021, if such matter(s) would not have disqualified such person under § 275.206(4)-3(a)(1)(ii) of this chapter, as in effect prior to May 4, 2021",
            ),
        ],
        "named miss: grandfather sentence",
    ),
    "ecfr:17-CFR-275.206(4)-1(b)(4)(iii)(C)": (
        True,
        [],
        "item under 'is not required to comply with:'",
    ),
    "ecfr:17-CFR-275.206(4)-1(d)(3)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(d)(4)(ii)": (
        True,
        [],
        "item under 'may exclude any related portfolios if:'",
    ),
    "ecfr:17-CFR-275.206(4)-1(d)(6)(ii)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(12)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(13)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(17)(iii)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(4)(vi)(B)": (
        True,
        [("provided_that", "provided that")],
        "item under 'does not include'",
    ),
    "ecfr:17-CFR-275.206(4)-1(e)(6)": (False, [], ""),
    "eurlex:32023R1114:art10(4)": (
        False,
        [],
        "'until the right of withdrawal ... has expired' is a duration",
    ),
    "eurlex:32023R1114:art109(3)(b)": (False, [], ""),
    "eurlex:32023R1114:art119(6)(e)": (False, [], ""),
    "eurlex:32023R1114:art122(1)(f)": (False, [], ""),
    "eurlex:32023R1114:art130(3)(d)": (False, [], ""),
    "eurlex:32023R1114:art140(2)(a)": (False, [], ""),
    "eurlex:32023R1114:art17(4)": (
        True,
        [("does_not_apply", "shall not be subject to Articles")],
        "disapplies Articles to credit institutions",
    ),
    "eurlex:32023R1114:art17(5)": (False, [], "'where ...' conditions"),
    "eurlex:32023R1114:art19(4)(a)": (False, [], "warning wording"),
    "eurlex:32023R1114:art2(2)(f)": (True, [], "item under 'This Regulation does not apply to:'"),
    "eurlex:32023R1114:art3(1)(20)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(33)(a)": (
        False,
        [("other_than", "other than asset-referenced tokens")],
        "",
    ),
    "eurlex:32023R1114:art3(1)(38)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(41)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(45)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(51)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(7)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(8)": (False, [], ""),
    "eurlex:32023R1114:art3(2)": (False, [], ""),
    "eurlex:32023R1114:art35(4)": (False, [], ""),
    "eurlex:32023R1114:art36(7)": (False, [], ""),
    "eurlex:32023R1114:art42(1)(e)": (False, [], "'reasonable grounds to suspect' is a criterion"),
    "eurlex:32023R1114:art43(1)(f)": (False, [], ""),
    "eurlex:32023R1114:art5(3)": (
        False,
        [("derogation", "By way of derogation from paragraph 1")],
        "",
    ),
    "eurlex:32023R1114:art6(5)(c)": (False, [], "warning wording"),
    "eurlex:32023R1114:art60(3)(a)": (False, [], ""),
    "eurlex:32023R1114:art62(3)(b)": (False, [], ""),
    "eurlex:32023R1114:art63(10)": (False, [], ""),
    "eurlex:32023R1114:art68(10)(a)": (False, [], ""),
    "eurlex:32023R1114:art73(1)(b)": (
        False,
        [],
        "'does not alter' preserves obligations; not a carve-out",
    ),
    "eurlex:32023R1114:art75(1)(d)": (False, [], ""),
    "eurlex:32023R1114:art79(1)(a)": (False, [], ""),
    "eurlex:32023R1114:art79(1)(b)": (False, [], ""),
    "eurlex:32023R1114:art84(1)(d)": (False, [], ""),
    "eurlex:32023R1114:art88(3)": (
        False,
        [("member_state_option", "Member States may provide")],
        "named miss: Member State option",
    ),
    "eurlex:32023R1114:art95(8)": (False, [], ""),
    "eurlex:32023R1114:rec10": (
        False,
        [
            ("does_not_apply", "should not apply"),
            ("does_not_apply", "Nor should this Regulation apply"),
        ],
        "recitals are never exemption provisions",
    ),
    "eurlex:32023R1114:rec100": (False, [], ""),
    "eurlex:32023R1114:rec101": (False, [], ""),
    "eurlex:32023R1114:rec34": (False, [], ""),
    "eurlex:32023R1114:rec4": (
        False,
        [("other_than", "other than those in respect of anti-money laundering")],
        "', however,' is contrastive here",
    ),
    "eurlex:32023R1114:rec49": (False, [], ""),
    "eurlex:32023R1114:rec67": (False, [("does_not_apply", "are not relevant")], ""),
    "eurlex:32023R1114:rec68": (False, [], ""),
    "eurlex:32023R1114:rec7": (False, [], ""),
    "eurlex:32023R1114:rec79": (False, [("unless", "unless expressly stated otherwise")], ""),
    "eurlex:32023R1114:rec87": (
        False,
        [("does_not_apply", "should not be a crypto-asset service")],
        "'However,' is contrastive here",
    ),
    "legislation-uk:ukpga/2000/8/section/21(14)": (False, [], ""),
    "legislation-uk:ukpga/2000/8/section/21(9)(a)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/16(1)(c)": (
        True,
        [],
        "item under 'does not apply to any communication which'; 'exempt person' is a defined term",
    ),
    "legislation-uk:uksi/2005/1529/article/16(2)(a)": (
        True,
        [],
        "item under a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/17A(2)": (
        False,
        [],
        "conditions paragraph of an exemption article",
    ),
    "legislation-uk:uksi/2005/1529/article/2(1)[def:close-relative]": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/2(1)[def:relevant-investment-activities]": (
        False,
        [],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/20(2)(c)(i)": (
        False,
        [],
        "paragraph of an exemption article; no carve-out of its own",
    ),
    "legislation-uk:uksi/2005/1529/article/22(3)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/28(3)(a)": (False, [], "condition of the exemption"),
    "legislation-uk:uksi/2005/1529/article/28B(1)(b)(iii)": (
        True,
        [],
        "descendant of 'does not apply to any real time communication which—'",
    ),
    "legislation-uk:uksi/2005/1529/article/3(3)(c)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/34(b)": (
        True,
        [],
        "item under 'does not apply to any communication which—'",
    ),
    "legislation-uk:uksi/2005/1529/article/37(4)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/46A(1)(a)": (
        True,
        [],
        "item under a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/46A(3)(b)": (
        True,
        [],
        "item under a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/49(2)(a)(ii)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/50A(6)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/50A(6)(a)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/50A(8)(ba)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/51(1)": (
        True,
        [("does_not_apply", "does not apply to any non-real time communication")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/52(7)(b)": (False, [], "warning wording"),
    "legislation-uk:uksi/2005/1529/article/59(3)(b)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/61(3)(d)": (
        True,
        [],
        "item under 'the exemption in paragraph (2) does not apply if'",
    ),
    "legislation-uk:uksi/2005/1529/article/61[def:customer]": (
        False,
        [("other_than", "other than an individual")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/62(4)(a)(ii)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/64(2)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/67(2)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/68(2)(a)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/69(1)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/7(5)(a)": (
        False,
        [("save_where", "save for details of the recipient's identity")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/73B(3)(b)(iii)": (
        True,
        [],
        "descendant of a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/73F(a)": (True, [], "item under a disapplying lead-in"),
    "legislation-uk:uksi/2005/1529/article/8A": (False, [], "repealed"),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/10BB": (
        False,
        [],
        "'but for article 60O (exempt agreements ...)' widens, not narrows",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/11A(3)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/11A(3)(f)(iv)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/14(2)(b)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/15(1)(d)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/15(2)(a)": (
        True,
        [],
        "item under 'there are excluded from that sub-paragraph'",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/17(2)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/23(4A)(c)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/26E": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/28[def:non-equity-mifid-instrument]": (
        False,
        [],
        "",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/28[def:regulated-sale-and-rent-back-agreement]": (
        False,
        [],
        "",
    ),
    "legislation-uk:uksi/2005/1529/schedule/4/paragraph/16(c)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/4/paragraph/45(a)": (False, [], ""),
    "ecfr:17-CFR-230.144(a)(3)(vii)": (False, [], ""),
    "ecfr:17-CFR-230.144(d)(2)(iii)": (
        True,
        [],
        "item under 'shall not be deemed full payment ... unless'",
    ),
    "ecfr:17-CFR-230.144(d)(3)": (False, [], ""),
    "ecfr:17-CFR-230.144(d)(3)(ii)[note]": (
        False,
        [
            ("other_than", "other than solely securities of the same issuer"),
            ("provided_that", "so long as, in the conversion"),
        ],
        "",
    ),
    "ecfr:17-CFR-230.144(g)(1)": (False, [], ""),
    "ecfr:17-CFR-230.144(g)(4)[note]": (False, [], ""),
    "ecfr:17-CFR-230.144(h)(1)": (False, [], ""),
    "ecfr:17-CFR-230.501(a)(10)(iv)": (False, [], ""),
    "ecfr:17-CFR-230.501(a)(4)": (False, [], ""),
    "ecfr:17-CFR-230.501(a)(5)(ii)(B)": (
        True,
        [],
        "item under 'will not apply ... provided that:'",
    ),
    "ecfr:17-CFR-230.501(f)": (False, [], "'may be deemed' widens"),
    "ecfr:17-CFR-230.501(i)(1)(i)": (True, [], "item under 'except where the purchaser is:'"),
    "ecfr:17-CFR-230.501[note-3]": (False, [], "'does not relieve' preserves the obligation"),
    "ecfr:17-CFR-230.506(d)(1)(i)(C)": (
        True,
        [],
        "item under 'No exemption ... shall be available'",
    ),
    "ecfr:17-CFR-230.506(d)(2)(iv)[instruction]": (False, [("unless", "unless it has made")], ""),
    "ecfr:17-CFR-240.15c3-5(b)": (
        False,
        [
            ("does_not_apply", "shall not be required to comply with this rule"),
            ("cross_ref_exception", "except with regard to paragraph (c)(1)(ii)"),
        ],
        "",
    ),
    "ecfr:17-CFR-240.15c3-5(d)": (False, [], "'that is subject to paragraph (b)' is descriptive"),
    "ecfr:17-CFR-240.15c3-5(e)(1)": (False, [], ""),
    "ecfr:17-CFR-240.15l-1(a)(2)(iv)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(c)(2)(ii)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(c)(2)(iii)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(d)(1)(ii)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(d)(7)": (False, [("unless", "unless:")], ""),
    "ecfr:17-CFR-275.206(4)-1(d)(7)(iv)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(1)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(1)(i)": (
        True,
        [("except", "but does not include")],
        "definition that excludes",
    ),
    "ecfr:17-CFR-275.206(4)-1(e)(1)(i)(C)(1)": (True, [], "descendant of 'does not include:'"),
    "ecfr:17-CFR-275.206(4)-1(e)(1)(i)(C)(2)": (True, [], "descendant of 'does not include:'"),
    "ecfr:17-CFR-275.206(4)-1(e)(2)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(8)": (False, [], ""),
    "eurlex:32023R1114:art103(2)": (False, [("provided_that", "only if all of the following")], ""),
    "eurlex:32023R1114:art104(6)": (False, [], ""),
    "eurlex:32023R1114:art105(1)(a)": (False, [], ""),
    "eurlex:32023R1114:art109(3)(g)": (False, [], ""),
    "eurlex:32023R1114:art110a(4)(b)(iii)": (False, [], ""),
    "eurlex:32023R1114:art115(3)": (False, [], ""),
    "eurlex:32023R1114:art120(1)(d)": (False, [], ""),
    "eurlex:32023R1114:art123(1)(a)": (False, [], ""),
    "eurlex:32023R1114:art130(7)": (False, [], ""),
    "eurlex:32023R1114:art138(4)": (False, [], ""),
    "eurlex:32023R1114:art148(1)": (
        False,
        [],
        "'by 30 December 2024' is a deadline, not transitional",
    ),
    "eurlex:32023R1114:art19(9)": (False, [], ""),
    "eurlex:32023R1114:art26(1)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(16)(h)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(16)(j)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(35)": (False, [], ""),
    "eurlex:32023R1114:art35(6)(b)": (False, [], ""),
    "eurlex:32023R1114:art36(1)(b)": (False, [], ""),
    "eurlex:32023R1114:art59(3)": (
        False,
        [],
        "'shall only provide ... if' is an ordinary condition",
    ),
    "eurlex:32023R1114:art62(2)": (False, [], ""),
    "eurlex:32023R1114:art62(2)(b)": (False, [], ""),
    "eurlex:32023R1114:art63(8)": (False, [], ""),
    "eurlex:32023R1114:art76(1)(c)": (False, [], ""),
    "eurlex:32023R1114:art76(16)": (False, [], ""),
    "eurlex:32023R1114:art8(2)": (
        False,
        [("other_than", "other than asset-referenced tokens")],
        "",
    ),
    "eurlex:32023R1114:art83(3)": (False, [], ""),
    "eurlex:32023R1114:art85(1)": (False, [], ""),
    "eurlex:32023R1114:art94(1)(f)": (False, [], ""),
    "eurlex:32023R1114:art94(5)(a)": (False, [], ""),
    "eurlex:32023R1114:rec106": (False, [], ""),
    "eurlex:32023R1114:rec39": (False, [], ""),
    "eurlex:32023R1114:rec45": (False, [], ""),
    "eurlex:32023R1114:rec82": (False, [("provided_that", "only where they are authorised")], ""),
    "legislation-uk:ukpga/2000/8/section/21(4)": (
        False,
        [],
        "power to specify circumstances; not itself a carve-out",
    ),
    "legislation-uk:uksi/2005/1529/article/18(2)(a)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/18A": (
        True,
        [("does_not_apply", "does not apply to an electronic commerce communication")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/2(1)[def:qualifying-credit]": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/2(1)[def:qualifying-cryptoasset][2]": (
        False,
        [("except", "except that the condition")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/20(2)(c)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/20A(2)(b)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/22(2)(d)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/22(2)(f)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/3(2)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/48(8)": (
        False,
        [("provided_that", "provided in each case that")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/55(3)": (
        False,
        [],
        "'but for' defines excluded activities by reference",
    ),
    "legislation-uk:uksi/2005/1529/article/58(2)(b)": (
        True,
        [],
        "item under a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/59(7)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/60(2)(b)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/63(2)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/72C(2)(e)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/72[def:group-personal-pension-scheme]": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/73J(2)": (
        True,
        [("does_not_apply", "does not apply in the case of a referral")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/73ZB(2)[def:the-register]": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/10B(1)(b)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/10G": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/11A(5)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/15(1)(c)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/23(5)": (False, [], "repealed"),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/26B": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/28[def:regulated-home-purchase-plan]": (
        False,
        [],
        "",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/4(1)(c)": (
        False,
        [("provided_that", "so far as relevant")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/4C(1)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/4C(3)(c)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/6(2)(b)": (
        False,
        [],
        "'since 1st June 1997' is a look-back condition, not a transitional carve-out",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/7(2)(a)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/4/paragraph/5": (False, [], ""),
}

# v2 relabelling of v1 entries under the v2 labelling rule (exemption = the provision itself states
# the exemption, is the top provision under an exemption heading, or is listed under an excluding
# lead-in; new kinds). Only entries whose label changes are listed.
V1_OVERRIDES = {
    # a paragraph whose carve-out is an opening override or derogation clause is not additionally an
    # exemption provision (the clause marker carries it); same rule as the v2 derogation paragraphs
    "ecfr:17-CFR-240.15c3-5(d)(1)": (
        False,
        [("notwithstanding", "Notwithstanding the foregoing"), ("provided_that", "provided that")],
        "relief stated by an opening override",
    ),
    "ecfr:17-CFR-230.144(i)(2)": (
        False,
        [
            ("notwithstanding", "Notwithstanding paragraph (i)(1)"),
            ("other_than", "other than Form 8-K reports"),
            ("subject_to", "subject to the requirements of this section"),
        ],
        "relief stated by an opening override",
    ),
    "ecfr:17-CFR-230.506(d)(1)(ii)": (
        True,
        [],
        "item under 'No exemption ... shall be available'; 'subject to any order' is not a carve-out",
    ),
    "ecfr:17-CFR-230.144(g)": (False, [], "'deemed to include' expands"),
    "ecfr:17-CFR-230.501(a)": (
        False,
        [("reasonable_belief", "or who the issuer reasonably believes")],
        "named miss: reasonable-belief qualifier",
    ),
    "ecfr:17-CFR-230.506(c)(2)(ii)(C)": (False, [], "method within the verification safe harbour"),
    "ecfr:17-CFR-230.506(c)(2)(ii)(D)": (
        False,
        [("transitional", "prior to September 23, 2013")],
        "grandfathered purchasers",
    ),
    "ecfr:17-CFR-230.144(d)(3)(ix)(B)": (False, [], ""),
    "ecfr:17-CFR-230.144(a)(3)(ii)": (
        False,
        [],
        "'subject to the resale limitations' is descriptive",
    ),
    "ecfr:17-CFR-230.144(f)(2)(ii)": (
        False,
        [("other_than", "other than the broker or dealer")],
        "",
    ),
    "ecfr:17-CFR-230.506(c)(2)(i)": (False, [], ""),
    "ecfr:17-CFR-230.506(d)(1)(iv)(C)": (
        True,
        [],
        "item under 'No exemption ... shall be available'",
    ),
    "ecfr:17-CFR-230.506(d)(1)(iv)(A)": (
        True,
        [],
        "item under 'No exemption ... shall be available'",
    ),
    "legislation-uk:uksi/2005/1529/article/73B(1)(c)(i)": (
        True,
        [],
        "descendant of a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/37(2)(b)(ii)": (
        False,
        [],
        "condition of an exemption article",
    ),
    "legislation-uk:uksi/2005/1529/article/12(4)(b)": (
        False,
        [],
        "condition of an exemption article",
    ),
    "legislation-uk:uksi/2005/1529/article/32(3)(b)": (
        False,
        [],
        "warning wording ('may not apply') is content, not a carve-out",
    ),
    "legislation-uk:uksi/2005/1529/article/19(1)(b)": (
        True,
        [],
        "item under a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/37(4)(b)": (
        False,
        [],
        "definition inside an exemption article",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/10B(1A)(a)": (
        False,
        [("transitional", "on or after 31st October 2004")],
        "temporal scope tied to commencement",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/26F(3)(e)(ii)(ac)": (
        True,
        [],
        "descendant of 'does not fall within sub-paragraph (1) if it is—'",
    ),
    "legislation-uk:uksi/2005/1529/article/12(1)(a)": (
        True,
        [],
        "item under a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/46A(1)(b)": (
        True,
        [],
        "item under a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/42(1)(d)": (
        True,
        [],
        "item under a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/19(5)(d)": (
        False,
        [],
        "definition inside an exemption article",
    ),
    "legislation-uk:uksi/2005/1529/article/59(7)(b)": (False, [], "repealed"),
    "ecfr:17-CFR-230.506(d)(2)(ii)": (
        True,
        [("without_prejudice", "without prejudice to any other action")],
        "waiver of disqualification",
    ),
    "legislation-uk:uksi/2005/1529/article/50A(1)": (
        False,
        [],
        "definition inside an exemption article",
    ),
    "eurlex:32023R1114:art143(1)": (
        True,
        [
            ("does_not_apply", "shall not apply to offers"),
            ("transitional", "ended before 30 December 2024"),
        ],
        "transitional disapplication",
    ),
    "ecfr:17-CFR-230.144(e)(1)(ii)": (
        False,
        [],
        "'or if no such notice is required' is an alternative",
    ),
    "ecfr:17-CFR-230.144(f)(2)(i)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/73ZA(2)(a)": (
        True,
        [],
        "item under '(1) does not apply where'",
    ),
    "legislation-uk:uksi/2005/1529/article/55(3)(b)": (
        False,
        [],
        "'but for' defines excluded activities by reference",
    ),
    "legislation-uk:uksi/2005/1529/article/20A(1)(b)(ii)": (
        True,
        [],
        "descendant of a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/20(3)(c)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/67(1)(a)": (
        True,
        [],
        "item under a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/19(4)(a)": (
        False,
        [],
        "'available only to such persons' is the wording of the indication",
    ),
    "eurlex:32023R1114:art55": (
        False,
        [
            ("derogation", "By way of derogation from Article 46(2)"),
            ("derogation", "By way of derogation from Article 47(3)"),
        ],
        "",
    ),
}

# v2 purposive additions (tuning only): the misses pack authors reported and the implicit forms
# listed as hard. Detector output on these was looked at.
PURPOSIVE = {
    "eurlex:32023R1114:art7(2)": (
        False,
        [("without_prejudice", "shall not be affected")],
        "named miss: market soundings saving",
    ),
    "eurlex:32023R1114:art13(5)": (
        False,
        [
            (
                "does_not_apply",
                "the right of withdrawal shall not be exercised after the end of the subscription period",
            )
        ],
        "named miss",
    ),
    "eurlex:32023R1114:art143(3)": (
        False,
        [
            (
                "transitional",
                "Crypto-asset service providers that provided their services in accordance with applicable law before 30 December 2024, may continue to do so until 1 July 2026",
            ),
            (
                "member_state_option",
                "Member States may decide not to apply the transitional regime for crypto-asset service providers provided for in the first subparagraph or to reduce its duration where they consider that their national regulatory framework applicable before 30 December 2024 is less strict than this Regulation",
            ),
        ],
        "named miss; 'By 30 June 2024' is a deadline",
    ),
    "ecfr:17-CFR-230.506(b)(2)(i)": (
        False,
        [("reasonable_belief", "or the issuer reasonably believes")],
        "named miss",
    ),
    "ecfr:17-CFR-230.506(b)(2)(ii)": (
        False,
        [("reasonable_belief", "or the issuer reasonably believes")],
        "named miss",
    ),
    "eurlex:32023R1114:art143(2)": (
        False,
        [
            ("derogation", "By way of derogation from Title II"),
            ("other_than", "other than asset-referenced tokens and e-money tokens"),
            ("transitional", "admitted to trading before 30 December 2024"),
        ],
        "derogation paragraph: the clause marker carries the carve-out",
    ),
    "eurlex:32023R1114:art143(4)": (
        False,
        [
            ("other_than", "other than credit institutions"),
            (
                "transitional",
                "issued asset-referenced tokens in accordance with applicable law before 30 June 2024, may continue to do so",
            ),
            ("provided_that", "provided that they apply for authorisation before 30 July 2024"),
        ],
        "",
    ),
    "eurlex:32023R1114:art143(5)": (
        False,
        [
            (
                "transitional",
                "Credit institutions that issued asset-referenced tokens in accordance with applicable law before 30 June 2024, may continue to do so",
            ),
            (
                "provided_that",
                "provided that they notify their competent authority pursuant to paragraph 1 of that Article before 30 July 2024",
            ),
        ],
        "",
    ),
    "eurlex:32023R1114:art143(6)": (
        False,
        [
            ("derogation", "By way of derogation from Articles 62 and 63"),
            ("member_state_option", "Member States may apply a simplified procedure"),
            (
                "transitional",
                "between 30 December 2024 and 1 July 2026 by entities that on 30 December 2024, were authorised under national law",
            ),
        ],
        "",
    ),
    "eurlex:32023R1114:art48(5)": (
        True,
        [
            ("except", "with the exception of paragraph 7"),
            ("does_not_apply", "shall not apply in respect of e-money tokens"),
        ],
        "'exempt pursuant to' describes the Directive exemption",
    ),
    "eurlex:32023R1114:art49(1)": (
        False,
        [("derogation", "By way of derogation from Article 11 of Directive 2009/110/EC")],
        "",
    ),
    "eurlex:32023R1114:art58(1)": (
        False,
        [("derogation", "By way of derogation from Article 36(9)")],
        "",
    ),
    "eurlex:32023R1114:art102(3)": (
        False,
        [("derogation", "By way of derogation from the first subparagraph")],
        "",
    ),
    "eurlex:32023R1114:art111(1)": (
        False,
        [
            ("without_prejudice", "Without prejudice to any criminal penalties"),
            ("without_prejudice", "without prejudice to the supervisory"),
            ("member_state_option", "Member States may decide not to lay down rules"),
        ],
        "'subject to criminal penalties' is descriptive",
    ),
    "eurlex:32023R1114:art2(6)": (
        False,
        [("without_prejudice", "shall be without prejudice to Regulation")],
        "",
    ),
    "eurlex:32023R1114:art4(7)": (
        False,
        [
            ("other_than", "other than an asset-referenced token", 1),
            ("without_prejudice", "without prejudice to the possible application"),
            ("does_not_apply", "No additional crypto-asset white paper shall be required"),
            ("other_than", "other than an asset-referenced token", 2),
            ("provided_that", "so long as a crypto-asset white paper"),
        ],
        "",
    ),
    "eurlex:32023R1114:art35(3)": (False, [], "discretion to require more; not a carve-out"),
    "eurlex:32023R1114:art85(3)": (
        False,
        [("without_prejudice", "Without prejudice to the responsibilities")],
        "",
    ),
    "eurlex:32023R1114:art97(3)": (
        False,
        [],
        "'excluded from the scope ... pursuant to Article 2(3)' is descriptive",
    ),
    "eurlex:32023R1114:art29(6)": (
        False,
        [("without_prejudice", "does not affect the ability")],
        "",
    ),
    "eurlex:32023R1114:art139(3)": (
        False,
        [("without_prejudice", "shall not affect the validity")],
        "",
    ),
    "eurlex:32023R1114:art114(1)": (
        False,
        [("does_not_apply", "need not be published")],
        "'subject to that decision' is descriptive",
    ),
    "eurlex:32023R1114:art17(2)": (
        True,
        [("does_not_apply", "shall not be required to submit")],
        "",
    ),
    "eurlex:32023R1114:art60(9)": (
        True,
        [("does_not_apply", "shall not be required to submit")],
        "",
    ),
    "eurlex:32023R1114:art149(3)": (
        False,
        [
            ("derogation", "By way of derogation from paragraph 2"),
            ("transitional", "shall apply from 30 June 2024"),
        ],
        "",
    ),
    "eurlex:32023R1114:art56(7)": (
        False,
        [
            ("derogation", "By way of derogation from paragraph 6"),
            ("other_than", "other than the euro"),
            ("does_not_apply", "shall not be transferred to EBA"),
        ],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/19(1)(a)": (
        True,
        [("reasonable_belief", "believes on reasonable grounds")],
        "item under a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/28A(2)(b)": (
        False,
        [("reasonable_belief", "believes on reasonable grounds")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/47(1)": (
        True,
        [
            ("does_not_apply", "does not apply to any communication"),
            ("reasonable_belief", "believes on reasonable grounds"),
        ],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/33(2)": (
        False,
        [("reasonable_belief", "believes on reasonable grounds")],
        "",
    ),
    "ecfr:17-CFR-230.501(i)": (
        False,
        [("reasonable_belief", "or who the issuer reasonably believes")],
        "",
    ),
    "ecfr:17-CFR-275.206(4)-1(c)(2)": (
        False,
        [("reasonable_belief", "or the investment adviser reasonably believes")],
        "",
    ),
    "ecfr:17-CFR-275.206(4)-1(b)(4)(ii)": (
        True,
        [("does_not_apply", "is not required to comply with"), ("provided_that", "provided that")],
        "",
    ),
}
# drawn into the v2 random sample but named by pack authors as known misses: moved to tuning
# --- sample B (seed 20261216, drawn after the v2.1 detector was frozen at commit 1badb5a and
# labelled from text only, before any detector output on it was seen); see draw_sample.py ---
VB = {
    "ecfr:17-CFR-230.144(a)(2)(ii)": (False, [], ""),
    "ecfr:17-CFR-230.144(a)(3)(vi)": (False, [], ""),
    "ecfr:17-CFR-230.144(d)(1)(iii)": (
        False,
        [],
        "'until the full purchase price is paid' is a condition",
    ),
    "ecfr:17-CFR-230.144(d)(2)": (
        True,
        [
            ("does_not_apply", "shall not be deemed full payment"),
            ("unless", "unless the promissory note"),
        ],
        "negative deeming",
    ),
    "ecfr:17-CFR-230.144(d)(3)(ii)": (False, [], ""),
    "ecfr:17-CFR-230.144(d)(3)(ix)(C)": (
        False,
        [("other_than", "other than securities of the predecessor company")],
        "",
    ),
    "ecfr:17-CFR-230.144(d)(3)(viii)": (
        False,
        [("cross_ref_exception", "except as otherwise provided in paragraphs (d)(3)(ii) and (ix)")],
        "",
    ),
    "ecfr:17-CFR-230.144(d)(3)(x)[note-1]": (
        False,
        [
            ("other_than", "other than solely securities of the same issuer"),
            ("provided_that", "so long as the exercise itself was cashless"),
        ],
        "",
    ),
    "ecfr:17-CFR-230.144(e)(3)(vii)(C)": (True, [], "item under 'need not be included'"),
    "ecfr:17-CFR-230.144(f)(1)(iii)(A)": (
        False,
        [("except", "exclusive of an explicitly disclosed markup")],
        "",
    ),
    "ecfr:17-CFR-230.144(f)(1)(iii)(B)": (False, [], ""),
    "ecfr:17-CFR-230.144(f)(3)(ii)": (True, [], "item under 'shall not apply to:'"),
    "ecfr:17-CFR-230.144(g)(3)": (
        False,
        [("provided_that", "Provided, that the foregoing shall not preclude")],
        "",
    ),
    "ecfr:17-CFR-230.144(g)(3)(i)": (True, [], "item under 'the foregoing shall not preclude:'"),
    "ecfr:17-CFR-230.144(g)(3)(ii)[note]": (False, [], ""),
    "ecfr:17-CFR-230.144(g)(3)(iv)": (
        True,
        [("provided_that", "provided that the broker has published")],
        "item under 'shall not preclude:'",
    ),
    "ecfr:17-CFR-230.144(i)(1)(i)(B)(2)": (
        True,
        [],
        "descendant of 'This section is not available for ...:'",
    ),
    "ecfr:17-CFR-230.501(a)(10)[note-1]": (False, [], ""),
    "ecfr:17-CFR-230.501(a)(5)(ii)(C)": (
        True,
        [("other_than", "other than such right"), ("transitional", "on July 20, 2010")],
        "item under 'will not apply ... provided that:'",
    ),
    "ecfr:17-CFR-230.501(b)": (False, [], ""),
    "ecfr:17-CFR-230.501(e)(1)(i)": (True, [], "item under 'shall be excluded:'"),
    "ecfr:17-CFR-230.501(e)(3)[note]": (
        False,
        [],
        "'regardless of the amount of discretion' widens",
    ),
    "ecfr:17-CFR-230.501[note-2]": (False, [], ""),
    "ecfr:17-CFR-230.506(b)(2)(i)[note-1]": (False, [], ""),
    "ecfr:17-CFR-230.506(c)(2)(ii)(B)": (False, [], "method within the verification safe harbour"),
    "ecfr:17-CFR-230.506(c)(2)(ii)[instruction]": (
        False,
        [("does_not_apply", "is not required to use")],
        "",
    ),
    "ecfr:17-CFR-230.506(d)(1)(iii)(A)(2)": (
        True,
        [],
        "descendant of 'No exemption ... shall be available'",
    ),
    "ecfr:17-CFR-230.506(d)(1)(v)(A)": (
        True,
        [],
        "descendant of 'No exemption ... shall be available'",
    ),
    "ecfr:17-CFR-230.506(d)(1)(v)(B)": (
        True,
        [],
        "descendant of 'No exemption ... shall be available'",
    ),
    "ecfr:17-CFR-230.506(d)(3)": (
        True,
        [("does_not_apply", "will be not considered disqualifying")],
        "",
    ),
    "ecfr:17-CFR-230.506(d)(3)(i)": (
        True,
        [],
        "item under 'will be not considered disqualifying if ... not:'",
    ),
    "ecfr:17-CFR-240.15c3-5(c)(2)(ii)": (False, [], ""),
    "ecfr:17-CFR-240.15c3-5(d)(2)": (False, [], "'shall not relieve' preserves the obligation"),
    "ecfr:17-CFR-240.15l-1(a)(2)(i)": (False, [], ""),
    "ecfr:17-CFR-240.15l-1(a)(2)(i)(A)(1)": (False, [], ""),
    "ecfr:17-CFR-240.15l-1(b)(1)(i)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(a)(4)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(a)(7)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(b)(1)(i)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(b)(1)(i)(B)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(b)(2)(ii)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(b)(4)(iii)(B)": (
        True,
        [],
        "item under 'is not required to comply with:'",
    ),
    "ecfr:17-CFR-275.206(4)-1(e)(1)(i)(A)": (True, [], "item under 'does not include:'"),
    "ecfr:17-CFR-275.206(4)-1(e)(11)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(17)(ii)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(4)(i)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(4)(iv)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(5)(i)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(8)(i)": (False, [], "'includes, but is not limited to' widens"),
    "ecfr:17-CFR-275.206(4)-1(e)(8)(ii)(A)(4)": (
        True,
        [],
        "descendant of 'Hypothetical performance does not include:'",
    ),
    "eurlex:32023R1114:art105(2)(d)": (False, [], ""),
    "eurlex:32023R1114:art109(8)": (False, [], "deadline"),
    "eurlex:32023R1114:art110a(5)(c)": (False, [], ""),
    "eurlex:32023R1114:art111(4)": (False, [], ""),
    "eurlex:32023R1114:art119(2)(b)": (False, [], ""),
    "eurlex:32023R1114:art122(2)": (False, [], ""),
    "eurlex:32023R1114:art122(2)(c)": (False, [], ""),
    "eurlex:32023R1114:art124(9)": (False, [], ""),
    "eurlex:32023R1114:art125(2)(a)": (
        False,
        [],
        "ground for refusing a request; not an exclusion list",
    ),
    "eurlex:32023R1114:art140(2)(i)": (False, [], ""),
    "eurlex:32023R1114:art140(2)(l)": (False, [], ""),
    "eurlex:32023R1114:art140(2)(r)": (False, [], ""),
    "eurlex:32023R1114:art140(2)(t)": (False, [], ""),
    "eurlex:32023R1114:art141(k)": (False, [], ""),
    "eurlex:32023R1114:art2(2)(b)": (
        True,
        [("cross_ref_exception", "except for the purposes of Article 47")],
        "item under 'This Regulation does not apply to:'",
    ),
    "eurlex:32023R1114:art24(1)(b)": (False, [], ""),
    "eurlex:32023R1114:art25(1)(d)": (False, [], ""),
    "eurlex:32023R1114:art25(1)(g)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(3)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(31)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(33)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(33)(c)": (
        False,
        [("other_than", "other than asset-referenced tokens")],
        "",
    ),
    "eurlex:32023R1114:art3(1)(37)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(4)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(49)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(5)": (False, [], ""),
    "eurlex:32023R1114:art35(6)(c)(vii)": (False, [], ""),
    "eurlex:32023R1114:art39(2)": (
        False,
        [
            ("other_than", "other than electronic money", 1),
            ("other_than", "other than electronic money", 2),
            ("other_than", "other than electronic money", 3),
        ],
        "",
    ),
    "eurlex:32023R1114:art4(4)": (
        True,
        [
            ("does_not_apply", "shall not apply where"),
            ("other_than", "other than an asset-referenced token"),
        ],
        "disapplies the exemptions",
    ),
    "eurlex:32023R1114:art51(5)": (
        False,
        [],
        "'to the best of the knowledge' is the wording of the statement",
    ),
    "eurlex:32023R1114:art53(2)": (False, [], ""),
    "eurlex:32023R1114:art60(7)(b)(iii)": (False, [], ""),
    "eurlex:32023R1114:art64(1)(d)": (False, [], ""),
    "eurlex:32023R1114:art65(1)(c)": (False, [], ""),
    "eurlex:32023R1114:art67(5)": (False, [], ""),
    "eurlex:32023R1114:art68(7)": (False, [], "'where that is not possible' is an alternative"),
    "eurlex:32023R1114:art72(1)(a)(iv)": (False, [], ""),
    "eurlex:32023R1114:art76(4)": (False, [], ""),
    "eurlex:32023R1114:art8(6)": (
        False,
        [("other_than", "other than asset-referenced tokens")],
        "",
    ),
    "eurlex:32023R1114:art94(3)(d)": (False, [], ""),
    "eurlex:32023R1114:rec104": (
        False,
        [
            ("other_than", "other than the euro"),
            ("does_not_apply", "should not be transferred to EBA"),
        ],
        "",
    ),
    "eurlex:32023R1114:rec22": (
        False,
        [
            ("does_not_apply", "they should not fall within the scope of this Regulation"),
            ("does_not_apply", "they should not fall within the scope of Title II"),
            ("except", "should, however, be covered"),
        ],
        "'however' carves back",
    ),
    "eurlex:32023R1114:rec24": (
        False,
        [
            ("other_than", "other than asset-referenced tokens"),
            ("except", "However, the crypto-asset white paper should not contain"),
        ],
        "",
    ),
    "eurlex:32023R1114:rec25": (False, [], ""),
    "eurlex:32023R1114:rec35": (False, [("other_than", "other than asset-referenced tokens")], ""),
    "eurlex:32023R1114:rec40": (False, [], ""),
    "eurlex:32023R1114:rec73": (False, [], "'despite the potential risks' is descriptive"),
    "eurlex:32023R1114:rec77": (False, [], ""),
    "eurlex:32023R1114:rec88": (
        False,
        [("does_not_apply", "should not be deemed to be a separate offer")],
        "",
    ),
    "eurlex:32023R1114:rec93": (False, [("except", "should not include the validators")], ""),
    "legislation-uk:ukpga/2000/8/section/21(13)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/10(1)(a)": (False, [], "describes the counterparty"),
    "legislation-uk:uksi/2005/1529/article/10(1)(b)": (False, [], "'exempt person' is descriptive"),
    "legislation-uk:uksi/2005/1529/article/12(1)(b)": (
        True,
        [],
        "item under a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/12(4)(c)": (
        False,
        [],
        "condition of an exemption article",
    ),
    "legislation-uk:uksi/2005/1529/article/18(1)": (
        True,
        [
            ("subject_to", "Subject to paragraph (4)"),
            ("does_not_apply", "does not apply to any communication"),
        ],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/2(1)[def:qualifying-cryptoasset]": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/20(1)(a)": (
        True,
        [],
        "item under 'does not apply to any non-real time communication if—'",
    ),
    "legislation-uk:uksi/2005/1529/article/20(4)(b)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/28B(3)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/28B(4)": (
        False,
        [],
        "'but who does not carry on' is a definitional element",
    ),
    "legislation-uk:uksi/2005/1529/article/3(2)(c)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/34(a)": (True, [], "item under a disapplying lead-in"),
    "legislation-uk:uksi/2005/1529/article/40(a)": (True, [], "item under a disapplying lead-in"),
    "legislation-uk:uksi/2005/1529/article/41(1)(c)": (
        True,
        [],
        "item under a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/41(2)(b)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/43(2)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/5": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/50(1)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/50(3)(b)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/50A(7)(b)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/51(1)(a)(iii)": (
        True,
        [],
        "descendant of a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/52(1)": (
        False,
        [],
        "'might reasonably be regarded' is definitional",
    ),
    "legislation-uk:uksi/2005/1529/article/52(3)(b)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/55A(5)": (False, [], "'does not apply' is descriptive"),
    "legislation-uk:uksi/2005/1529/article/58(2)": (
        True,
        [("does_not_apply", "does not apply to any non-real time communication")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/59(6)": (False, [], "interpretive"),
    "legislation-uk:uksi/2005/1529/article/6": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/61(3)(b)": (
        True,
        [],
        "item under 'the exemption ... does not apply if ... relates to—'",
    ),
    "legislation-uk:uksi/2005/1529/article/62(4)(b)(iii)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/68(2)(b)": (False, [], "repealed"),
    "legislation-uk:uksi/2005/1529/article/72A(2)(c)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/72E(2)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/73ZA(1)(a)": (
        True,
        [],
        "item under a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/73ZB(2)[def:registered-service]": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/8(1)(a)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/10H(b)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/10K(b)(i)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/15(2)(c)": (
        True,
        [],
        "item under 'there are excluded from'",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/15A(3)(h)": (
        False,
        [],
        "descriptive 'subject to'",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/16(2)(a)": (
        True,
        [("provided_that", "so far as applicable")],
        "item under 'there are excluded from'",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/21(4)(a)": (
        False,
        [],
        "condition under an 'only apply' lead-in",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/22(1A)(a)": (
        False,
        [],
        "'does not apply' identifies futures; descriptive",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/22(3)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/23(4B)(b)": (
        False,
        [],
        "condition under an 'only applies' lead-in",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/26F(2)(b)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/26F(4)[def:digitally-issued-fiat-currency]": (
        False,
        [],
        "",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/4(1)(aa)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/4C(6)(a)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/4/paragraph/34": (False, [], ""),
}

# --- sample C (seed 20261217, drawn after the v2.2 detector was frozen at commit c4c1ad0 and
# labelled from text only, before any detector output on it was seen); see draw_sample.py ---
VC = {
    "ecfr:17-CFR-230.144(a)(1)": (False, [], ""),
    "ecfr:17-CFR-230.144(a)(2)(iii)": (False, [("other_than", "other than the issuer")], ""),
    "ecfr:17-CFR-230.144(a)(3)(iv)": (False, [], "descriptive 'subject to the conditions'"),
    "ecfr:17-CFR-230.144(b)": (
        False,
        [("subject_to", "Subject to paragraph (i) of this section")],
        "",
    ),
    "ecfr:17-CFR-230.144(b)(1)(i)": (
        True,
        [
            ("does_not_apply", "shall not apply to restricted securities"),
            ("provided_that", "provided a period of one year has elapsed"),
        ],
        "grants the safe harbour ('shall be deemed not to be an underwriter')",
    ),
    "ecfr:17-CFR-230.144(c)[note]": (
        False,
        [
            ("other_than", "other than Form 8-K reports"),
            ("except", "however"),
            ("reasonable_belief", "knows or has reason to believe"),
        ],
        "guidance",
    ),
    "ecfr:17-CFR-230.144(d)(3)(v)": (False, [], ""),
    "ecfr:17-CFR-230.144(d)(3)(vii)[note]": (False, [], "explanatory"),
    "ecfr:17-CFR-230.144(e)(1)(i)": (False, [], ""),
    "ecfr:17-CFR-230.144(e)(2)": (False, [], "'regardless of whether' is descriptive"),
    "ecfr:17-CFR-230.144(e)(3)(ii)": (
        False,
        [],
        "'or within one year if' is an alternative period",
    ),
    "ecfr:17-CFR-230.144(e)(3)(ii)[note]": (
        False,
        [("does_not_apply", "will not be aggregated")],
        "guidance",
    ),
    "ecfr:17-CFR-230.144(e)(3)(v)": (
        False,
        [("provided_that", "Provided, that no limitation on amount shall apply")],
        "",
    ),
    "ecfr:17-CFR-230.144(e)(3)(vii)(A)": (True, [], "item under 'need not be included'"),
    "ecfr:17-CFR-230.144(e)(3)(vii)(D)": (True, [], "item under 'need not be included'"),
    "ecfr:17-CFR-230.144(h)(3)": (
        False,
        [("without_prejudice", "shall be deemed to preclude the Commission")],
        "preserves the Commission's powers",
    ),
    "ecfr:17-CFR-230.144(i)(1)(i)(A)": (
        True,
        [],
        "descendant of 'This section is not available for ...:'",
    ),
    "ecfr:17-CFR-230.144(i)(1)(ii)": (
        True,
        [],
        "item under 'This section is not available for ...:'",
    ),
    "ecfr:17-CFR-230.501(a)(5)(i)(B)": (
        False,
        [
            ("does_not_apply", "shall not be included as a liability"),
            ("except", "except that"),
            ("other_than", "other than as a result of"),
        ],
        "",
    ),
    "ecfr:17-CFR-230.501(e)(1)(iv)": (True, [], "item under 'shall be excluded:'"),
    "ecfr:17-CFR-230.501(g)": (False, [], ""),
    "ecfr:17-CFR-230.506(c)(2)(ii)(C)(1)": (False, [], ""),
    "ecfr:17-CFR-230.506(c)(2)(ii)(C)(2)": (False, [], ""),
    "ecfr:17-CFR-230.506(c)(2)(ii)(C)(3)": (False, [], ""),
    "ecfr:17-CFR-230.506(d)(1)(i)": (True, [], "item under 'No exemption ... shall be available'"),
    "ecfr:17-CFR-230.506(d)(1)(i)(A)": (
        True,
        [],
        "descendant of 'No exemption ... shall be available'",
    ),
    "ecfr:17-CFR-230.506(d)(1)(ii)(B)": (
        True,
        [],
        "descendant of 'No exemption ... shall be available'",
    ),
    "ecfr:17-CFR-230.506(d)(1)(iii)(A)(1)": (
        True,
        [],
        "descendant of 'No exemption ... shall be available'",
    ),
    "ecfr:17-CFR-230.506(d)(1)(iv)": (True, [], "item under 'No exemption ... shall be available'"),
    "ecfr:17-CFR-230.506(d)(1)(vi)": (True, [], "item under 'No exemption ... shall be available'"),
    "ecfr:17-CFR-230.506(d)(1)(vii)": (
        True,
        [],
        "item under 'No exemption ... shall be available'",
    ),
    "ecfr:17-CFR-230.506(d)(1)(viii)": (
        True,
        [],
        "item under 'No exemption ... shall be available'",
    ),
    "ecfr:17-CFR-230.506(d)(2)": (True, [("does_not_apply", "shall not apply")], ""),
    "ecfr:17-CFR-230.506(d)(3)(ii)": (
        True,
        [],
        "item under 'will be not considered disqualifying if ... not:'",
    ),
    "ecfr:17-CFR-240.15c3-5(e)(2)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(b)": (
        False,
        [
            ("unless", "unless the investment adviser complies"),
            ("subject_to", "subject to the exemptions in paragraph (b)(4)"),
        ],
        "",
    ),
    "ecfr:17-CFR-275.206(4)-1(b)(1)(i)(A)": (
        False,
        [("other_than", "other than a current client or investor")],
        "",
    ),
    "ecfr:17-CFR-275.206(4)-1(b)(1)(ii)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(c)(2)(i)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(d)": (False, [], "prohibition lead-in, not an exclusion"),
    "ecfr:17-CFR-275.206(4)-1(d)(7)(i)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(10)(ii)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(10)(ii)(B)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(16)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(4)(iii)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(4)(vi)(B)(2)": (
        True,
        [],
        "condition of an exclusion from 'disqualifying event'",
    ),
    "ecfr:17-CFR-275.206(4)-1(e)(5)": (
        False,
        [("other_than", "other than a current client or investor")],
        "",
    ),
    "ecfr:17-CFR-275.206(4)-1(e)(5)(ii)": (False, [], ""),
    "ecfr:17-CFR-275.206(4)-1(e)(8)(ii)(A)": (
        True,
        [("provided_that", "provided that the investment adviser:")],
        "item under 'does not include:'",
    ),
    "ecfr:17-CFR-275.206(4)-1(e)(8)(ii)(A)(1)": (
        True,
        [],
        "condition of an exclusion from 'hypothetical performance'",
    ),
    "eurlex:32023R1114:art110a(3)": (False, [], "deadline"),
    "eurlex:32023R1114:art12(4)": (False, [], ""),
    "eurlex:32023R1114:art120(1)(b)": (False, [], ""),
    "eurlex:32023R1114:art122(1)(b)": (False, [], ""),
    "eurlex:32023R1114:art131(2)(g)": (False, [], ""),
    "eurlex:32023R1114:art138(1)": (False, [], ""),
    "eurlex:32023R1114:art140(2)(af)": (False, [], ""),
    "eurlex:32023R1114:art149(2)": (
        False,
        [("transitional", "shall apply from 30 December 2024")],
        "",
    ),
    "eurlex:32023R1114:art17(1)(b)": (False, [], "deadline"),
    "eurlex:32023R1114:art17(1)(b)(viii)": (False, [], ""),
    "eurlex:32023R1114:art18(2)(c)": (False, [], ""),
    "eurlex:32023R1114:art18(5)(c)": (False, [], ""),
    "eurlex:32023R1114:art19(1)(b)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(10)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(16)(a)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(16)(b)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(16)(d)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(32)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(35)(b)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(39)": (False, [], ""),
    "eurlex:32023R1114:art3(1)(46)": (False, [], ""),
    "eurlex:32023R1114:art32(1)(d)": (False, [], ""),
    "eurlex:32023R1114:art36(4)(b)": (False, [], ""),
    "eurlex:32023R1114:art37(6)": (False, [], ""),
    "eurlex:32023R1114:art38(5)(b)": (False, [], ""),
    "eurlex:32023R1114:art4(3)(c)": (
        True,
        [],
        "item under 'The obligation to draw up a crypto-asset white paper ... shall not apply to the following offers'",
    ),
    "eurlex:32023R1114:art41(2)": (False, [], ""),
    "eurlex:32023R1114:art48(1)(b)": (False, [], ""),
    "eurlex:32023R1114:art51(1)(f)": (False, [], ""),
    "eurlex:32023R1114:art6(8)": (False, [], ""),
    "eurlex:32023R1114:art60(3)(f)": (False, [], ""),
    "eurlex:32023R1114:art62(2)(k)": (False, [], ""),
    "eurlex:32023R1114:art64(1)": (False, [], ""),
    "eurlex:32023R1114:art67(6)(c)": (False, [], ""),
    "eurlex:32023R1114:art70(3)": (
        False,
        [
            ("other_than", "other than e-money tokens", 1),
            ("other_than", "other than e-money tokens", 2),
        ],
        "",
    ),
    "eurlex:32023R1114:art85(3)(c)": (False, [], ""),
    "eurlex:32023R1114:art87(3)": (False, [], ""),
    "eurlex:32023R1114:art90(2)": (
        False,
        [("reasonable_belief", "knows or ought to know")],
        "knowledge qualifier (as 206(4)-1(b)(3))",
    ),
    "eurlex:32023R1114:art93(2)": (False, [], "organisational option, not a disapplication"),
    "eurlex:32023R1114:art95(4)(c)": (False, [], ""),
    "eurlex:32023R1114:rec105": (False, [], ""),
    "eurlex:32023R1114:rec111": (False, [], ""),
    "eurlex:32023R1114:rec113": (
        False,
        [
            ("other_than", "other than asset-referenced tokens"),
            ("transitional", "issued before the date of application of this Regulation"),
            ("except", "should be exempt from the obligation"),
            ("except", "However, certain obligations should apply"),
        ],
        "",
    ),
    "eurlex:32023R1114:rec42": (False, [], ""),
    "eurlex:32023R1114:rec46": (
        False,
        [
            ("provided_that", "insofar as it obliges"),
            ("other_than", "other than recommendations or opinions"),
        ],
        "', however,' is contrastive",
    ),
    "eurlex:32023R1114:rec47": (False, [], ""),
    "eurlex:32023R1114:rec56": (False, [], ""),
    "eurlex:32023R1114:rec60": (False, [], ""),
    "eurlex:32023R1114:rec8": (False, [], ""),
    "eurlex:32023R1114:rec98": (
        False,
        [
            ("other_than", "other than asset-referenced tokens or e-money tokens"),
            ("does_not_apply", "should not be subject to supervision under this Regulation"),
        ],
        "",
    ),
    "legislation-uk:ukpga/2000/8/section/21(15)": (False, [], ""),
    "legislation-uk:ukpga/2000/8/section/21(2A)": (
        False,
        [("provided_that", "only if the giving of the approval")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/15(1A)(d)": (
        True,
        [],
        "item under 'Paragraph (1) does not apply to any communication ...'",
    ),
    "legislation-uk:uksi/2005/1529/article/17(b)": (True, [], "item under a disapplying lead-in"),
    "legislation-uk:uksi/2005/1529/article/18(2)(b)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/2(1)[def:unsolicited-real-time-communication]": (
        False,
        [],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/20(2)(c)(ii)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/25(2)(b)": (
        False,
        [("provided_that", "provided that the risks relate")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/28A(2)(c)": (
        False,
        [("reasonable_belief", "believes on reasonable grounds")],
        "condition of an exemption",
    ),
    "legislation-uk:uksi/2005/1529/article/30(3)": (
        True,
        [("does_not_apply", "does not apply to any communication")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/41(1)(a)": (
        True,
        [],
        "item under a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/41(3)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/41(3)(a)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/42(2)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/48(1)(a)": (
        True,
        [],
        "item under a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/48(2)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/49(6)(a)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/52(6)(b)": (False, [], "non-exhaustive clarification"),
    "legislation-uk:uksi/2005/1529/article/52(7)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/6(g)": (False, [], "repealed"),
    "legislation-uk:uksi/2005/1529/article/67(2)(a)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/68(1)(a)": (
        True,
        [],
        "item under a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/69(4)(b)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/69[def:relevant-investment]": (
        False,
        [("provided_that", "so far as relating to any investment")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/article/72A(2)(f)(i)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/72C(2)(d)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/article/73B(3)(b)(ii)": (
        True,
        [],
        "descendant of a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/73C(4)(c)": (
        True,
        [],
        "item under 'But a body is not prevented from being ... if ... permits—'",
    ),
    "legislation-uk:uksi/2005/1529/article/73G(1)(b)": (
        True,
        [],
        "item under a disapplying lead-in",
    ),
    "legislation-uk:uksi/2005/1529/article/73J(1)(a)": (
        True,
        [],
        "item under 'does not apply to any communication ... if –'",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/10BAA": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/10BAA(a)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/15A(3)(d)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/16(2)": (
        True,
        [("subject_to", "Subject to sub-paragraph (3)"), ("except", "there are excluded from")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/23A(2)(d)": (
        False,
        [],
        "condition under an 'only applies' lead-in",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/25": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/28[def:agreement-seller]": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/28[def:aifm]": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/28[def:eu-trading-venue]": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/28[def:property]": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/3(3)": (
        False,
        [("other_than", "otherwise than as a debtor or a surety")],
        "",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/4C(2D)(b)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/4C(3)(h)(ii)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/4C(9)[def:credit]": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/4C(9)[def:relevant-person]": (
        False,
        [],
        "",
    ),
    "legislation-uk:uksi/2005/1529/schedule/1/paragraph/7A(2)(c)": (
        True,
        [("subject_to", "subject to paragraph (d)"), ("does_not_apply", "does not apply where")],
        "disapplies (b)(iii)",
    ),
    "legislation-uk:uksi/2005/1529/schedule/3/part/I/paragraph/wrapper1n2(b)(iv)": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/4/paragraph/16": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/4/paragraph/7": (False, [], ""),
    "legislation-uk:uksi/2005/1529/schedule/4/paragraph/9": (False, [], ""),
}

NAMED_MISSES = {"eurlex:32023R1114:art88(3)", "ecfr:17-CFR-275.206(4)-1(b)(3)"}

provs = {}
for f in glob.glob(f"{ROOT}/corpus/*/*.jsonl"):
    with open(f, encoding="utf-8") as fh:
        for line in fh:
            p = json.loads(line)
            provs[p["id"]] = p

split_v2 = draw(v1_ids())
assert set(split_v2) == set(V2), sorted(set(split_v2) ^ set(V2))
items = []
for k, v in L.items():
    items.append((k, V1_OVERRIDES.get(k, v), "dev", "v1"))
for k, v in HELDOUT.items():
    items.append((k, V1_OVERRIDES.get(k, v), "heldout_v1", "v1"))
for k, v in PURPOSIVE.items():
    items.append((k, v, "dev", "v2-purposive"))
for k, v in V2.items():
    split = "tune" if k in NAMED_MISSES else split_v2[k]
    items.append((k, v, "heldout_a" if split == "heldout" else split, "v2-random"))
assert set(draw_b(labelled_before_b())) == set(VB)
for k, v in VB.items():
    items.append((k, v, "heldout_b", "v2-B"))
assert set(draw_c()) == set(VC)
for k, v in VC.items():
    items.append((k, v, "heldout", "v2-C"))
assert len({k for k, *_ in items}) == len(items), "duplicate label"

out = []
bad = 0
for pid, (ex, cos, note), split, sample in items:
    p = provs.get(pid)
    if p is None:
        print("MISSING", pid)
        bad += 1
        continue
    labels = []
    for co in cos:
        kind, anchor = co[0], co[1]
        occ = co[2] if len(co) > 2 else 1
        idx = -1
        for _ in range(occ):
            idx = p["text"].find(anchor, idx + 1)
        if idx < 0:
            print("ANCHOR NOT FOUND", pid, anchor)
            bad += 1
            continue
        labels.append(
            {"kind": kind, "anchor": anchor, "occurrence": occ, "span": [idx, idx + len(anchor)]}
        )
    out.append(
        {
            "id": pid,
            "source": p["source"],
            "kind": p["kind"],
            "heading": p["heading"],
            "text": p["text"],
            "sha256": p["sha256"],
            "split": split,
            "sample": sample,
            "exemption": ex,
            "carve_outs": labels,
            "note": note,
        }
    )
with open(f"{ROOT}/tests/ingest/fixtures/labels.jsonl", "w", encoding="utf-8") as fh:
    for e in out:
        fh.write(json.dumps(e, ensure_ascii=False) + "\n")
print(
    len(out),
    "labelled;",
    sum(len(e["carve_outs"]) for e in out),
    "carve-outs;",
    sum(e["exemption"] for e in out),
    "exemption provisions; bad",
    bad,
)
