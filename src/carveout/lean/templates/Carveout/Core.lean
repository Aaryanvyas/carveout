/-!
# Carveout core: three-valued conditions, defeasible rules, pack verdicts

Static and hand-written; copied verbatim into every exported pack project.
This file is the Lean transcription of SPEC.md § "Semantics" and is kept
deliberately small: certificates import only this module and the generated
`CarveoutPack.Pack`.

* Facts are identified by `Nat` indices (the exporter emits named aliases).
  An `Env` gives, per fact, `some v` (known) or `none` (unknown / absent).
  Bool, enum and integer facts live in separate partial maps, so a condition
  can never read a value of the wrong type.
* `eval : Env → Cond → Tri` is total (Kleene strong connectives).
* `Rule.fires = A ∧ V ∧ ¬(E₁ ∨ … ∨ Eₙ)` with `encoded ↦ when`,
  `marked ↦ when ∧ unknown` (`unknown` without `when`), `excluded ↦ no`.
* Delegation `{pack: [id, v]}` is `.pack i v`: the verdict of sub-pack `i` on the same input
  is an *input* (`Env.pack i`), proved separately by the sub-pack's own certificate. An
  escalated (or absent) sub-verdict is `unknown`; otherwise `yes` iff it equals `v`.
* `Pack.verdict` evaluates the pack scope first, then the rules.
-/

namespace Carveout

/-! ## Three-valued truth -/

inductive Tri where
  | yes
  | no
  | unknown
  deriving DecidableEq, Repr, Inhabited

namespace Tri

def not : Tri → Tri
  | yes => no
  | no => yes
  | unknown => unknown

/-- Kleene strong conjunction. -/
def and : Tri → Tri → Tri
  | no, _ => no
  | _, no => no
  | yes, yes => yes
  | _, _ => unknown

/-- Kleene strong disjunction. -/
def or : Tri → Tri → Tri
  | yes, _ => yes
  | _, yes => yes
  | no, no => no
  | _, _ => unknown

def ofBool : Bool → Tri
  | true => yes
  | false => no

/-- Information order: `unknown ⊑ x`, and a definite value is only below itself.
`a.le b` reads "`b` is at least as informed as `a`". -/
def le : Tri → Tri → Bool
  | unknown, _ => true
  | yes, yes => true
  | no, no => true
  | _, _ => false

end Tri

/-- The four pack-level answers. `notApplicable` is a distinct constructor:
it cannot be confused with `compliant`. -/
inductive Verdict where
  | compliant
  | violation
  | escalate
  | notApplicable
  deriving DecidableEq, Repr

/-! ## Facts and environments -/

inductive FactTy where
  | bool
  /-- An enum with `card` values, encoded as `0 … card-1` in declaration order. -/
  | enum (card : Nat)
  | int
  deriving DecidableEq, Repr

structure FactDecl where
  name : String
  ty : FactTy
  deriving DecidableEq, Repr

/-- A three-valued fact environment: `none` means unknown (absent). `pack i` is the verdict
of delegated pack `i` on the same input (an input to this pack; `none` = not supplied). -/
structure Env where
  bool : Nat → Option Bool
  enum : Nat → Option Nat
  int : Nat → Option Int
  pack : Nat → Option Verdict := fun _ => none

def assoc {α : Type} : List (Nat × α) → Nat → Option α
  | [], _ => none
  | (k, v) :: kvs, f => if k == f then some v else assoc kvs f

def Env.ofLists (bs : List (Nat × Bool)) (es : List (Nat × Nat)) (is : List (Nat × Int))
    (ps : List (Nat × Verdict) := []) : Env :=
  ⟨assoc bs, assoc es, assoc is, assoc ps⟩

def Env.empty : Env := ⟨fun _ => none, fun _ => none, fun _ => none, fun _ => none⟩

/-- `ρ'` refines `ρ`: every fact known in `ρ` has the same value in `ρ'`;
`ρ'` may additionally know facts that `ρ` leaves unknown. A definite (non-`escalate`)
sub-pack verdict is kept; an `escalate` one may become anything — which is exactly what the
sub-pack's own `verdict_refine` allows when the shared input is refined. -/
def Env.Refines (ρ' ρ : Env) : Prop :=
  (∀ f b, ρ.bool f = some b → ρ'.bool f = some b) ∧
  (∀ f k, ρ.enum f = some k → ρ'.enum f = some k) ∧
  (∀ f n, ρ.int f = some n → ρ'.int f = some n) ∧
  (∀ i v, ρ.pack i = some v → v ≠ .escalate → ρ'.pack i = some v)

/-! ## Conditions -/

inductive CmpOp where
  | ge
  | gt
  | le
  | lt
  deriving DecidableEq, Repr

/-- `op.test k n` is `k op n`, e.g. `CmpOp.ge.test k n = (k ≥ n)`. -/
def CmpOp.test : CmpOp → Int → Int → Bool
  | .ge, k, n => decide (n ≤ k)
  | .gt, k, n => decide (n < k)
  | .le, k, n => decide (k ≤ n)
  | .lt, k, n => decide (k < n)

/-- SPEC condition grammar, typed. `fact` ↦ `.bool f true`; `{eq: [f, v]}` ↦
`.bool f v` / `.enumIn f [v]` / `.intIn f [v]`; `{in: …}` ↦ `.enumIn` / `.intIn`. -/
inductive Cond where
  | bool (f : Nat) (v : Bool)
  | enumIn (f : Nat) (vs : List Nat)
  | intIn (f : Nat) (vs : List Int)
  | cmp (op : CmpOp) (f : Nat) (n : Int)
  | not (c : Cond)
  | all (cs : List Cond)
  | any (cs : List Cond)
  /-- Delegation: the verdict of sub-pack `p` (index into `Pack.subpacks`) is `v`. -/
  | pack (p : Nat) (v : Verdict)
  deriving Repr

/-- An atomic test on a possibly-unknown value. -/
def atom {α : Type} (o : Option α) (p : α → Bool) : Tri :=
  match o with
  | none => .unknown
  | some a => Tri.ofBool (p a)

/-- A delegated verdict as a truth value: `escalate` (or absent) ↦ `unknown`, so neither
`{pack: [P, v]}` nor its negation is ever `yes` on an escalated sub-pack (fail closed). -/
def packAtom (o : Option Verdict) (v : Verdict) : Tri :=
  match o with
  | none => .unknown
  | some .escalate => .unknown
  | some w => Tri.ofBool (w == v)

mutual
def eval (ρ : Env) : Cond → Tri
  | .bool f v => atom (ρ.bool f) (· == v)
  | .enumIn f vs => atom (ρ.enum f) (vs.contains ·)
  | .intIn f vs => atom (ρ.int f) (vs.contains ·)
  | .cmp op f n => atom (ρ.int f) (op.test · n)
  | .not c => (eval ρ c).not
  | .all cs => evalAll ρ cs
  | .any cs => evalAny ρ cs
  | .pack p v => packAtom (ρ.pack p) v

def evalAll (ρ : Env) : List Cond → Tri
  | [] => .yes
  | c :: cs => Tri.and (eval ρ c) (evalAll ρ cs)

def evalAny (ρ : Env) : List Cond → Tri
  | [] => .no
  | c :: cs => Tri.or (eval ρ c) (evalAny ρ cs)
end

-- Well-typedness of a condition against a fact schema (`s[f]` is the type of fact `f`).
mutual
def Cond.wt (s : List FactTy) : Cond → Bool
  | .bool f _ => s[f]? == some .bool
  | .enumIn f vs =>
    match s[f]? with
    | some (.enum n) => vs.all (· < n)
    | _ => false
  | .intIn f _ => s[f]? == some .int
  | .cmp _ f _ => s[f]? == some .int
  | .not c => Cond.wt s c
  | .all cs => Cond.wtList s cs
  | .any cs => Cond.wtList s cs
  | .pack _ _ => true

def Cond.wtList (s : List FactTy) : List Cond → Bool
  | [] => true
  | c :: cs => Cond.wt s c && Cond.wtList s cs
end

/-! ## Exceptions and rules -/

inductive ExcStatus where
  | encoded
  | marked
  | excluded
  deriving DecidableEq, Repr

structure Exception where
  id : String
  status : ExcStatus
  /-- Required for `encoded`; optional for `marked` (a necessary condition: when it is `no`
  the carve-out cannot apply); ignored for `excluded`. -/
  «when» : Option Cond := none
  reason : String := ""
  cites : List String := []
  /-- Handled exception markers, split as `(provision id, marker id)`. -/
  handles : List (String × String) := []

/-- SPEC: `encoded ↦ when`, `marked ↦ when ∧ unknown` (`unknown` without `when`),
`excluded ↦ no`. An `encoded` exception without `when` (rejected by lint) evaluates to
`unknown` (fail closed). -/
def Exception.value (ρ : Env) (e : Exception) : Tri :=
  match e.status with
  | .encoded =>
    match e.when with
    | some c => eval ρ c
    | none => .unknown
  | .marked =>
    match e.when with
    | some c => Tri.and (eval ρ c) .unknown
    | none => .unknown
  | .excluded => .no

/-- SPEC lint 4: `encoded` has `when`; `marked` and `excluded` have a non-empty `reason`. -/
def Exception.wf (e : Exception) : Bool :=
  match e.status with
  | .encoded => e.when.isSome
  | .marked => !e.reason.isEmpty
  | .excluded => !e.reason.isEmpty

def anyExc (ρ : Env) : List Exception → Tri
  | [] => .no
  | e :: es => Tri.or (e.value ρ) (anyExc ρ es)

inductive RuleStatus where
  | draft
  | reviewed
  | approved
  deriving DecidableEq, Repr

structure Rule where
  id : String
  title : String := ""
  cites : List String
  status : RuleStatus
  applies : Cond
  violated : Cond
  exceptions : List Exception := []

/-- `fires = A ∧ V ∧ ¬(E₁ ∨ … ∨ Eₙ)` (Kleene). -/
def Rule.fires (ρ : Env) (r : Rule) : Tri :=
  Tri.and (Tri.and (eval ρ r.applies) (eval ρ r.violated)) (anyExc ρ r.exceptions).not

/-- The rule has a `marked` (known but not yet encoded) exception without a `when`: it can
never report a violation. -/
def Rule.hasPendingMarked (r : Rule) : Bool :=
  r.exceptions.any (fun e => e.status == .marked && e.when.isNone)

def Rule.wt (s : List FactTy) (r : Rule) : Bool :=
  r.applies.wt s && r.violated.wt s &&
    r.exceptions.all fun e => match e.when with
      | some c => c.wt s
      | none => true

/-! ## Packs and verdicts -/

inductive FindingKind where
  | violation
  | escalate
  deriving DecidableEq, Repr

structure Pack where
  id : String
  facts : List FactDecl := []
  /-- pack.yaml `scope`; absent ↦ `all []` (= yes). -/
  scope : Cond := .all []
  requireApproved : Bool := true
  rules : List Rule
  /-- Delegated pack ids; `Cond.pack i _` refers to `subpacks[i]`. -/
  subpacks : List String := []

def Pack.schema (p : Pack) : List FactTy := p.facts.map (·.ty)

/-- A definite `yes` from rule `r` is a `violation` iff `r` is approved, or the
pack does not require approval. -/
def Pack.binding (p : Pack) (r : Rule) : Bool :=
  r.status == .approved || !p.requireApproved

/-- SPEC (require_approved): a non-approved rule whose `applies` is not definitely `no`
blocks `compliant`, even if it did not fire ("a draft rule that merely didn't fire can't
vouch for compliance"). -/
def Pack.blocks (p : Pack) (ρ : Env) (r : Rule) : Bool :=
  p.requireApproved && r.status != .approved && eval ρ r.applies != .no

def Rule.finding? (ρ : Env) (r : Rule) : Option FindingKind :=
  match r.fires ρ with
  | .yes => some .violation
  | .unknown => some .escalate
  | .no => none

/-- Rule-level findings `(rule id, kind)` in pack order; empty unless scope is `yes`. -/
def Pack.findings (p : Pack) (ρ : Env) : List (String × FindingKind) :=
  match eval ρ p.scope with
  | .yes => p.rules.filterMap fun r => (r.finding? ρ).map (r.id, ·)
  | _ => []

/-- `unapproved_rules`: ids of the rules that `blocks`; empty unless scope is `yes`. -/
def Pack.unapproved (p : Pack) (ρ : Env) : List String :=
  match eval ρ p.scope with
  | .yes => (p.rules.filter (p.blocks ρ)).map (·.id)
  | _ => []

/-- SPEC pack verdict: scope first; then a binding definite violation; then any finding
(`fires ≠ no`) or any blocking non-approved rule escalates; otherwise `compliant`. -/
def Pack.verdict (p : Pack) (ρ : Env) : Verdict :=
  match eval ρ p.scope with
  | .no => .notApplicable
  | .unknown => .escalate
  | .yes =>
    if p.rules.any (fun r => r.fires ρ == .yes && p.binding r) then .violation
    else if p.rules.any (fun r => r.fires ρ != .no || p.blocks ρ r) then .escalate
    else .compliant

structure Decision where
  verdict : Verdict
  findings : List (String × FindingKind)
  unapproved : List String := []
  deriving DecidableEq, Repr

def Pack.decision (p : Pack) (ρ : Env) : Decision :=
  ⟨p.verdict ρ, p.findings ρ, p.unapproved ρ⟩

/-! ## Rendering (used by the differential test) -/

def FindingKind.tag : FindingKind → String
  | .violation => "violation"
  | .escalate => "escalate"

def Verdict.tag : Verdict → String
  | .compliant => "compliant"
  | .violation => "violation"
  | .escalate => "escalate"
  | .notApplicable => "not_applicable"

def Decision.render (d : Decision) : String :=
  d.verdict.tag ++ "|" ++ ",".intercalate (d.findings.map fun (r, k) => r ++ "=" ++ k.tag) ++
    "|" ++ ",".intercalate d.unapproved

end Carveout
