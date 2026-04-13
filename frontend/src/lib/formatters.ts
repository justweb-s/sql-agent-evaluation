import type { AgentMetrics, RunListItem } from '../types'

export function formatTimestamp(rawValue: string | null | undefined): string {
  if (!rawValue) {
    return 'No timestamp'
  }

  const compactTimestamp = rawValue.match(/^(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})(\d{2})$/)
  if (compactTimestamp) {
    const [, year, month, day, hours, minutes, seconds] = compactTimestamp
    return `${day}/${month}/${year} ${hours}:${minutes}:${seconds}`
  }

  const parsedDate = new Date(rawValue)
  if (Number.isNaN(parsedDate.getTime())) {
    return rawValue
  }

  return parsedDate.toLocaleString()
}

export function formatPercent(value: number | undefined): string {
  return `${((value ?? 0) * 100).toFixed(1)}%`
}

export function formatSigned(value: number, digits = 4): string {
  const sign = value > 0 ? '+' : ''
  return `${sign}${value.toFixed(digits)}`
}

export function getRunBestAccuracy(run: RunListItem): string {
  const metrics = Object.values(run.summary.by_agent ?? {})
  if (metrics.length === 0) {
    return 'n/a'
  }

  return formatPercent(Math.max(...metrics.map((item) => item.accuracy)))
}

export function getMetricLeader(
  entries: [string, AgentMetrics][],
  metric: keyof AgentMetrics,
  strategy: 'max' | 'min',
): string {
  if (entries.length === 0) {
    return 'n/a'
  }

  return entries.reduce((best, current) => {
    const bestValue = best[1][metric] as number
    const currentValue = current[1][metric] as number

    if (strategy === 'max') {
      return currentValue > bestValue ? current : best
    }

    return currentValue < bestValue ? current : best
  })[0]
}
