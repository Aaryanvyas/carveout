<script setup lang="ts">
import type { RuleRow } from '../api'
import { href } from '../router'
import StatusPill from './StatusPill.vue'
defineProps<{ pack: string; rules: RuleRow[] }>()
</script>

<template>
  <div class="overflow-x-auto">
    <table class="w-full text-left text-sm">
      <thead class="label border-b border-ink/15">
        <tr>
          <th class="py-2 pr-3">rule</th>
          <th class="py-2 pr-3">status</th>
          <th class="py-2 pr-3">cites</th>
          <th class="py-2" title="exceptions: encoded / marked / excluded">exceptions</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="r in rules" :key="r.id" class="border-b border-ink/5 align-top hover:bg-white">
          <td class="py-2 pr-3">
            <a class="mono font-semibold" :href="href('packs', pack, 'rules', r.id)">{{ r.id }}</a>
            <div class="text-ink/75">{{ r.title }}</div>
            <div v-if="r.delegates_to.length" class="text-xs text-gold-600">asks {{ r.delegates_to.join(', ') }}</div>
          </td>
          <td class="py-2 pr-3">
            <StatusPill :status="r.status" />
            <div v-if="r.effective_status !== r.status" class="mt-1 text-xs">effective <StatusPill :status="r.effective_status" /></div>
          </td>
          <td class="py-2 pr-3 text-xs">
            <div v-for="c in r.cites.slice(0, 3)" :key="c.id"><code class="mono" :class="c.resolved ? '' : 'text-violation'">{{ c.id }}</code></div>
            <div v-if="r.cites.length > 3" class="text-ink/50">+{{ r.cites.length - 3 }} more</div>
            <div class="text-ink/50">{{ [...new Set(r.cites.map((c) => c.source))].join(', ') }}</div>
          </td>
          <td class="py-2 text-xs whitespace-nowrap">
            <span class="text-compliant">{{ r.exceptions.encoded }}</span> /
            <span class="text-escalate">{{ r.exceptions.marked }}</span> /
            <span class="text-na">{{ r.exceptions.excluded }}</span>
          </td>
        </tr>
      </tbody>
    </table>
    <p class="mt-2 text-xs text-ink/50">exceptions: <span class="text-compliant">encoded</span> / <span class="text-escalate">marked</span> / <span class="text-na">excluded</span></p>
  </div>
</template>
