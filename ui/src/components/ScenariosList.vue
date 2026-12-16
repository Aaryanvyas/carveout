<script setup lang="ts">
import type { Scenario } from '../api'
import { href } from '../router'
import VerdictPill from './VerdictPill.vue'
defineProps<{ pack: string; scenarios: Scenario[] }>()
</script>

<template>
  <div>
    <p class="text-sm text-ink/70">
      The pack's own golden scenarios (<code class="mono">scenarios/*.yaml</code>): facts and the exact expected verdict
      and findings. Lint L5 runs them; a mismatch fails CI. Run any of them in Check.
    </p>
    <ul class="mt-3 divide-y divide-ink/5">
      <li v-for="(s, i) in scenarios" :key="i" class="flex flex-wrap items-start gap-3 py-2">
        <VerdictPill :verdict="s.expect" class="mt-0.5" />
        <div class="min-w-0 flex-1">
          <div class="text-sm text-ink-900">{{ s.name }}</div>
          <div v-if="s.description" class="text-xs text-ink/60">{{ s.description }}</div>
          <div class="text-xs text-ink/50">
            {{ Object.keys(s.facts).length }} facts · {{ s.require_approved ? 'require_approved' : '--no-require-approved' }}
          </div>
        </div>
        <a class="btn-ghost no-underline" :href="href('check', pack) + '?scenario=' + i + '&run=1'">Run</a>
      </li>
    </ul>
  </div>
</template>
