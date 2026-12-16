<script setup lang="ts">
// A sha256 pin: shortened, full value on hover and copy.
import CopyButton from './CopyButton.vue'
defineProps<{ value: string | null | undefined; label?: string }>()
</script>

<template>
  <span v-if="value" class="inline-flex items-center gap-1.5">
    <span class="mono text-ink/70" :title="value">{{ label ?? 'sha256' }} {{ value.slice(0, 16) }}…</span>
    <CopyButton :text="value" />
  </span>
</template>
