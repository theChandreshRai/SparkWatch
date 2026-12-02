import meters from './meters.json'

// Anchor the 7-day hourly mock series to the current reference timestamp (UTC)
const END_UTC_MS = Date.parse('2026-12-02T12:00:00.000Z')
const HOURS_IN_SEVEN_DAYS = 7 * 24

function deterministicNoise(seed) {
  const x = Math.sin(seed * 12.9898) * 43758.5453
  return x - Math.floor(x)
}

function buildInitialReadings() {
  const list = []
  let seq = 1

  meters.forEach((meter, meterIdx) => {
    if (!meter.active) return

    for (let offset = HOURS_IN_SEVEN_DAYS - 1; offset >= 0; offset -= 1) {
      const tsMs = END_UTC_MS - offset * 3600 * 1000
      const date = new Date(tsMs)
      // Convert UTC hour to approximate IST (+5.5h) so daytime/nighttime shapes feel realistic
      const istHour = (date.getUTCHours() + 5.5) % 24
      const noise = deterministicNoise(meterIdx * 1000 + offset)

      let value = 0
      if (meter.meter_type === 'electricity') {
        const isLibrary = meter.building_name === 'Library Block'
        const base = isLibrary ? 6.5 : 1.4
        const daytimeBoost =
          istHour >= 8 && istHour <= 22
            ? isLibrary
              ? 8.5 * Math.sin(((istHour - 8) / 14) * Math.PI)
              : 2.1 * Math.sin(((istHour - 8) / 14) * Math.PI)
            : 0.25
        value = Number((base + daytimeBoost + noise * 0.6).toFixed(2))

        // Inject a clear night-time electricity spike on Room 101 (m-1) at ~02:30 IST
        if (meter.id === 'm-1' && offset === 15) {
          value = 7.8
        }
      } else {
        const isLibrary = meter.building_name === 'Library Block'
        const morningPeak = istHour >= 6 && istHour <= 10 ? 48 : 0
        const eveningPeak = istHour >= 17 && istHour <= 21 ? 36 : 0
        const base = isLibrary ? 22 : 12
        value = Math.round(base + morningPeak + eveningPeak + noise * 18)

        // Inject a constant-flow water leak on Room 102 (m-4) over the last 18 hours
        if (meter.id === 'm-4' && offset < 18) {
          value = Math.max(value, 38 + Math.round(noise * 4))
        }
      }

      list.push({
        id: `r-${seq}`,
        meter_id: meter.id,
        timestamp_utc: date.toISOString(),
        value,
        source: seq % 19 === 0 ? 'csv' : 'simulator',
      })
      seq += 1
    }
  })

  return list
}

export const initialReadings = buildInitialReadings()
