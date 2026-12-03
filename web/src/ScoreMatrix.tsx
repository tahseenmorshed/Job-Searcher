// Every criterion a job's score is built from, with the points each can earn and how many you got,
// so weights and thresholds in scoring.py can be tuned against real jobs.
import { MATCH_LABELS, RATING_LABELS, type Assessment, type Breakdown, type Criterion, type YearsCheck } from './types'

const IMPORTANCE_LABEL = { must_have: 'Must have', preferred: 'Preferred', bonus: 'Bonus' }

const isDuty = (c: Criterion) => c.jev?.kind === 'duty'

// What a criterion counts as, which sets its weight.
function countsAs(c: Criterion): string {
  if (isDuty(c)) return 'Duty'
  if (c.described) return 'Only in the duties'
  return IMPORTANCE_LABEL[c.importance]
}

const num = (n: number) => (Number.isInteger(n) ? String(n) : n.toFixed(2))

// One table row: a criterion, or the years asked for one (shown under it).
type Line = { kind: 'criterion'; c: Criterion } | { kind: 'years'; y: YearsCheck; of: Criterion }

export function ScoreMatrix({ assessment: a }: { assessment: Assessment }) {
  const b = a.breakdown
  // What's asked for first, then what's only described; biggest possible points first in each.
  // Each years row goes straight under its requirement.
  const order = a.criteria
    .map((c, i) => ({ c, i }))
    .sort((x, y) => Number(Boolean(x.c.described)) - Number(Boolean(y.c.described)) || y.c.weight - x.c.weight)
  const lines: Line[] = order.flatMap(({ c, i }) => [
    { kind: 'criterion' as const, c },
    ...a.years_checks.filter((y) => y.position === i).map((y) => ({ kind: 'years' as const, y, of: c })),
  ])
  const nextUp = [...b.thresholds].reverse().find(([min]) => min > a.score)

  return (
    <div className="mt-2 text-xs">
      <p className="text-slate-700 dark:text-slate-300">
        Score <span className="font-semibold">{a.score}</span> = {num(b.earned)} earned ÷ {num(b.possible)} possible
        points → {RATING_LABELS[b.score_rating]}
        {b.score_rating !== a.rating && <>, capped to {RATING_LABELS[a.rating]}</>}
        {nextUp && (
          <span className="text-slate-500 dark:text-slate-400">
            {' '}
            · {RATING_LABELS[nextUp[1]]} needs {nextUp[0]}
          </span>
        )}
      </p>
      <p className="text-slate-500 dark:text-slate-400">
        Duties and skills named only in them: {Math.round(b.described_share * 100)}% of possible points (limit{' '}
        {Math.round(b.described_max_share * 100)}%
        {b.described_scaled_by < 1 && <>, reached: their weights scaled ×{b.described_scaled_by.toFixed(2)}</>})
      </p>

      <div className="mt-2 overflow-x-auto">
        <table className="w-full min-w-[680px] border-collapse text-left tabular-nums">
          <thead className="text-slate-500 dark:text-slate-400">
            <tr className="border-b border-slate-200 dark:border-slate-700">
              <th className="py-1 pr-2 font-medium">Criterion</th>
              <th className="py-1 pr-2 font-medium">Counts as</th>
              <th className="py-1 pr-2 text-right font-medium">Possible</th>
              <th className="py-1 pr-2 font-medium">Your match</th>
              <th className="py-1 pr-2 text-right font-medium">Earned</th>
              <th className="py-1 pr-2 text-right font-medium">Lost</th>
              <th className="py-1 font-medium">Caps rating</th>
            </tr>
          </thead>
          <tbody>
            {lines.map((line, i) =>
              line.kind === 'criterion' ? (
                <Row
                  key={i}
                  name={line.c.requirement}
                  countsAs={countsAs(line.c)}
                  notes={[
                    line.c.generic && 'generic ×0.25',
                    line.c.described && line.c.weight < line.c.base_weight - 1e-9 && `scaled from ${num(line.c.base_weight)}`,
                  ]}
                  match={matchText(line.c, b)}
                  row={line.c}
                  muted={Boolean(line.c.described)}
                  possible={b.possible}
                />
              ) : (
                <Row
                  key={i}
                  name={`↳ ${line.y.years_asked}+ years`}
                  countsAs={`Years (×${b.years_share} of the row above)`}
                  notes={[]}
                  match={`${num(line.y.years_have)} of ${line.y.years_asked} years → ${num(line.y.score)}`}
                  row={line.y}
                  muted={line.y.described}
                  possible={b.possible}
                />
              ),
            )}
          </tbody>
          <tfoot className="font-semibold text-slate-800 dark:text-slate-200">
            <tr className="border-t border-slate-300 dark:border-slate-600">
              <td className="py-1 pr-2">Total</td>
              <td />
              <td className="py-1 pr-2 text-right">{num(b.possible)}</td>
              <td />
              <td className="py-1 pr-2 text-right">{num(b.earned)}</td>
              <td className="py-1 pr-2 text-right">{num(b.possible - b.earned)}</td>
              <td />
            </tr>
          </tfoot>
        </table>
      </div>

      <p className="mt-2 text-slate-500 dark:text-slate-400">
        Match scores:{' '}
        {b.short_by_scores
          ? `your level against the depth needed: meets it 1 · ${Object.entries(b.short_by_scores)
              .filter(([n]) => n !== '0')
              .map(([n, s]) => `${n} short ${s}`)
              .join(' · ')} · None 0`
          : Object.entries(b.match_scores)
              .map(([m, s]) => `${MATCH_LABELS[m as Criterion['match']]} ${s}`)
              .join(' · ')}
        {'equivalent_factor' in b && a.criteria.some((c) => c.exact !== null) && (
          <>
            {' '}
            (each weighted by Jev's probability for it) · similar skill ×{b.equivalent_factor} (×1 when the listing
            accepts equivalents) · not at work ×{b.not_at_work_factor} · a must-have below{' '}
            {b.level_cap_below.map(([below, r]) => `${below} caps at ${RATING_LABELS[r]}`).join(', ')} · years short by
            more than {b.max_years_gap} caps the rating
          </>
        )}
        {a.criteria.some((c) => c.match === 'held' || c.match === 'not_held') &&
          ' · a credential scores the chance you hold it'}
        . Ratings: {b.thresholds.map(([min, r]) => `${RATING_LABELS[r]} ${min}+`).join(' · ')}.
      </p>
    </div>
  )
}

// "Strong (needs Expert), fit 0.72 · similar ×0.75 · not at work ×0.8 → 0.43", "Held 93% → 0.93", or an
// older version's label and score.
function matchText(c: Criterion, b: Breakdown): string {
  if (c.match === 'held' || c.match === 'not_held') return `${MATCH_LABELS[c.match]} ${Math.round(c.score * 100)}% likely → ${num(c.score)}`
  if (c.fit !== null) {
    const needed = c.jev?.depth_needed as string | undefined
    const level = needed ? `${MATCH_LABELS[c.match]} (needs ${MATCH_LABELS[needed as Criterion['match']]})` : MATCH_LABELS[c.match]
    const parts = [`${level}, fit ${num(c.fit)}`]
    if (c.exact === false) parts.push(c.flexible ? 'similar (equivalents accepted)' : `similar ×${b.equivalent_factor}`)
    if (c.at_work === false) parts.push(`not at work ×${b.not_at_work_factor}`)
    return parts.length > 1 ? `${parts.join(' · ')} → ${num(c.score)}` : parts[0]
  }
  const base = b.match_scores[c.match]
  const parts = [`${MATCH_LABELS[c.match]}${base !== undefined ? ` ${num(base)}` : ''}`]
  if (c.exact === false) parts.push(c.flexible ? 'similar (equivalents accepted)' : `similar ×${b.equivalent_factor}`)
  if (c.at_work === false) parts.push(`not at work ×${b.not_at_work_factor}`)
  if (c.exact === null && c.flexible && c.match === 'transferable') parts.push('equivalents accepted')
  return parts.length > 1 || base !== c.score ? `${parts.join(' · ')} → ${num(c.score)}` : parts[0]
}

function Row({
  name,
  countsAs,
  notes,
  match,
  row,
  muted,
  possible,
}: {
  name: string
  countsAs: string
  notes: (string | false | undefined)[]
  match: string
  row: { weight: number; points: number; cap: Criterion['cap'] }
  muted: boolean
  possible: number
}) {
  const lost = row.weight - row.points
  const shown = notes.filter(Boolean)
  return (
    <tr className={`border-b border-slate-100 align-top dark:border-slate-800 ${muted ? 'text-slate-500 dark:text-slate-400' : ''}`}>
      <td className="py-1 pr-2">{name}</td>
      <td className="py-1 pr-2 whitespace-nowrap">
        {countsAs}
        {shown.length > 0 && <div className="text-slate-400 dark:text-slate-500">{shown.join(' · ')}</div>}
      </td>
      <td className="py-1 pr-2 text-right" title={`${Math.round((row.weight / possible) * 100)}% of the score`}>
        {num(row.weight)}
      </td>
      <td className="py-1 pr-2">{match}</td>
      <td className="py-1 pr-2 text-right">{num(row.points)}</td>
      <td className={`py-1 pr-2 text-right ${lost > 0.5 ? 'font-semibold text-red-700 dark:text-red-400' : ''}`}>
        {lost > 1e-9 ? num(lost) : ''}
      </td>
      <td className="py-1 whitespace-nowrap text-amber-800 dark:text-amber-300">{row.cap && `→ ${RATING_LABELS[row.cap]}`}</td>
    </tr>
  )
}
