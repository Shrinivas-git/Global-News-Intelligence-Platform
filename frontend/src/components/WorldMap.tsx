import { useCallback, useEffect, useRef } from 'react'
import type { Map as LeafletMap, Path, PathOptions } from 'leaflet'
import {
  CircleMarker,
  GeoJSON,
  MapContainer,
  Tooltip,
} from 'react-leaflet'
import type { SelectedCountry } from '../App'
import { activityColor, countries, mainlandBounds } from '../mapData'
import type { CountryFeature } from '../mapData'

interface WorldMapProps {
  selectedCountry: SelectedCountry | null
  onCountrySelect: (country: SelectedCountry) => void
}

interface EventMarker {
  name: string
  position: [number, number]
  count: number
}

// Sample values until the backend provides real counts.
const activityByCountry: Record<string, number> = {
  'United States of America': 94,
  Ukraine: 88,
  Israel: 81,
  China: 76,
  Russia: 72,
  India: 68,
  'United Kingdom': 62,
  France: 58,
  Germany: 54,
  Iran: 49,
  Brazil: 43,
  Japan: 39,
  Australia: 31,
  Canada: 28,
  'South Africa': 24,
}

const eventMarkers: EventMarker[] = [
  { name: 'Washington', position: [38.9, -77.04], count: 94 },
  { name: 'Kyiv', position: [50.45, 30.52], count: 88 },
  { name: 'Jerusalem', position: [31.77, 35.21], count: 81 },
  { name: 'Beijing', position: [39.9, 116.4], count: 76 },
  { name: 'Moscow', position: [55.75, 37.62], count: 72 },
  { name: 'New Delhi', position: [28.61, 77.2], count: 68 },
]

function getActivity(name: string) {
  return activityByCountry[name] ?? 0
}

function getCountryStyle(name: string, selected: boolean): PathOptions {
  return {
    color: selected ? '#ffffff' : '#8fb3d1',
    weight: selected ? 2.2 : 0.9,
    fillColor: activityColor(getActivity(name)),
    fillOpacity: 1,
  }
}

function WorldMap({ selectedCountry, onCountrySelect }: WorldMapProps) {
  const mapRef = useRef<LeafletMap>(null)
  // Leaflet event handlers are bound once, so they read the selection here.
  const selectedName = useRef<string | undefined>(undefined)
  selectedName.current = selectedCountry?.name

  const style = useCallback(
    (country?: { properties: { name?: string } | null }) => {
      const name = country?.properties?.name ?? ''
      return getCountryStyle(name, selectedCountry?.name === name)
    },
    [selectedCountry],
  )

  useEffect(() => {
    if (!selectedCountry) mapRef.current?.flyTo([20, 0], 2, { duration: 0.6 })
  }, [selectedCountry])

  return (
    <MapContainer
      ref={mapRef}
      center={[20, 0]}
      zoom={2}
      minZoom={2}
      maxZoom={7}
      zoomSnap={0.5}
      maxBounds={[
        [-70, -190],
        [88, 200],
      ]}
      maxBoundsViscosity={1}
      className="world-map"
    >
      <GeoJSON
        data={countries}
        // Draw borders with less point-dropping than Leaflet's default.
        {...{ smoothFactor: 0.3 }}
        attribution="Boundaries: Natural Earth"
        style={style}
        onEachFeature={(countryFeature, layer) => {
          const country = countryFeature as CountryFeature
          const { name } = country.properties
          const path = layer as Path

          path.bindTooltip(name, { sticky: true, direction: 'top' })
          path.on({
            click: () => {
              onCountrySelect({ name, activity: getActivity(name) })
              mapRef.current?.flyToBounds(mainlandBounds(country), {
                maxZoom: 5,
                padding: [30, 30],
                duration: 0.6,
              })
            },
            mouseover: () => {
              path.setStyle({ color: '#dce7f4', weight: 1.6, fillOpacity: 1 })
            },
            mouseout: () => {
              path.setStyle(getCountryStyle(name, selectedName.current === name))
            },
          })
        }}
      />

      {eventMarkers.map((marker) => (
        <CircleMarker
          key={marker.name}
          center={marker.position}
          radius={3 + marker.count / 25}
          pathOptions={{
            className: 'event-marker',
            color: '#ffffff',
            fillColor: '#ff4d67',
            fillOpacity: 0.9,
            weight: 1,
          }}
        >
          <Tooltip>
            <strong>{marker.name}</strong>
            <br />
            {marker.count} sample events
          </Tooltip>
        </CircleMarker>
      ))}
    </MapContainer>
  )
}

export default WorldMap
