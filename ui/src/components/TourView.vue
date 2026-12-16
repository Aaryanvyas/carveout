<script setup lang="ts">
// The guided tour: every step is a real check on a bundled pack (src/carveout/tour.py), the
// same steps `carveout demo` walks through in a terminal.
import { computed, onMounted, ref, watch } from 'vue'
import { getMeta, getTour, type Meta, type TourStep } from '../api'
import { href, route } from '../router'
import { useCheck } from '../useCheck'
import Loading from './Loading.vue'
import ResultView from './ResultView.vue'
import VerdictPill from './VerdictPill.vue'

const steps = ref<TourStep[]>([])
const meta = ref<Meta | null>(null)
const error = ref<string | null>(null)
const { result, error: checkError, loading, previousId, input, run } = useCheck()

const stepId = computed(() => route.value.parts[1] ?? null)
const current = computed(() => steps.value.find((s) => s.id === stepId.value) ?? null)
const index = computed(() => steps.value.findIndex((s) => s.id === stepId.value))
const autoCertify = computed(() => route.value.query.get('certify') === '1')

const capabilityLabel: Record<string, string> = {
  check: 'verdict',
  'carve-outs': 'carve-outs',
  'decision-record': 'approval gate',
  delegation: 'delegation',
}

function runCurrent() {
  const s = current.value
  if (s) run({ pack: s.pack, facts: s.facts, require_approved: s.require_approved })
}

onMounted(async () => {
  try {
    ;[steps.value, meta.value] = await Promise.all([getTour(), getMeta()])
    runCurrent()
  } catch (e) {
    error.value = (e as Error).message
  }
})
watch(stepId, () => {
  result.value = null
  runCurrent()
})

function changeText(s: TourStep): string {
  const bits = Object.entries(s.changes.set).map(([k, v]) => `${k}: ${JSON.stringify(v)}`)
  bits.push(...s.changes.drop.map((k) => `${k} removed (unknown)`))
  return bits.join(', ')
}
</script>

<template>
  <Loading v-if="!steps.length" :error="error" what="the tour" />

  <!-- One step: the story, then the real result -->
  <div v-else-if="current" class="space-y-5">
    <nav class="flex items-center justify-between text-sm">
      <a :href="href('tour')">← All tour steps</a>
      <span class="text-ink/50">step {{ index + 1 }} of {{ steps.length }}</span>
      <a v-if="index + 1 < steps.length" :href="href('tour', steps[index + 1]!.id)">Next: {{ steps[index + 1]!.title }} →</a>
      <span v-else />
    </nav>
    <section class="card p-5">
      <div class="flex flex-wrap items-center gap-2">
        <h2 class="text-2xl">{{ current.title }}</h2>
      </div>
      <div class="mt-1 flex flex-wrap items-center gap-2 text-sm text-ink/70">
        <span>pack <a :href="href('packs', current.pack)">{{ current.pack }}</a></span>
        <span>· expected</span><VerdictPill :verdict="current.expect" />
        <span v-if="!current.require_approved">· --no-require-approved (draft rules decide)</span>
        <span v-else>· default: require_approved</span>
      </div>
      <p class="mt-3 text-ink-900">{{ current.story }}</p>
      <p v-if="changeText(current)" class="mt-2 text-sm text-ink/70">
        Changed from the first step: <code class="mono">{{ changeText(current) }}</code>
      </p>
      <p class="mt-2 text-sm text-ink/80"><span class="label">why</span> {{ current.why }}</p>
      <div class="mt-3 flex gap-2">
        <a class="btn-ghost no-underline" :href="href('check', current.pack) + '?step=' + current.id">Edit these facts in Check</a>
      </div>
    </section>
    <Loading v-if="!result" :error="checkError" what="the check" />
    <ResultView
      v-else-if="input"
      :result="result"
      :input="input"
      :previous-id="previousId"
      :loading="loading"
      :auto-certify="autoCertify"
      @rerun="runCurrent"
    />
  </div>

  <!-- The list of steps -->
  <div v-else class="space-y-6">
    <section>
      <h1 class="text-3xl">Check an action against the exact text of the regulation</h1>
      <p class="mt-2 max-w-3xl text-ink/80">
        carveout returns one of four verdicts, cites the provision behind every finding, escalates instead of guessing,
        and gives each decision a reproducible id. The Lean 4 kernel can check the decision. Each step below is a real
        run on a bundled pack; click one to see the result and why.
      </p>
      <dl v-if="meta" class="mt-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
        <div v-for="(m, v) in meta.verdicts" :key="v" class="card p-3">
          <dt><VerdictPill :verdict="String(v)" /></dt>
          <dd class="mt-1 text-sm text-ink/70">{{ m }}</dd>
        </div>
      </dl>
    </section>
    <ol class="grid gap-3 md:grid-cols-2">
      <li v-for="(s, i) in steps" :key="s.id">
        <a :href="href('tour', s.id)" class="card block h-full p-4 no-underline transition hover:border-gold hover:shadow">
          <div class="flex items-center gap-2">
            <span class="font-serif text-lg text-gold-600">{{ i + 1 }}</span>
            <h2 class="text-lg">{{ s.title }}</h2>
          </div>
          <div class="mt-1 flex flex-wrap items-center gap-2 text-xs text-ink/60">
            <VerdictPill :verdict="s.expect" />
            <code class="mono">{{ s.pack }}</code>
            <span class="pill bg-ink/5 text-ink/70">{{ capabilityLabel[s.capability] ?? s.capability }}</span>
          </div>
          <p class="mt-2 text-sm text-ink/80">{{ s.story }}</p>
        </a>
      </li>
      <li>
        <a :href="href('tour', steps[0]!.id) + '?certify=1'" class="card block h-full p-4 no-underline transition hover:border-gold hover:shadow">
          <div class="flex items-center gap-2">
            <span class="font-serif text-lg text-gold-600">{{ steps.length + 1 }}</span>
            <h2 class="text-lg">Certify the first decision with Lean</h2>
          </div>
          <div class="mt-1 text-xs text-ink/60">{{ meta?.lean.available ? 'Lean is installed: runs the real kernel check' : 'Lean is not installed: shows how to enable it' }}</div>
          <p class="mt-2 text-sm text-ink/80">
            The pack is exported to Lean 4 and the kernel checks that its semantics give the same verdict on the same facts.
          </p>
        </a>
      </li>
      <li>
        <a :href="href('mcp')" class="card block h-full p-4 no-underline transition hover:border-gold hover:shadow">
          <div class="flex items-center gap-2">
            <span class="font-serif text-lg text-gold-600">{{ steps.length + 2 }}</span>
            <h2 class="text-lg">The same check from a coding agent (MCP)</h2>
          </div>
          <p class="mt-2 text-sm text-ink/80">The read-only MCP server's tools, and a real check_action call.</p>
        </a>
      </li>
    </ol>
  </div>
</template>
