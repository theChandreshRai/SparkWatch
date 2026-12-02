import { AlertOctagon, AlertTriangle, Info, CircleDot, Eye, CheckCircle2 } from 'lucide-react'

const SEVERITY_CONFIG = {
  high: {
    label: 'High',
    icon: AlertOctagon,
    dotClass: 'bg-danger',
    pillClass: 'bg-danger-tint text-[#A83B3B] dark:text-danger',
  },
  medium: {
    label: 'Medium',
    icon: AlertTriangle,
    dotClass: 'bg-warning',
    pillClass: 'bg-warning-tint text-[#9A5512] dark:text-warning',
  },
  low: {
    label: 'Low',
    icon: Info,
    dotClass: 'bg-brand',
    pillClass: 'bg-brand-tint text-brand-hover dark:text-brand',
  },
}

const STATUS_CONFIG = {
  new: {
    label: 'New',
    icon: CircleDot,
    pillClass: 'bg-danger-tint text-[#A83B3B] dark:text-danger',
  },
  acknowledged: {
    label: 'Acknowledged',
    icon: Eye,
    pillClass: 'bg-warning-tint text-[#9A5512] dark:text-warning',
  },
  resolved: {
    label: 'Resolved',
    icon: CheckCircle2,
    pillClass: 'bg-success-tint text-[#256D47] dark:text-success',
  },
}

export function SeverityBadge({ severity }) {
  const cfg = SEVERITY_CONFIG[severity] || SEVERITY_CONFIG.low
  const Icon = cfg.icon

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ${cfg.pillClass}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${cfg.dotClass}`} aria-hidden="true" />
      <Icon className="h-3 w-3 shrink-0" strokeWidth={2} aria-hidden="true" />
      <span>{cfg.label}</span>
    </span>
  )
}

export function AlertStatusBadge({ status }) {
  const cfg = STATUS_CONFIG[status] || STATUS_CONFIG.new
  const Icon = cfg.icon

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ${cfg.pillClass}`}
    >
      <Icon className="h-3 w-3 shrink-0" strokeWidth={2} aria-hidden="true" />
      <span>{cfg.label}</span>
    </span>
  )
}
