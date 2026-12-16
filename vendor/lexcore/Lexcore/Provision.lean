/-!
# Provisions as Lean data

A `Provision` is one entry of the pinned corpus (`corpus/<source>/<doc>.jsonl`): its stable id,
the source and document it comes from, the version date at source (`asOf`), the sha256 of its
whitespace-normalised verbatim text, and the URL of the primary source.

Every provision in the corpus is generated as a Lean definition under `Lexcore.Corpus`
(`Lexcore/Corpus/<Source>/<Doc>.lean`, by `lexcore gen-lean`). A formalisation never writes a
`Provision` by hand: it refers to the generated definition, and it *pins* the hash it read with a
string literal (`pin`). If the corpus is re-pinned to new text, the generated hash changes, the
pin no longer matches, and the formalisation's `decide` proof that its pins hold fails, so
`lake build` fails until someone reviews the formalisation against the new text.

The verbatim text itself is not in Lean (it lives in the corpus, where `lexcore verify` re-hashes
it); generated definitions carry it in their docstrings for reading only.
-/

namespace Lexcore

/-- One pinned provision of the corpus. Generated; do not construct by hand. -/
structure Provision where
  /-- Stable, source-prefixed id, e.g. `legislation-uk:ukpga/2000/8/section/21(1)`. -/
  id : String
  /-- Corpus source: `legislation-uk`, `eurlex`, `ecfr`, ... -/
  source : String
  /-- Parent document within the source, e.g. `ukpga/2000/8/section/21`. -/
  doc : String
  /-- Version (point-in-time) date of the text at the source, `YYYY-MM-DD`. -/
  asOf : String
  /-- sha256 (hex) of the UTF-8 text after whitespace normalisation. -/
  sha256 : String
  /-- The primary source URL of this provision. -/
  url : String
  /-- `rule`, `guidance`, `evidential`, `definition`, `recital` or `other`. -/
  kind : String := "rule"
  /-- Language of the pinned text (BCP 47). -/
  lang : String := "en"
  /-- `true` for a text with legal force in this language; `false` for a translation, which is
  pinned separately and never replaces the authoritative text. -/
  authoritative : Bool := true
  deriving DecidableEq, Repr, Inhabited

/-- A citation of a provision together with the hash the formaliser read, written as a literal. -/
structure Pin where
  provision : Provision
  sha256 : String
  deriving DecidableEq, Repr, Inhabited

/-- `pin p "…"`: cite `p`, asserting that its pinned text has hash `"…"`. -/
def pin (p : Provision) (sha256 : String) : Pin := ⟨p, sha256⟩

namespace Pin

/-- The literal hash still matches the generated corpus. -/
def ok (c : Pin) : Bool := c.provision.sha256 == c.sha256

def id (c : Pin) : String := c.provision.id

end Pin

/-- Every pin matches the corpus. A formalisation proves `allPinned cites = true := by decide`. -/
def allPinned (cs : List Pin) : Bool := cs.all Pin.ok

/-- Every provision id in `ids` is one of the pinned citations `cs`. -/
def citesOnly (cs : List Pin) (ids : List String) : Bool :=
  ids.all fun i => cs.any fun c => c.id == i

/-- Only authoritative texts may be pinned as the basis of a rule. -/
def allAuthoritative (cs : List Pin) : Bool := cs.all fun c => c.provision.authoritative

theorem Pin.ok_iff (c : Pin) : c.ok = true ↔ c.provision.sha256 = c.sha256 := by
  simp [Pin.ok]

theorem allPinned_mem {cs : List Pin} (h : allPinned cs = true) {c : Pin} (hc : c ∈ cs) :
    c.provision.sha256 = c.sha256 := by
  simp only [allPinned, List.all_eq_true] at h
  exact (Pin.ok_iff c).1 (h c hc)

end Lexcore
