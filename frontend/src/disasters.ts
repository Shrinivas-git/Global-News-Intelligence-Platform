export interface Disaster {
  kind: 'earthquake' | 'storm' | 'flood' | 'volcano'
  title: string
  latitude: number
  longitude: number
  strength: number | null
  time: string
  url: string
}

export const disasterColors: Record<Disaster['kind'], string> = {
  earthquake: '#f7be50',
  storm: '#60a5fa',
  flood: '#22d3ee',
  volcano: '#ff7a45',
}
