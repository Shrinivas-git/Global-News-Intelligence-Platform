import { categoryColors } from '../categories'
import { countries } from '../mapData'
import type { Filters } from '../types'

const countryNames = countries.features.map((country) => country.properties.name).sort()

interface ToolbarProps {
  filters: Filters
  counts: Record<string, number>
  sources: string[]
  onChange: (change: Partial<Filters>) => void
  onCountry: (name: string) => void
  /** Places the search box can jump to; countries if not given. */
  places?: string[]
}

function Toolbar({
  filters,
  counts,
  sources,
  onChange,
  onCountry,
  places = countryNames,
}: ToolbarProps) {
  const typed = filters.q.trim().toLowerCase()
  const suggestions =
    typed.length < 2
      ? []
      : places
          .filter((name) => name.toLowerCase().includes(typed))
          // Names that start with the typed letters come first: India, then the rest.
          .sort((a, b) => Number(b.toLowerCase().startsWith(typed)) - Number(a.toLowerCase().startsWith(typed)))
          .slice(0, 5)

  return (
    <section className="toolbar">
      <div className="toolbar-row">
        <div className="search">
          <input
            type="search"
            value={filters.q}
            maxLength={100}
            placeholder="Search headlines or a place…"
            aria-label="Search headlines or a place"
            onChange={(event) => onChange({ q: event.target.value })}
          />
          {suggestions.length > 0 && (
            <div className="suggestions">
              {suggestions.map((name) => (
                <button
                  key={name}
                  type="button"
                  onClick={() => {
                    onCountry(name)
                    onChange({ q: '' })
                  }}
                >
                  Go to {name}
                </button>
              ))}
            </div>
          )}
        </div>
        <select
          aria-label="Time"
          value={filters.hours}
          onChange={(event) => onChange({ hours: Number(event.target.value) })}
        >
          <option value={0}>Any time</option>
          <option value={1}>Last hour</option>
          <option value={6}>Last 6 hours</option>
          <option value={24}>Last 24 hours</option>
          <option value={168}>Last 7 days</option>
        </select>
        <select
          aria-label="Source"
          value={filters.source}
          onChange={(event) => onChange({ source: event.target.value })}
        >
          <option value="">All sources</option>
          {sources.map((source) => (
            <option key={source}>{source}</option>
          ))}
        </select>
        <select
          aria-label="Sort by"
          value={filters.sort}
          onChange={(event) =>
            onChange({ sort: event.target.value as Filters['sort'] })
          }
        >
          <option value="newest">Newest first</option>
          <option value="oldest">Oldest first</option>
          <option value="source">By source</option>
        </select>
      </div>

      <div className="chips">
        <button
          type="button"
          className={filters.trade ? 'chip chip-on' : 'chip'}
          style={{ '--chip': '#f7be50' } as React.CSSProperties}
          aria-pressed={filters.trade}
          onClick={() => onChange({ trade: !filters.trade })}
        >
          ⚓ Trade only
        </button>
        {['', ...Object.keys(categoryColors)].map((name) => (
          <button
            key={name}
            type="button"
            className={filters.category === name ? 'chip chip-on' : 'chip'}
            style={{ '--chip': categoryColors[name] ?? '#55d6c9' } as React.CSSProperties}
            aria-pressed={filters.category === name}
            onClick={() => onChange({ category: name })}
          >
            {name || 'All'}
            {name && <small>{counts[name] ?? 0}</small>}
          </button>
        ))}
      </div>
    </section>
  )
}

export default Toolbar
