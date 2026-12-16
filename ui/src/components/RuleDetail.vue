<script setup lang="ts">
// One rule: its conditions, exceptions, and the verbatim provisions it cites with every
// carve-out marker and how the rule handles it (lint L1).
import { computed, onMounted, ref } from 'vue'
import { api, type MarkerHandling, type RuleDetail } from '../api'
import { href } from '../router'
import Loading from './Loading.vue'
import ProvisionCard from './ProvisionCard.vue'
import StatusPill from './StatusPill.vue'

const props = defineProps<{ pack: string; rule: string }>()
const info = ref<RuleDetail | null>(null)
const error = ref<string | null>(null)
const shown = ref(5)
onMounted(async () => {
  try {
    info.value = await api.rule(props.pack, props.rule)
  } catch (e) {
    error.value = (e as Error).message
  }
})

const handling = computed<Record<string, MarkerHandling>>(() =>
  Object.fromEntries((info.value?.markers ?? []).map((m) => [m.marker, m])),
)
const reasons = computed<Record<string, string | null>>(() =>
  Object.fromEntries((info.value?.exceptions ?? []).map((e) => [e.id, e.reason])),
)
const markerCounts = computed(() => {
  const c: Record<string, number> = {}
  for (const m of info.value?.markers ?? []) c[m.status ?? 'unhandled'] = (c[m.status ?? 'unhandled'] ?? 0) + 1
  return c
})
const unhandled = computed(() => (info.value?.markers ?? []).filter((m) => !m.handled_by).length)
</script>

<template>
  <Loading v-if="!info" :error="error" what="the rule" />
  <div v-else class="space-y-5">
    <a :href="href('packs', pack)">← {{ pack }}</a>
    <section class="card p-5">
      <div class="flex flex-wrap items-center gap-2">
        <code class="mono font-semibold">{{ info.rule }}</code>
        <StatusPill :status="info.status" />
        <span v-if="info.effective_status !== info.status" class="text-xs">effective <StatusPill :status="info.effective_status" /></span>
        <span v-if="info.file" class="mono text-xs text-ink/50">{{ info.file }}</span>
      </div>
      <h1 class="mt-2 text-2xl">{{ info.title }}</h1>
      <p v-if="info.notes" class="mt-2 text-sm text-ink/70">{{ info.notes }}</p>
      <dl class="mt-3 space-y-1 text-sm">
        <div><dt class="label inline">applies</dt> <dd class="inline"><code class="mono">{{ info.applies }}</code></dd></div>
        <div><dt class="label inline">violated</dt> <dd class="inline"><code class="mono">{{ info.violated }}</code></dd></div>
      </dl>
      <p class="mt-2 text-xs text-ink/60">{{ info.semantics }}</p>
    </section>

    <section class="card p-5">
      <h2 class="text-xl">Carve-outs in the cited text</h2>
      <p class="mt-1 text-sm text-ink/70">
        The ingest detector found {{ info.markers.length }} carve-out marker(s) in the provisions this rule cites. Lint L1
        fails unless each one is handled: encoded as a condition, marked (known but not encoded, so it escalates) or
        excluded with a reason.
      </p>
      <div class="mt-2 flex flex-wrap items-center gap-3 text-sm">
        <span v-for="(n, st) in markerCounts" :key="st" class="flex items-center gap-1"><StatusPill :status="st === 'unhandled' ? null : String(st)" /> {{ n }}</span>
        <span :class="unhandled ? 'text-violation' : 'text-compliant'">{{ unhandled ? `${unhandled} unhandled: L1 fails` : 'all handled: L1 passes' }}</span>
      </div>
    </section>

    <section class="card p-5">
      <h2 class="text-xl">Cited provisions ({{ info.cites.length }})</h2>
      <div class="mt-3 space-y-3">
        <ProvisionCard v-for="c in info.cites.slice(0, shown)" :key="c.id" :p="c" :handling="handling" :reasons="reasons" />
      </div>
      <button v-if="info.cites.length > shown" type="button" class="btn-ghost mt-3" @click="shown += 10">
        Show more ({{ info.cites.length - shown }} left)
      </button>
    </section>

    <section class="card p-5">
      <h2 class="text-xl">Exceptions ({{ info.exceptions.length }})</h2>
      <ul class="mt-2 divide-y divide-ink/5">
        <li v-for="e in info.exceptions" :key="e.id" class="py-2 text-sm">
          <div class="flex flex-wrap items-center gap-2">
            <StatusPill :status="e.status" /><code class="mono font-semibold">{{ e.id }}</code>
            <span v-if="e.shared" class="text-xs text-ink/50">shared: {{ e.shared }}</span>
          </div>
          <div v-if="e.when" class="mt-0.5 text-xs"><span class="label">when</span> <code class="mono">{{ e.when }}</code></div>
          <div v-if="e.reason" class="mt-0.5 text-xs text-ink/70">{{ e.reason }}</div>
          <div class="mt-0.5 text-xs text-ink/50">handles {{ e.handles.length }} marker(s)</div>
        </li>
      </ul>
    </section>
  </div>
</template>
