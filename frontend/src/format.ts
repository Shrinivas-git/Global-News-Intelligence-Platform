const short = new Intl.NumberFormat('en', { notation: 'compact', maximumFractionDigits: 2 })
const plain = new Intl.NumberFormat('en', { maximumFractionDigits: 1 })

export function format(value: number | string, unit: string) {
  if (typeof value === 'string') return value
  if (unit === 'money') return `$${short.format(value)}`
  if (unit === 'number') return short.format(value)
  if (unit === 'percent') return `${plain.format(value)}%`
  if (unit === 'years') return `${plain.format(value)} years`
  if (unit === 'km2') return `${short.format(value)} km²`
  if (unit === 'tonnes') return `${short.format(value)} tonnes`
  if (unit === 'co2') return `${plain.format(value)} t`
  if (unit === 'km') return `${plain.format(value)} km`
  if (unit === 'index') return value.toFixed(3)
  if (unit === 'mach') return `Mach ${plain.format(value)}`
  return plain.format(value)
}

// 1st, 2nd, 3rd, 4th … 11th, 21st.
export function ordinal(place: number) {
  const teen = place % 100 > 10 && place % 100 < 14
  return `${place}${teen ? 'th' : (['th', 'st', 'nd', 'rd'][place % 10] ?? 'th')}`
}
