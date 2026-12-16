<script setup lang="ts">
// A strong-Kleene truth value: yes, no or unknown.
defineProps<{ value: string; label?: string }>()
const tone: Record<string, string> = {
  yes: 'bg-ink text-paper',
  no: 'bg-ink/5 text-ink/70 ring-1 ring-inset ring-ink/15',
  unknown: 'bg-escalate/15 text-escalate ring-1 ring-inset ring-escalate/40',
}
</script>

<template>
  <span class="pill gap-1 font-mono" :class="tone[value] ?? 'bg-ink/5'"
    ><span v-if="label" class="opacity-70">{{ label }}</span>{{ value.toUpperCase() }}</span
  >
</template>
