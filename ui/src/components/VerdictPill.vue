<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(defineProps<{ verdict: string; size?: 'sm' | 'lg' }>(), { size: 'sm' })

const tone: Record<string, string> = {
  violation: 'bg-violation/10 text-violation ring-violation/30',
  escalate: 'bg-escalate/10 text-escalate ring-escalate/30',
  compliant: 'bg-compliant/10 text-compliant ring-compliant/30',
  not_applicable: 'bg-na/10 text-na ring-na/30',
}
const cls = computed(() => [
  tone[props.verdict] ?? 'bg-ink/5 text-ink ring-ink/20',
  props.size === 'lg' ? 'px-4 py-1.5 text-xl tracking-wide' : 'px-2 py-0.5 text-xs',
])
</script>

<template>
  <span class="inline-flex items-center rounded-full font-semibold uppercase ring-1 ring-inset" :class="cls">{{
    verdict.replace('_', ' ')
  }}</span>
</template>
