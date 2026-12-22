const monthFormat = new Intl.DateTimeFormat('en', { month: 'short', timeZone: 'UTC' })

export const formatMonth = (date) => monthFormat.format(new Date(date))
export const formatNumber = (value) => value.toLocaleString('en')
export const formatPercent = (value, digits = 1) => `${value.toFixed(digits)}%`
// Rounds the size, so +17.5 and -17.5 become +18% and -18%.
export const formatGrowth = (value) => `${value > 0 ? '+' : '-'}${Math.round(Math.abs(value))}%`
export const formatCompact = (value) =>
  new Intl.NumberFormat('en', { notation: 'compact', maximumFractionDigits: 1 }).format(value)
