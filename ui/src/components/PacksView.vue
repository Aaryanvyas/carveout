<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { getMeta, type Meta } from '../api'
import { href } from '../router'
import Loading from './Loading.vue'
import StatusPill from './StatusPill.vue'

const meta = ref<Meta | null>(null)
const error = ref<string | null>(null)
onMounted(async () => {
  try {
    meta.value = await getMeta()
  } catch (e) {
    error.value = (e as Error).message
  }
})
</script>

<template>
  <Loading v-if="!meta" :error="error" what="packs" />
  <div v-else>
    <h1 class="text-3xl">Rule packs</h1>
    <p class="mt-1 max-w-3xl text-ink/75">
      Each pack encodes one regime as YAML rules that cite provision ids in a verbatim corpus (eCFR, EUR-Lex,
      legislation.gov.uk), with golden scenarios. {{ meta.packs.length }} packs are bundled.
    </p>
    <ul class="mt-4 grid gap-3 md:grid-cols-2">
      <li v-for="p in meta.packs" :key="p.id">
        <a :href="href('packs', p.id)" class="card block h-full p-4 no-underline transition hover:border-gold hover:shadow">
          <div class="flex flex-wrap items-center gap-2">
            <code class="mono font-semibold text-ink">{{ p.id }}</code>
            <span class="text-xs text-ink/50">{{ p.version }}</span>
            <span v-for="j in p.jurisdictions" :key="j" class="pill bg-ink text-paper">{{ j }}</span>
            <StatusPill v-for="s in p.statuses" :key="s" :status="s" />
          </div>
          <p v-if="p.error" class="mt-2 text-sm text-violation">{{ p.error }}</p>
          <template v-else>
            <h2 class="mt-1.5 text-base leading-snug">{{ p.title }}</h2>
            <div class="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink/60">
              <span>{{ p.rules }} rules</span>
              <span>{{ p.scenarios }} scenarios</span>
              <span>{{ p.sources.join(', ') }}</span>
              <span v-if="p.sources.includes('FCA Handbook')" class="text-escalate">FCA text is a paraphrase fixture (#29)</span>
            </div>
            <div v-if="p.delegates.length || p.delegated_by.length" class="mt-2 flex flex-wrap gap-2 text-xs">
              <span v-for="d in p.delegates" :key="d" class="pill bg-gold/15 text-gold-600">delegates to {{ d }}</span>
              <span v-for="d in p.delegated_by" :key="d" class="pill bg-ink/5 text-ink/70">used by {{ d }}</span>
            </div>
          </template>
        </a>
      </li>
    </ul>
  </div>
</template>
