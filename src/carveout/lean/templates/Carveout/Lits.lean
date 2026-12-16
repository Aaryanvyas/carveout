import Carveout.Theorems

/-!
# Literal abstraction: decidable "lint as theorems"

`yesLits c` is a list of literal constraints that every environment making
`c` definitely `yes` must satisfy (and `noLits c` likewise for `no`).
Two rules whose `yes`-literals conflict can never both fire `yes` in the same
environment — a *generic* soundness theorem, so per-pack exclusivity and
dead-rule checks reduce to a `decide` over the rule syntax (no enumeration of
environments, so integer facts are handled too).

The abstraction is sound but incomplete: a pair the checker does not flag may
still be exclusive.
-/

namespace Carveout

inductive Lit where
  /-- `ρ.bool f = some v` -/
  | bool (f : Nat) (v : Bool)
  /-- `ρ.enum f = some k` with `k ∈ vs` -/
  | enumIn (f : Nat) (vs : List Nat)
  /-- `ρ.enum f = some k` with `k ∉ vs` -/
  | enumNotIn (f : Nat) (vs : List Nat)
  /-- `ρ.int f = some k` with `k ∈ vs` -/
  | intIn (f : Nat) (vs : List Int)
  /-- `ρ.int f = some k` with `k ∉ vs` -/
  | intNotIn (f : Nat) (vs : List Int)
  /-- `ρ.int f = some k` with `lo ≤ k ≤ hi` (missing bound = unbounded) -/
  | intRange (f : Nat) (lo hi : Option Int)
  deriving Repr

def inRange (lo hi : Option Int) (k : Int) : Bool :=
  (match lo with | some l => decide (l ≤ k) | none => true) &&
  (match hi with | some h => decide (k ≤ h) | none => true)

/-- `o` is known and its value satisfies `p`. -/
def optSat {α : Type} (o : Option α) (p : α → Bool) : Bool :=
  match o with
  | some k => p k
  | none => false

def Lit.sat (ρ : Env) : Lit → Bool
  | .bool f v => optSat (ρ.bool f) (· == v)
  | .enumIn f vs => optSat (ρ.enum f) (vs.contains ·)
  | .enumNotIn f vs => optSat (ρ.enum f) (!vs.contains ·)
  | .intIn f vs => optSat (ρ.int f) (vs.contains ·)
  | .intNotIn f vs => optSat (ρ.int f) (!vs.contains ·)
  | .intRange f lo hi => optSat (ρ.int f) (inRange lo hi ·)

def CmpOp.yesRange : CmpOp → Int → Option Int × Option Int
  | .ge, n => (some n, none)
  | .gt, n => (some (n + 1), none)
  | .le, n => (none, some n)
  | .lt, n => (none, some (n - 1))

def CmpOp.noRange : CmpOp → Int → Option Int × Option Int
  | .ge, n => (none, some (n - 1))
  | .gt, n => (none, some n)
  | .le, n => (some (n + 1), none)
  | .lt, n => (some n, none)

mutual
def yesLits : Cond → List Lit
  | .bool f v => [.bool f v]
  | .enumIn f vs => [.enumIn f vs]
  | .intIn f vs => [.intIn f vs]
  | .cmp op f n => [.intRange f (op.yesRange n).1 (op.yesRange n).2]
  | .not c => noLits c
  | .all cs => yesLitsAll cs
  | .any _ => []
  | .pack _ _ => []

def noLits : Cond → List Lit
  | .bool f v => [.bool f (!v)]
  | .enumIn f vs => [.enumNotIn f vs]
  | .intIn f vs => [.intNotIn f vs]
  | .cmp op f n => [.intRange f (op.noRange n).1 (op.noRange n).2]
  | .not c => yesLits c
  | .all _ => []
  | .any cs => noLitsAny cs
  | .pack _ _ => []

def yesLitsAll : List Cond → List Lit
  | [] => []
  | c :: cs => yesLits c ++ yesLitsAll cs

def noLitsAny : List Cond → List Lit
  | [] => []
  | c :: cs => noLits c ++ noLitsAny cs
end

/-- Literals implied by `r.fires ρ = yes`: `A` and `V` are `yes`, every encoded
exception's `when` is `no`, and so is every marked exception's `when`. -/
def Rule.yesLits (r : Rule) : List Lit :=
  Carveout.yesLits r.applies ++ Carveout.yesLits r.violated ++
    r.exceptions.flatMap fun e => match e.status, e.when with
      | .encoded, some c => noLits c
      | .marked, some c => noLits c
      | _, _ => []

def disjointNat (xs ys : List Nat) : Bool := xs.all fun x => !ys.contains x
def disjointInt (xs ys : List Int) : Bool := xs.all fun x => !ys.contains x

/-- Two literals that no environment satisfies together (checked one way). -/
def Lit.conflict1 : Lit → Lit → Bool
  | .bool f v, .bool g w => f == g && v != w
  | .enumIn f vs, .enumIn g ws => f == g && disjointNat vs ws
  | .enumIn f vs, .enumNotIn g ws => f == g && vs.all (ws.contains ·)
  | .intIn f vs, .intIn g ws => f == g && disjointInt vs ws
  | .intIn f vs, .intNotIn g ws => f == g && vs.all (ws.contains ·)
  | .intIn f vs, .intRange g lo hi => f == g && vs.all (fun k => !inRange lo hi k)
  | .intRange f lo₁ hi₁, .intRange g lo₂ hi₂ =>
    f == g &&
      ((match lo₁, hi₂ with | some l, some h => decide (h < l) | _, _ => false) ||
       (match lo₂, hi₁ with | some l, some h => decide (h < l) | _, _ => false))
  | _, _ => false

def Lit.conflict (a b : Lit) : Bool := a.conflict1 b || b.conflict1 a

def litsConflict (xs ys : List Lit) : Bool :=
  xs.any fun a => ys.any fun b => a.conflict b

/-! ## Soundness -/

theorem optSat_both {α : Type} {o : Option α} {p q : α → Bool}
    (hp : optSat o p = true) (hq : optSat o q = true) : ∃ k, p k = true ∧ q k = true := by
  cases o with
  | none => cases hp
  | some k => exact ⟨k, hp, hq⟩

theorem optSat_of_eq {α : Type} {o : Option α} {a : α} {p : α → Bool}
    (ho : o = some a) (hp : p a = true) : optSat o p = true := by
  subst ho; exact hp

theorem inRange_iff (lo hi : Option Int) (k : Int) :
    inRange lo hi k = true ↔ (∀ l, lo = some l → l ≤ k) ∧ (∀ h, hi = some h → k ≤ h) := by
  cases lo <;> cases hi <;> simp [inRange]

theorem Lit.conflict1_sound (ρ : Env) :
    ∀ a b : Lit, a.conflict1 b = true → a.sat ρ = true → b.sat ρ = true → False := by
  intro a b hc ha hb
  cases a <;> cases b <;> simp only [Lit.conflict1, Bool.false_eq_true] at hc <;>
    simp only [Bool.and_eq_true, beq_iff_eq] at hc <;>
    obtain ⟨rfl, hc⟩ := hc <;>
    simp only [Lit.sat] at ha hb <;>
    obtain ⟨k, hk1, hk2⟩ := optSat_both ha hb
  case bool.bool =>
    simp only [beq_iff_eq] at hk1 hk2; subst hk1; subst hk2
    simp at hc
  case enumIn.enumIn vs ws =>
    simp only [disjointNat, List.all_eq_true, Bool.not_eq_true', List.contains_iff_mem] at hc hk1 hk2
    have := hc k hk1; simp [hk2] at this
  case enumIn.enumNotIn vs ws =>
    simp only [List.all_eq_true, List.contains_iff_mem, Bool.not_eq_true'] at hc hk1 hk2
    have := hc k hk1; simp_all
  case intIn.intIn vs ws =>
    simp only [disjointInt, List.all_eq_true, Bool.not_eq_true', List.contains_iff_mem] at hc hk1 hk2
    have := hc k hk1; simp [hk2] at this
  case intIn.intNotIn vs ws =>
    simp only [List.all_eq_true, List.contains_iff_mem, Bool.not_eq_true'] at hc hk1 hk2
    have := hc k hk1; simp_all
  case intIn.intRange vs lo hi =>
    simp only [List.all_eq_true, List.contains_iff_mem, Bool.not_eq_true'] at hc hk1
    have := hc k hk1; simp_all
  case intRange.intRange lo₁ hi₁ lo₂ hi₂ =>
    rw [inRange_iff] at hk1 hk2
    simp only [Bool.or_eq_true] at hc
    rcases hc with hc | hc
    · split at hc
      · next l h => have := hk1.1 l rfl; have := hk2.2 h rfl; simp at hc; omega
      · cases hc
    · split at hc
      · next l h => have := hk2.1 l rfl; have := hk1.2 h rfl; simp at hc; omega
      · cases hc

theorem Lit.conflict_sound (ρ : Env) (a b : Lit) (hc : a.conflict b = true)
    (ha : a.sat ρ = true) (hb : b.sat ρ = true) : False := by
  unfold Lit.conflict at hc
  rcases Bool.or_eq_true _ _ ▸ hc with h | h
  · exact Lit.conflict1_sound ρ a b h ha hb
  · exact Lit.conflict1_sound ρ b a h hb ha

theorem atom_yes {α : Type} {o : Option α} {p : α → Bool} (h : atom o p = .yes) :
    optSat o p = true := by
  cases o with
  | none => cases h
  | some k => simp only [atom] at h; cases hp : p k <;> simp_all [Tri.ofBool, optSat]

theorem atom_no {α : Type} {o : Option α} {p : α → Bool} (h : atom o p = .no) :
    optSat o (fun k => !p k) = true := by
  cases o with
  | none => cases h
  | some k => simp only [atom] at h; cases hp : p k <;> simp_all [Tri.ofBool, optSat]

theorem cmp_yesRange (op : CmpOp) (n k : Int) (h : op.test k n = true) :
    inRange (op.yesRange n).1 (op.yesRange n).2 k = true := by
  cases op <;> simp_all [CmpOp.test, CmpOp.yesRange, inRange] <;> omega

theorem cmp_noRange (op : CmpOp) (n k : Int) (h : op.test k n = false) :
    inRange (op.noRange n).1 (op.noRange n).2 k = true := by
  cases op <;> simp_all [CmpOp.test, CmpOp.noRange, inRange] <;> omega

theorem optSat_mono {α : Type} {o : Option α} {p q : α → Bool} (h : optSat o p = true)
    (hpq : ∀ k, p k = true → q k = true) : optSat o q = true := by
  cases o with
  | none => cases h
  | some k => exact hpq k h

section
variable {ρ : Env}

mutual
theorem yesLits_sound : ∀ c : Cond, eval ρ c = .yes → ∀ l ∈ yesLits c, l.sat ρ = true
  | .bool f v, h, l, hl => by
    simp only [yesLits, List.mem_singleton] at hl; subst hl; exact atom_yes h
  | .enumIn f vs, h, l, hl => by
    simp only [yesLits, List.mem_singleton] at hl; subst hl; exact atom_yes h
  | .intIn f vs, h, l, hl => by
    simp only [yesLits, List.mem_singleton] at hl; subst hl; exact atom_yes h
  | .cmp op f n, h, l, hl => by
    simp only [yesLits, List.mem_singleton] at hl; subst hl
    exact optSat_mono (atom_yes h) (fun k hk => cmp_yesRange op n k hk)
  | .not c, h, l, hl => by
    simp only [eval, Tri.not_eq_yes] at h; simp only [yesLits] at hl
    exact noLits_sound c h l hl
  | .all cs, h, l, hl => by
    simp only [eval] at h; simp only [yesLits] at hl
    exact yesLitsAll_sound cs h l hl
  | .any _, _, l, hl => by simp [yesLits] at hl
  | .pack _ _, _, l, hl => by simp [yesLits] at hl

theorem noLits_sound : ∀ c : Cond, eval ρ c = .no → ∀ l ∈ noLits c, l.sat ρ = true
  | .bool f v, h, l, hl => by
    simp only [noLits, List.mem_singleton] at hl; subst hl
    exact optSat_mono (atom_no h) (fun k hk => by cases v <;> cases k <;> simp_all)
  | .enumIn f vs, h, l, hl => by
    simp only [noLits, List.mem_singleton] at hl; subst hl; exact atom_no h
  | .intIn f vs, h, l, hl => by
    simp only [noLits, List.mem_singleton] at hl; subst hl; exact atom_no h
  | .cmp op f n, h, l, hl => by
    simp only [noLits, List.mem_singleton] at hl; subst hl
    exact optSat_mono (atom_no h) (fun k hk => cmp_noRange op n k (by simpa using hk))
  | .not c, h, l, hl => by
    simp only [eval, Tri.not_eq_no] at h; simp only [noLits] at hl
    exact yesLits_sound c h l hl
  | .all _, _, l, hl => by simp [noLits] at hl
  | .pack _ _, _, l, hl => by simp [noLits] at hl
  | .any cs, h, l, hl => by
    simp only [eval] at h; simp only [noLits] at hl
    exact noLitsAny_sound cs h l hl

theorem yesLitsAll_sound : ∀ cs : List Cond, evalAll ρ cs = .yes → ∀ l ∈ yesLitsAll cs, l.sat ρ = true
  | [], _, l, hl => by simp [yesLitsAll] at hl
  | c :: cs, h, l, hl => by
    simp only [evalAll, Tri.and_eq_yes] at h
    simp only [yesLitsAll, List.mem_append] at hl
    rcases hl with hl | hl
    · exact yesLits_sound c h.1 l hl
    · exact yesLitsAll_sound cs h.2 l hl

theorem noLitsAny_sound : ∀ cs : List Cond, evalAny ρ cs = .no → ∀ l ∈ noLitsAny cs, l.sat ρ = true
  | [], _, l, hl => by simp [noLitsAny] at hl
  | c :: cs, h, l, hl => by
    simp only [evalAny, Tri.or_eq_no] at h
    simp only [noLitsAny, List.mem_append] at hl
    rcases hl with hl | hl
    · exact noLits_sound c h.1 l hl
    · exact noLitsAny_sound cs h.2 l hl
end

theorem anyExc_no_mem {es : List Exception} (h : anyExc ρ es = .no) :
    ∀ e ∈ es, e.value ρ = .no := by
  induction es with
  | nil => intro e he; cases he
  | cons x xs ih =>
    simp only [anyExc, Tri.or_eq_no] at h
    intro e he
    rcases List.mem_cons.1 he with rfl | hx
    · exact h.1
    · exact ih h.2 e hx

theorem Rule.yesLits_sound (r : Rule) (h : r.fires ρ = .yes) :
    ∀ l ∈ r.yesLits, l.sat ρ = true := by
  unfold Rule.fires at h
  simp only [Tri.and_eq_yes, Tri.not_eq_yes] at h
  obtain ⟨⟨ha, hv⟩, he⟩ := h
  intro l hl
  simp only [Rule.yesLits, List.mem_append, List.mem_flatMap] at hl
  rcases hl with (hl | hl) | ⟨e, hem, hl⟩
  · exact Carveout.yesLits_sound _ ha l hl
  · exact Carveout.yesLits_sound _ hv l hl
  · have hev := anyExc_no_mem he e hem
    unfold Exception.value at hev
    split at hl
    · next c hst hw => rw [hst, hw] at hev; exact noLits_sound c hev l hl
    · next c hst hw =>
      rw [hst, hw] at hev
      exact noLits_sound c (Tri.and_unknown_eq_no.1 hev) l hl
    · cases hl
end

theorem litsConflict_sound {ρ : Env} {xs ys : List Lit} (hc : litsConflict xs ys = true)
    (hx : ∀ l ∈ xs, l.sat ρ = true) (hy : ∀ l ∈ ys, l.sat ρ = true) : False := by
  simp only [litsConflict, List.any_eq_true] at hc
  obtain ⟨a, ha, b, hb, hab⟩ := hc
  exact Lit.conflict_sound ρ a b hab (hx a ha) (hy b hb)

/-- **Exclusivity by construction.** If the `yes`-literals of two rules conflict
(a decidable, syntactic check), no environment makes both rules fire `yes`. -/
theorem Rule.exclusive_of_conflict (r₁ r₂ : Rule) (hc : litsConflict r₁.yesLits r₂.yesLits = true)
    (ρ : Env) : ¬ (r₁.fires ρ = .yes ∧ r₂.fires ρ = .yes) :=
  fun ⟨h₁, h₂⟩ => litsConflict_sound hc (r₁.yesLits_sound h₁) (r₂.yesLits_sound h₂)

/-- **Dead rule.** If a rule's own `yes`-literals conflict, it can never fire `yes`. -/
theorem Rule.never_yes_of_conflict (r : Rule) (hc : litsConflict r.yesLits r.yesLits = true)
    (ρ : Env) : r.fires ρ ≠ .yes :=
  fun h => litsConflict_sound hc (r.yesLits_sound h) (r.yesLits_sound h)

end Carveout
