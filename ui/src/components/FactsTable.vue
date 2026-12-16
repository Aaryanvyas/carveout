<script setup lang="ts">
import type { FactSpec } from '../api'
defineProps<{ facts: Record<string, FactSpec> }>()
</script>

<template>
  <div>
    <p class="text-sm text-ink/70">
      The facts this pack declares. Facts files are YAML or JSON mappings, flat (<code class="mono">promo.targets_gb: true</code>)
      or nested. A missing or <code class="mono">null</code> fact is unknown. A <code class="mono">carveout facts</code>
      command that prints a template is coming:
      <a href="https://github.com/esploro-group/carveout/issues/1" target="_blank" rel="noopener noreferrer">issue #1</a>.
    </p>
    <div class="mt-3 overflow-x-auto">
      <table class="w-full text-left text-sm">
        <thead class="label border-b border-ink/15">
          <tr><th class="py-2 pr-3">fact</th><th class="py-2 pr-3">type</th><th class="py-2">meaning</th></tr>
        </thead>
        <tbody>
          <tr v-for="(f, name) in facts" :key="name" class="border-b border-ink/5 align-top">
            <td class="py-2 pr-3"><code class="mono font-semibold">{{ name }}</code></td>
            <td class="py-2 pr-3 text-ink/70">
              {{ f.type }}
              <div v-if="f.values" class="mt-0.5 flex flex-wrap gap-1">
                <code v-for="v in f.values" :key="v" class="mono rounded bg-ink/5 px-1">{{ v }}</code>
              </div>
            </td>
            <td class="py-2 text-ink/80">{{ f.doc }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
