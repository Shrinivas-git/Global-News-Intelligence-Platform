import { useEffect, useState } from 'react'
import { format } from '../format'
import { useStored } from '../storage'

interface Ranking {
  unit: string
  rows: { name: string; value: number | string }[]
}

interface Question {
  ask: string
  names: [string, string]
  values: [string, string]
  right: number
}

const ASK: Record<string, string> = {
  population: 'Which has more people?',
  gdp: 'Which has the bigger economy?',
  income: 'Where is income per person higher?',
  life: 'Where do people live longer?',
  density: 'Which is more crowded?',
  soldiers: 'Which has more soldiers?',
  forest: 'Which has more of its land under forest?',
  internet: 'Where is a bigger share of people online?',
}
const COUNT = 10

// The same numbers for everyone on the same day.
function random(seed: number) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

function makeQuestions(day: string, lists: Record<string, Ranking>): Question[] {
  const next = random(Number(day.replaceAll('-', '')))
  const pick = <T,>(items: T[]) => items[Math.floor(next() * items.length)]
  // Only the sixty most populous countries, which most people have heard of.
  const known = new Set(lists.population.rows.slice(0, 60).map((row) => row.name))
  const ids = Object.keys(ASK).filter((id) => lists[id])
  const questions: Question[] = []
  for (let tries = 0; questions.length < COUNT && tries < 500; tries++) {
    const id = ids[questions.length % ids.length]
    const rows = lists[id].rows.filter((row) => known.has(row.name))
    const a = pick(rows)
    const b = pick(rows)
    const [big, small] = [Number(a.value), Number(b.value)].sort((x, y) => y - x)
    // Too close to call is not a fair question.
    if (a.name === b.name || big - small < big * 0.05) continue
    questions.push({
      ask: ASK[id],
      names: [a.name, b.name],
      values: [format(a.value, lists[id].unit), format(b.value, lists[id].unit)],
      right: Number(a.value) > Number(b.value) ? 0 : 1,
    })
  }
  return questions
}

// The visitor's own date, as YYYY-MM-DD.
export const localDay = () => new Date().toLocaleDateString('en-CA')

function Quiz() {
  const day = localDay()
  const [questions, setQuestions] = useState<Question[]>()
  const [failed, setFailed] = useState(false)
  const [saved, setSaved] = useStored<{ day: string; picks: number[] }>('quiz', {
    day: '',
    picks: [],
  })
  const picks = saved.day === day ? saved.picks : []

  useEffect(() => {
    const controller = new AbortController()
    Promise.all(
      Object.keys(ASK).map((id) =>
        fetch(`/api/rankings/${id}`, { signal: controller.signal }).then(async (response) => {
          if (!response.ok) throw new Error(`HTTP ${response.status}`)
          return [id, (await response.json()) as Ranking] as const
        }),
      ),
    )
      .then((pairs) => setQuestions(makeQuestions(day, Object.fromEntries(pairs))))
      .catch(() => !controller.signal.aborted && setFailed(true))
    return () => controller.abort()
  }, [day])

  if (!questions)
    return <p className="panel-copy">{failed ? 'Could not load the quiz.' : 'Loading…'}</p>

  const score = picks.filter((pick, index) => pick === questions[index]?.right).length
  const done = picks.length >= questions.length

  return (
    <>
      <p className="panel-copy">
        {done
          ? `You got ${score} of ${questions.length}. New questions come tomorrow.`
          : `${questions.length} questions, new every day. Score: ${score}`}
      </p>
      <ol className="quiz">
        {questions.slice(0, picks.length + 1).map((question, index) => (
          <li key={index}>
            <p>
              <b>{index + 1}.</b> {question.ask}
            </p>
            <div>
              {question.names.map((name, side) => {
                const answered = index < picks.length
                const mark = !answered
                  ? ''
                  : side === question.right
                    ? 'right'
                    : picks[index] === side
                      ? 'wrong'
                      : ''
                return (
                  <button
                    key={name}
                    type="button"
                    className={mark}
                    disabled={answered}
                    onClick={() => setSaved({ day, picks: [...picks, side] })}
                  >
                    {mark === 'right' && '✓ '}
                    {mark === 'wrong' && '✗ '}
                    {name}
                    {answered && <small>{question.values[side]}</small>}
                  </button>
                )
              })}
            </div>
          </li>
        ))}
      </ol>
      <p className="profile-source">Figures: World Bank (CC BY 4.0) and Wikipedia (CC BY-SA).</p>
    </>
  )
}

export default Quiz
