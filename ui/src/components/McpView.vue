<script setup lang="ts">
// How a coding agent sees carveout: the read-only MCP server's real tool list and a real call.
import { onMounted, ref } from 'vue'
import { api, type McpInfo } from '../api'
import CopyButton from './CopyButton.vue'
import JsonBlock from './JsonBlock.vue'
import Loading from './Loading.vue'

const info = ref<McpInfo | null>(null)
const error = ref<string | null>(null)
onMounted(async () => {
  try {
    info.value = await api.mcp()
  } catch (e) {
    error.value = (e as Error).message
  }
})
const flags: Record<string, string> = {
  read_only_hint: 'read-only',
  destructive_hint: 'destructive',
  idempotent_hint: 'idempotent',
  open_world_hint: 'open-world',
}
</script>

<template>
  <Loading v-if="!info" :error="error" what="the MCP server's tools" />
  <div v-else class="space-y-5">
    <section>
      <h1 class="text-3xl">From a coding agent (MCP)</h1>
      <p class="mt-1 max-w-3xl text-ink/75">
        <code class="mono">carveout mcp</code> runs a read-only MCP server on stdio. Agents get the same engine, verdicts
        and decision records as the CLI and this page. Packs are named by id only; paths are rejected.
      </p>
    </section>
    <section class="card space-y-3 p-5">
      <h2 class="text-xl">Add it to an agent</h2>
      <div class="flex flex-wrap items-center gap-2">
        <span class="label">Claude Code</span>
        <code class="mono break-all">{{ info.setup.claude_code }}</code>
        <CopyButton :text="info.setup.claude_code" />
      </div>
      <JsonBlock :value="info.setup.json" summary="Other MCP clients (JSON config)" open />
      <div>
        <span class="label">Server instructions sent to the model</span>
        <p class="mt-1 text-sm text-ink/80">{{ info.instructions }}</p>
      </div>
    </section>
    <section class="card p-5">
      <h2 class="text-xl">Tools ({{ info.tools.length }})</h2>
      <ul class="mt-2 divide-y divide-ink/5">
        <li v-for="t in info.tools" :key="t.name" class="py-3">
          <div class="flex flex-wrap items-center gap-2">
            <code class="mono font-semibold">{{ t.name }}</code>
            <span class="text-sm text-ink/70">{{ t.title }}</span>
            <template v-for="(v, k) in t.annotations ?? {}" :key="k">
              <span v-if="flags[k]" class="pill" :class="v ? 'bg-ink/10 text-ink' : 'bg-ink/5 text-ink/40 line-through'">{{ flags[k] }}</span>
            </template>
          </div>
          <p class="mt-1 text-sm whitespace-pre-line text-ink/80">{{ t.description }}</p>
          <JsonBlock class="mt-1" :value="t.input_schema" summary="input schema" />
        </li>
      </ul>
    </section>
    <section class="card space-y-2 p-5">
      <h2 class="text-xl">A real call</h2>
      <p class="text-sm text-ink/70">
        The server just ran <code class="mono">{{ info.example.tool }}</code> on the first tour step ({{ info.example.arguments_note }}).
      </p>
      <JsonBlock :value="info.example.arguments" summary="arguments" open />
      <JsonBlock :value="info.example.result" summary="result (the decision record)" />
    </section>
  </div>
</template>
