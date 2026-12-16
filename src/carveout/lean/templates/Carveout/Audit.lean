import Carveout.Lits

/-! Axiom audit of the generic theorems: each must depend on at most
`propext`, `Classical.choice`, `Quot.sound` (never `sorryAx` or `Lean.ofReduceBool`). -/

#print axioms Carveout.Rule.fires_refine
#print axioms Carveout.eval_refine
#print axioms Carveout.verdict_refine
#print axioms Carveout.violation_refine
#print axioms Carveout.violation_never_compliant
#print axioms Carveout.compliant_refine
#print axioms Carveout.escalate_in_scope_refine
#print axioms Carveout.escalate_scope_unknown_may_become_notApplicable
#print axioms Carveout.Rule.fires_ne_yes_of_marked
#print axioms Carveout.Rule.fires_ne_yes_of_hasPendingMarked
#print axioms Carveout.Rule.fires_ne_yes_of_marked_when
#print axioms Carveout.Rule.marked_when_no_of_fires_yes
#print axioms Carveout.Exception.value_marked_ne_yes
#print axioms Carveout.Exception.value_marked_eq_no
#print axioms Carveout.eval_pack_escalate
#print axioms Carveout.eval_pack_yes
#print axioms Carveout.Rule.fires_of_marked
#print axioms Carveout.Rule.fires_no_iff_of_marked
#print axioms Carveout.Rule.fires_drop_excluded
#print axioms Carveout.Rule.fires_insert_excluded
#print axioms Carveout.not_compliant_of_unapproved_finding
#print axioms Carveout.unapproved_applicable_escalates
#print axioms Carveout.not_compliant_of_unapproved_applicable
#print axioms Carveout.Pack.blocks_refine
#print axioms Carveout.violation_has_approved_rule
#print axioms Carveout.verdict_of_scope_no
#print axioms Carveout.verdict_of_scope_unknown
#print axioms Carveout.compliant_scope_yes
#print axioms Carveout.verdict_compliant_iff
#print axioms Carveout.verdict_violation_iff
#print axioms Carveout.verdict_notApplicable_iff
#print axioms Carveout.compliant_iff_no_findings
#print axioms Carveout.verdict_ne_escalate_of_total
#print axioms Carveout.Rule.exclusive_of_conflict
#print axioms Carveout.Rule.never_yes_of_conflict
