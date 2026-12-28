import type { Disaster } from './disasters'
import { countries } from './mapData'

type Point = [number, number]

// Is the point inside these rings? Count the edges a line to the east crosses.
function inside([x, y]: Point, rings: number[][][]) {
  let result = false
  for (const ring of rings) {
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const [ax, ay] = ring[i]
      const [bx, by] = ring[j]
      if (ay > y !== by > y && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) result = !result
    }
  }
  return result
}

function contains(geometry: GeoJSON.Geometry, point: Point) {
  if (geometry.type === 'Polygon') return inside(point, geometry.coordinates)
  if (geometry.type === 'MultiPolygon')
    return geometry.coordinates.some((rings) => inside(point, rings))
  return false
}

/** Events inside the country's border, or at sea with the country in the title. */
export function eventsIn(name: string, events: Disaster[]) {
  const country = countries.features.find((feature) => feature.properties.name === name)
  if (!country) return []
  const named = new RegExp(`\\b${name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\b`)
  return events.filter((event) => {
    const point: Point = [event.longitude, event.latitude]
    if (contains(country.geometry, point)) return true
    return named.test(event.title) && !countries.features.some((c) => contains(c.geometry, point))
  })
}
