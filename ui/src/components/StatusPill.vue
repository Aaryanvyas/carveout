<script setup lang="ts">
// Rule status (draft / reviewed / approved) or exception status (encoded / marked / excluded).
defineProps<{ status: string | null }>()
const tone: Record<string, string> = {
  draft: 'bg-gold/15 text-gold-600 ring-gold/40',
  reviewed: 'bg-ink/10 text-ink ring-ink/30',
  approved: 'bg-compliant/10 text-compliant ring-compliant/30',
  encoded: 'bg-compliant/10 text-compliant ring-compliant/30',
  marked: 'bg-escalate/10 text-escalate ring-escalate/30',
  excluded: 'bg-na/10 text-na ring-na/30',
  definitional: 'bg-ink/10 text-ink ring-ink/30',
}
</script>

<template>
  <span class="pill ring-1 ring-inset" :class="tone[status ?? ''] ?? 'bg-violation/10 text-violation ring-violation/30'">{{
    status ?? 'unhandled'
  }}</span>
</template>
