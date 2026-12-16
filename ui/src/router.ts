// A tiny hash router: no dependency, deep-linkable views (the README screenshots use these).
//
//   #/tour                         the guided tour (default)
//   #/tour/<step-id>               run a tour step and show the result
//   #/tour/<step-id>?certify=1     ... and certify it with Lean
//   #/packs                        all packs
//   #/packs/<id>                   a pack (tabs: rules, scenarios, coverage, facts)
//   #/packs/<id>/<tab>
//   #/packs/<id>/rules/<rule-id>   a rule with its verbatim provisions and carve-outs
//   #/check                        the check form
//   #/check/<pack>?step=<id>&run=1         load a tour step (and run it)
//   #/check/<pack>?scenario=<n>&run=1      load the pack's n-th scenario (and run it)
//   #/mcp                          how an agent sees carveout over MCP
import { ref } from 'vue'

export interface Route {
  parts: string[]
  query: URLSearchParams
}

function parse(): Route {
  const raw = window.location.hash.replace(/^#\/?/, '')
  const [path, qs] = raw.split('?', 2)
  const parts = (path ?? '')
    .split('/')
    .filter(Boolean)
    .map((p) => decodeURIComponent(p))
  return { parts: parts.length ? parts : ['tour'], query: new URLSearchParams(qs ?? '') }
}

export const route = ref<Route>(parse())
window.addEventListener('hashchange', () => {
  route.value = parse()
  window.scrollTo(0, 0)
})

export function href(...parts: string[]): string {
  return '#/' + parts.map((p) => encodeURIComponent(p)).join('/')
}

export function go(...parts: string[]): void {
  window.location.hash = href(...parts).slice(1)
}
