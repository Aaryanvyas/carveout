<script setup lang="ts">
// The strong-Kleene evaluation of each rule: fires = applies AND violated AND NOT (any exception).
import { computed, ref } from 'vue'
import type { TraceRow } from '../api'
import StatusPill from './StatusPill.vue'
import TriChip from './TriChip.vue'

const props = defineProps<{ trace: TraceRow[] }>()
const showAll = ref(false)
const relevant = computed(() => props.trace.filter((t) => t.fires !== 'no'))
const quiet = computed(() => props.trace.filter((t) => t.fires === 'no'))
const rows = computed(() => (showAll.value ? [...relevant.value, ...quiet.value] : relevant.value))

function why(t: TraceRow): string {
  if (t.fires === 'no') {
    if (t.applies === 'no') return 'does not apply'
    if (t.violated === 'no') return 'not violated'
    return 'an exception definitely holds'
  }
  if (t.fires === 'yes') return 'applies, violated, and every exception is definitely false'
  const parts = []
  if (t.applies === 'unknown') parts.push('whether it applies is unknown')
  if (t.violated === 'unknown') parts.push('whether it is violated is unknown')
  if (t.defeated === 'unknown') parts.push('an exception is unknown or marked')
  return parts.join('; ')
}
</script>

<template>
  <div>
    <p class="text-sm text-ink/70">
      Each rule is <code class="mono">applies AND violated AND NOT (any exception)</code> in strong Kleene logic:
      YES AND UNKNOWN is UNKNOWN, NO AND UNKNOWN is NO. An absent fact is UNKNOWN; there are no defaults.
    </p>
    <p v-if="!relevant.length" class="mt-3 text-sm text-ink/70">No rule fires or is unknown.</p>
    <ul class="mt-3 space-y-2">
      <li v-for="t in rows" :key="t.rule" class="rounded-md border border-ink/10 bg-white p-3">
        <div class="flex flex-wrap items-center gap-2">
          <code class="mono font-semibold">{{ t.rule }}</code>
          <StatusPill :status="t.status" />
        </div>
        <div class="mt-0.5 text-sm text-ink/70">{{ t.title }}</div>
        <div class="mt-2 flex flex-wrap items-center gap-1.5 text-xs">
          <TriChip :value="t.applies" label="applies" />
          <span class="text-ink/50">AND</span>
          <TriChip :value="t.violated" label="violated" />
          <span class="text-ink/50">AND NOT</span>
          <TriChip :value="t.defeated" label="exception" />
          <span class="text-ink/50">=</span>
          <TriChip :value="t.fires" label="fires" />
          <span class="ml-1 text-ink/60">{{ why(t) }}</span>
        </div>
        <details v-if="t.fires !== 'no'" class="mt-2 text-xs">
          <summary class="cursor-pointer text-ink/70">conditions and {{ t.exceptions.length }} exception(s)</summary>
          <div class="mt-1 space-y-1">
            <div><span class="label">applies</span> <code class="mono">{{ t.applies_expr }}</code></div>
            <div><span class="label">violated</span> <code class="mono">{{ t.violated_expr }}</code></div>
            <ul class="mt-1 grid gap-1 sm:grid-cols-2">
              <li v-for="e in t.exceptions" :key="e.id" class="flex items-center gap-1.5">
                <TriChip :value="e.value" />
                <StatusPill :status="e.status" />
                <code class="mono truncate" :title="e.id">{{ e.id }}</code>
              </li>
            </ul>
          </div>
        </details>
      </li>
    </ul>
    <button v-if="quiet.length" type="button" class="btn-ghost mt-3" @click="showAll = !showAll">
      {{ showAll ? 'Hide' : 'Show' }} the {{ quiet.length }} rule(s) that do not fire
    </button>
  </div>
</template>
