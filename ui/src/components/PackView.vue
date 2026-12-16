<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { getMeta, getPack, type PackDetail } from '../api'
import { href, route } from '../router'
import CoverageReport from './CoverageReport.vue'
import FactsTable from './FactsTable.vue'
import Loading from './Loading.vue'
import RuleDetail from './RuleDetail.vue'
import RulesTable from './RulesTable.vue'
import ScenariosList from './ScenariosList.vue'

const props = defineProps<{ pack: string }>()
const detail = ref<PackDetail | null>(null)
const error = ref<string | null>(null)
onMounted(async () => {
  try {
    const [d, meta] = await Promise.all([getPack(props.pack), getMeta()])
    // /api/packs/{id} has no reverse delegation; take it from the pack list.
    d.delegated_by = meta.packs.find((p) => p.id === d.id)?.delegated_by ?? []
    detail.value = d
  } catch (e) {
    error.value = (e as Error).message
  }
})

const tabs = ['rules', 'scenarios', 'coverage', 'facts'] as const
const tab = computed(() => route.value.parts[2] ?? 'rules')
const ruleId = computed(() => (tab.value === 'rules' ? (route.value.parts[3] ?? null) : null))
</script>

<template>
  <RuleDetail v-if="ruleId" :key="ruleId" :pack="pack" :rule="ruleId" />
  <Loading v-else-if="!detail" :error="error" what="the pack" />
  <div v-else class="space-y-4">
    <a :href="href('packs')">← All packs</a>
    <header>
      <div class="flex flex-wrap items-center gap-2">
        <code class="mono font-semibold">{{ detail.id }}</code>
        <span class="text-xs text-ink/50">{{ detail.version }}</span>
        <span v-for="j in detail.jurisdictions" :key="j" class="pill bg-ink text-paper">{{ j }}</span>
        <span class="text-xs text-ink/60">{{ detail.sources.join(', ') }}</span>
      </div>
      <h1 class="mt-1 text-3xl">{{ detail.title }}</h1>
      <details v-if="detail.description" class="mt-2 max-w-4xl text-sm text-ink/75">
        <summary class="cursor-pointer">About this pack</summary>
        <p class="mt-1 whitespace-pre-line">{{ detail.description }}</p>
      </details>
      <p v-if="detail.scope" class="mt-2 text-sm"><span class="label">scope</span> <code class="mono">{{ detail.scope }}</code></p>
      <div v-if="detail.delegates.length || detail.delegated_by.length" class="mt-2 flex flex-wrap gap-2 text-sm">
        <span v-for="d in detail.delegates" :key="d" class="pill bg-gold/15 text-gold-600"
          >delegates to&nbsp;<a :href="href('packs', d)">{{ d }}</a></span
        >
        <span v-for="d in detail.delegated_by" :key="d" class="pill bg-ink/5 text-ink/70"
          >used by&nbsp;<a :href="href('packs', d)">{{ d }}</a></span
        >
      </div>
      <a class="btn mt-3 no-underline" :href="href('check', detail.id)">Check facts against this pack</a>
    </header>
    <nav class="flex gap-1 border-b border-ink/15" aria-label="Pack sections">
      <a
        v-for="t in tabs"
        :key="t"
        :href="href('packs', pack, t)"
        class="-mb-px border-b-2 px-3 py-2 text-sm capitalize no-underline"
        :class="tab === t ? 'border-gold font-semibold text-ink' : 'border-transparent text-ink/60 hover:text-ink'"
        :aria-current="tab === t ? 'page' : undefined"
        >{{ t }}{{ t === 'rules' ? ` (${detail.rules})` : t === 'scenarios' ? ` (${detail.scenarios})` : '' }}</a
      >
    </nav>
    <RulesTable v-if="tab === 'rules'" :pack="pack" :rules="detail.rules_detail" />
    <ScenariosList v-else-if="tab === 'scenarios'" :pack="pack" :scenarios="detail.scenarios_detail" />
    <CoverageReport v-else-if="tab === 'coverage'" :pack="pack" />
    <FactsTable v-else-if="tab === 'facts'" :facts="detail.facts" />
  </div>
</template>
