import CarveoutPack.Pack
import Lexcore.UK.FSMA.S21
import Lexcore.UK.FPO.Investors

/-!
# lexcore bridge for `uk-financial-promotion` (hand-written; checked on every export)

`carveout.lean.export` copies this file to `CarveoutPack/LexcoreBridge.lean` of the pack's Lean
project, next to the generated `CarveoutPack.Pack` and the vendored lexcore library.

lexcore formalises FSMA 2000 s21 in `Lexcore.UK.FSMA.S21` (facts 0-9; its Treasury-order
exemptions, s21(5)/(6), are one input fact, 9) and FPO 2005 arts 48, 50 and 50A in
`Lexcore.UK.FPO.Investors`, whose `pack` is the s21 restriction with the three articles as
further exceptions over facts 10-25. This bridge proves the pack agrees with that combined model.

`toFpo` reads lexcore's facts off this pack's facts:

* Facts 0-8 (s21) map as in `toS21`, with three readings: `communicates` is true (every fact of
  this pack describes a communication the communicator makes or causes, s21(13)); the
  invitation-or-inducement fact is restricted to FPO Sch 1 paras 3-11 (the pack's scope) for
  `inducesInvestmentActivity` and to claims management for `inducesClaimsManagement`; and
  `approvalPermitted` (s21(2A)) is s55NA permission or an s55NB exemption.
* Facts 10-25 (arts 48, 50, 50A) come from the pack's article facts. Where the pack is finer
  than lexcore, the lexcore fact is the pack's conjunction: the belief facts 11 and 24 are the
  pack's statement tests (complies with Sch 5, indicates the status, signed within twelve
  months); fact 12 is `fpo.para8_investments_only` and not a qualifying cryptoasset; fact 16 is
  at most two business days to the written warning; fact 20 is the art 50 statement signed in
  the prescribed terms within twelve months; fact 10 is `comm.form` non-real time or solicited.
  The pack's art 48(1)(b) and 50A(3)(a) reasonable-belief limbs are `marked`, so a belief that
  does not rest on a statement escalates; they count among the other FPO exemptions below.
* Fact 9 (`treasuryOrderExemption`) is every other FPO exemption of the pack: the encoded,
  marked and excluded exceptions after the three s21 ones, without arts 48, 50 and 50A
  (`otherFpo`). So lexcore sees each of the three articles once, through its own facts.

`toS21` is the earlier reading, with all of the pack's FPO exemptions as fact 9; the s21-only
theorems below are stated against it and are kept.

## Theorems

* `fires_eq`: in scope, the pack's one rule and lexcore's s21 rule give the same three-valued
  result on every input (Kleene algebra, `kleene`, after the translation).
* `fpo_value`, `fires_fpo`: on every input, lexcore's FPO rule on `toFpo` is lexcore's s21 rule on
  `toS21`; the three articles' values are the pack's (`art48_value`, `art50_value`,
  `art50A_value`).
* `fires_eq_fpo`: in scope, the pack's rule and lexcore's FPO rule give the same result.
* `agrees`: in scope, the pack without the approval gate gives lexcore's verdict, which is the
  verdict of `Lexcore.UK.FPO.Investors.pack` (`lexcoreVerdict`). `agrees_s21`: the same for
  `Lexcore.UK.FSMA.S21.pack` on `toS21` (`s21Verdict`); `lexcore_fpo_eq_s21` relates the two.
* `lexcore_exempt_implies_pack_exempt`, `fpo_exempt_implies_pack_exempt`: an exemption lexcore
  recognises (`S21.exempt`, or one of arts 48, 50, 50A known to apply, `Investors.fpoExempt`)
  means the pack's rule does not fire.
* `pack_pass_implies_lexcore_compliant`, `pack_pass_has_known_basis`,
  `pack_pass_has_fpo_known_basis`: a pass here is a pass in lexcore, and rests on lexcore's
  `knownBasis` (fail closed), in the s21 model and in the FPO model.
* `lexcore_violation_implies_pack_violation`.

If the pack or lexcore's model changes so that they disagree, `lake build` of this file fails, and
so do the pack's Lean tests and certificates.
-/

namespace CarveoutPack.LexcoreBridge

open Lexcore CarveoutPack

/-- The pack's one rule. -/
abbrev restriction : Rule := R.«uk.fsma.s21.financial_promotion_restriction»

/-- The FPO exemptions: every exception of the rule after the three s21 ones (s21(2)(a), s21(2)(b)
with (2A), s21(3)). `exceptions_split` checks the split. -/
def fpoExceptions : List Exception := restriction.exceptions.drop 3

/-- A three-valued truth value as an optional boolean fact. -/
def toOpt : Tri → Option Bool
  | .yes => some true
  | .no => some false
  | .unknown => none

theorem atom_toOpt (t : Tri) : atom (toOpt t) (· == true) = t := by cases t <;> rfl

/-- The facts of lexcore's `S21` model, read off this pack's facts. -/
def toS21 (ρ : Env) : Env where
  bool f := match f with
    | 0 => some true
    | 1 => ρ.bool F.«comm.in_course_of_business»
    | 2 => toOpt (eval ρ (.all [.enumIn F.«comm.subject_matter»
        [V.«comm.subject_matter».sch1_paras_3_to_11.toNat],
        .bool F.«comm.is_invitation_or_inducement» true]))
    | 3 => toOpt (eval ρ (.all [.enumIn F.«comm.subject_matter»
        [V.«comm.subject_matter».claims_management.toNat],
        .bool F.«comm.is_invitation_or_inducement» true]))
    | 4 => ρ.bool F.«comm.originates_outside_uk»
    | 5 => ρ.bool F.«comm.capable_of_effect_in_uk»
    | 6 => ρ.bool F.«communicator.is_authorised»
    | 7 => ρ.bool F.«approval.content_approved_by_authorised_person»
    | 8 => toOpt (eval ρ (.any [.bool F.«approval.approver_has_s55na_permission» true,
        .bool F.«approval.within_s55nb_exemption» true]))
    | 9 => toOpt (anyExc ρ fpoExceptions)
    | _ => none
  enum _ := none
  int _ := none

/-- lexcore's s21 verdict on the pack's input (all FPO exemptions as the s21(5) input). -/
def s21Verdict (ρ : Env) : Verdict := Lexcore.UK.FSMA.S21.pack.verdict (toS21 ρ)

theorem kleene (C I A P O K F : Tri) :
    Tri.and (Tri.and C I) (Tri.or A (Tri.or P (Tri.or (Tri.and O K.not) F))).not =
      Tri.and (Tri.and (Tri.and I (Tri.or O.not K)) C) (Tri.or A (Tri.or P F)).not := by
  cases C <;> cases I <;> cases A <;> cases P <;> cases O <;> cases K <;> cases F <;> rfl

theorem exceptions_split (ρ : Env) : anyExc ρ restriction.exceptions =
    Tri.or (eval ρ (.bool F.«communicator.is_authorised» true))
      (Tri.or (eval ρ (.all [.bool F.«approval.content_approved_by_authorised_person» true,
          .any [.bool F.«approval.approver_has_s55na_permission» true,
            .bool F.«approval.within_s55nb_exemption» true]]))
        (Tri.or (eval ρ (.all [.bool F.«comm.originates_outside_uk» true,
            .not (.bool F.«comm.capable_of_effect_in_uk» true)]))
          (anyExc ρ fpoExceptions))) := rfl

section
variable (x : Tri)
theorem and_yes' : Tri.and x .yes = x := by cases x <;> rfl
theorem yes_and' : Tri.and .yes x = x := by cases x <;> rfl
theorem or_no' : Tri.or x .no = x := by cases x <;> rfl
theorem no_and' : Tri.and .no x = .no := by cases x <;> rfl
end

theorem atom_false (o : Option Bool) : atom o (· == false) = (atom o (· == true)).not := by
  cases o with
  | none => rfl
  | some b => cases b <;> rfl

open Lexcore.UK.FSMA in
theorem fires_eq (ρ : Env) (h : eval ρ pack.scope = .yes) :
    restriction.fires ρ = S21.restriction.fires (toS21 ρ) := by
  have hsub : eval ρ (.enumIn F.«comm.subject_matter»
      [V.«comm.subject_matter».sch1_paras_3_to_11.toNat]) = .yes := h
  have hcm : eval ρ (.enumIn F.«comm.subject_matter»
      [V.«comm.subject_matter».claims_management.toNat]) = .no := by
    have hs' := hsub
    simp only [eval] at hs' ⊢
    cases hk : ρ.enum F.«comm.subject_matter» with
    | none => rw [hk] at hs'; cases hs'
    | some k =>
      rw [hk] at hs'
      cases k with
      | zero => rfl
      | succ k =>
        exact absurd hs' (by simp [atom, V.«comm.subject_matter».toNat, Tri.ofBool])
  have eInv : eval (toS21 ρ) (S21.holds S21.inducesInvestmentActivity) =
      eval ρ (.bool F.«comm.is_invitation_or_inducement» true) := by
    show atom (toOpt _) _ = _
    rw [atom_toOpt]
    show Tri.and _ (Tri.and _ .yes) = _
    rw [hsub, yes_and', and_yes']
  have eCm : eval (toS21 ρ) (S21.holds S21.inducesClaimsManagement) = .no := by
    show atom (toOpt _) _ = _
    rw [atom_toOpt]
    show Tri.and _ _ = _
    rw [hcm, no_and']
  have eOut : eval (toS21 ρ) (S21.fails S21.originatesOutsideUK) =
      (eval ρ (.bool F.«comm.originates_outside_uk» true)).not := atom_false _
  have ePerm : eval (toS21 ρ) (S21.holds S21.approvalPermitted) =
      eval ρ (.any [.bool F.«approval.approver_has_s55na_permission» true,
        .bool F.«approval.within_s55nb_exemption» true]) := atom_toOpt _
  have eTreas : eval (toS21 ρ) (S21.holds S21.treasuryOrderExemption) = anyExc ρ fpoExceptions :=
    atom_toOpt _
  have eComm : eval (toS21 ρ) (S21.holds S21.communicates) = .yes := rfl
  have eBus : eval (toS21 ρ) (S21.holds S21.inCourseOfBusiness) =
      eval ρ (.bool F.«comm.in_course_of_business» true) := rfl
  have eCap : eval (toS21 ρ) (S21.holds S21.capableOfEffectInUK) =
      eval ρ (.bool F.«comm.capable_of_effect_in_uk» true) := rfl
  have eAuth : eval (toS21 ρ) (S21.holds S21.communicatorAuthorised) =
      eval ρ (.bool F.«communicator.is_authorised» true) := rfl
  have eAppr : eval (toS21 ρ) (S21.holds S21.contentApproved) =
      eval ρ (.bool F.«approval.content_approved_by_authorised_person» true) := rfl
  have lhs : restriction.fires ρ =
      Tri.and (Tri.and (eval ρ (.bool F.«comm.in_course_of_business» true))
      (eval ρ (.bool F.«comm.is_invitation_or_inducement» true)))
      (Tri.or (eval ρ (.bool F.«communicator.is_authorised» true))
        (Tri.or (Tri.and (eval ρ (.bool F.«approval.content_approved_by_authorised_person» true))
            (eval ρ (.any [.bool F.«approval.approver_has_s55na_permission» true,
              .bool F.«approval.within_s55nb_exemption» true])))
          (Tri.or (Tri.and (eval ρ (.bool F.«comm.originates_outside_uk» true))
              (eval ρ (.bool F.«comm.capable_of_effect_in_uk» true)).not)
            (anyExc ρ fpoExceptions)))).not := by
    unfold Rule.fires
    rw [exceptions_split]
    show Tri.and _ (Tri.or _ (Tri.or (Tri.and _ (Tri.and _ .yes))
      (Tri.or (Tri.and _ (Tri.and (Tri.not _) .yes)) _))).not = _
    rw [and_yes', and_yes']
    rfl
  have rhs : S21.restriction.fires (toS21 ρ) =
      Tri.and (Tri.and (Tri.and (eval ρ (.bool F.«comm.is_invitation_or_inducement» true))
          (Tri.or (eval ρ (.bool F.«comm.originates_outside_uk» true)).not
            (eval ρ (.bool F.«comm.capable_of_effect_in_uk» true))))
        (eval ρ (.bool F.«comm.in_course_of_business» true)))
      (Tri.or (eval ρ (.bool F.«communicator.is_authorised» true))
        (Tri.or (Tri.and (eval ρ (.bool F.«approval.content_approved_by_authorised_person» true))
            (eval ρ (.any [.bool F.«approval.approver_has_s55na_permission» true,
              .bool F.«approval.within_s55nb_exemption» true])))
          (anyExc ρ fpoExceptions))).not := by
    conv =>
      lhs
      simp only [Rule.fires, S21.restriction, S21.applies, S21.violated, S21.authorisedPerson,
        S21.approvedContent, S21.treasuryOrder, anyExc, Exception.value, eval, evalAll, evalAny]
    rw [eInv, eCm, eOut, eCap, eComm, eBus, eAuth, eAppr, ePerm, eTreas]
    simp only [or_no', and_yes', yes_and']
  rw [lhs, rhs, kleene]

/-- In scope, the pack without the approval gate gives lexcore's s21 verdict. -/
theorem agrees_s21 (ρ : Env) (h : eval ρ pack.scope = .yes) :
    ({ pack with requireApproved := false }).verdict ρ = s21Verdict ρ := by
  unfold s21Verdict
  rw [verdict_of_scope_yes ({ pack with requireApproved := false }) ρ h,
    verdict_of_scope_yes Lexcore.UK.FSMA.S21.pack (toS21 ρ) rfl]
  simp only [pack, Lexcore.UK.FSMA.S21.pack, List.any_cons, List.any_nil, Pack.binding,
    Pack.blocks, fires_eq ρ h, Bool.not_false, Bool.or_true, Bool.and_true, Bool.false_and,
    Bool.or_false]


/-! ## Arts 48, 50 and 50A through lexcore's FPO module -/

section
variable (a b c : Tri)
theorem and_assoc' : Tri.and (Tri.and a b) c = Tri.and a (Tri.and b c) := by
  cases a <;> cases b <;> cases c <;> rfl
theorem or_assoc' : Tri.or (Tri.or a b) c = Tri.or a (Tri.or b c) := by
  cases a <;> cases b <;> cases c <;> rfl
theorem no_or' : Tri.or .no a = a := by cases a <;> rfl
end

theorem anyExc_append (ρ : Env) (l₁ l₂ : List Exception) :
    anyExc ρ (l₁ ++ l₂) = Tri.or (anyExc ρ l₁) (anyExc ρ l₂) := by
  induction l₁ with
  | nil => exact (no_or' _).symm
  | cons e es ih => simp only [List.cons_append, anyExc, ih, or_assoc']

instance : Inhabited Exception := ⟨{ id := "", status := .excluded }⟩

/-- Art 48, 49, 50 and 50A: four consecutive exceptions of the pack (`fpo_split`, `*_id`). -/
def exc48 : Exception := fpoExceptions[11]!
def exc49 : Exception := fpoExceptions[12]!
def exc50 : Exception := fpoExceptions[13]!
def exc50A : Exception := fpoExceptions[14]!

theorem exc48_id : exc48.id = "fpo-art-48-certified-hnw-individuals" := rfl
theorem exc49_id : exc49.id = "fpo-art-49-hnw-companies" := rfl
theorem exc50_id : exc50.id = "fpo-art-50-certified-sophisticated" := rfl
theorem exc50A_id : exc50A.id = "fpo-art-50a-self-certified-sophisticated" := rfl

theorem fpo_split : fpoExceptions =
    fpoExceptions.take 11 ++ exc48 :: exc49 :: exc50 :: exc50A :: fpoExceptions.drop 15 := rfl

/-- Every FPO exemption of the pack except arts 48, 50 and 50A: lexcore's s21(5) input. -/
def otherFpo : List Exception := fpoExceptions.take 11 ++ exc49 :: fpoExceptions.drop 15

theorem kleene_or (T u v w x D : Tri) :
    Tri.or T (Tri.or u (Tri.or v (Tri.or w (Tri.or x D)))) =
      Tri.or (Tri.or T (Tri.or v D)) (Tri.or u (Tri.or w x)) := by
  cases T <;> cases u <;> cases v <;> cases w <;> cases x <;> cases D <;> rfl

/-- The pack's FPO exemptions are the other ones, or art 48, 50 or 50A. -/
theorem fpo_value (ρ : Env) : anyExc ρ fpoExceptions =
    Tri.or (anyExc ρ otherFpo) (Tri.or (exc48.value ρ) (Tri.or (exc50.value ρ) (exc50A.value ρ))) := by
  conv => lhs; rw [fpo_split]
  simp only [otherFpo, anyExc_append, anyExc]
  exact kleene_or _ _ _ _ _ _

/-- The facts of lexcore's `Lexcore.UK.FPO.Investors` model (s21 facts 0-9, article facts 10-25),
read off this pack's facts. -/
def toFpo (ρ : Env) : Env where
  bool f := match f with
    | 9 => toOpt (anyExc ρ otherFpo)
    | 10 => toOpt (eval ρ (.enumIn F.«comm.form»
        [V.«comm.form».non_real_time.toNat, V.«comm.form».solicited_real_time.toNat]))
    | 11 => toOpt (eval ρ (.all [.bool F.«fpo.a48.statement_complies_sch5_part1» true,
        .bool F.«fpo.a48.statement_indicates_hnw» true,
        .cmp .lt F.«fpo.a48.statement_months_since_signed» 12]))
    | 12 => toOpt (eval ρ (.all [.bool F.«fpo.para8_investments_only» true,
        .not (.bool F.«comm.relates_to_qualifying_cryptoasset» true)]))
    | 13 => ρ.bool F.«fpo.warning.accompanies_communication»
    | 14 => ρ.bool F.«fpo.warning.not_reasonably_practicable»
    | 15 => ρ.bool F.«fpo.warning.oral_warning_at_start»
    | 16 => toOpt (eval ρ (.cmp .le F.«fpo.warning.business_days_to_written_warning» 2))
    | 17 => ρ.bool F.«fpo.a48.indications_present»
    | 18 => ρ.bool F.«fpo.a50.certificate_by_authorised_person»
    | 19 => ρ.bool F.«fpo.a50.certificate_current»
    | 20 => toOpt (eval ρ (.all [.bool F.«fpo.a50.statement_signed_in_prescribed_terms» true,
        .cmp .lt F.«fpo.a50.statement_months_since_signed» 12]))
    | 21 => ρ.bool F.«fpo.a50.invites_engagement_with_certifier»
    | 22 => ρ.bool F.«fpo.a50.relates_only_to_certified_description»
    | 23 => ρ.bool F.«fpo.a50.indications_present»
    | 24 => toOpt (eval ρ (.all [.bool F.«fpo.a50a.statement_complies_sch5_part2» true,
        .bool F.«fpo.a50a.statement_indicates_sophisticated» true,
        .cmp .lt F.«fpo.a50a.statement_months_since_signed» 12]))
    | 25 => ρ.bool F.«fpo.a50a.indications_present»
    | f => (toS21 ρ).bool f
  enum _ := none
  int _ := none

/-- lexcore's verdict on the pack's input: its s21 model with FPO arts 48, 50 and 50A. -/
def lexcoreVerdict (ρ : Env) : Verdict := Lexcore.UK.FPO.Investors.pack.verdict (toFpo ρ)

section
open Lexcore.UK.FPO.Investors
open Lexcore.UK.FSMA.S21 (holds fails)
variable (ρ : Env)

theorem t10 : atom ((toFpo ρ).bool nonRealTimeOrSolicited) (· == true) =
    eval ρ (.enumIn F.«comm.form»
      [V.«comm.form».non_real_time.toNat, V.«comm.form».solicited_real_time.toNat]) :=
  atom_toOpt _
theorem t11 : atom ((toFpo ρ).bool believesHighNetWorth) (· == true) =
    eval ρ (.all [.bool F.«fpo.a48.statement_complies_sch5_part1» true,
      .bool F.«fpo.a48.statement_indicates_hnw» true,
      .cmp .lt F.«fpo.a48.statement_months_since_signed» 12]) := atom_toOpt _
theorem t12 : atom ((toFpo ρ).bool onlyListedInvestments) (· == true) =
    eval ρ (.all [.bool F.«fpo.para8_investments_only» true,
      .not (.bool F.«comm.relates_to_qualifying_cryptoasset» true)]) := atom_toOpt _
theorem t16 : atom ((toFpo ρ).bool writtenWarningSent) (· == true) =
    eval ρ (.cmp .le F.«fpo.warning.business_days_to_written_warning» 2) := atom_toOpt _
theorem t20 : atom ((toFpo ρ).bool signedStatement50) (· == true) =
    eval ρ (.all [.bool F.«fpo.a50.statement_signed_in_prescribed_terms» true,
      .cmp .lt F.«fpo.a50.statement_months_since_signed» 12]) := atom_toOpt _
theorem t21 : atom ((toFpo ρ).bool invitesDealingWithCertifier) (· == false) =
    (atom (ρ.bool F.«fpo.a50.invites_engagement_with_certifier») (· == true)).not :=
  atom_false _
theorem t24 : atom ((toFpo ρ).bool believesSelfCertified) (· == true) =
    eval ρ (.all [.bool F.«fpo.a50a.statement_complies_sch5_part2» true,
      .bool F.«fpo.a50a.statement_indicates_sophisticated» true,
      .cmp .lt F.«fpo.a50a.statement_months_since_signed» 12]) := atom_toOpt _
theorem t13 : (toFpo ρ).bool warningAccompanies = ρ.bool F.«fpo.warning.accompanies_communication» :=
  rfl
theorem t14 : (toFpo ρ).bool warningImpracticable =
    ρ.bool F.«fpo.warning.not_reasonably_practicable» := rfl
theorem t15 : (toFpo ρ).bool oralWarningGiven = ρ.bool F.«fpo.warning.oral_warning_at_start» := rfl
theorem t17 : (toFpo ρ).bool indicationHighNetWorth = ρ.bool F.«fpo.a48.indications_present» := rfl
theorem t18 : (toFpo ρ).bool holdsCertificate =
    ρ.bool F.«fpo.a50.certificate_by_authorised_person» := rfl
theorem t19 : (toFpo ρ).bool certificateCurrent = ρ.bool F.«fpo.a50.certificate_current» := rfl
theorem t22 : (toFpo ρ).bool onlyCertifiedDescription =
    ρ.bool F.«fpo.a50.relates_only_to_certified_description» := rfl
theorem t23 : (toFpo ρ).bool indicationCertified = ρ.bool F.«fpo.a50.indications_present» := rfl
theorem t25 : (toFpo ρ).bool indicationSelfCertified =
    ρ.bool F.«fpo.a50a.indications_present» := rfl

/-- **Art 48.** The pack's art 48 exception is lexcore's `art48` on the translated facts. -/
theorem art48_value : exc48.value ρ = eval (toFpo ρ) art48 := by
  show eval ρ (.all [.enumIn F.«comm.form» [V.«comm.form».non_real_time.toNat,
      V.«comm.form».solicited_real_time.toNat],
    .bool F.«fpo.a48.statement_complies_sch5_part1» true,
    .bool F.«fpo.a48.statement_indicates_hnw» true,
    .cmp .lt F.«fpo.a48.statement_months_since_signed» 12,
    .bool F.«fpo.para8_investments_only» true,
    .not (.bool F.«comm.relates_to_qualifying_cryptoasset» true),
    .any [.bool F.«fpo.warning.accompanies_communication» true,
      .all [.bool F.«fpo.warning.not_reasonably_practicable» true,
        .bool F.«fpo.warning.oral_warning_at_start» true,
        .cmp .le F.«fpo.warning.business_days_to_written_warning» 2]],
    .bool F.«fpo.a48.indications_present» true]) = _
  simp only [art48, warningRequirement, holds, eval, evalAll, evalAny]
  rw [t10, t11, t12, t16, t13, t14, t15, t17]
  simp only [eval, evalAll, and_yes', and_assoc']

/-- **Art 50.** The pack's art 50 exception is lexcore's `art50` on the translated facts. -/
theorem art50_value : exc50.value ρ = eval (toFpo ρ) art50 := by
  show eval ρ (.all [.bool F.«fpo.a50.certificate_by_authorised_person» true,
    .bool F.«fpo.a50.certificate_current» true,
    .bool F.«fpo.a50.statement_signed_in_prescribed_terms» true,
    .cmp .lt F.«fpo.a50.statement_months_since_signed» 12,
    .not (.bool F.«fpo.a50.invites_engagement_with_certifier» true),
    .bool F.«fpo.a50.relates_only_to_certified_description» true,
    .bool F.«fpo.a50.indications_present» true]) = _
  simp only [art50, holds, fails, eval, evalAll]
  rw [t20, t21, t18, t19, t22, t23]
  simp only [eval, evalAll, and_yes', and_assoc']

/-- **Art 50A.** The pack's art 50A exception is lexcore's `art50A` on the translated facts. -/
theorem art50A_value : exc50A.value ρ = eval (toFpo ρ) art50A := by
  show eval ρ (.all [.bool F.«fpo.a50a.statement_complies_sch5_part2» true,
    .bool F.«fpo.a50a.statement_indicates_sophisticated» true,
    .cmp .lt F.«fpo.a50a.statement_months_since_signed» 12,
    .bool F.«fpo.para8_investments_only» true,
    .not (.bool F.«comm.relates_to_qualifying_cryptoasset» true),
    .any [.bool F.«fpo.warning.accompanies_communication» true,
      .all [.bool F.«fpo.warning.not_reasonably_practicable» true,
        .bool F.«fpo.warning.oral_warning_at_start» true,
        .cmp .le F.«fpo.warning.business_days_to_written_warning» 2]],
    .bool F.«fpo.a50a.indications_present» true]) = _
  simp only [art50A, warningRequirement, holds, eval, evalAll, evalAny]
  rw [t24, t12, t16, t13, t14, t15, t25]
  simp only [eval, evalAll, and_yes', and_assoc']

end

open Lexcore.UK.FSMA in
/-- On every input, lexcore's FPO rule on `toFpo` is lexcore's s21 rule on `toS21`: the three
articles, read off the pack's facts, are exactly the part of the s21(5) input that `toS21` took
from the pack's arts 48, 50 and 50A. -/
theorem fires_fpo (ρ : Env) :
    Lexcore.UK.FPO.Investors.restriction.fires (toFpo ρ) = S21.restriction.fires (toS21 ρ) := by
  have hT1 : S21.treasuryOrder.value (toFpo ρ) = anyExc ρ otherFpo := atom_toOpt _
  have hT2 : S21.treasuryOrder.value (toS21 ρ) = anyExc ρ fpoExceptions := atom_toOpt _
  have h48 : Lexcore.UK.FPO.Investors.highNetWorth.value (toFpo ρ) = exc48.value ρ :=
    (art48_value ρ).symm
  have h50 : Lexcore.UK.FPO.Investors.certifiedSophisticated.value (toFpo ρ) = exc50.value ρ :=
    (art50_value ρ).symm
  have h50A : Lexcore.UK.FPO.Investors.selfCertifiedSophisticated.value (toFpo ρ) =
      exc50A.value ρ := (art50A_value ρ).symm
  show Tri.and (Tri.and (eval (toS21 ρ) S21.applies) (eval (toS21 ρ) S21.violated))
      (anyExc (toFpo ρ) ([S21.authorisedPerson, S21.approvedContent, S21.treasuryOrder] ++
        [Lexcore.UK.FPO.Investors.highNetWorth, Lexcore.UK.FPO.Investors.certifiedSophisticated,
          Lexcore.UK.FPO.Investors.selfCertifiedSophisticated])).not =
    Tri.and (Tri.and (eval (toS21 ρ) S21.applies) (eval (toS21 ρ) S21.violated))
      (anyExc (toS21 ρ) [S21.authorisedPerson, S21.approvedContent, S21.treasuryOrder]).not
  have hA : S21.authorisedPerson.value (toFpo ρ) = S21.authorisedPerson.value (toS21 ρ) := rfl
  have hP : S21.approvedContent.value (toFpo ρ) = S21.approvedContent.value (toS21 ρ) := rfl
  simp only [List.cons_append, List.nil_append, anyExc]
  rw [hA, hP, hT1, hT2, h48, h50, h50A, fpo_value]
  simp only [or_no']

/-- In scope, the pack's rule and lexcore's FPO rule give the same three-valued result. -/
theorem fires_eq_fpo (ρ : Env) (h : eval ρ pack.scope = .yes) :
    restriction.fires ρ = Lexcore.UK.FPO.Investors.restriction.fires (toFpo ρ) :=
  (fires_eq ρ h).trans (fires_fpo ρ).symm

theorem agrees (ρ : Env) (h : eval ρ pack.scope = .yes) :
    ({ pack with requireApproved := false }).verdict ρ = lexcoreVerdict ρ := by
  unfold lexcoreVerdict
  rw [verdict_of_scope_yes ({ pack with requireApproved := false }) ρ h,
    verdict_of_scope_yes Lexcore.UK.FPO.Investors.pack (toFpo ρ) rfl]
  simp only [pack, Lexcore.UK.FPO.Investors.pack, List.any_cons, List.any_nil, Pack.binding,
    Pack.blocks, fires_eq_fpo ρ h, Bool.not_false, Bool.or_true, Bool.and_true, Bool.false_and,
    Bool.or_false]

/-- lexcore's two models agree on the pack's input in scope: adding arts 48, 50 and 50A (from
the pack's facts) to the s21 model changes nothing the pack's FPO exemptions did not already
supply. -/
theorem lexcore_fpo_eq_s21 (ρ : Env) (h : eval ρ pack.scope = .yes) :
    lexcoreVerdict ρ = s21Verdict ρ :=
  (agrees ρ h).symm.trans (agrees_s21 ρ h)

/-! ## Consequences -/

open Lexcore.UK.FSMA in
/-- **lexcore's exemption implies the pack exempts.** In scope, if lexcore's model knows an
exemption route (s21(2)(a), s21(2)(b) with (2A), or a Treasury-order exemption, which here means
one of the pack's FPO exemptions), the pack's rule does not fire. -/
theorem lexcore_exempt_implies_pack_exempt (ρ : Env) (h : eval ρ pack.scope = .yes)
    (he : S21.exempt (toS21 ρ)) : restriction.fires ρ = .no :=
  (fires_eq ρ h).trans (S21.exempt_never_violates _ he).1

/-- **An FPO exemption lexcore recognises means the pack exempts.** In scope, if art 48, 50 or
50A is known to apply in lexcore's model on the translated facts, the pack's rule does not fire. -/
theorem fpo_exempt_implies_pack_exempt (ρ : Env) (h : eval ρ pack.scope = .yes)
    (he : Lexcore.UK.FPO.Investors.fpoExempt (toFpo ρ)) : restriction.fires ρ = .no :=
  (fires_eq_fpo ρ h).trans (Lexcore.UK.FPO.Investors.fpo_exempt_never_violates _ he).1

/-- **A pass here is a pass in lexcore.** If the pack says `compliant` (with or without the
approval gate), lexcore's s21 model says `compliant` on the translated facts. -/
theorem pack_pass_implies_lexcore_compliant (ρ : Env)
    (hc : ({ pack with requireApproved := false }).verdict ρ = .compliant) :
    lexcoreVerdict ρ = .compliant :=
  (agrees ρ (compliant_scope_yes ({ pack with requireApproved := false }) ρ hc)).symm.trans hc

open Lexcore.UK.FSMA in
/-- **Fail closed, through lexcore.** A pass here rests on one of the known facts lexcore's
`compliant_has_known_basis` lists. -/
theorem pack_pass_has_known_basis (ρ : Env) (hc : pack.verdict ρ = .compliant) :
    S21.knownBasis (toS21 ρ) := by
  have hc' := Pack.compliant_ungated hc
  have hs := compliant_scope_yes ({ pack with requireApproved := false }) ρ hc'
  exact S21.compliant_has_known_basis _ ((agrees_s21 ρ hs).symm.trans hc')

/-- **Fail closed, through lexcore's FPO model.** A pass here rests on an s21 basis or on one of
arts 48, 50, 50A known to apply (`Lexcore.UK.FPO.Investors.compliant_has_known_basis`). -/
theorem pack_pass_has_fpo_known_basis (ρ : Env) (hc : pack.verdict ρ = .compliant) :
    Lexcore.UK.FPO.Investors.knownBasis (toFpo ρ) :=
  Lexcore.UK.FPO.Investors.compliant_has_known_basis _
    (pack_pass_implies_lexcore_compliant ρ (Pack.compliant_ungated hc))

/-- In scope, a violation in lexcore's model is a violation here (without the approval gate). -/
theorem lexcore_violation_implies_pack_violation (ρ : Env) (h : eval ρ pack.scope = .yes)
    (hv : lexcoreVerdict ρ = .violation) :
    ({ pack with requireApproved := false }).verdict ρ = .violation :=
  (agrees ρ h).trans hv

end CarveoutPack.LexcoreBridge
