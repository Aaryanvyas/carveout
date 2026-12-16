import CarveoutPack.Pack
import Lexcore.UK.FSMA.S21

/-!
# lexcore bridge for `uk-financial-promotion` (hand-written; checked on every export)

`carveout.lean.export` copies this file to `CarveoutPack/LexcoreBridge.lean` of the pack's Lean
project, next to the generated `CarveoutPack.Pack` and the vendored lexcore library.

lexcore formalises FSMA 2000 s21 in `Lexcore.UK.FSMA.S21` (15 pinned citations, 10
observations). Its Treasury-order exemptions (s21(5)/(6)) are one input fact, "a separate
formalisation". This pack *is* that formalisation for the Financial Promotion Order 2005: its
FPO exceptions (every exception after the three s21 ones) are what `toS21` feeds into lexcore's
`treasuryOrderExemption`. The other facts map one to one, with three readings:

* `communicates` is true: every fact of this pack describes a communication the communicator
  makes or causes (s21(13); the pack folds it into `comm.in_course_of_business`).
* `inducesInvestmentActivity` is the invitation-or-inducement fact restricted to FPO Sch 1
  paras 3-11 (the pack's scope); `inducesClaimsManagement` is that fact for claims management.
* `approvalPermitted` (s21(2A)) is s55NA permission or an s55NB exemption.

## Theorems

* `fires_eq`: in scope, the pack's one rule and lexcore's s21 rule give the same three-valued
  result on every input (Kleene algebra, `kleene`, after the translation).
* `agrees`: in scope, the pack without the approval gate gives lexcore's verdict.
* `lexcore_exempt_implies_pack_exempt`: an exemption lexcore recognises (`S21.exempt`) means the
  pack's rule does not fire.
* `pack_pass_implies_lexcore_compliant`, `pack_pass_has_known_basis`: a pass here is a pass in
  lexcore, and rests on lexcore's `knownBasis` (fail closed).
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

/-- lexcore's verdict on the pack's input. -/
def lexcoreVerdict (ρ : Env) : Verdict := Lexcore.UK.FSMA.S21.pack.verdict (toS21 ρ)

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

theorem agrees (ρ : Env) (h : eval ρ pack.scope = .yes) :
    ({ pack with requireApproved := false }).verdict ρ = lexcoreVerdict ρ := by
  unfold lexcoreVerdict
  rw [verdict_of_scope_yes ({ pack with requireApproved := false }) ρ h,
    verdict_of_scope_yes Lexcore.UK.FSMA.S21.pack (toS21 ρ) rfl]
  simp only [pack, Lexcore.UK.FSMA.S21.pack, List.any_cons, List.any_nil, Pack.binding,
    Pack.blocks, fires_eq ρ h, Bool.not_false, Bool.or_true, Bool.and_true, Bool.false_and,
    Bool.or_false]

/-! ## Consequences -/

open Lexcore.UK.FSMA in
/-- **lexcore's exemption implies the pack exempts.** In scope, if lexcore's model knows an
exemption route (s21(2)(a), s21(2)(b) with (2A), or a Treasury-order exemption, which here means
one of the pack's FPO exemptions), the pack's rule does not fire. -/
theorem lexcore_exempt_implies_pack_exempt (ρ : Env) (h : eval ρ pack.scope = .yes)
    (he : S21.exempt (toS21 ρ)) : restriction.fires ρ = .no :=
  (fires_eq ρ h).trans (S21.exempt_never_violates _ he).1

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
    S21.knownBasis (toS21 ρ) :=
  S21.compliant_has_known_basis _
    (pack_pass_implies_lexcore_compliant ρ (Pack.compliant_ungated hc))

/-- In scope, a violation in lexcore's model is a violation here (without the approval gate). -/
theorem lexcore_violation_implies_pack_violation (ρ : Env) (h : eval ρ pack.scope = .yes)
    (hv : lexcoreVerdict ρ = .violation) :
    ({ pack with requireApproved := false }).verdict ρ = .violation :=
  (agrees ρ h).trans hv

end CarveoutPack.LexcoreBridge
