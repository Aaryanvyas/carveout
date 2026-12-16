import Lean
import Lexcore.Provision

/-!
# Observations: the written record of every interpretive choice

A formalisation turns legal text into definitions. Wherever that step involves a choice (an
ambiguous phrase, a carve-out, a cross-reference to text outside the model, a definition the
model depends on, a discretion left to someone, a date, a scope limit, a translation), the
formaliser writes an `Observation` next to the code it explains. An observation records:

* `kind`: one of the eight `ObservationKind`s;
* `provision` and `sha256`: the pinned provision it rests on, with the hash the formaliser read
  (a literal, checked against the generated corpus by `decide`);
* `quote`: the verbatim words it rests on (a substring of the provision's text, checked by
  `lexcore check-registry` against the corpus);
* `interpretation`: the reading chosen;
* `alternatives`: the readings considered and why each was rejected;
* `effect`: what the choice does to the formal model, and `affects`: the Lean declarations it
  shapes (written ``` ``name ```, so they must exist).

Tag each observation `@[observation]`. `#observations` prints every observation in scope (or those
under a namespace: `#observations Lexcore.UK.FSMA.S21`). Tag a module's list of citations
`@[citations]`. `#export_registry "index/registry.json"` writes both, per module, as JSON.
-/

namespace Lexcore

/-- What kind of interpretive step an observation records. -/
inductive ObservationKind where
  /-- The words admit more than one reasonable reading. -/
  | ambiguity
  /-- An exception, exemption, proviso or limit on the main rule. -/
  | carveOut
  /-- The text points elsewhere (another provision, instrument or regulator's rules). -/
  | crossReference
  /-- The rule depends on a defined term; says where the definition is and how it is modelled. -/
  | definitionDependency
  /-- Someone (a regulator, minister, firm) has a discretion the model cannot decide. -/
  | discretion
  /-- Commencement, transitional periods, dates and durations. -/
  | temporal
  /-- What the formalisation covers and what it deliberately leaves out. -/
  | scope
  /-- The model reads a translation, or language versions differ. -/
  | translation
  deriving DecidableEq, Repr, Inhabited

def ObservationKind.tag : ObservationKind → String
  | .ambiguity => "ambiguity"
  | .carveOut => "carve-out"
  | .crossReference => "cross-reference"
  | .definitionDependency => "definition-dependency"
  | .discretion => "discretion"
  | .temporal => "temporal"
  | .scope => "scope"
  | .translation => "translation"

/-- A reading that was considered and rejected. -/
structure Alternative where
  reading : String
  rejectedBecause : String
  deriving DecidableEq, Repr, Inhabited

structure Observation where
  /-- Stable slug, unique in the library, e.g. `uk.fsma.s21.territorial-limit`. -/
  id : String
  kind : ObservationKind
  /-- The provision the observation rests on (a generated `Lexcore.Corpus` definition). -/
  provision : Provision
  /-- The hash of `provision` the formaliser read: a literal. -/
  sha256 : String
  /-- Verbatim words of `provision` (whitespace-normalised substring of its text). -/
  quote : String
  /-- The reading the formalisation adopts. -/
  interpretation : String
  /-- Readings considered and rejected, each with its reason. -/
  alternatives : List Alternative := []
  /-- What the choice does to the formal model. -/
  effect : String
  /-- Declarations whose definition this choice shapes. -/
  affects : List Lean.Name := []
  deriving Repr, Inhabited

namespace Observation

/-- The literal hash still matches the generated corpus. -/
def pinned (o : Observation) : Bool := o.provision.sha256 == o.sha256

/-- Structural requirements (see FORMALISATION.md): non-empty quote, interpretation and effect;
an `ambiguity` or `translation` observation names at least one rejected alternative; every
alternative gives a reason. -/
def wf (o : Observation) : Bool :=
  o.id != "" && o.quote != "" && o.interpretation != "" && o.effect != "" &&
    (match o.kind with
      | .ambiguity | .translation => !o.alternatives.isEmpty
      | _ => true) &&
    o.alternatives.all (fun a => a.reading != "" && a.rejectedBecause != "")

/-- Pinned and well formed. A module proves `observations.all Observation.ok = true := by decide`. -/
def ok (o : Observation) : Bool := o.pinned && o.wf

/-- Human-readable form, as printed by `#observations`. -/
def render (o : Observation) : String :=
  let alts := o.alternatives.map fun a => s!"    - {a.reading}\n      rejected: {a.rejectedBecause}"
  let affects := ", ".intercalate (o.affects.map toString)
  s!"[{o.kind.tag}] {o.id}\n" ++
  s!"  provision: {o.provision.id} (as of {o.provision.asOf}, sha256 {o.sha256})\n" ++
  s!"  quote: \"{o.quote}\"\n" ++
  s!"  interpretation: {o.interpretation}\n" ++
  (if alts.isEmpty then "" else "  alternatives rejected:\n" ++ "\n".intercalate alts ++ "\n") ++
  s!"  effect on the model: {o.effect}" ++
  (if affects.isEmpty then "" else s!"\n  affects: {affects}")

end Observation

/-! ## Registry: `@[observation]`, `@[citations]`, `#observations`, `#export_registry` -/

open Lean Elab Command

initialize observationAttr : TagAttribute ←
  registerTagAttribute `observation
    "an `Lexcore.Observation` about a formalisation; listed by `#observations`"
    (validate := fun decl => do
      let info ← getConstInfo decl
      unless info.type == mkConst ``Lexcore.Observation do
        throwError "@[observation] needs a declaration of type `Lexcore.Observation`")

initialize citationsAttr : TagAttribute ←
  registerTagAttribute `citations
    "the `List Lexcore.Pin` a formalisation cites; exported by `#export_registry`"
    (validate := fun decl => do
      let info ← getConstInfo decl
      unless info.type == mkApp (mkConst ``List [Level.zero]) (mkConst ``Lexcore.Pin) do
        throwError "@[citations] needs a declaration of type `List Lexcore.Pin`")

/-- All declarations carrying `attr`, in the imported modules and the current file, with the
module that declares them. Sorted by module, then by name. -/
def taggedDecls (env : Environment) (attr : TagAttribute) : Array (Name × Name) := Id.run do
  let mut out : Array (Name × Name) := #[]
  for h : i in [0:env.header.moduleNames.size] do
    let mod := env.header.moduleNames[i]
    for d in attr.ext.getModuleEntries env i do
      out := out.push (mod, d)
  for d in (attr.ext.getState env).toList do
    out := out.push (env.mainModule, d)
  return out.qsort fun a b =>
    a.1.toString < b.1.toString || (a.1 == b.1 && a.2.toString < b.2.toString)

unsafe def evalObservationUnsafe (n : Name) : CommandElabM Observation :=
  liftTermElabM <| evalConstCheck Observation ``Lexcore.Observation n

@[implemented_by evalObservationUnsafe]
opaque evalObservation (n : Name) : CommandElabM Observation

unsafe def evalPinsUnsafe (n : Name) : CommandElabM (List Pin) :=
  -- the attribute has checked the type
  liftTermElabM <| evalConst (List Pin) n

@[implemented_by evalPinsUnsafe]
opaque evalPins (n : Name) : CommandElabM (List Pin)

/-- `#observations` prints every `@[observation]` in scope; `#observations NS` only those whose
declaration name starts with `NS`. -/
syntax (name := observationsCmd) "#observations" (ppSpace ident)? : command

@[command_elab observationsCmd]
def elabObservations : CommandElab
  | `(#observations $[$ns]?) => do
    let pre : Name := match ns with
      | some i => i.getId
      | none => .anonymous
    let decls := (taggedDecls (← getEnv) observationAttr).filter fun (_, d) => pre.isPrefixOf d
    if decls.isEmpty then
      logInfo m!"no observations{if pre.isAnonymous then "" else s!" under {pre}"}"
      return
    let mut parts : Array String := #[]
    for (mod, d) in decls do
      let o ← evalObservation d
      parts := parts.push s!"{o.render}\n  declared: {d} ({mod})"
    logInfo m!"{decls.size} observation(s)\n\n{"\n\n".intercalate parts.toList}"
  | _ => throwUnsupportedSyntax

private def jstr (s : String) : Json := Json.str s

def Provision.toJson (p : Provision) : Json :=
  Json.mkObj [("id", jstr p.id), ("source", jstr p.source), ("doc", jstr p.doc),
    ("as_of", jstr p.asOf), ("sha256", jstr p.sha256), ("url", jstr p.url),
    ("lang", jstr p.lang), ("authoritative", Json.bool p.authoritative)]

def Observation.toJson (decl : Name) (o : Observation) : Json :=
  Json.mkObj [("decl", jstr decl.toString), ("id", jstr o.id), ("kind", jstr o.kind.tag),
    ("provision", jstr o.provision.id), ("provision_sha256", jstr o.provision.sha256),
    ("sha256", jstr o.sha256), ("quote", jstr o.quote),
    ("interpretation", jstr o.interpretation),
    ("alternatives", Json.arr (o.alternatives.toArray.map fun a =>
      Json.mkObj [("reading", jstr a.reading), ("rejected_because", jstr a.rejectedBecause)])),
    ("effect", jstr o.effect),
    ("affects", Json.arr (o.affects.toArray.map fun n => jstr n.toString))]

/-- `#export_registry "path"` writes every `@[citations]` list and `@[observation]` in scope, per
module, as JSON (schema `lexcore-registry/1`). Run by `lexcore registry`. -/
syntax (name := exportRegistryCmd) "#export_registry " str : command

@[command_elab exportRegistryCmd]
def elabExportRegistry : CommandElab
  | `(#export_registry $path:str) => do
    let env ← getEnv
    let obs := taggedDecls env observationAttr
    let cits := taggedDecls env citationsAttr
    let mods := ((obs ++ cits).map (·.1)).toList.eraseDups.toArray.qsort
      (fun a b => a.toString < b.toString)
    let mut modsJson : Array Json := #[]
    for m in mods do
      let mut cs : Array Json := #[]
      for (mod, d) in cits do
        if mod == m then
          for p in ← evalPins d do
            cs := cs.push <| Json.mkObj [("decl", jstr d.toString), ("id", jstr p.id),
              ("sha256", jstr p.sha256), ("provision_sha256", jstr p.provision.sha256)]
      let mut os : Array Json := #[]
      for (mod, d) in obs do
        if mod == m then
          os := os.push (Observation.toJson d (← evalObservation d))
      modsJson := modsJson.push <| Json.mkObj
        [("module", jstr m.toString), ("citations", Json.arr cs), ("observations", Json.arr os)]
    let out := Json.mkObj [("schema", jstr "lexcore-registry/1"), ("modules", Json.arr modsJson)]
    IO.FS.writeFile path.getString (out.pretty ++ "\n")
    logInfo m!"wrote {path.getString}: {mods.size} module(s), {obs.size} observation(s)"
  | _ => throwUnsupportedSyntax

end Lexcore
