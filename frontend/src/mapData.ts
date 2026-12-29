import type { Feature, FeatureCollection, MultiPolygon, Polygon, Position } from 'geojson'
// Natural Earth 1:10m, India point of view, simplified for the web.
import countriesIndiaView from './data/countries-ind.json'

export type CountryFeature = Feature<Polygon | MultiPolygon, { name: string }>

// Low → high activity. The legend and the map both use these stops.
const colorStops = [
  [31, 78, 96],
  [36, 214, 186],
  [247, 190, 80],
  [240, 77, 103],
]

export const noActivityColor = '#22405c'

export const legendGradient = `linear-gradient(90deg, ${colorStops
  .map((rgb) => `rgb(${rgb.join(',')})`)
  .join(', ')})`

export function activityColor(activity: number) {
  if (activity <= 0) return noActivityColor

  const position = (Math.min(activity, 100) / 100) * (colorStops.length - 1)
  const index = Math.min(Math.floor(position), colorStops.length - 2)
  const mix = position - index
  const rgb = colorStops[index].map((from, channel) =>
    Math.round(from + (colorStops[index + 1][channel] - from) * mix),
  )

  return `rgb(${rgb.join(',')})`
}

// One colour, for a place in a ranking: 0 is the bottom of the list, 1 the top.
// The top stands out from the map: brightest on dark, darkest on light.
const rankStops = {
  dark: [[29, 62, 76], [125, 240, 224]],
  light: [[198, 234, 228], [8, 92, 82]],
}

export function rankColor(share: number, light: boolean) {
  const [low, high] = rankStops[light ? 'light' : 'dark']
  return `rgb(${low.map((from, i) => Math.round(from + (high[i] - from) * share)).join(',')})`
}

// Grey, so a country with no figure does not look like any place in the list.
export const unlistedColor = (light: boolean) => (light ? '#dfe2e7' : '#2e333c')

export const rankGradient = (light: boolean) =>
  `linear-gradient(90deg, ${rankColor(0, light)}, ${rankColor(1, light)})`

// Keeps a ring continuous across the date line. Without this, Russia and Fiji
// are drawn with horizontal streaks across the whole map.
function unwrapRing(ring: Position[]): Position[] {
  let offset = 0

  return ring.map(([longitude, latitude], index) => {
    if (index > 0) {
      const step = longitude - ring[index - 1][0]
      if (step > 180) offset -= 360
      else if (step < -180) offset += 360
    }
    return [longitude + offset, latitude]
  })
}

function unwrapCountry(country: CountryFeature): CountryFeature {
  const { geometry } = country

  return {
    ...country,
    geometry:
      geometry.type === 'Polygon'
        ? { type: 'Polygon', coordinates: geometry.coordinates.map(unwrapRing) }
        : {
            type: 'MultiPolygon',
            coordinates: geometry.coordinates.map((polygon) =>
              polygon.map(unwrapRing),
            ),
          },
  }
}

const allCountries = countriesIndiaView as unknown as {
  features: CountryFeature[]
}

export const countries: FeatureCollection<Polygon | MultiPolygon, { name: string }> = {
  type: 'FeatureCollection',
  // Antarctica has no news feed, and its ring wraps the pole.
  features: allCountries.features
    .filter((country) => country.properties.name !== 'Antarctica')
    .map(unwrapCountry),
}

// The largest landmass, so zooming to France or the USA is not stretched by
// distant territories.
export function mainlandBounds(country: CountryFeature) {
  const { geometry } = country
  const polygons =
    geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates

  const boxes = polygons.map(([outer]) => {
    const longitudes = outer.map((point) => point[0])
    const latitudes = outer.map((point) => point[1])
    const west = Math.min(...longitudes)
    const east = Math.max(...longitudes)
    const south = Math.min(...latitudes)
    const north = Math.max(...latitudes)
    return { west, east, south, north, area: (east - west) * (north - south) }
  })

  const largest = boxes.reduce((a, b) => (b.area > a.area ? b : a))

  return [
    [largest.south, largest.west],
    [largest.north, largest.east],
  ] as [[number, number], [number, number]]
}
