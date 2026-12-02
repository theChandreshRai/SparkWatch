const IST_TIMEZONE = 'Asia/Kolkata'

/**
 * Format a UTC ISO timestamp in the user's local timezone (Asia/Kolkata).
 */
export function formatISTDateTime(utcIso) {
  if (!utcIso) return '—'
  const date = new Date(utcIso)
  if (Number.isNaN(date.getTime())) return '—'

  return new Intl.DateTimeFormat('en-IN', {
    timeZone: IST_TIMEZONE,
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hour12: true,
  }).format(date)
}

/**
 * Format a short time or date label for charts in Asia/Kolkata.
 */
export function formatISTShort(utcIso, mode = 'time') {
  if (!utcIso) return ''
  const date = new Date(utcIso)
  if (Number.isNaN(date.getTime())) return ''

  if (mode === 'date') {
    return new Intl.DateTimeFormat('en-IN', {
      timeZone: IST_TIMEZONE,
      day: '2-digit',
      month: 'short',
    }).format(date)
  }

  return new Intl.DateTimeFormat('en-IN', {
    timeZone: IST_TIMEZONE,
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }).format(date)
}

/**
 * Return the current date key (YYYY-MM-DD) in Asia/Kolkata for "today" checks.
 */
export function getISTDateKey(utcIso) {
  const date = utcIso ? new Date(utcIso) : new Date()
  if (Number.isNaN(date.getTime())) return ''
  return new Intl.DateTimeFormat('en-CA', {
    timeZone: IST_TIMEZONE,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(date)
}

/**
 * Return the human-readable unit for a meter type.
 */
export function getUnitForMeterType(meterType) {
  return meterType === 'water' ? 'litres' : 'kWh'
}

/**
 * Format numbers cleanly without losing small decimals.
 */
export function formatNumber(value, decimals = 1) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return '0'
  }
  return Number(value).toLocaleString('en-IN', {
    maximumFractionDigits: decimals,
    minimumFractionDigits: 0,
  })
}
