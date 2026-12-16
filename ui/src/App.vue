<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { getMeta, type Meta } from './api'
import { href, route } from './router'
import CaveatBanner from './components/CaveatBanner.vue'
import CheckView from './components/CheckView.vue'
import McpView from './components/McpView.vue'
import PacksView from './components/PacksView.vue'
import PackView from './components/PackView.vue'
import TourView from './components/TourView.vue'

const meta = ref<Meta | null>(null)
onMounted(async () => {
  try {
    meta.value = await getMeta()
  } catch {
    /* views show their own errors */
  }
})

const view = computed(() => route.value.parts[0] ?? 'tour')
const packId = computed(() => (view.value === 'packs' ? (route.value.parts[1] ?? null) : null))
const nav = [
  { id: 'tour', label: 'Tour' },
  { id: 'packs', label: 'Packs' },
  { id: 'check', label: 'Check' },
  { id: 'mcp', label: 'MCP' },
]
</script>

<template>
  <div class="min-h-screen">
    <header class="border-b border-ink/10 bg-white">
      <div class="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-5 py-3">
        <a :href="href('tour')" class="flex items-center gap-2.5 no-underline">
          <img src="/favicon.svg" alt="" class="size-8" />
          <span class="font-serif text-2xl font-semibold text-ink">carveout</span>
          <span v-if="meta" class="text-xs text-ink/50">{{ meta.version }}</span>
        </a>
        <nav class="flex gap-1" aria-label="Main">
          <a
            v-for="n in nav"
            :key="n.id"
            :href="href(n.id)"
            class="rounded-md px-3 py-1.5 text-sm no-underline"
            :class="view === n.id ? 'bg-ink text-paper' : 'text-ink hover:bg-ink/5'"
            :aria-current="view === n.id ? 'page' : undefined"
            >{{ n.label }}</a
          >
        </nav>
        <span class="ml-auto hidden text-sm text-ink/60 md:inline">Check a financial action against the exact text of the regulation.</span>
      </div>
      <CaveatBanner v-if="meta" :text="meta.caveat" />
    </header>
    <main class="mx-auto max-w-6xl px-5 py-6">
      <TourView v-if="view === 'tour'" />
      <PackView v-else-if="view === 'packs' && packId" :key="packId" :pack="packId" />
      <PacksView v-else-if="view === 'packs'" />
      <CheckView v-else-if="view === 'check'" />
      <McpView v-else-if="view === 'mcp'" />
      <p v-else>Not found. <a :href="href('tour')">Go to the tour</a>.</p>
    </main>
    <footer class="mx-auto max-w-6xl px-5 pb-8 text-xs text-ink/50">
      carveout runs locally on this machine; nothing leaves it. Read-only apart from running checks and Lean
      certificates.
      <a href="https://github.com/esploro-group/carveout" target="_blank" rel="noopener noreferrer">Source</a>
    </footer>
  </div>
</template>
