<script setup lang="ts">
defineProps<{ text: string }>()
</script>

<template>
  <div role="note" class="border-l-4 border-gold bg-gold/10 px-4 py-2.5 text-sm text-ink-900">
    <strong class="font-semibold">Draft rules, no legal review.</strong>
    {{ text.replace(/^Draft rules, no legal review\.\s*/, '') }}
  </div>
</template>
