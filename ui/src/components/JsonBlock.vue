<script setup lang="ts">
import { computed } from 'vue'
import CopyButton from './CopyButton.vue'

const props = defineProps<{ value: unknown; summary: string; open?: boolean }>()
const text = computed(() => (typeof props.value === 'string' ? props.value : JSON.stringify(props.value, null, 2)))
</script>

<template>
  <details class="group" :open="open">
    <summary class="cursor-pointer text-sm text-ink hover:text-ink-900">{{ summary }}</summary>
    <div class="relative mt-2">
      <div class="absolute top-2 right-2"><CopyButton :text="text" /></div>
      <pre class="codebox max-h-[28rem]">{{ text }}</pre>
    </div>
  </details>
</template>
