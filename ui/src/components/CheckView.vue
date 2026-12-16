<script setup lang="ts">
// Check facts against a pack: pick a pack, paste or edit YAML/JSON facts (or load one of the
// pack's scenarios or a tour step), and run the real engine.
import { computed, onMounted, ref, watch } from 'vue'
import { factsToText, getMeta, getPack, getTour, type Meta, type PackDetail, type TourStep } from '../api'
import { go, route } from '../router'
import { useCheck } from '../useCheck'
import FactsTable from './FactsTable.vue'
import Loading from './Loading.vue'
import ResultView from './ResultView.vue'

const meta = ref<Meta | null>(null)
const tour = ref<TourStep[]>([])
const detail = ref<PackDetail | null>(null)
const pack = ref('')
const factsText = ref('')
const draftsDecide = ref(true)
const example = ref('')
const loadError = ref<string | null>(null)
const { result, error, loading, previousId, input, run } = useCheck()

const steps = computed(() => tour.value.filter((s) => s.pack === pack.value))

async function loadPack(id: string) {
  detail.value = null
  try {
    detail.value = await getPack(id)
  } catch (e) {
    loadError.value = (e as Error).message
  }
}

function applyExample(value: string) {
  if (value.startsWith('step:')) {
    const s = tour.value.find((t) => t.id === value.slice(5))
    if (s) {
      factsText.value = factsToText(s.facts)
      draftsDecide.value = !s.require_approved
    }
  } else if (value.startsWith('scenario:') && detail.value) {
    const s = detail.value.scenarios_detail[Number(value.slice(9))]
    if (s) {
      factsText.value = factsToText(s.facts)
      draftsDecide.value = !s.require_approved
    }
  }
}

function submit() {
  run({ pack: pack.value, facts_text: factsText.value, require_approved: !draftsDecide.value })
}

async function fromRoute() {
  const id = route.value.parts[1] ?? pack.value ?? ''
  if (id && id !== pack.value) {
    pack.value = id
    await loadPack(id)
  }
  const q = route.value.query
  const step = q.get('step')
  const scen = q.get('scenario')
  if (step) example.value = `step:${step}`
  else if (scen !== null) example.value = `scenario:${scen}`
  if (example.value) applyExample(example.value)
  if (q.get('run') === '1' || step) submit()
}

onMounted(async () => {
  try {
    ;[meta.value, tour.value] = await Promise.all([getMeta(), getTour()])
  } catch (e) {
    loadError.value = (e as Error).message
    return
  }
  if (!route.value.parts[1]) {
    // Default: the first tour step, so the form is never empty.
    const s = tour.value[0]
    if (s) {
      pack.value = s.pack
      await loadPack(s.pack)
      example.value = `step:${s.id}`
      applyExample(example.value)
    }
  } else {
    await fromRoute()
  }
})

watch(
  () => route.value.parts[1],
  (id) => {
    if (id && id !== pack.value) fromRoute()
  },
)

function onPackChange() {
  example.value = ''
  factsText.value = ''
  result.value = null
  go('check', pack.value)
}
</script>

<template>
  <Loading v-if="!meta" :error="loadError" what="packs" />
  <div v-else class="space-y-5">
    <h1 class="text-3xl">Check</h1>
    <form class="card grid gap-4 p-5 lg:grid-cols-[1fr_20rem]" @submit.prevent="submit">
      <div class="space-y-3">
        <div class="grid gap-3 sm:grid-cols-2">
          <label class="block">
            <span class="label">Pack</span>
            <select v-model="pack" class="mt-1 w-full rounded-md border border-ink/20 bg-white px-2 py-1.5 text-sm" @change="onPackChange">
              <option v-for="p in meta.packs" :key="p.id" :value="p.id">{{ p.id }}: {{ p.title }}</option>
            </select>
          </label>
          <label class="block">
            <span class="label">Load an example</span>
            <select
              v-model="example"
              class="mt-1 w-full rounded-md border border-ink/20 bg-white px-2 py-1.5 text-sm"
              :disabled="!detail"
              @change="applyExample(example)"
            >
              <option value="">choose…</option>
              <optgroup v-if="steps.length" label="Tour steps">
                <option v-for="s in steps" :key="s.id" :value="`step:${s.id}`">{{ s.title }} ({{ s.expect }})</option>
              </optgroup>
              <optgroup v-if="detail" label="The pack's scenarios">
                <option v-for="(s, i) in detail.scenarios_detail" :key="i" :value="`scenario:${i}`">
                  [{{ s.expect }}] {{ s.name }}
                </option>
              </optgroup>
            </select>
          </label>
        </div>
        <label class="block">
          <span class="label">Facts (YAML or JSON; missing or null = unknown)</span>
          <textarea
            v-model="factsText"
            rows="14"
            spellcheck="false"
            class="mt-1 w-full rounded-md border border-ink/20 bg-white p-2 font-mono text-xs leading-relaxed"
            placeholder="promo.targets_gb: true"
          />
        </label>
      </div>
      <div class="space-y-3 text-sm">
        <label class="flex items-start gap-2">
          <input v-model="draftsDecide" type="checkbox" class="mt-1 accent-ink" />
          <span>
            <strong>Let draft rules decide</strong> (<code class="mono">--no-require-approved</code>)
            <span class="mt-1 block text-ink/70">
              Off by default in the CLI: an applicable rule that is not approved forces escalate. Every bundled rule is
              draft, so with this off every check that reaches a rule escalates. Turn it on to see what the draft rules say.
            </span>
          </span>
        </label>
        <button type="submit" class="btn w-full justify-center" :disabled="loading || !pack">{{ loading ? 'Checking…' : 'Run check' }}</button>
        <p v-if="error" class="rounded-md bg-violation/5 p-2 text-violation">{{ error }}</p>
        <details v-if="detail">
          <summary class="cursor-pointer">Declared facts ({{ Object.keys(detail.facts).length }})</summary>
          <FactsTable class="mt-2 max-h-96 overflow-auto" :facts="detail.facts" />
        </details>
      </div>
    </form>
    <ResultView v-if="result && input" :result="result" :input="input" :previous-id="previousId" :loading="loading" @rerun="run(input)" />
  </div>
</template>
