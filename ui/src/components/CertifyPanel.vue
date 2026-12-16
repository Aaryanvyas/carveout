<script setup lang="ts">
// "Certify with Lean": runs the real `carveout certify` as a background job on the server and
// polls it. The Lean kernel checks that the pack's semantics give this decision on these facts.
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { api, ApiError, getMeta, type CheckInput, type Job } from '../api'
import CopyButton from './CopyButton.vue'
import Hash from './Hash.vue'
import JsonBlock from './JsonBlock.vue'

const props = defineProps<{ input: CheckInput; auto?: boolean }>()
const available = ref<boolean | null>(null)
const howTo = ref<string[]>([])
const job = ref<Job | null>(null)
const error = ref<string | null>(null)
let timer: number | undefined

async function poll(id: string) {
  try {
    job.value = await api.job(id)
  } catch (e) {
    error.value = (e as Error).message
    return
  }
  if (job.value.state !== 'done' && job.value.state !== 'error') timer = window.setTimeout(() => poll(id), 700)
}

async function start() {
  error.value = null
  job.value = null
  try {
    const j = await api.certify(props.input)
    job.value = j
    poll(j.id)
  } catch (e) {
    if (e instanceof ApiError && e.status === 409) {
      available.value = false
    }
    error.value = (e as Error).message
  }
}

onMounted(async () => {
  const meta = await getMeta()
  available.value = meta.lean.available
  howTo.value = meta.lean.how_to_enable
  if (props.auto && available.value) start()
})
onBeforeUnmount(() => window.clearTimeout(timer))
</script>

<template>
  <section class="card p-4">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <h3 class="text-lg">Certify with Lean</h3>
      <button v-if="available" type="button" class="btn" :disabled="!!job && job.state !== 'done' && job.state !== 'error'" @click="start">
        {{ job ? 'Certify again' : 'Certify with Lean' }}
      </button>
    </div>
    <p class="mt-1 text-sm text-ink/70">
      Exports the pack to Lean 4 and has the Lean kernel check that the pack's semantics give this decision on these
      facts. Delegated packs are certified first.
    </p>
    <div v-if="available === false" class="mt-3 text-sm">
      <p class="font-medium">Lean is not installed on this machine. To enable it:</p>
      <ol class="mt-1 list-decimal space-y-1 pl-5 text-ink/80">
        <li v-for="s in howTo" :key="s">{{ s }}</li>
      </ol>
    </div>
    <p v-if="error" class="mt-3 text-sm text-violation">{{ error }}</p>
    <div v-if="job" class="mt-3 text-sm">
      <div v-if="job.state !== 'done' && job.state !== 'error'" class="flex items-center gap-2 text-ink/80">
        <span class="inline-block size-3 animate-spin rounded-full border-2 border-gold border-t-transparent" />
        {{ job.stage }} ({{ job.elapsed_s }}s)
      </div>
      <p v-else-if="job.state === 'error'" class="text-violation">Certification failed to run: {{ job.error }}</p>
      <div v-else-if="job.result" class="space-y-2">
        <div class="flex flex-wrap items-center gap-3">
          <span
            class="pill px-3 py-1 text-sm font-semibold ring-1 ring-inset"
            :class="job.result.passed ? 'bg-compliant/10 text-compliant ring-compliant/30' : 'bg-violation/10 text-violation ring-violation/30'"
            >certificate: {{ job.result.passed ? 'PASSED' : 'FAILED' }}</span
          >
          <span class="text-ink/70">expected verdict {{ String(job.result.expected.verdict) }}</span>
          <span class="text-ink/60">kernel check {{ job.result.wall_s }}s, build {{ job.result.build_s }}s</span>
        </div>
        <div class="flex flex-wrap items-center gap-3">
          <Hash :value="job.result.cert_sha256" label="certificate sha256" />
          <span class="mono text-ink/60">{{ job.result.cert_file }}</span>
        </div>
        <ul v-if="job.result.sub_certificates" class="text-ink/80">
          <li v-for="(s, k) in job.result.sub_certificates" :key="k">
            delegated <code class="mono">{{ k }}</code>: {{ s.passed ? 'PASSED' : 'FAILED' }}
          </li>
        </ul>
        <div class="flex items-center gap-2"><code class="mono">$ {{ job.result.command }}</code><CopyButton :text="job.result.command" /></div>
        <JsonBlock v-if="job.result.certificate_source" :value="job.result.certificate_source" summary="Certificate (Lean source the kernel checked)" />
        <JsonBlock v-if="!job.result.passed && job.result.output" :value="job.result.output" summary="Lean output" open />
      </div>
    </div>
  </section>
</template>
