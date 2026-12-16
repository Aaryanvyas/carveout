<script setup lang="ts">
// One cited provision: verbatim text from the corpus, its sha256 pin and source, with the
// carve-out markers the ingest detector found highlighted (and, given `handling`, how the rule
// accounts for each one).
import { computed } from 'vue'
import type { MarkerHandling, Provision } from '../api'
import Hash from './Hash.vue'
import StatusPill from './StatusPill.vue'

const props = defineProps<{
  p: Provision
  handling?: Record<string, MarkerHandling>
  reasons?: Record<string, string | null>
  compact?: boolean
}>()

interface Segment {
  text: string
  marker?: string
}

const segments = computed<Segment[]>(() => {
  const text = props.p.text ?? ''
  const ranges: { start: number; end: number; ref: string }[] = []
  for (const m of props.p.markers ?? []) {
    const i = m.text ? text.indexOf(m.text) : -1
    if (i >= 0) ranges.push({ start: i, end: i + m.text.length, ref: m.ref })
  }
  ranges.sort((a, b) => a.start - b.start || b.end - a.end)
  const out: Segment[] = []
  let pos = 0
  for (const r of ranges) {
    if (r.start < pos) continue // overlapping marker: listed below, not highlighted twice
    if (r.start > pos) out.push({ text: text.slice(pos, r.start) })
    out.push({ text: text.slice(r.start, r.end), marker: r.ref })
    pos = r.end
  }
  if (pos < text.length) out.push({ text: text.slice(pos) })
  return out
})
</script>

<template>
  <article class="rounded-md border border-ink/10 bg-paper/60 p-3">
    <header class="flex flex-wrap items-baseline gap-x-3 gap-y-1">
      <code class="mono font-semibold text-ink">{{ p.id }}</code>
      <span v-if="p.heading" class="font-serif text-ink/80">{{ p.heading }}</span>
    </header>
    <div v-if="!p.resolved" class="mt-1 text-sm text-violation">Not found in the corpus (lint L2 would fail).</div>
    <template v-else>
      <div class="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink/60">
        <span>{{ p.source }}</span>
        <span v-if="p.as_of">as of {{ p.as_of }}</span>
        <span v-if="p.licence">{{ p.licence }}</span>
        <span v-if="p.kind">{{ p.kind }}</span>
        <a v-if="p.source_url" :href="p.source_url" target="_blank" rel="noopener noreferrer">source</a>
        <Hash :value="p.sha256" />
      </div>
      <div v-if="p.paraphrase" class="mt-2 inline-block rounded bg-escalate/10 px-2 py-0.5 text-xs text-escalate ring-1 ring-escalate/30">
        Paraphrase fixture, not verbatim: FCA Handbook ingestion is
        <a href="https://github.com/esploro-group/carveout/issues/29" target="_blank" rel="noopener noreferrer">issue #29</a>
      </div>
      <blockquote v-if="p.text" class="mt-2 border-l-2 border-ink/20 pl-3 font-serif text-[0.95rem] leading-relaxed text-ink-900">
        <template v-for="(s, i) in segments" :key="i"
          ><mark v-if="s.marker" class="rounded-sm bg-gold/25 px-0.5 text-ink-900" :title="s.marker">{{ s.text }}</mark
          ><template v-else>{{ s.text }}</template></template
        >
      </blockquote>
      <p v-else class="mt-2 text-sm text-ink/60">Text not stored (licence); fetched at build time.</p>
      <ul v-if="!compact && p.markers?.length" class="mt-2 space-y-1 text-xs">
        <li v-for="m in p.markers" :key="m.ref" class="flex flex-wrap items-center gap-2">
          <span class="pill bg-gold/15 text-gold-600">{{ m.kind }}</span>
          <span class="text-ink/80">“{{ m.text.length > 90 ? m.text.slice(0, 90) + '…' : m.text }}”</span>
          <template v-if="handling">
            <span class="text-ink/40">→</span>
            <StatusPill :status="handling[m.ref]?.status ?? null" />
            <code v-if="handling[m.ref]?.handled_by" class="mono text-ink/70">{{ handling[m.ref]?.handled_by }}</code>
            <span v-if="reasons && handling[m.ref]?.handled_by && reasons[handling[m.ref]!.handled_by!]" class="text-ink/50">
              {{ reasons[handling[m.ref]!.handled_by!] }}
            </span>
          </template>
        </li>
      </ul>
    </template>
  </article>
</template>
