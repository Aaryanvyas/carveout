<script setup lang="ts">
defineProps<{ error?: string | null; what?: string }>()
</script>

<template>
  <p v-if="error" class="rounded-md border border-violation/30 bg-violation/5 px-3 py-2 text-sm text-violation">{{ error }}</p>
  <p v-else class="animate-pulse text-sm text-ink/60">Loading {{ what ?? '' }}…</p>
</template>
