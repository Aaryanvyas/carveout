<script setup lang="ts">
import { ref } from 'vue'

const props = defineProps<{ text: string; label?: string }>()
const done = ref(false)
async function copy() {
  try {
    await navigator.clipboard.writeText(props.text)
    done.value = true
    setTimeout(() => (done.value = false), 1500)
  } catch {
    /* clipboard needs a secure context; 127.0.0.1 is one */
  }
}
</script>

<template>
  <button type="button" class="rounded border border-ink/20 px-1.5 py-0.5 text-[11px] text-ink/70 hover:bg-ink/5" @click="copy">
    {{ done ? 'copied' : (label ?? 'copy') }}
  </button>
</template>
