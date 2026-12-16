import Lexcore.Core

/-!
# Generic theorems (proved once, for every pack)

No `sorry`, no `native_decide`, no axioms beyond Lean's core ones
(checked by `#print axioms` in `Lexcore/Audit.lean`).

1. **Fail-closed monotonicity.** Refining unknown facts never changes a definite
   rule result, nor a definite verdict (`compliant`, `violation`, `notApplicable`).
   An in-scope `escalate` can only become `violation`, `compliant` or `escalate`.
2. **Marked exceptions** are never `yes`. A marked exception without `when` (or whose `when`
   is not `no`) makes the rule's result `no` or `unknown`, never `yes`; and `no` only if
   `A ∧ V` is `no` or some exception definitely applies. A rule fires `yes` only if every
   marked exception's `when` is definitely `no`.
3. **Excluded exceptions** have no effect on evaluation.
4. **require_approved**: a non-approved rule whose `applies` is not definitely `no`
   rules out `compliant` (fired or not); a `violation` verdict is always backed by an
   approved rule.
5. **Scope**: `no ⇒ notApplicable`, `unknown ⇒ escalate`, `compliant ⇒ yes`.
6. **No spurious escalation**: on a total, well-typed environment with every delegated
   sub-verdict definite, with no marked exceptions and every rule binding, the verdict is
   never `escalate`.
7. **Delegation** is fail closed: an escalated sub-verdict makes `{pack: [P, v]}` and its
   negation `unknown`, for every `v`.
8. **Congruence**: two packs with the same scope value, approval gate and per-rule summaries
   (id, status, result, `applies` value) make the same decision (`Pack.decision_congr`); dropping
   the approval gate keeps `compliant` (`Pack.compliant_ungated`).
-/

namespace Lexcore

/-! ## Tri lemmas -/

namespace Tri

@[simp] theorem le_refl (a : Tri) : a.le a = true := by cases a <;> rfl

theorem eq_of_le {a b : Tri} (h : a.le b = true) (ha : a ≠ unknown) : b = a := by
  cases a <;> cases b <;> first | rfl | (exact absurd rfl ha) | (exact absurd h (by decide))

theorem not_mono {a b : Tri} (h : a.le b = true) : a.not.le b.not = true := by
  cases a <;> cases b <;> first | rfl | exact absurd h (by decide)

theorem and_mono {a b c d : Tri} (h1 : a.le c = true) (h2 : b.le d = true) :
    (a.and b).le (c.and d) = true := by
  revert h1 h2; cases a <;> cases b <;> cases c <;> cases d <;> decide

theorem or_mono {a b c d : Tri} (h1 : a.le c = true) (h2 : b.le d = true) :
    (a.or b).le (c.or d) = true := by
  revert h1 h2; cases a <;> cases b <;> cases c <;> cases d <;> decide

theorem and_eq_yes {a b : Tri} : a.and b = yes ↔ a = yes ∧ b = yes := by
  cases a <;> cases b <;> decide

theorem and_eq_no {a b : Tri} : a.and b = no ↔ a = no ∨ b = no := by
  cases a <;> cases b <;> decide

theorem and_unknown_ne_yes (a : Tri) : a.and unknown ≠ yes := by cases a <;> decide

theorem and_unknown_eq_no {a : Tri} : a.and unknown = no ↔ a = no := by cases a <;> decide

theorem or_eq_yes {a b : Tri} : a.or b = yes ↔ a = yes ∨ b = yes := by
  cases a <;> cases b <;> decide

theorem or_eq_no {a b : Tri} : a.or b = no ↔ a = no ∧ b = no := by
  cases a <;> cases b <;> decide

theorem not_eq_yes {a : Tri} : a.not = yes ↔ a = no := by cases a <;> decide
theorem not_eq_no {a : Tri} : a.not = no ↔ a = yes := by cases a <;> decide

theorem ofBool_ne_unknown (b : Bool) : ofBool b ≠ unknown := by cases b <;> decide

theorem not_ne_unknown {a : Tri} (h : a ≠ unknown) : a.not ≠ unknown := by
  revert h; cases a <;> decide
theorem and_ne_unknown {a b : Tri} (h1 : a ≠ unknown) (h2 : b ≠ unknown) : a.and b ≠ unknown := by
  revert h1 h2; cases a <;> cases b <;> decide
theorem or_ne_unknown {a b : Tri} (h1 : a ≠ unknown) (h2 : b ≠ unknown) : a.or b ≠ unknown := by
  revert h1 h2; cases a <;> cases b <;> decide

end Tri

/-! ## 1. Monotonicity of conditions, exceptions and rules -/

theorem atom_mono {α : Type} {o o' : Option α} (p : α → Bool)
    (h : ∀ a, o = some a → o' = some a) : (atom o p).le (atom o' p) = true := by
  cases o with
  | none => rfl
  | some a => rw [h a rfl]; exact Tri.le_refl _

theorem packAtom_mono {o o' : Option Verdict} (v : Verdict)
    (h : ∀ w, o = some w → w ≠ .escalate → o' = some w) :
    (packAtom o v).le (packAtom o' v) = true := by
  cases o with
  | none => rfl
  | some w =>
    cases w with
    | escalate => rfl
    | compliant => rw [h _ rfl (by decide)]; exact Tri.le_refl _
    | violation => rw [h _ rfl (by decide)]; exact Tri.le_refl _
    | notApplicable => rw [h _ rfl (by decide)]; exact Tri.le_refl _

section
variable {ρ ρ' : Env}

mutual
theorem eval_mono (h : ρ'.Refines ρ) : ∀ c : Cond, (eval ρ c).le (eval ρ' c) = true
  | .bool f _ => atom_mono _ (h.1 f)
  | .enumIn f _ => atom_mono _ (h.2.1 f)
  | .intIn f _ => atom_mono _ (h.2.2.1 f)
  | .cmp _ f _ => atom_mono _ (h.2.2.1 f)
  | .pack i v => packAtom_mono v (h.2.2.2 i)
  | .not c => by simp only [eval]; exact Tri.not_mono (eval_mono h c)
  | .all cs => by simp only [eval]; exact evalAll_mono h cs
  | .any cs => by simp only [eval]; exact evalAny_mono h cs

theorem evalAll_mono (h : ρ'.Refines ρ) : ∀ cs : List Cond, (evalAll ρ cs).le (evalAll ρ' cs) = true
  | [] => rfl
  | c :: cs => by simp only [evalAll]; exact Tri.and_mono (eval_mono h c) (evalAll_mono h cs)

theorem evalAny_mono (h : ρ'.Refines ρ) : ∀ cs : List Cond, (evalAny ρ cs).le (evalAny ρ' cs) = true
  | [] => rfl
  | c :: cs => by simp only [evalAny]; exact Tri.or_mono (eval_mono h c) (evalAny_mono h cs)
end

/-- A definite condition value survives any refinement of the environment. -/
theorem eval_refine (h : ρ'.Refines ρ) (c : Cond) (hd : eval ρ c ≠ .unknown) :
    eval ρ' c = eval ρ c :=
  Tri.eq_of_le (eval_mono h c) hd

theorem Exception.value_mono (h : ρ'.Refines ρ) (e : Exception) :
    (e.value ρ).le (e.value ρ') = true := by
  unfold Exception.value
  cases e.status with
  | encoded => cases e.when with
    | some c => exact eval_mono h c
    | none => rfl
  | marked => cases e.when with
    | some c => exact Tri.and_mono (eval_mono h c) (Tri.le_refl _)
    | none => rfl
  | excluded => rfl

theorem anyExc_mono (h : ρ'.Refines ρ) :
    ∀ es : List Exception, (anyExc ρ es).le (anyExc ρ' es) = true
  | [] => rfl
  | e :: es => by
    simp only [anyExc]; exact Tri.or_mono (e.value_mono h) (anyExc_mono h es)

theorem Rule.fires_mono (h : ρ'.Refines ρ) (r : Rule) : (r.fires ρ).le (r.fires ρ') = true := by
  unfold Rule.fires
  exact Tri.and_mono (Tri.and_mono (eval_mono h _) (eval_mono h _))
    (Tri.not_mono (anyExc_mono h _))

/-- **Fail-closed monotonicity (rules).** Refining unknown facts to known values
never changes a definite `yes`/`no` rule result. -/
theorem Rule.fires_refine (h : ρ'.Refines ρ) (r : Rule) (hd : r.fires ρ ≠ .unknown) :
    r.fires ρ' = r.fires ρ :=
  Tri.eq_of_le (r.fires_mono h) hd

end

/-! ## Verdict characterisation -/

section
variable (p : Pack) (ρ : Env)

theorem verdict_of_scope_no (hs : eval ρ p.scope = .no) : p.verdict ρ = .notApplicable := by
  simp [Pack.verdict, hs]

theorem verdict_of_scope_unknown (hs : eval ρ p.scope = .unknown) : p.verdict ρ = .escalate := by
  simp [Pack.verdict, hs]

theorem verdict_of_scope_yes (hs : eval ρ p.scope = .yes) :
    p.verdict ρ =
      if p.rules.any (fun r => r.fires ρ == .yes && p.binding r) then .violation
      else if p.rules.any (fun r => r.fires ρ != .no || p.blocks ρ r) then .escalate
      else .compliant := by
  simp only [Pack.verdict, hs]

theorem verdict_violation_iff :
    p.verdict ρ = .violation ↔
      eval ρ p.scope = .yes ∧ ∃ r ∈ p.rules, r.fires ρ = .yes ∧ p.binding r = true := by
  cases hs : eval ρ p.scope
  · rw [verdict_of_scope_yes p ρ hs]
    by_cases h1 : p.rules.any (fun r => r.fires ρ == .yes && p.binding r) = true
    · simp only [h1, ite_true, true_and]
      simpa [List.any_eq_true] using h1
    · simp only [h1, ite_false, Bool.false_eq_true]
      simp only [List.any_eq_true, Bool.and_eq_true, beq_iff_eq, not_exists, not_and] at h1
      constructor
      · intro h; split at h <;> cases h
      · rintro ⟨-, r, hr, hy, hb⟩; exact absurd hb (by simp [h1 r hr hy])
  · simp [verdict_of_scope_no p ρ hs]
  · simp [verdict_of_scope_unknown p ρ hs]

theorem verdict_compliant_iff :
    p.verdict ρ = .compliant ↔
      eval ρ p.scope = .yes ∧ ∀ r ∈ p.rules, r.fires ρ = .no ∧ p.blocks ρ r = false := by
  cases hs : eval ρ p.scope
  · rw [verdict_of_scope_yes p ρ hs]
    simp only [true_and]
    by_cases h2 : p.rules.any (fun r => r.fires ρ != .no || p.blocks ρ r) = true
    · have h2' := h2
      simp only [List.any_eq_true, Bool.or_eq_true, bne_iff_ne, ne_eq] at h2'
      obtain ⟨r, hr, hn⟩ := h2'
      constructor
      · intro h; split at h <;> (try split at h) <;> cases h
      · intro hall
        have := hall r hr
        rcases hn with hn | hn
        · exact absurd this.1 hn
        · rw [this.2] at hn; cases hn
    · have h2' := h2
      simp only [List.any_eq_true, Bool.or_eq_true, bne_iff_ne, ne_eq, not_exists, not_and,
        not_or, Decidable.not_not, Bool.not_eq_true] at h2'
      have h1 : p.rules.any (fun r => r.fires ρ == .yes && p.binding r) = false := by
        simp only [List.any_eq_false, Bool.and_eq_true, beq_iff_eq, not_and]
        intro r hr hy; rw [(h2' r hr).1] at hy; cases hy
      simp only [h1, h2, ite_false, Bool.false_eq_true]
      exact ⟨fun _ => h2', fun _ => trivial⟩
  · simp [verdict_of_scope_no p ρ hs]
  · simp [verdict_of_scope_unknown p ρ hs]

theorem verdict_notApplicable_iff : p.verdict ρ = .notApplicable ↔ eval ρ p.scope = .no := by
  cases hs : eval ρ p.scope
  · rw [verdict_of_scope_yes p ρ hs]
    constructor
    · intro h; split at h <;> (try split at h) <;> cases h
    · intro h; cases h
  · simp [verdict_of_scope_no p ρ hs]
  · simp [verdict_of_scope_unknown p ρ hs]

/-! ## 5. Scope -/

/-- **Scope.** `compliant` implies the pack scope is definitely `yes`. -/
theorem compliant_scope_yes (h : p.verdict ρ = .compliant) : eval ρ p.scope = .yes :=
  ((verdict_compliant_iff p ρ).1 h).1

/-- `compliant` is never reported for an unknown input that matters: every rule is definitely `no`. -/
theorem compliant_all_rules_no (h : p.verdict ρ = .compliant) : ∀ r ∈ p.rules, r.fires ρ = .no :=
  fun r hr => (((verdict_compliant_iff p ρ).1 h).2 r hr).1

/-- `compliant` iff scope is `yes`, there are no findings and no blocking unapproved rules. -/
theorem compliant_iff_no_findings :
    p.verdict ρ = .compliant ↔
      eval ρ p.scope = .yes ∧ p.findings ρ = [] ∧ p.unapproved ρ = [] := by
  rw [verdict_compliant_iff]
  unfold Pack.findings Pack.unapproved
  cases hs : eval ρ p.scope <;> simp only [reduceCtorEq, false_and, true_and]
  simp only [List.filterMap_eq_nil_iff, Option.map_eq_none_iff, Rule.finding?, List.map_eq_nil_iff,
    List.filter_eq_nil_iff]
  constructor
  · intro h
    refine ⟨fun r hr => by rw [(h r hr).1], fun r hr => by simp [(h r hr).2]⟩
  · rintro ⟨h1, h2⟩ r hr
    refine ⟨?_, by simpa using h2 r hr⟩
    have := h1 r hr
    revert this; cases r.fires ρ <;> simp

/-- The API cannot confuse `notApplicable` with `compliant`. -/
theorem notApplicable_ne_compliant : Verdict.notApplicable ≠ Verdict.compliant := by decide

end

/-! ## 1'. Fail-closed monotonicity of verdicts -/

section
variable {p : Pack} {ρ ρ' : Env}

/-- A non-blocking rule stays non-blocking: `applies = no` is definite. -/
theorem Pack.blocks_refine {r : Rule} (h : ρ'.Refines ρ) (hb : p.blocks ρ r = false) :
    p.blocks ρ' r = false := by
  unfold Pack.blocks at *
  by_cases ha : eval ρ r.applies = .no
  · rw [eval_refine h _ (by rw [ha]; decide), ha]; simp
  · have : (p.requireApproved && r.status != .approved) = false := by
      revert hb; simp only [Bool.and_eq_false_iff, bne_eq_false_iff_eq]
      rintro (h1 | h1) <;> simp_all
    simp only [Bool.and_eq_false_iff] at this ⊢
    exact Or.inl this

/-- **Fail-closed monotonicity (verdicts).** Any verdict other than `escalate`
(i.e. `compliant`, `violation`, `notApplicable`) is stable under every
refinement of unknown facts to known values. -/
theorem verdict_refine (h : ρ'.Refines ρ) (hv : p.verdict ρ ≠ .escalate) :
    p.verdict ρ' = p.verdict ρ := by
  cases hs : eval ρ p.scope
  · have hs' : eval ρ' p.scope = .yes := by rw [eval_refine h _ (by rw [hs]; decide), hs]
    cases hvv : p.verdict ρ
    · obtain ⟨-, hall⟩ := (verdict_compliant_iff p ρ).1 hvv
      exact (verdict_compliant_iff p ρ').2
        ⟨hs', fun r hr => ⟨by rw [r.fires_refine h (by rw [(hall r hr).1]; decide), (hall r hr).1],
          Pack.blocks_refine h (hall r hr).2⟩⟩
    · obtain ⟨-, r, hr, hy, hb⟩ := (verdict_violation_iff p ρ).1 hvv
      exact (verdict_violation_iff p ρ').2
        ⟨hs', r, hr, by rw [r.fires_refine h (by rw [hy]; decide), hy], hb⟩
    · exact absurd hvv hv
    · exact absurd ((verdict_notApplicable_iff p ρ).1 hvv) (by rw [hs]; decide)
  · have hs' : eval ρ' p.scope = .no := by rw [eval_refine h _ (by rw [hs]; decide), hs]
    rw [verdict_of_scope_no p ρ hs, verdict_of_scope_no p ρ' hs']
  · exact absurd (verdict_of_scope_unknown p ρ hs) hv

/-- A `violation` can never become `compliant` (it stays `violation`). -/
theorem violation_refine (h : ρ'.Refines ρ) (hv : p.verdict ρ = .violation) :
    p.verdict ρ' = .violation := by
  rw [verdict_refine h (by rw [hv]; decide), hv]

theorem violation_never_compliant (h : ρ'.Refines ρ) (hv : p.verdict ρ = .violation) :
    p.verdict ρ' ≠ .compliant := by
  rw [violation_refine h hv]; decide

/-- `compliant` survives every refinement: an unknown fact was never the reason for a pass. -/
theorem compliant_refine (h : ρ'.Refines ρ) (hv : p.verdict ρ = .compliant) :
    p.verdict ρ' = .compliant := by
  rw [verdict_refine h (by rw [hv]; decide), hv]

/-- An in-scope `escalate` can only become `violation`, `compliant` or `escalate`
(never `notApplicable`). -/
theorem escalate_in_scope_refine (h : ρ'.Refines ρ) (hs : eval ρ p.scope = .yes) :
    p.verdict ρ' ≠ .notApplicable := by
  rw [Ne, verdict_notApplicable_iff, eval_refine h _ (by rw [hs]; decide), hs]; decide

/-- …but an `escalate` caused by an unknown *scope* may become `notApplicable`:
the restriction to in-scope escalations above is necessary. -/
theorem escalate_scope_unknown_may_become_notApplicable :
    ∃ (p : Pack) (ρ ρ' : Env), ρ'.Refines ρ ∧ p.verdict ρ = .escalate ∧
      p.verdict ρ' = .notApplicable := by
  refine ⟨{ id := "p", scope := .bool 0 true, rules := [] }, Env.empty,
    Env.ofLists [(0, false)] [] [], ⟨?_, ?_, ?_, ?_⟩, by decide, by decide⟩ <;>
    intro f v hf <;> cases hf

end

/-! ## 2. Marked exceptions -/

theorem anyExc_ne_no_of_mem {ρ : Env} {es : List Exception} {e : Exception} (he : e ∈ es)
    (hv : e.value ρ ≠ .no) : anyExc ρ es ≠ .no := by
  induction es with
  | nil => cases he
  | cons x xs ih =>
    simp only [anyExc, ne_eq, Tri.or_eq_no]
    rcases List.mem_cons.1 he with rfl | hx
    · exact fun h => hv h.1
    · exact fun h => ih hx h.2

theorem anyExc_eq_yes_iff {ρ : Env} {es : List Exception} :
    anyExc ρ es = .yes ↔ ∃ e ∈ es, e.value ρ = .yes := by
  induction es with
  | nil => simp [anyExc]
  | cons x xs ih => simp [anyExc, Tri.or_eq_yes, ih]

/-- A marked exception is never definitely `yes` (with or without `when`). -/
theorem Exception.value_marked_ne_yes {ρ : Env} {e : Exception} (h : e.status = .marked) :
    e.value ρ ≠ .yes := by
  simp only [Exception.value, h]
  cases e.when with
  | some c => exact Tri.and_unknown_ne_yes _
  | none => simp

/-- A marked exception is `no` exactly when it has a `when` that is `no`. -/
theorem Exception.value_marked_eq_no {ρ : Env} {e : Exception} (h : e.status = .marked) :
    e.value ρ = .no ↔ ∃ c, e.when = some c ∧ eval ρ c = .no := by
  simp only [Exception.value, h]
  cases e.when with
  | some c => simp [Tri.and_unknown_eq_no]
  | none => simp

/-- Without `when` a marked exception is `unknown` (the pre-`when` semantics). -/
theorem Exception.value_marked {ρ : Env} {e : Exception} (h : e.status = .marked)
    (hw : e.when = none) : e.value ρ = .unknown := by
  simp [Exception.value, h, hw]

/-- A marked exception whose `when` is not `no` is `unknown`. -/
theorem Exception.value_marked_of_when {ρ : Env} {e : Exception} (h : e.status = .marked)
    (hw : ∀ c, e.when = some c → eval ρ c ≠ .no) : e.value ρ = .unknown := by
  have hny := Exception.value_marked_ne_yes (ρ := ρ) h
  have hnn : e.value ρ ≠ .no := fun hn => by
    obtain ⟨c, hc, hno⟩ := (Exception.value_marked_eq_no h).1 hn
    exact hw c hc hno
  revert hny hnn; cases e.value ρ <;> decide

/-- **Marked exceptions block definite violations unless ruled out.** If a rule has a
`marked` exception whose `when` is not definitely `no` (in particular one without `when`),
it does not fire `yes`. -/
theorem Rule.fires_ne_yes_of_marked_when {ρ : Env} {r : Rule} {e : Exception}
    (he : e ∈ r.exceptions) (hm : e.status = .marked)
    (hw : ∀ c, e.when = some c → eval ρ c ≠ .no) : r.fires ρ ≠ .yes := by
  have hne : anyExc ρ r.exceptions ≠ .no :=
    anyExc_ne_no_of_mem he (by rw [Exception.value_marked_of_when hm hw]; decide)
  unfold Rule.fires
  rw [Ne, Tri.and_eq_yes, Tri.not_eq_yes]
  exact fun ⟨_, h⟩ => hne h

/-- **Marked exceptions never yield a definite violation** (without `when`): a rule with a
`marked` exception that has no `when` can never fire `yes`. -/
theorem Rule.fires_ne_yes_of_marked {ρ : Env} {r : Rule} {e : Exception}
    (he : e ∈ r.exceptions) (hm : e.status = .marked) (hw : e.when = none) :
    r.fires ρ ≠ .yes :=
  Rule.fires_ne_yes_of_marked_when he hm (fun c hc => by rw [hw] at hc; cases hc)

/-- Decidable form, for per-pack instantiation: a rule with a pending (`when`-less) marked
exception can only ever escalate, never report a violation. -/
theorem Rule.fires_ne_yes_of_hasPendingMarked {ρ : Env} {r : Rule}
    (h : r.hasPendingMarked = true) : r.fires ρ ≠ .yes := by
  simp only [Rule.hasPendingMarked, List.any_eq_true, Bool.and_eq_true, beq_iff_eq,
    Option.isNone_iff_eq_none] at h
  obtain ⟨e, he, hm, hw⟩ := h
  exact Rule.fires_ne_yes_of_marked he hm hw

/-- **A definite violation rules every marked carve-out out**: if a rule fires `yes`, every
marked exception has a `when`, and it is definitely `no`. -/
theorem Rule.marked_when_no_of_fires_yes {ρ : Env} {r : Rule} (hy : r.fires ρ = .yes) :
    ∀ e ∈ r.exceptions, e.status = .marked → ∃ c, e.when = some c ∧ eval ρ c = .no := by
  intro e he hm
  refine Classical.byContradiction fun hx => ?_
  refine Rule.fires_ne_yes_of_marked_when he hm (fun c hc hno => hx ⟨c, hc, hno⟩) hy

/-- **Marked exceptions never yield a silent pass.** With a `marked` exception whose `when`
is not `no`, the rule is `no` only if `A ∧ V` is definitely `no` or some exception definitely
applies; in every other case it is `unknown` (an escalation). -/
theorem Rule.fires_of_marked {ρ : Env} {r : Rule} {e : Exception}
    (he : e ∈ r.exceptions) (hm : e.status = .marked)
    (hw : ∀ c, e.when = some c → eval ρ c ≠ .no)
    (hav : Tri.and (eval ρ r.applies) (eval ρ r.violated) ≠ .no)
    (hexc : ∀ e' ∈ r.exceptions, e'.value ρ ≠ .yes) : r.fires ρ = .unknown := by
  have hne : anyExc ρ r.exceptions ≠ .no :=
    anyExc_ne_no_of_mem he (by rw [Exception.value_marked_of_when hm hw]; decide)
  have hny : anyExc ρ r.exceptions ≠ .yes := by
    rw [Ne, anyExc_eq_yes_iff]; exact fun ⟨e', h1, h2⟩ => hexc e' h1 h2
  unfold Rule.fires
  revert hav hne hny
  cases Tri.and (eval ρ r.applies) (eval ρ r.violated) <;>
    cases anyExc ρ r.exceptions <;> decide

/-- The same, as a characterisation: with a marked exception whose `when` is not `no`, the
rule result is `no` or `unknown`, and `no` exactly when `A ∧ V = no` or an exception is `yes`. -/
theorem Rule.fires_no_iff_of_marked {ρ : Env} {r : Rule} {e : Exception}
    (he : e ∈ r.exceptions) (hm : e.status = .marked)
    (hw : ∀ c, e.when = some c → eval ρ c ≠ .no) :
    (r.fires ρ = .no ∨ r.fires ρ = .unknown) ∧
    (r.fires ρ = .no ↔ Tri.and (eval ρ r.applies) (eval ρ r.violated) = .no ∨
      ∃ e' ∈ r.exceptions, e'.value ρ = .yes) := by
  have hny := Rule.fires_ne_yes_of_marked_when (ρ := ρ) he hm hw
  refine ⟨by revert hny; cases r.fires ρ <;> decide, ?_⟩
  constructor
  · intro hno
    by_cases hav : Tri.and (eval ρ r.applies) (eval ρ r.violated) = .no
    · exact Or.inl hav
    · refine Or.inr (Classical.byContradiction fun hx => ?_)
      have hexc : ∀ e' ∈ r.exceptions, e'.value ρ ≠ .yes := fun e' h1 h2 => hx ⟨e', h1, h2⟩
      rw [Rule.fires_of_marked he hm hw hav hexc] at hno; cases hno
  · rintro (hav | hex)
    · unfold Rule.fires; rw [Tri.and_eq_no]; exact Or.inl hav
    · unfold Rule.fires; rw [Tri.and_eq_no, Tri.not_eq_no, anyExc_eq_yes_iff]; exact Or.inr hex

/-! ## 7. Delegation -/

/-- **Delegation is fail closed.** If the delegated pack escalated (or its verdict is not
supplied), `{pack: [P, v]}` is `unknown` — and so is its negation — whatever `v` is. -/
theorem eval_pack_escalate {ρ : Env} {i : Nat} (v : Verdict)
    (h : ρ.pack i = some .escalate ∨ ρ.pack i = none) :
    eval ρ (.pack i v) = .unknown ∧ eval ρ (.not (.pack i v)) = .unknown := by
  rcases h with h | h <;> simp [eval, packAtom, h, Tri.not]

/-- `{pack: [P, v]}` is `yes` only if the sub-pack's verdict is exactly `v` (and not
`escalate`). -/
theorem eval_pack_yes {ρ : Env} {i : Nat} {v : Verdict} (h : eval ρ (.pack i v) = .yes) :
    ρ.pack i = some v ∧ v ≠ .escalate := by
  simp only [eval] at h
  unfold packAtom at h
  cases hp : ρ.pack i with
  | none => rw [hp] at h; cases h
  | some w =>
    rw [hp] at h
    cases w <;> cases v <;> first | exact ⟨rfl, by decide⟩ | exact absurd h (by decide)

/-! ## 3. Excluded exceptions -/

theorem Exception.value_excluded {ρ : Env} {e : Exception} (h : e.status = .excluded) :
    e.value ρ = .no := by
  simp [Exception.value, h]

theorem anyExc_filter_excluded (ρ : Env) :
    ∀ es : List Exception, anyExc ρ (es.filter (·.status != .excluded)) = anyExc ρ es
  | [] => rfl
  | e :: es => by
    by_cases h : e.status = .excluded
    · have : (e.status != ExcStatus.excluded) = false := by simp [h]
      rw [List.filter_cons_of_neg (by simp [h]), anyExc_filter_excluded ρ es, anyExc,
        Exception.value_excluded h]
      cases anyExc ρ es <;> rfl
    · rw [List.filter_cons_of_pos (by simpa using h), anyExc, anyExc, anyExc_filter_excluded ρ es]

/-- **Excluded exceptions have no effect**: removing all of them leaves `fires` unchanged. -/
theorem Rule.fires_drop_excluded (ρ : Env) (r : Rule) :
    ({ r with exceptions := r.exceptions.filter (·.status != .excluded) } : Rule).fires ρ =
      r.fires ρ := by
  simp only [Rule.fires, anyExc_filter_excluded]

/-- …and neither does adding one, wherever it is inserted. -/
theorem Rule.fires_insert_excluded (ρ : Env) (r : Rule) (e : Exception)
    (h : e.status = .excluded) (pre post : List Exception) (hr : r.exceptions = pre ++ post) :
    ({ r with exceptions := pre ++ e :: post } : Rule).fires ρ = r.fires ρ := by
  rw [← Rule.fires_drop_excluded ρ r, ← Rule.fires_drop_excluded ρ { r with exceptions := _ }]
  simp only [hr, List.filter_append, List.filter_cons, h, bne_self_eq_false, Bool.false_eq_true,
    ite_false]

/-! ## 4. require_approved -/

/-- **require_approved.** If the pack requires approval, any non-approved rule whose
`applies` is not definitely `no` rules out `compliant` — whether or not it fired. -/
theorem not_compliant_of_unapproved_applicable {p : Pack} {ρ : Env} {r : Rule}
    (hreq : p.requireApproved = true) (hr : r ∈ p.rules) (hst : r.status ≠ .approved)
    (ha : eval ρ r.applies ≠ .no) : p.verdict ρ ≠ .compliant := by
  intro h
  have hb := (((verdict_compliant_iff p ρ).1 h).2 r hr).2
  simp [Pack.blocks, hreq, hst, ha] at hb

/-- In particular, any finding (`yes` or `unknown`) from a non-approved rule rules out `compliant`. -/
theorem not_compliant_of_unapproved_finding {p : Pack} {ρ : Env} {r : Rule}
    (_hreq : p.requireApproved = true) (hr : r ∈ p.rules) (_hst : r.status ≠ .approved)
    (hf : r.fires ρ ≠ .no) : p.verdict ρ ≠ .compliant :=
  fun h => hf (compliant_all_rules_no p ρ h r hr)

/-- Sharper: in scope, such a rule gives `escalate`, unless an approved rule independently
yields `violation`. -/
theorem unapproved_applicable_escalates {p : Pack} {ρ : Env} {r : Rule}
    (hreq : p.requireApproved = true) (hr : r ∈ p.rules) (hst : r.status ≠ .approved)
    (hs : eval ρ p.scope = .yes) (ha : eval ρ r.applies ≠ .no) :
    p.verdict ρ = .escalate ∨
      (p.verdict ρ = .violation ∧ ∃ r' ∈ p.rules, r'.status = .approved ∧ r'.fires ρ = .yes) := by
  rw [verdict_of_scope_yes p ρ hs]
  by_cases h1 : p.rules.any (fun r => r.fires ρ == .yes && p.binding r) = true
  · simp only [h1, ite_true, true_and]
    right
    simp only [List.any_eq_true, Bool.and_eq_true, beq_iff_eq, Pack.binding, hreq,
      Bool.not_true, Bool.or_false] at h1
    obtain ⟨r', hr', hy, hb⟩ := h1
    exact ⟨r', hr', by simpa using hb, hy⟩
  · have h2 : p.rules.any (fun r => r.fires ρ != .no || p.blocks ρ r) = true :=
      List.any_eq_true.2 ⟨r, hr, by simp [Pack.blocks, hreq, hst, ha]⟩
    simp [h1, h2]

/-- With `require_approved`, a `violation` verdict is always backed by an approved rule. -/
theorem violation_has_approved_rule {p : Pack} {ρ : Env} (hreq : p.requireApproved = true)
    (h : p.verdict ρ = .violation) :
    ∃ r ∈ p.rules, r.status = .approved ∧ r.fires ρ = .yes := by
  obtain ⟨-, r, hr, hy, hb⟩ := (verdict_violation_iff p ρ).1 h
  simp only [Pack.binding, hreq, Bool.not_true, Bool.or_false, beq_iff_eq] at hb
  exact ⟨r, hr, hb, hy⟩

/-! ## 6. No spurious escalation on total, well-typed inputs -/

/-- `ρ` knows every fact declared in schema `s`, and every delegated sub-verdict is
supplied and definite (not `escalate`). -/
def Env.Total (s : List FactTy) (ρ : Env) : Prop :=
  (∀ f, (s[f]? = some .bool → (ρ.bool f).isSome) ∧
    (∀ n, s[f]? = some (.enum n) → (ρ.enum f).isSome) ∧
    (s[f]? = some .int → (ρ.int f).isSome)) ∧
  (∀ i, ∃ w, ρ.pack i = some w ∧ w ≠ .escalate)

theorem atom_ne_unknown {α : Type} {o : Option α} (p : α → Bool) (h : o.isSome) :
    atom o p ≠ .unknown := by
  cases o with
  | none => cases h
  | some a => exact Tri.ofBool_ne_unknown _

section
variable {s : List FactTy} {ρ : Env}

mutual
theorem eval_definite (ht : ρ.Total s) : ∀ c : Cond, c.wt s = true → eval ρ c ≠ .unknown
  | .bool f _, h => atom_ne_unknown _ ((ht.1 f).1 (by simpa [Cond.wt] using h))
  | .enumIn f _, h => by
    simp only [Cond.wt] at h
    split at h
    · next n hn => exact atom_ne_unknown _ ((ht.1 f).2.1 n hn)
    · cases h
  | .intIn f _, h => atom_ne_unknown _ ((ht.1 f).2.2 (by simpa [Cond.wt] using h))
  | .cmp _ f _, h => atom_ne_unknown _ ((ht.1 f).2.2 (by simpa [Cond.wt] using h))
  | .pack i v, _ => by
    obtain ⟨w, hw, hne⟩ := ht.2 i
    simp only [eval, packAtom, hw]
    cases w <;> first | exact absurd rfl hne | exact Tri.ofBool_ne_unknown _
  | .not c, h => by
    simp only [eval]; exact Tri.not_ne_unknown (eval_definite ht c (by simpa [Cond.wt] using h))
  | .all cs, h => by
    simp only [eval]; exact evalAll_definite ht cs (by simpa [Cond.wt] using h)
  | .any cs, h => by
    simp only [eval]; exact evalAny_definite ht cs (by simpa [Cond.wt] using h)

theorem evalAll_definite (ht : ρ.Total s) :
    ∀ cs : List Cond, Cond.wtList s cs = true → evalAll ρ cs ≠ .unknown
  | [], _ => by simp [evalAll]
  | c :: cs, h => by
    simp only [Cond.wtList, Bool.and_eq_true] at h
    simp only [evalAll]
    exact Tri.and_ne_unknown (eval_definite ht c h.1) (evalAll_definite ht cs h.2)

theorem evalAny_definite (ht : ρ.Total s) :
    ∀ cs : List Cond, Cond.wtList s cs = true → evalAny ρ cs ≠ .unknown
  | [], _ => by simp [evalAny]
  | c :: cs, h => by
    simp only [Cond.wtList, Bool.and_eq_true] at h
    simp only [evalAny]
    exact Tri.or_ne_unknown (eval_definite ht c h.1) (evalAny_definite ht cs h.2)
end

theorem anyExc_definite (ht : ρ.Total s) :
    ∀ es : List Exception,
      (∀ e ∈ es, e.status ≠ .marked ∧ e.wf = true ∧ (∀ c, e.when = some c → c.wt s = true)) →
      anyExc ρ es ≠ .unknown
  | [], _ => by simp [anyExc]
  | e :: es, h => by
    simp only [anyExc]
    refine Tri.or_ne_unknown ?_ (anyExc_definite ht es fun x hx => h x (List.mem_cons_of_mem _ hx))
    obtain ⟨hm, hwf, hwt⟩ := h e List.mem_cons_self
    unfold Exception.value
    unfold Exception.wf at hwf
    cases hst : e.status <;> rw [hst] at hwf hm
    · cases hw : e.when with
      | none => rw [hw] at hwf; cases hwf
      | some c => exact eval_definite ht c (hwt c hw)
    · exact absurd rfl hm
    · simp

/-- **No spurious escalation.** On an environment that knows every declared fact (and
every delegated sub-verdict, definitely), a well-typed pack whose exceptions are well-formed and none `marked`, and whose
rules are all binding (approved, or approval not required), never escalates. -/
theorem verdict_ne_escalate_of_total {p : Pack} (ht : ρ.Total p.schema)
    (hscope : p.scope.wt p.schema = true)
    (hrules : ∀ r ∈ p.rules, r.wt p.schema = true ∧ p.binding r = true ∧
      ∀ e ∈ r.exceptions, e.status ≠ .marked ∧ e.wf = true) :
    p.verdict ρ ≠ .escalate := by
  have hsd := eval_definite ht p.scope hscope
  have hfd : ∀ r ∈ p.rules, r.fires ρ ≠ .unknown := by
    intro r hr
    obtain ⟨hwt, -, hex⟩ := hrules r hr
    simp only [Rule.wt, Bool.and_eq_true, List.all_eq_true] at hwt
    obtain ⟨⟨ha, hv⟩, he⟩ := hwt
    unfold Rule.fires
    refine Tri.and_ne_unknown (Tri.and_ne_unknown (eval_definite ht _ ha)
      (eval_definite ht _ hv)) (Tri.not_ne_unknown (anyExc_definite ht _ ?_))
    intro e hmem
    refine ⟨(hex e hmem).1, (hex e hmem).2, fun c hc => ?_⟩
    have := he e hmem; rw [hc] at this; exact this
  cases hs : eval ρ p.scope
  · rw [verdict_of_scope_yes p ρ hs]
    by_cases h1 : p.rules.any (fun r => r.fires ρ == .yes && p.binding r) = true
    · simp [h1]
    · have h2 : p.rules.any (fun r => r.fires ρ != .no || p.blocks ρ r) = false := by
        simp only [List.any_eq_false, Bool.or_eq_true, bne_iff_ne, ne_eq, not_or,
          Decidable.not_not, Bool.not_eq_true]
        intro r hr
        have hb := (hrules r hr).2.1
        simp only [List.any_eq_true, Bool.and_eq_true, beq_iff_eq, not_exists, not_and] at h1
        have hny : r.fires ρ ≠ .yes := fun hy => absurd hb (by simp [h1 r hr hy])
        refine ⟨?_, ?_⟩
        · revert hny; have := hfd r hr; revert this; cases r.fires ρ <;> decide
        · simp only [Pack.binding, Bool.or_eq_true, beq_iff_eq, Bool.not_eq_true'] at hb
          simp only [Pack.blocks, Bool.and_eq_false_iff, bne_eq_false_iff_eq]
          rcases hb with hb | hb
          · exact Or.inl (Or.inr hb)
          · exact Or.inl (Or.inl hb)
      simp [h1, h2]
  · rw [verdict_of_scope_no p ρ hs]; decide
  · exact absurd hs hsd

end

/-! ## 8. Congruence: comparing two encodings of the same text

A consumer that encodes a text itself (a rule pack) can prove its encoding agrees with a lexcore
formalisation by showing the two packs read the same things off each input. -/

/-- What a pack's decision reads off one rule: its id, status, result and `applies`. -/
def Rule.summary (ρ : Env) (r : Rule) : String × RuleStatus × Tri × Tri :=
  (r.id, r.status, r.fires ρ, eval ρ r.applies)

/-- `Rule.finding?` as a function of the rule's result. -/
def findingOf : Tri → Option FindingKind
  | .yes => some .violation
  | .unknown => some .escalate
  | .no => none

theorem finding?_eq (ρ : Env) (r : Rule) : r.finding? ρ = findingOf (r.fires ρ) := by
  unfold Rule.finding? findingOf; rfl

/-- **Decisions depend only on rule summaries.** Two packs with the same scope value, the same
`requireApproved` and the same rule summaries (ids, statuses, results, `applies` values, in order)
make the same decision. -/
theorem Pack.decision_congr {p q : Pack} {ρ : Env} (hs : eval ρ p.scope = eval ρ q.scope)
    (hreq : p.requireApproved = q.requireApproved)
    (hr : p.rules.map (Rule.summary ρ) = q.rules.map (Rule.summary ρ)) :
    p.decision ρ = q.decision ρ := by
  have hv : ∀ (l : List Rule) (b : Bool), l.any (fun r => r.fires ρ == .yes &&
      (r.status == .approved || !b)) = (l.map (Rule.summary ρ)).any (fun x => x.2.2.1 == .yes &&
      (x.2.1 == .approved || !b)) := by
    intro l b; simp [List.any_map, Rule.summary, Function.comp_def]
  have he : ∀ (l : List Rule) (b : Bool), l.any (fun r => r.fires ρ != .no ||
      (b && r.status != .approved && eval ρ r.applies != .no)) =
      (l.map (Rule.summary ρ)).any (fun x => x.2.2.1 != .no ||
      (b && x.2.1 != .approved && x.2.2.2 != .no)) := by
    intro l b; simp [List.any_map, Rule.summary, Function.comp_def]
  have hf : ∀ l : List Rule, l.filterMap (fun r => (r.finding? ρ).map (r.id, ·)) =
      (l.map (Rule.summary ρ)).filterMap (fun x => (findingOf x.2.2.1).map (x.1, ·)) := by
    intro l; simp only [finding?_eq, List.filterMap_map, Function.comp_def, Rule.summary]
  have hu : ∀ (pk : Pack) (l : List Rule), (l.filter (pk.blocks ρ)).map (·.id) =
      ((l.map (Rule.summary ρ)).filter fun x =>
        pk.requireApproved && x.2.1 != .approved && x.2.2.2 != .no).map (·.1) := by
    intro pk l; induction l with
    | nil => rfl
    | cons r rs ih =>
      have hb : (pk.requireApproved && (Rule.summary ρ r).2.1 != .approved &&
          (Rule.summary ρ r).2.2.2 != .no) = pk.blocks ρ r := rfl
      simp only [List.filter_cons, List.map_cons, hb]
      cases pk.blocks ρ r <;> simp [ih, Rule.summary]
  simp only [Pack.decision, Pack.verdict, Pack.findings, Pack.unapproved, Pack.binding,
    Pack.blocks, hs, hv, he, hf, hu, hr, hreq]

/-- Dropping the approval gate keeps `compliant`: the gate can only turn `compliant` into
`escalate`. -/
theorem Pack.compliant_ungated {p : Pack} {ρ : Env} (h : p.verdict ρ = .compliant) :
    ({ p with requireApproved := false }).verdict ρ = .compliant :=
  (verdict_compliant_iff _ ρ).2 ⟨compliant_scope_yes p ρ h,
    fun r hr => ⟨compliant_all_rules_no p ρ h r hr, by simp [Pack.blocks]⟩⟩

end Lexcore
