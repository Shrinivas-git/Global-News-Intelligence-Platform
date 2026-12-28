import { format, ordinal } from '../format'
import { useRanks } from '../ranks'

// The lists shown in a country's profile, if it is in them.
const HEADLINE = [
  'population', 'gdp', 'hdi', 'income', 'exports', 'stocks', 'life', 'soldiers', 'tanks', 'doctors',
]

function CountryRanks({ name, onOpen }: { name: string; onOpen: (address: string) => void }) {
  const ranks = useRanks(name)
  const shown = HEADLINE.flatMap((id) => ranks?.find((rank) => rank.id === id) ?? [])

  return (
    <div className="profile-ranks">
      <h3>Where {name} ranks</h3>
      {ranks === null && <p className="panel-copy">Could not load the rankings.</p>}
      <ul>
        {shown.map((rank) => (
          <li key={rank.id}>
            <button type="button" onClick={() => onOpen(`/rankings?list=${rank.id}`)}>
              <strong>{ordinal(rank.place)}</strong>
              <span>{rank.title}</span>
              <em>{format(rank.value, rank.unit)}</em>
            </button>
          </li>
        ))}
      </ul>
      <button
        type="button"
        className="follow"
        onClick={() => onOpen(`/compare?${new URLSearchParams({ a: name })}`)}
      >
        ⇄ Compare with another country
      </button>
    </div>
  )
}

export default CountryRanks
