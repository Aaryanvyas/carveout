<script setup lang="ts">
// Everything about one decision: verdict, decision id, findings, why, delegation, the cited
// provisions' verbatim text, the decision record and the Lean certificate.
import { computed } from 'vue'
import { EXIT_CODES, type CheckInput, type CheckResult } from '../api'
import { href } from '../router'
import CertifyPanel from './CertifyPanel.vue'
import CopyButton from './CopyButton.vue'
import Hash from './Hash.vue'
import JsonBlock from './JsonBlock.vue'
import KleeneTrace from './KleeneTrace.vue'
import ProvisionCard from './ProvisionCard.vue'
import StatusPill from './StatusPill.vue'
import TriChip from './TriChip.vue'
import VerdictPill from './VerdictPill.vue'

const props = defineProps<{
  result: CheckResult
  input: CheckInput
  previousId: string | null
  loading?: boolean
  autoCertify?: boolean
}>()
const emit = defineEmits<{ rerun: [] }>()

const rec = computed(() => props.result.record)
const meaning = computed(() => {
  const m: Record<string, string> = {
    compliant: 'Every applicable rule is definitely not breached.',
    violation: 'At least one counted rule definitely fires.',
    escalate: 'Something is unknown, marked or unapproved: a human must decide. Never treat this as compliant.',
    not_applicable: "The pack's scope is not met: the pack says nothing about this action. This is not compliant.",
  }
  return m[rec.value.verdict]
})
const unknownFacts = computed(() => [...new Set(rec.value.findings.flatMap((f) => f.unknown_facts))].sort())
const markedExceptions = computed(() => [...new Set(rec.value.findings.flatMap((f) => f.marked_exceptions))])
const escalatedPacks = computed(() => [...new Set(rec.value.findings.flatMap((f) => f.escalated_packs))])
const draftViolations = computed(() =>
  rec.value.findings.filter((f) => f.kind === 'violation' && rec.value.require_approved && f.rule_status !== 'approved'),
)
const sameId = computed(() => props.previousId !== null && props.previousId === rec.value.decision_id)
// In the order the findings cite them (the API returns them sorted by id).
const provisions = computed(() => {
  const order = [...new Set(rec.value.findings.flatMap((f) => f.cites.map((c) => c.id)))]
  return order.map((id) => props.result.provisions[id]).filter((p) => p !== undefined)
})
function short(text: string, n = 240): string {
  return text.length > n ? text.slice(0, n) + '…' : text
}
</script>

<template>
  <div class="space-y-5">
    <section class="card p-5">
      <div class="flex flex-wrap items-center gap-4">
        <VerdictPill :verdict="rec.verdict" size="lg" />
        <div class="text-sm text-ink/70">
          <div>
            exit code <code class="mono font-semibold text-ink">{{ EXIT_CODES[rec.verdict] }}</code>
            <span class="text-ink/50"> (only compliant exits 0)</span>
          </div>
          <div>
            pack <a :href="href('packs', rec.pack)">{{ rec.pack }}</a> {{ rec.pack_version }}
            <span class="mono text-ink/50" :title="rec.pack_digest">digest {{ rec.pack_digest.slice(0, 16) }}</span>
            · require_approved {{ rec.require_approved ? 'on (default)' : 'off: draft rules decide' }}
          </div>
        </div>
      </div>
      <p class="mt-3 text-ink-900">{{ meaning }}</p>
      <ul v-if="rec.reasons.length" class="mt-2 list-disc space-y-0.5 pl-5 text-sm text-ink/80">
        <li v-for="r in rec.reasons.slice(0, 12)" :key="r" class="break-words" :title="r">{{ short(r) }}</li>
        <li v-if="rec.reasons.length > 12" class="text-ink/50">… {{ rec.reasons.length - 12 }} more in the decision record</li>
      </ul>

      <div class="mt-4 rounded-md bg-paper p-3 ring-1 ring-ink/10">
        <div class="flex flex-wrap items-center gap-2">
          <span class="label">decision_id</span>
          <code class="mono break-all text-ink">{{ rec.decision_id }}</code>
          <CopyButton :text="rec.decision_id" />
          <button type="button" class="btn-ghost ml-auto" :disabled="loading" @click="emit('rerun')">Run again</button>
        </div>
        <p class="mt-1 text-xs text-ink/60">
          sha256 of the canonical decision record without <code class="mono">decided_at</code>: the same facts on the same
          pack version always give the same id.
          <span v-if="sameId" class="font-semibold text-compliant">Same decision_id as the previous run of this input ✓</span>
        </p>
      </div>
    </section>

    <section v-if="rec.verdict === 'escalate' || rec.verdict === 'not_applicable'" class="card p-5">
      <h3 class="text-lg">Why {{ rec.verdict === 'escalate' ? 'it escalated' : 'it is not applicable' }}</h3>
      <dl class="mt-2 space-y-2 text-sm">
        <div v-if="rec.scope !== 'yes'">
          <dt class="label">pack scope</dt>
          <dd class="mt-0.5 flex flex-wrap items-center gap-2">
            <TriChip :value="rec.scope" /> <code class="mono">{{ result.scope_expr }}</code>
            <span v-if="rec.scope_unknown_facts.length">missing: <code class="mono">{{ rec.scope_unknown_facts.join(', ') }}</code></span>
          </dd>
        </div>
        <div v-if="unknownFacts.length">
          <dt class="label">unknown facts (absent or null: no defaults)</dt>
          <dd class="mt-0.5 flex flex-wrap gap-1">
            <code v-for="f in unknownFacts" :key="f" class="mono rounded bg-escalate/10 px-1.5 text-escalate">{{ f }}</code>
          </dd>
        </div>
        <div v-if="markedExceptions.length">
          <dt class="label">marked carve-outs: known, not yet encoded, so they count as unknown</dt>
          <dd class="mt-0.5 flex flex-wrap gap-1">
            <code v-for="f in markedExceptions" :key="f" class="mono rounded bg-ink/5 px-1.5">{{ f }}</code>
          </dd>
        </div>
        <div v-if="escalatedPacks.length">
          <dt class="label">delegated packs that escalated</dt>
          <dd class="mt-0.5"><code class="mono">{{ escalatedPacks.join(', ') }}</code></dd>
        </div>
        <div v-if="draftViolations.length || rec.unapproved_rules.length">
          <dt class="label">require_approved: rules that are not approved</dt>
          <dd class="mt-0.5 text-ink/80">
            {{ draftViolations.length + rec.unapproved_rules.length }} applicable rule(s) are draft. With require_approved on
            (the default), a draft rule cannot support a verdict other than escalate.
            <code class="mono">--no-require-approved</code> lets draft rules decide.
          </dd>
        </div>
      </dl>
    </section>

    <section v-if="rec.findings.length" class="card p-5">
      <h3 class="text-lg">Findings</h3>
      <ul class="mt-2 space-y-2">
        <li v-for="f in rec.findings" :key="f.rule" class="rounded-md border border-ink/10 p-3">
          <div class="flex flex-wrap items-center gap-2">
            <VerdictPill :verdict="f.kind" />
            <a class="mono font-semibold" :href="href('packs', rec.pack, 'rules', f.rule)">{{ f.rule }}</a>
            <StatusPill :status="f.rule_status" />
          </div>
          <div class="mt-1 text-sm text-ink/80">{{ result.rule_titles[f.rule] }}</div>
          <div class="mt-1 text-xs text-ink/60">
            cites <code v-for="c in f.cites.slice(0, 4)" :key="c.id" class="mono mr-2">{{ c.id }}</code>
            <span v-if="f.cites.length > 4">and {{ f.cites.length - 4 }} more (below)</span>
          </div>
        </li>
      </ul>
    </section>

    <section v-if="Object.keys(rec.sub_decisions).length" class="card p-5">
      <h3 class="text-lg">Delegated packs</h3>
      <p class="text-sm text-ink/70">
        A rule here asks another pack for its verdict on the same facts (<code class="mono">{pack: [id, verdict]}</code>).
        If that pack escalates, the answer is unknown.
      </p>
      <ul class="mt-2 space-y-1 text-sm">
        <li v-for="(d, k) in rec.sub_decisions" :key="k" class="flex flex-wrap items-center gap-2">
          <a :href="href('packs', String(k))">{{ k }}</a> {{ d.pack_version }}
          <span class="text-ink/50">→</span>
          <VerdictPill :verdict="d.verdict" />
          <code class="mono text-ink/60" :title="d.decision_id">decision_id {{ d.decision_id.slice(0, 16) }}…</code>
        </li>
      </ul>
    </section>

    <section v-if="result.trace.length" class="card p-5">
      <h3 class="text-lg">Why: the evaluation, rule by rule</h3>
      <KleeneTrace class="mt-2" :trace="result.trace" />
    </section>

    <section v-if="provisions.length" class="card p-5">
      <h3 class="text-lg">Cited provisions</h3>
      <p class="text-sm text-ink/70">
        The text each finding cites, from the corpus, pinned by sha256. If the text changes, a reviewed or approved rule
        drops back to draft.
      </p>
      <div class="mt-3 space-y-3">
        <ProvisionCard v-for="p in provisions.slice(0, 6)" :key="p.id" :p="p" />
        <details v-if="provisions.length > 6">
          <summary class="cursor-pointer text-sm">{{ provisions.length - 6 }} more cited provision(s)</summary>
          <div class="mt-3 space-y-3"><ProvisionCard v-for="p in provisions.slice(6)" :key="p.id" :p="p" /></div>
        </details>
      </div>
    </section>

    <CertifyPanel :key="rec.decision_id" :input="input" :auto="autoCertify" />

    <section class="card space-y-3 p-5">
      <h3 class="text-lg">Decision record</h3>
      <div class="flex flex-wrap items-center gap-2 text-sm">
        <span class="text-ink/70">Same check from a terminal:</span>
        <code class="mono">$ {{ result.command }}</code><CopyButton :text="result.command" />
      </div>
      <div class="flex flex-wrap gap-3 text-xs text-ink/60">
        <Hash :value="rec.pack_digest" label="pack digest" />
        <span>engine {{ rec.engine_version }}</span>
        <span>decided_at {{ rec.decided_at }}</span>
      </div>
      <JsonBlock :value="rec" summary="Full decision record (JSON, as carveout check --json prints it)" />
    </section>
  </div>
</template>
