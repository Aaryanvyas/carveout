import pytest

from carveout.ingest.markers import RefHit, detect_markers


def kinds(text, **kw):
    return [m["kind"] for m in detect_markers(text, provision_id=kw.pop("pid", "t:1"), **kw)]


def one(text, marker_kind, **kw):
    ms = [m for m in detect_markers(text, provision_id="t:1", **kw) if m["kind"] == marker_kind]
    assert ms, f"no {marker_kind} marker in {text!r}: {kinds(text, **kw)}"
    m = ms[0]
    assert text[m["span"][0] : m["span"][1]] == m["text"]
    return m


@pytest.mark.parametrize(
    "text,kind,expect",
    [
        (
            "A person must not communicate unless the firm is authorised.",
            "unless",
            "unless the firm is authorised",
        ),
        (
            "The definition applies, except that a trustee is the issuer.",
            "except",
            "except that a trustee is the issuer",
        ),
        ("This section does not apply to a bank.", "does_not_apply", "does not apply to a bank"),
        (
            "A firm need not comply with paragraph (b).",
            "does_not_apply",
            "need not comply with paragraph (b)",
        ),
        ("Any person other than an individual.", "other_than", "other than an individual"),
        ("Subject to paragraph (2), a firm must act.", "subject_to", "Subject to paragraph (2)"),
        (
            "Notwithstanding paragraph (a), a firm may act.",
            "notwithstanding",
            "Notwithstanding paragraph (a)",
        ),
        (
            "Despite section 21, the communication is lawful.",
            "notwithstanding",
            "Despite section 21",
        ),
        (
            "A firm may rely on it; provided, however, that it keeps records.",
            "provided_that",
            "provided, however, that it keeps records",
        ),
        (
            "The restriction applies save where the client consents.",
            "save_where",
            "save where the client consents",
        ),
        (
            "Subsection (1) applies only if the communication has an effect in the UK.",
            "provided_that",
            "only if the communication has an effect in the UK",
        ),
    ],
)
def test_clause_kinds(text, kind, expect):
    assert one(text, kind)["text"] == expect


def test_cross_ref_exception_needs_a_resolved_ref():
    text = "Except as provided in paragraph (c) of this section, a broker shall not act."
    start = text.index("paragraph (c)")
    hit = RefHit(start, start + len("paragraph (c) of this section"), ("ecfr:17-CFR-1.1(c)",))
    m = one(text, "cross_ref_exception", ref_hits=[hit])
    assert m["refs"] == ["ecfr:17-CFR-1.1(c)"]
    assert m["text"] == "Except as provided in paragraph (c) of this section"
    # without a resolvable reference it is a plain "except"
    assert "except" in kinds(text) and "cross_ref_exception" not in kinds(text)


def test_except_followed_directly_by_ref_is_cross_ref():
    text = "Schedule 2 (except paragraph 26) applies."
    s = text.index("paragraph 26")
    m = one(text, "cross_ref_exception", ref_hits=[RefHit(s, s + 12, ("x:sch2/26",))])
    assert m["refs"] == ["x:sch2/26"]


def test_descriptive_subject_to_is_not_a_marker():
    assert "subject_to" not in kinds("Such person is subject to an order of the Commission.")


@pytest.mark.parametrize(
    "text,kind,headings",
    [
        ("This section does not apply to any communication made to a company.", "rule", []),
        (
            "The financial promotion restriction does not apply to any communication which—",
            "rule",
            [],
        ),
        ("Offers by an issuer shall be exempt from section 5.", "rule", []),
        (
            "Investment professional means a person who is authorised.",
            "definition",
            [
                "Investment professionals",
                "PART IV EXEMPT COMMUNICATIONS: ALL CONTROLLED ACTIVITIES",
            ],
        ),
        ("Advertisement does not include a live oral communication.", "definition", []),
        (
            "A person is not engaged in a distribution if it complies.",
            "rule",
            ["Persons deemed not to be engaged in a distribution"],
        ),
    ],
)
def test_exemption_provisions(text, kind, headings):
    m = one(text, "exemption", kind=kind, headings=headings)
    assert m["span"] == [0, len(text)]


def test_plain_obligation_has_no_markers():
    assert detect_markers("A firm must keep records for five years.", provision_id="t:1") == []


def test_marker_ids_stable_and_position_independent():
    a = detect_markers("A firm must act unless the client objects.", provision_id="p:1")
    b = detect_markers(
        "Each year, a firm must promptly act unless the client objects.", provision_id="p:1"
    )
    assert a[0]["marker_id"] == b[0]["marker_id"]  # text elsewhere in the provision changed
    assert a[0]["span"] != b[0]["span"]
    again = detect_markers("A firm must act unless the client objects.", provision_id="p:1")
    assert again == a
    other = detect_markers("A firm must act unless the client objects.", provision_id="p:2")
    assert other[0]["marker_id"] != a[0]["marker_id"]


def test_marker_ids_unique_for_repeated_text():
    ms = detect_markers("Act unless; and also act unless; then stop.", provision_id="p:1")
    ids = [m["marker_id"] for m in ms]
    assert len(ids) == len(set(ids)) == 2


# -- detector v2 ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text,kind,expect",
    [
        (
            "By way of derogation from paragraph 1, a person may agree in writing.",
            "derogation",
            "By way of derogation from paragraph 1",
        ),
        (
            "This Regulation shall be without prejudice to Regulation (EU) No 1024/2013.",
            "without_prejudice",
            "without prejudice to Regulation (EU) No 1024/2013.",
        ),
        (
            "The ability of the offeror to conduct market soundings shall not be affected.",
            "without_prejudice",
            "shall not be affected",
        ),
        (
            "Providers that provided their services before 30 December 2024, may continue to do so "
            "until 1 July 2026.",
            "transitional",
            "before 30 December 2024, may continue to do so until 1 July 2026.",
        ),
        (
            "This paragraph shall not disqualify any person for any matter(s) that occurred prior "
            "to May 4, 2021.",
            "transitional",
            "prior to May 4, 2021.",
        ),
        (
            "There are no more than, or the issuer reasonably believes that there are no more "
            "than, 35 purchasers.",
            "reasonable_belief",
            "reasonably believes that there are no more than, 35 purchasers",
        ),
        (
            "It is made only to recipients whom the person believes on reasonable grounds to be "
            "investment professionals.",
            "reasonable_belief",
            "believes on reasonable grounds to be investment professionals",
        ),
        (
            "Member States may decide not to apply the transitional regime.",
            "member_state_option",
            "Member States may decide not to apply the transitional regime",
        ),
        (
            "The right of withdrawal shall not be exercised after the end of the period.",
            "does_not_apply",
            "shall not be exercised after the end of the period",
        ),
        (
            "No additional white paper shall be required for any subsequent offer.",
            "does_not_apply",
            "No additional white paper shall be required for any subsequent offer",
        ),
        (
            "An investment falls within this paragraph if provided in each case that it is listed.",
            "provided_that",
            "provided in each case that it is listed",
        ),
    ],
)
def test_v2_clause_kinds(text, kind, expect):
    assert one(text, kind)["text"] == expect
    assert len([m for m in detect_markers(text, provision_id="t:1") if m["kind"] == kind]) == 1


@pytest.mark.parametrize(
    "text",
    [
        "The issuer has been subject to the reporting requirements of section 13 for 90 days.",
        "The communication is made by an exempt person.",
        "Such crypto-assets shall be subject to that decision of the authority.",
        "Member States may require issuers to hold more own funds.",
        "ESMA shall submit the draft standards to the Commission by 30 June 2024.",
        "Holders may continue the review as long as the tokens are held by the public.",
        "The inquiry should include, but not necessarily be limited to, the following matters.",
        "Disclosure does not relieve the representative of his obligation.",
    ],
)
def test_v2_descriptive_uses_are_not_markers(text):
    assert detect_markers(text, provision_id="t:1") == [], kinds(text)


def test_exemption_heading_marks_the_owner_only():
    part = "PART IV EXEMPT COMMUNICATIONS: ALL CONTROLLED ACTIVITIES"
    heads = ["Investment professionals", part]
    # the article's top provision owns the Part heading (no parent provision)
    assert "exemption" in kinds("", headings=heads, inherited_headings=[])
    # a condition paragraph shares the heading with its parent article: no heading flood
    para = "The conditions are that the communication is accompanied by an indication."
    assert "exemption" not in kinds(para, headings=heads, inherited_headings=heads)
    # ... unless its own text states the carve-out
    own = "The financial promotion restriction does not apply to any communication which—"
    assert "exemption" in kinds(own, headings=heads, inherited_headings=heads)
    # interpretation headings of an exemptions Part are not exemptions
    interp = ["Interpretation: real time communications", "PART III Exemptions: Interpretation"]
    assert "exemption" not in kinds("x", headings=interp, inherited_headings=[])


def test_marker_ids_survive_reclassification():
    # the v1 detector called this 'notwithstanding'; the id depends only on the text
    text = "By way of derogation from Article 46(2), the date shall be six months."
    (m,) = detect_markers(text, provision_id="eurlex:x:art55")
    from carveout.ingest.normalize import short_hash

    assert m["kind"] == "derogation"
    assert m["marker_id"] == "m" + short_hash("eurlex:x:art55", m["text"])
