import { useState } from 'react'
import { api, ApiError } from './api'

const DAYS = 21

// Labels for the confirm box, in the order they're listed. Tables not named here are left out.
const LABELS: [string, string][] = [
  ['evaluations', 'triage results'],
  ['requirements', 'requirements'],
  ['assessments', 'assessments'],
  ['assessment_criteria', 'rated requirements'],
  ['jev_requests', 'Jev requests'],
  ['job_matches', 'duplicate pairs'],
]

// Deletes jobs posted more than three weeks ago (cleanup.py). Shows what would go and asks first.
export function CleanupButton({ disabled, onDone }: { disabled: boolean; onDone: () => void }) {
  const [busy, setBusy] = useState(false)

  async function run() {
    setBusy(true)
    try {
      const { counts } = await api.cleanupPreview(DAYS)
      if (counts.jobs === 0) {
        window.alert(`No jobs were posted more than ${DAYS} days ago.`)
        return
      }
      const lines = LABELS.filter(([key]) => counts[key]).map(([key, label]) => `  ${counts[key]} ${label}`)
      const message = [`Delete ${counts.jobs} jobs posted more than ${DAYS} days ago, with:`, ...lines, '', 'This cannot be undone.']
      if (!window.confirm(message.join('\n'))) return
      await api.cleanup(DAYS)
      onDone()
    } catch (e) {
      window.alert(e instanceof ApiError ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <button
      onClick={run}
      disabled={disabled || busy}
      title={disabled ? 'Wait for the current run to finish' : `Delete jobs posted more than ${DAYS} days ago`}
      className="rounded-md border border-slate-300 bg-white px-2 py-1 hover:border-red-400 hover:text-red-700 disabled:cursor-not-allowed disabled:opacity-50 dark:border-slate-600 dark:bg-slate-800 dark:hover:text-red-300"
    >
      {busy ? 'Clearing…' : 'Clear old jobs'}
    </button>
  )
}
