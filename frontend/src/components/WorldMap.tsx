import { useCallback, useEffect, useMemo, useRef } from 'react'
import type { Map as LeafletMap, Path, PathOptions } from 'leaflet'
import {
  CircleMarker,
  GeoJSON,
  MapContainer,
  Popup,
  Tooltip,
} from 'react-leaflet'
import type { SelectedCountry } from '../App'
import { disasterColors } from '../disasters'
import type { Disaster } from '../disasters'
import { activityColor, countries, mainlandBounds } from '../mapData'
import Sonar from './Sonar'
import type { CountryFeature } from '../mapData'

interface WorldMapProps {
  selectedCountry: SelectedCountry | null
  /** Headlines per country name. */
  counts: Record<string, number>
  disasters: Disaster[]
  onCountrySelect: (country: SelectedCountry) => void
}

function getCountryStyle(activity: number, selected: boolean): PathOptions {
  return {
    color: selected ? '#ffffff' : '#8fb3d1',
    weight: selected ? 2.2 : 0.9,
    fillColor: activityColor(activity),
    fillOpacity: 1,
  }
}

// Zoomed out further on phones, so that the whole world fits.
const worldZoom = window.innerWidth < 600 ? 0.5 : 2

function WorldMap({ selectedCountry, counts, disasters, onCountrySelect }: WorldMapProps) {
  // Colours are relative to the busiest country, from 0 to 100.
  const busiest = Math.max(1, ...Object.values(counts))
  const activityOf = (name: string) => ((counts[name] ?? 0) / busiest) * 100
  const activityRef = useRef(activityOf)
  activityRef.current = activityOf

  // A dot on each of the five countries with the most headlines.
  const topCountries = useMemo(
    () =>
      Object.entries(counts)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 5)
        .flatMap(([name, count]) => {
          const country = countries.features.find(
            (item) => item.properties.name === name,
          )
          if (!country) return []
          const [[south, west], [north, east]] = mainlandBounds(country)
          const position: [number, number] = [
            (south + north) / 2,
            (west + east) / 2,
          ]
          return [{ name, count, position }]
        }),
    [counts],
  )

  const mapRef = useRef<LeafletMap>(null)
  // Leaflet event handlers are bound once, so they read the selection here.
  const selectedName = useRef<string | undefined>(undefined)
  selectedName.current = selectedCountry?.name

  const style = useCallback(
    (country?: { properties: { name?: string } | null }) => {
      const name = country?.properties?.name ?? ''
      return getCountryStyle(
        activityRef.current(name),
        selectedCountry?.name === name,
      )
    },
    [selectedCountry, counts],
  )

  // Zoom here, so that choosing a country from search moves the map too.
  useEffect(() => {
    const country = countries.features.find(
      (item) => item.properties.name === selectedCountry?.name,
    )
    if (country) {
      mapRef.current?.flyToBounds(mainlandBounds(country), {
        maxZoom: 5,
        padding: [30, 30],
        duration: 0.8,
      })
    } else {
      mapRef.current?.flyTo([20, 0], worldZoom, { duration: 0.6 })
    }
  }, [selectedCountry])

  return (
    <MapContainer
      ref={mapRef}
      center={[20, 0]}
      zoom={worldZoom}
      minZoom={worldZoom}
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
            click: () => onCountrySelect({ name }),
            mouseover: () => {
              path.setStyle({ color: '#dce7f4', weight: 1.6, fillOpacity: 1 })
            },
            mouseout: () => {
              path.setStyle(
                getCountryStyle(
                  activityRef.current(name),
                  selectedName.current === name,
                ),
              )
            },
          })
        }}
      />

      <Sonar />
      {topCountries.map((marker) => (
        <CircleMarker
          key={marker.name}
          center={marker.position}
          radius={4 + (marker.count / busiest) * 4}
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
            {marker.count} headlines
          </Tooltip>
        </CircleMarker>
      ))}
      {disasters.map((event) => (
        <CircleMarker
          key={`${event.url}-${event.latitude}-${event.longitude}`}
          center={[event.latitude, event.longitude]}
          radius={event.strength ? Math.max(3, (event.strength - 3) * 2.2) : 7}
          pathOptions={{
            color: disasterColors[event.kind],
            fillColor: disasterColors[event.kind],
            fillOpacity: 0.45,
            weight: 1.5,
          }}
        >
          <Tooltip>{event.title}</Tooltip>
          <Popup>
            <strong>{event.title}</strong>
            <br />
            {new Date(event.time).toLocaleString()}
            <br />
            <a href={event.url} target="_blank" rel="noreferrer">
              Official details
            </a>
          </Popup>
        </CircleMarker>
      ))}
    </MapContainer>
  )
}

export default WorldMap
