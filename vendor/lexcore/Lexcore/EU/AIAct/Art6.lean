import Lexcore.Theorems
import Lexcore.Observation
import Lexcore.Corpus.Eurlex.Celex32024R1689

/-!
# EU: AI Act (Regulation (EU) 2024/1689), Article 6(2)-(3) and Annex III point 5(b)-(c): high-risk AI in credit and insurance

Source: `corpus/eurlex/32024R1689.jsonl` (EUR-Lex via Cellar, consolidated version
02024R1689-20260727, reuse under Commission Decision 2011/833/EU). Every provision used below is
a generated, pinned `Lexcore.Corpus.Eurlex.Celex32024R1689` definition; `citations` pins their
hashes. The consolidated text is documentation; the Official Journal texts are authentic.

## What is formalised

Whether an AI system is **high-risk** under Art 6(2) because it falls in Annex III point 5(b)
(creditworthiness or credit scoring of natural persons, except financial-fraud detection) or
5(c) (risk assessment and pricing for natural persons in life and health insurance), with the
Art 6(3) derogation and its profiling override, from the date Art 113(c)(i) sets.

A rule that *fires* here means **the system is high-risk**, so the Chapter III obligations attach;
it is a classification, not a breach. The verdicts therefore read: `violation` = high-risk;
`compliant` = not high-risk under these points; `escalate` = depends on unknown facts;
`notApplicable` is not used. The rule is one point of Annex III; a system that is not high-risk
under 5(b)-(c) may still be high-risk under another point or under Art 6(1).

## What is not formalised

* The other points of Annex III and Art 6(1) with Annex I.
* The high-risk obligations themselves (Articles 8 to 49) and the provider's duty to document a
  derogation (Art 6(4)), which is a separate obligation.
* The definition of an AI system (Art 3(1)): an input fact.

## Theorems

* `before_application_never_high_risk`: before 2 December 2027 the rule never fires.
* `profiling_defeats_derogation`: a system that profiles natural persons never gets Art 6(3).
* `fraud_detection_not_5b`: a fraud-detection system is not caught by point 5(b) alone.
* `compliant_has_known_basis`, `nothing_known_escalates`, `compliant_stable`: fail closed.
* `citations_pinned`, `rule_cites_only_pinned`, `observations_ok`: provenance.

No legal review: this is a reading of the text, recorded with its observations.
-/

namespace Lexcore.EU.AIAct.Art6

open Lexcore
open Lexcore.Corpus.Eurlex

/-! ## Pinned citations -/

@[citations] def citations : List Pin := [
  pin Celex32024R1689.art3_1 "c10c2da20e20ca9e48d566f676f466519241d24f6657f33bf647753a76fc005d",
  pin Celex32024R1689.art6_2 "17f500c4676631b568780fc06be89fbdff5a927b58c7333b74274f9c36609cc8",
  pin Celex32024R1689.art6_3 "9a1bfe2a7d09a7b0424ea8ec6c109053ceaecf70c6985376d0f560c5cdb5afad",
  pin Celex32024R1689.art6_3_a "62a9dcdfb8518508765fb7c2f92ac0f76c02b6da8074248a7dbc5e5ee285decc",
  pin Celex32024R1689.art6_3_b "229c4c7bf0486f41e55ea5a7888ae74cdb4f8a0637022189d4008763714bcd88",
  pin Celex32024R1689.art6_3_c "7d5986b4a88fc8a7d4d61c54b18c83c3c259f3998800846a88d8a836738b7625",
  pin Celex32024R1689.art6_3_d "662819335952e3d2f45dc194f7c7197a5cbd0da1974b5686051a154405b7a8e8",
  pin Celex32024R1689.art6_4 "96425693b48c2de1bc37212b0d18a9a945fcd23f0a6e83b849771a9094eeb74d",
  pin Celex32024R1689.art113_c "f4df3a331ff3cfedeee8a028ffcfe929ea2b50dd93acce7fbb11dbda5ef21eaf",
  pin Celex32024R1689.art113_c_i "2d54280e9ba1096cf4d3f30634c29fd049b81962349b412d66fc5b448d2a8f38",
  pin Celex32024R1689.anxIII "5240ae49a099ee7bd347efe4cfab1a163ef7ff24fb8ec3b254568eff4ef90c1a",
  pin Celex32024R1689.anxIII_5_b "dd63c3122d92d0ac6d19fbe4ce24105b58ab89a5bac9c670a8f8aac705b92f2d",
  pin Celex32024R1689.anxIII_5_c "0b0d0711c963f6eaed622b5dc9e277ee9c74d45af1f2594f08dadafe20473dc0"
]

/-! ## Facts -/

/-- The system is an AI system (Art 3(1)). -/
def isAiSystem : Nat := 0
/-- It is intended to be used to evaluate the creditworthiness of natural persons or establish
their credit score (Annex III 5(b)). -/
def creditworthiness : Nat := 1
/-- It is used for the purpose of detecting financial fraud (Annex III 5(b) exception). -/
def fraudDetection : Nat := 2
/-- It is intended to be used for risk assessment and pricing in relation to natural persons in
life and health insurance (Annex III 5(c)). -/
def lifeHealthPricing : Nat := 3
/-- It is intended to perform a narrow procedural task (Art 6(3)(a)). -/
def narrowProcedural : Nat := 4
/-- It is intended to improve the result of a previously completed human activity (Art 6(3)(b)). -/
def improvesHumanResult : Nat := 5
/-- It is intended to detect decision-making patterns or deviations without replacing or
influencing the human assessment absent proper human review (Art 6(3)(c)). -/
def detectsPatterns : Nat := 6
/-- It is intended to perform a preparatory task to an Annex III assessment (Art 6(3)(d)). -/
def preparatoryTask : Nat := 7
/-- It performs profiling of natural persons (Art 6(3) third subparagraph). -/
def profiling : Nat := 8
/-- The date of the assessment, as `YYYYMMDD`. -/
def dateYmd : Nat := 9

def facts : List FactDecl := [
  ⟨"system.is_ai_system", .bool⟩, ⟨"use.creditworthiness_natural_persons", .bool⟩,
  ⟨"use.financial_fraud_detection", .bool⟩, ⟨"use.life_health_insurance_pricing", .bool⟩,
  ⟨"art6_3.narrow_procedural_task", .bool⟩, ⟨"art6_3.improves_completed_human_activity", .bool⟩,
  ⟨"art6_3.detects_decision_patterns", .bool⟩, ⟨"art6_3.preparatory_task", .bool⟩,
  ⟨"system.profiles_natural_persons", .bool⟩, ⟨"assessment.date_ymd", .int⟩]

def holds (f : Nat) : Cond := .bool f true
def fails (f : Nat) : Cond := .bool f false

/-- 2 December 2027, as `YYYYMMDD` (Art 113(c)(i)). -/
def applicationDate : Int := 20271202

/-! ## The classification -/

def applies : Cond := .all [holds isAiSystem, .cmp .ge dateYmd applicationDate]

/-- Annex III point 5(b) (less its fraud-detection exception) or point 5(c). -/
def listed : Cond := .any [.all [holds creditworthiness, fails fraudDetection], holds lifeHealthPricing]

/-- Art 6(3): one of the conditions (a)-(d) is fulfilled and the system does not profile. -/
def derogation : Exception where
  id := "art6-3-derogation"
  status := .encoded
  «when» := some (.all [
    .any [holds narrowProcedural, holds improvesHumanResult, holds detectsPatterns,
      holds preparatoryTask],
    fails profiling])
  cites := [Celex32024R1689.art6_3.id, Celex32024R1689.art6_3_a.id, Celex32024R1689.art6_3_b.id,
    Celex32024R1689.art6_3_c.id, Celex32024R1689.art6_3_d.id]

def highRisk : Rule where
  id := "eu.aiact.art6.2.annex-iii-5"
  title := "High-risk AI system: Annex III point 5(b) or 5(c)"
  cites := [Celex32024R1689.art6_2.id, Celex32024R1689.anxIII.id, Celex32024R1689.anxIII_5_b.id,
    Celex32024R1689.anxIII_5_c.id, Celex32024R1689.art113_c.id, Celex32024R1689.art113_c_i.id]
  status := .draft
  applies := applies
  violated := listed
  exceptions := [derogation]

def pack : Pack where
  id := "eu-aiact-art6-annex-iii-5"
  facts := facts
  requireApproved := false
  rules := [highRisk]

/-! ## Observations -/

@[observation] def obsMeaning : Observation where
  id := "eu.aiact.art6.classification-not-breach"
  kind := .scope
  provision := Celex32024R1689.art6_2
  sha256 := "17f500c4676631b568780fc06be89fbdff5a927b58c7333b74274f9c36609cc8"
  quote := "AI systems referred to in Annex III shall be considered to be high-risk."
  interpretation := "Art 6(2) classifies; it imposes no duty itself. The rule fires when the system is high-risk, so `violation` means \"high-risk\" and `compliant` means \"not high-risk under Annex III points 5(b)-(c)\". Only those two points are modelled."
  alternatives := [
    { reading := "Model a duty (for example the Article 9 risk-management system) and fire when it is missing."
      rejectedBecause := "Those duties are in Articles 8 to 49; this module formalises the classification they depend on." }]
  effect := "Rule `highRisk`; its verdicts are read as a classification."
  affects := [``highRisk, ``listed]

@[observation] def obsAiSystem : Observation where
  id := "eu.aiact.art6.ai-system"
  kind := .definitionDependency
  provision := Celex32024R1689.art3_1
  sha256 := "c10c2da20e20ca9e48d566f676f466519241d24f6657f33bf647753a76fc005d"
  quote := "infers, from the input it receives, how to generate outputs such as predictions, content, recommendations, or decisions"
  interpretation := "Whether the system is an AI system under Art 3(1) is an input fact. A conventional scorecard that does not infer from its input how to generate outputs is not one, but that question is decided outside the model (the Commission's guidelines on the definition are not in the corpus)."
  alternatives := [
    { reading := "Treat every credit-scoring model as an AI system."
      rejectedBecause := "Art 3(1) requires a machine-based system that infers how to generate outputs; rules fixed entirely by humans may not meet it." }]
  effect := "Fact `isAiSystem` (index 0), part of `applies`."
  affects := [``isAiSystem, ``applies]

@[observation] def obs5b : Observation where
  id := "eu.aiact.art6.annex-iii-5b"
  kind := .carveOut
  provision := Celex32024R1689.anxIII_5_b
  sha256 := "dd63c3122d92d0ac6d19fbe4ce24105b58ab89a5bac9c670a8f8aac705b92f2d"
  quote := "with the exception of AI systems used for the purpose of detecting financial fraud"
  interpretation := "Point 5(b) lists systems intended to evaluate the creditworthiness of natural persons or establish their credit score, except systems used to detect financial fraud. The exception belongs to point 5(b) only, so it is part of the listing condition, not an exception to the whole rule: a fraud-detection system can still be listed under 5(c)."
  alternatives := [
    { reading := "The fraud exception applies only when fraud detection is the system's sole purpose."
      rejectedBecause := "The text says \"used for the purpose of\", not \"solely\". A dual-purpose system that also scores creditworthiness is a hard case; the model treats `fraudDetection` true as taking it out of 5(b), and flags this for legal review." },
    { reading := "Encode the exception as a rule-level exception."
      rejectedBecause := "That would also disapply point 5(c), which the exception does not qualify." }]
  effect := "`listed` = any [all [creditworthiness, not fraudDetection], lifeHealthPricing]."
  affects := [``creditworthiness, ``fraudDetection, ``listed]

@[observation] def obs5c : Observation where
  id := "eu.aiact.art6.annex-iii-5c"
  kind := .scope
  provision := Celex32024R1689.anxIII_5_c
  sha256 := "0b0d0711c963f6eaed622b5dc9e277ee9c74d45af1f2594f08dadafe20473dc0"
  quote := "AI systems intended to be used for risk assessment and pricing in relation to natural persons in the case of life and health insurance;"
  interpretation := "Point 5(c) is one input fact. \"Risk assessment and pricing\" is read as either risk assessment or pricing for life or health insurance of natural persons."
  alternatives := [
    { reading := "Both risk assessment and pricing are required (a system that only prices is not listed)."
      rejectedBecause := "The conjunction names the activities covered rather than requiring one system to do both; the narrower reading would let a pricing engine fed by another system's risk assessment escape. Flagged for legal review." }]
  effect := "Fact `lifeHealthPricing` (index 3)."
  affects := [``lifeHealthPricing, ``listed]

@[observation] def obsDerogation : Observation where
  id := "eu.aiact.art6.derogation-conditions"
  kind := .ambiguity
  provision := Celex32024R1689.art6_3
  sha256 := "9a1bfe2a7d09a7b0424ea8ec6c109053ceaecf70c6985376d0f560c5cdb5afad"
  quote := "The first subparagraph shall apply where any of the following conditions is fulfilled:"
  interpretation := "The derogation applies when any of conditions (a)-(d) is fulfilled: the conditions are read as the cases in which the system \"does not pose a significant risk of harm\" for the first subparagraph. There is no separate significant-risk fact."
  alternatives := [
    { reading := "The derogation needs both a condition in (a)-(d) and a separate finding that the system poses no significant risk of harm."
      rejectedBecause := "The second subparagraph says when the first \"shall apply\"; reading in a second, cumulative test would make the listed conditions necessary but not sufficient, which the words do not say. This is the main reading to confirm with a lawyer: the stricter reading would make more systems high-risk." }]
  effect := "Exception `derogation`: any [(a), (b), (c), (d)] and not profiling."
  affects := [``derogation, ``narrowProcedural, ``improvesHumanResult, ``detectsPatterns,
    ``preparatoryTask]

@[observation] def obsProfiling : Observation where
  id := "eu.aiact.art6.profiling-override"
  kind := .carveOut
  provision := Celex32024R1689.art6_3
  sha256 := "9a1bfe2a7d09a7b0424ea8ec6c109053ceaecf70c6985376d0f560c5cdb5afad"
  quote := "Notwithstanding the first subparagraph, an AI system referred to in Annex III shall always be considered to be high-risk where the AI system performs profiling of natural persons."
  interpretation := "Profiling of natural persons defeats the derogation. \"Profiling\" has the GDPR meaning (Art 3(52) refers to Article 4(4) of Regulation (EU) 2016/679); whether the system profiles is an input fact. Credit scoring of natural persons will usually involve profiling."
  alternatives := [
    { reading := "Treat every creditworthiness system as profiling, so 5(b) can never use the derogation."
      rejectedBecause := "Likely in practice, but the text makes it a question of fact (\"where the AI system performs profiling\"); the model keeps it as an input." }]
  effect := "The derogation requires `profiling` to be known false (`profiling_defeats_derogation`)."
  affects := [``profiling, ``derogation]

@[observation] def obsDocumentation : Observation where
  id := "eu.aiact.art6.derogation-documentation"
  kind := .scope
  provision := Celex32024R1689.art6_4
  sha256 := "96425693b48c2de1bc37212b0d18a9a945fcd23f0a6e83b849771a9094eeb74d"
  quote := "A provider who considers that an AI system referred to in Annex III is not high-risk shall document its assessment before that system is placed on the market or put into service."
  interpretation := "The provider's duty to document a derogation, and to register under Art 49(2), is a separate obligation. It is not a condition of the derogation and is not encoded."
  alternatives := [
    { reading := "No documented assessment, no derogation."
      rejectedBecause := "Art 6(4) attaches the duty to a provider \"who considers\" the system not high-risk; the classification in Art 6(3) does not refer to the documentation." }]
  effect := "None on `derogation`."
  affects := [``derogation]

@[observation] def obsApplication : Observation where
  id := "eu.aiact.art6.application-date"
  kind := .temporal
  provision := Celex32024R1689.art113_c_i
  sha256 := "2d54280e9ba1096cf4d3f30634c29fd049b81962349b412d66fc5b448d2a8f38"
  quote := "2 December 2027 as regards AI systems classified as high-risk pursuant to Article 6(2) and Annex III; and"
  interpretation := "In the pinned consolidated text, Chapter III Sections 1 to 3, which include Article 6, apply to Annex III systems from 2 December 2027. Before that date the rule does not apply. The date is the one in the consolidation of 27 July 2026; the OJ amending act is not separately pinned."
  alternatives := [
    { reading := "Classify from the Act's general date of application (2 August 2026) and apply only the obligations later."
      rejectedBecause := "Art 113(c) defers Chapter III Sections 1 to 3 as a whole, and Article 6 is in Section 1." }]
  effect := "`applies` requires `dateYmd` ≥ 20271202."
  affects := [``dateYmd, ``applicationDate, ``applies]

@[observation] def obsGuidelinesExcepted : Observation where
  id := "eu.aiact.art6.art6-5-excepted"
  kind := .scope
  provision := Celex32024R1689.art113_c
  sha256 := "f4df3a331ff3cfedeee8a028ffcfe929ea2b50dd93acce7fbb11dbda5ef21eaf"
  quote := "with the exception of Article 6(5)"
  interpretation := "Art 113(c) excepts Article 6(5) (the Commission's guidelines) from the deferred date. Article 6(5) is a duty of the Commission, not part of the classification rule, and is not formalised; the exception does not change when Article 6(2)-(3) apply."
  effect := "None on the rule."
  affects := [``applies]

def observations : List Observation := [
  obsMeaning, obsAiSystem, obs5b, obs5c, obsDerogation, obsProfiling, obsDocumentation,
  obsApplication,
  obsGuidelinesExcepted]

/-! ## Provenance theorems -/

theorem citations_pinned : allPinned citations = true := by decide

theorem rule_cites_only_pinned :
    citesOnly citations (highRisk.cites ++ highRisk.exceptions.flatMap (·.cites)) = true := by
  decide

theorem observations_ok :
    observations.all Observation.ok = true ∧
      citesOnly citations (observations.map (·.provision.id)) = true := by
  decide +kernel

/-! ## Semantic theorems -/

theorem eval_holds_no {ρ : Env} {f : Nat} : eval ρ (holds f) = .no ↔ ρ.bool f = some false := by
  simp only [holds, eval]
  cases h : ρ.bool f with
  | none => simp [atom]
  | some b => cases b <;> simp [atom, Tri.ofBool]

theorem eval_fails_no {ρ : Env} {f : Nat} : eval ρ (fails f) = .no ↔ ρ.bool f = some true := by
  simp only [fails, eval]
  cases h : ρ.bool f with
  | none => simp [atom]
  | some b => cases b <;> simp [atom, Tri.ofBool]

theorem eval_ge_no {ρ : Env} {f : Nat} {n : Int} :
    eval ρ (.cmp .ge f n) = .no ↔ ∃ k, ρ.int f = some k ∧ k < n := by
  simp only [eval]
  cases h : ρ.int f with
  | none => simp [atom]
  | some k =>
    by_cases hk : k < n
    · have h' : ¬ n ≤ k := Int.not_le.2 hk
      simp [atom, Tri.ofBool, CmpOp.test, h', hk]
    · have h' : n ≤ k := Int.not_lt.1 hk
      simp [atom, Tri.ofBool, CmpOp.test, h', hk]

/-- **Not before 2 December 2027.** Before the application date the rule never fires. -/
theorem before_application_never_high_risk (ρ : Env) (d : Int)
    (hd : ρ.int dateYmd = some d) (h : d < applicationDate) : highRisk.fires ρ = .no := by
  have ha : eval ρ highRisk.applies = .no := by
    simp only [highRisk, applies]
    change evalAll ρ _ = .no
    have : eval ρ (.cmp .ge dateYmd applicationDate) = .no := eval_ge_no.2 ⟨d, hd, h⟩
    simp only [evalAll, this]
    cases eval ρ (holds isAiSystem) <;> rfl
  unfold Rule.fires
  rw [ha]
  rfl

/-- **Profiling defeats the derogation.** -/
theorem profiling_defeats_derogation (ρ : Env) (h : ρ.bool profiling = some true) :
    derogation.value ρ = .no := by
  simp only [derogation, Exception.value]
  change evalAll ρ _ = .no
  have hp : eval ρ (fails profiling) = .no := eval_fails_no.2 h
  simp only [evalAll, hp]
  cases eval ρ (.any _) <;> rfl

/-- **Fraud detection is not 5(b).** A fraud-detection system that is known not to price life
or health insurance is not listed, whatever its credit use. -/
theorem fraud_detection_not_5b (ρ : Env) (h1 : ρ.bool fraudDetection = some true)
    (h2 : ρ.bool lifeHealthPricing = some false) : eval ρ listed = .no := by
  simp only [listed]
  change evalAny ρ _ = .no
  have hf : eval ρ (fails fraudDetection) = .no := eval_fails_no.2 h1
  have hl : eval ρ (holds lifeHealthPricing) = .no := eval_holds_no.2 h2
  have hc : eval ρ (.all [holds creditworthiness, fails fraudDetection]) = .no := by
    change evalAll ρ _ = .no
    simp only [evalAll, hf]
    cases eval ρ (holds creditworthiness) <;> rfl
  simp only [evalAny, hc, hl]
  rfl

/-- The known facts `compliant` (not high-risk) can rest on: not an AI system, before the
application date, not listed, or the derogation. -/
def knownBasis (ρ : Env) : Prop :=
  eval ρ applies = .no ∨ eval ρ listed = .no ∨ derogation.value ρ = .yes

theorem compliant_has_known_basis (ρ : Env) (h : pack.verdict ρ = .compliant) : knownBasis ρ := by
  have hf := compliant_all_rules_no pack ρ h highRisk (by simp [pack])
  unfold Rule.fires at hf
  rcases Tri.and_eq_no.1 hf with hav | hx
  · rcases Tri.and_eq_no.1 hav with ha | hv
    · exact Or.inl ha
    · exact Or.inr (Or.inl hv)
  · have hy := Tri.not_eq_no.1 hx
    simp only [highRisk, anyExc, Tri.or_eq_yes, reduceCtorEq, or_false] at hy
    exact Or.inr (Or.inr hy)

theorem nothing_known_escalates : pack.verdict Env.empty = .escalate := by decide

theorem compliant_stable {ρ ρ' : Env} (h : ρ'.Refines ρ) (hc : pack.verdict ρ = .compliant) :
    pack.verdict ρ' = .compliant :=
  compliant_refine h hc

/-! ## Worked examples -/

/-- A consumer credit-scoring AI in 2028 that profiles applicants: high-risk (`violation`). -/
def exScoring : Env :=
  Env.ofLists [(0, true), (1, true), (2, false), (3, false), (4, false), (5, false), (6, false),
    (7, false), (8, true)] [] [(9, 20280115)]

/-- The same system assessed in December 2026: not yet high-risk (`compliant`). -/
def exScoring2026 : Env :=
  Env.ofLists [(0, true), (1, true), (2, false), (8, true)] [] [(9, 20261216)]

/-- A preparatory data-quality tool for credit files, no profiling: derogation (`compliant`). -/
def exPreparatory : Env :=
  Env.ofLists [(0, true), (1, true), (2, false), (7, true), (8, false)] [] [(9, 20280115)]

/-- A scoring system whose profiling is unknown, preparatory task: `escalate`. -/
def exProfilingUnknown : Env :=
  Env.ofLists [(0, true), (1, true), (2, false), (7, true)] [] [(9, 20280115)]

theorem exScoring_high_risk : pack.verdict exScoring = .violation := by decide
theorem exScoring2026_not_yet : pack.verdict exScoring2026 = .compliant := by decide
theorem exPreparatory_derogation : pack.verdict exPreparatory = .compliant := by decide
theorem exProfilingUnknown_escalate : pack.verdict exProfilingUnknown = .escalate := by decide

end Lexcore.EU.AIAct.Art6
