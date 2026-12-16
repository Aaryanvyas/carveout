import Lexcore.Lits

/-! Axiom audit of the generic theorems: each must depend on at most
`propext`, `Classical.choice`, `Quot.sound` (never `sorryAx` or `Lean.ofReduceBool`). -/

#print axioms Lexcore.Rule.fires_refine
#print axioms Lexcore.eval_refine
#print axioms Lexcore.verdict_refine
#print axioms Lexcore.violation_refine
#print axioms Lexcore.violation_never_compliant
#print axioms Lexcore.compliant_refine
#print axioms Lexcore.escalate_in_scope_refine
#print axioms Lexcore.escalate_scope_unknown_may_become_notApplicable
#print axioms Lexcore.Rule.fires_ne_yes_of_marked
#print axioms Lexcore.Rule.fires_ne_yes_of_hasPendingMarked
#print axioms Lexcore.Rule.fires_ne_yes_of_marked_when
#print axioms Lexcore.Rule.marked_when_no_of_fires_yes
#print axioms Lexcore.Exception.value_marked_ne_yes
#print axioms Lexcore.Exception.value_marked_eq_no
#print axioms Lexcore.eval_pack_escalate
#print axioms Lexcore.eval_pack_yes
#print axioms Lexcore.Rule.fires_of_marked
#print axioms Lexcore.Rule.fires_no_iff_of_marked
#print axioms Lexcore.Rule.fires_drop_excluded
#print axioms Lexcore.Rule.fires_insert_excluded
#print axioms Lexcore.not_compliant_of_unapproved_finding
#print axioms Lexcore.unapproved_applicable_escalates
#print axioms Lexcore.not_compliant_of_unapproved_applicable
#print axioms Lexcore.Pack.blocks_refine
#print axioms Lexcore.violation_has_approved_rule
#print axioms Lexcore.verdict_of_scope_no
#print axioms Lexcore.verdict_of_scope_unknown
#print axioms Lexcore.compliant_scope_yes
#print axioms Lexcore.verdict_compliant_iff
#print axioms Lexcore.verdict_violation_iff
#print axioms Lexcore.verdict_notApplicable_iff
#print axioms Lexcore.compliant_iff_no_findings
#print axioms Lexcore.verdict_ne_escalate_of_total
#print axioms Lexcore.Rule.exclusive_of_conflict
#print axioms Lexcore.Rule.never_yes_of_conflict
#print axioms Lexcore.Pack.decision_congr
#print axioms Lexcore.Pack.compliant_ungated
