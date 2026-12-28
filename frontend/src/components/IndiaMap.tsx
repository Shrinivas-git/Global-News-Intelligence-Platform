import { useCallback, useEffect, useRef } from 'react'
import { geoJSON } from 'leaflet'
import type { Map as LeafletMap, Path, PathOptions } from 'leaflet'
import { GeoJSON, MapContainer } from 'react-leaflet'
import statesData from '../data/india-states.json'
import { activityColor } from '../mapData'

const states = statesData as unknown as GeoJSON.FeatureCollection<
  GeoJSON.MultiPolygon,
  { name: string }
>
export const stateNames = states.features.map((state) => state.properties.name).sort()
const indiaBounds = geoJSON(states).getBounds()

interface IndiaMapProps {
  selected: string | undefined
  /** Stories per state name. */
  counts: Record<string, number>
  onSelect: (name: string) => void
}

function stateStyle(activity: number, selected: boolean): PathOptions {
  return {
    color: selected ? '#ffffff' : '#8fb3d1',
    weight: selected ? 2.4 : 0.8,
    fillColor: activityColor(activity),
    fillOpacity: 1,
  }
}

function IndiaMap({ selected, counts, onSelect }: IndiaMapProps) {
  const busiest = Math.max(1, ...Object.values(counts))
  const activityOf = (name: string) => ((counts[name] ?? 0) / busiest) * 100
  // Leaflet handlers are bound once, so they read the latest values here.
  const latest = useRef({ activityOf, selected, counts })
  latest.current = { activityOf, selected, counts }
  const mapRef = useRef<LeafletMap>(null)

  const style = useCallback(
    (state?: { properties: { name?: string } | null }) => {
      const name = state?.properties?.name ?? ''
      return stateStyle(latest.current.activityOf(name), selected === name)
    },
    [selected, counts],
  )

  useEffect(() => {
    const state = states.features.find((item) => item.properties.name === selected)
    mapRef.current?.flyToBounds(state ? geoJSON(state).getBounds() : indiaBounds, {
      maxZoom: 7,
      padding: [20, 20],
      duration: 0.7,
    })
  }, [selected])

  return (
    <MapContainer
      ref={mapRef}
      bounds={indiaBounds}
      minZoom={3}
      maxZoom={9}
      zoomSnap={0.25}
      maxBounds={indiaBounds.pad(0.4)}
      maxBoundsViscosity={1}
      className="world-map"
    >
      <GeoJSON
        data={states}
        attribution='State boundaries: <a href="https://github.com/datameet/maps">DataMeet India</a> (CC BY 4.0)'
        style={style}
        onEachFeature={(feature, layer) => {
          const name = (feature.properties as { name: string }).name
          const path = layer as Path
          // A function, so that the count is current each time it opens.
          path.bindTooltip(() => `${name}: ${latest.current.counts[name] ?? 0}`, {
            sticky: true,
            direction: 'top',
          })
          path.on({
            click: () => onSelect(name),
            mouseover: () => {
              path.setStyle({ color: '#ffffff', weight: 1.8 })
            },
            mouseout: () => {
              const { activityOf, selected } = latest.current
              path.setStyle(stateStyle(activityOf(name), selected === name))
            },
          })
        }}
      />
    </MapContainer>
  )
}

export default IndiaMap
