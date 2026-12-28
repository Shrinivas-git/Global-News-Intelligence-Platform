import { Fragment, useEffect, useState } from 'react'
import { format, ordinal } from '../format'
import { countries } from '../mapData'
import { useRanks } from '../ranks'
import type { Rank } from '../ranks'
import Share from './Share'

const names = countries.features.map((country) => country.properties.name).sort()

function fromAddress(key: string, fallback: string) {
  const name = new URLSearchParams(window.location.search).get(key) ?? ''
  return names.includes(name) ? name : fallback
}

function Picker({ label, value, onChange }: { label: string; value: string; onChange: (v: string) => void }) {
  return (
    <label>
      {label}
      <select value={value} onChange={(event) => onChange(event.target.value)}>
        {names.map((name) => (
          <option key={name}>{name}</option>
        ))}
      </select>
    </label>
  )
}

function Cell({ rank }: { rank?: Rank }) {
  if (!rank) return <td className="compare-none">No figure</td>
  return (
    <td>
      {format(rank.value, rank.unit)}
      <small>
        {ordinal(rank.place)} of {rank.of}
        {rank.year && ` · ${rank.year}`}
      </small>
    </td>
  )
}

function Compare({ onOpen }: { onOpen: (address: string) => void }) {
  const [first, setFirst] = useState(() => fromAddress('a', 'India'))
  const [second, setSecond] = useState(() =>
    fromAddress('b', first === 'China' ? 'India' : 'China'),
  )
  const left = useRanks(first)
  const right = useRanks(second)

  // The address always names the two countries, so it can be shared.
  useEffect(() => {
    const query = new URLSearchParams({ a: first, b: second })
    window.history.replaceState(null, '', `/compare?${query}`)
    document.title = `${first} and ${second} compared · Orbivect`
  }, [first, second])

  // One row for each list that either country is in, in the server's order.
  const rows = new Map<string, Rank>()
  for (const rank of [...(left ?? []), ...(right ?? [])]) rows.set(rank.id, rank)
  const categories = [...new Set([...rows.values()].map((rank) => rank.category))]

  return (
    <section className="rankings compare">
      <p className="eyebrow">Compare</p>
      <div className="rank-head">
        <h2>Two countries, side by side</h2>
        <Share />
      </div>
      <div className="compare-pickers">
        <Picker label="First country" value={first} onChange={setFirst} />
        <Picker label="Second country" value={second} onChange={setSecond} />
      </div>

      {left === undefined || right === undefined ? (
        <p className="panel-copy">Loading…</p>
      ) : left === null || right === null ? (
        <p className="panel-copy">Could not load the figures.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th scope="col">List</th>
              <th scope="col">{first}</th>
              <th scope="col">{second}</th>
            </tr>
          </thead>
          <tbody>
            {categories.map((category) => (
              <Fragment key={category}>
                <tr>
                  <th colSpan={3} scope="colgroup" className="compare-category">
                    {category}
                  </th>
                </tr>
                {[...rows.values()]
                  .filter((rank) => rank.category === category)
                  .map((row) => (
                    <tr key={row.id}>
                      <th scope="row">
                        <a
                          href={`/rankings?list=${row.id}`}
                          onClick={(event) => {
                            if (event.ctrlKey || event.metaKey || event.shiftKey) return
                            event.preventDefault()
                            onOpen(`/rankings?list=${row.id}`)
                          }}
                        >
                          {row.title}
                        </a>
                      </th>
                      <Cell rank={left.find((rank) => rank.id === row.id)} />
                      <Cell rank={right.find((rank) => rank.id === row.id)} />
                    </tr>
                  ))}
              </Fragment>
            ))}
          </tbody>
        </table>
      )}
      <p className="profile-source">
        1st means top of that list, which is not always good: 1st in inflation means the highest.
        Each list in Rankings shows its source.
      </p>
    </section>
  )
}

export default Compare
