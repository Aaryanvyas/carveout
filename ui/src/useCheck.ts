// Running a check, remembering the decision id of each input so "run again" can show that the
// same input gives the same decision_id.
import { ref } from 'vue'
import { api, type CheckInput, type CheckResult } from './api'

const seen = new Map<string, string>() // input key -> decision_id of the last run

function key(input: CheckInput): string {
  return JSON.stringify([input.pack, input.facts ?? input.facts_text, input.require_approved])
}

export function useCheck() {
  const result = ref<CheckResult | null>(null)
  const error = ref<string | null>(null)
  const loading = ref(false)
  const previousId = ref<string | null>(null)
  const runs = ref(0)
  const input = ref<CheckInput | null>(null)

  async function run(i: CheckInput) {
    loading.value = true
    error.value = null
    try {
      const r = await api.check(i)
      previousId.value = seen.get(key(i)) ?? null
      seen.set(key(i), r.record.decision_id)
      result.value = r
      input.value = i
      runs.value++
    } catch (e) {
      error.value = (e as Error).message
      result.value = null
    } finally {
      loading.value = false
    }
  }

  return { result, error, loading, previousId, runs, input, run }
}
