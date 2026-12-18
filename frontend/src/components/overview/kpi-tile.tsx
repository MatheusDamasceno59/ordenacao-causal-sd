import { AlertTriangle, CheckCircle2, type LucideIcon } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import { cn } from '@/lib/utils'

export interface KpiTileProps {
  label: string
  value: string
  hint?: string
  status?: 'good' | 'critical'
  icon?: LucideIcon
}

export function KpiTile({ label, value, hint, status, icon: Icon }: KpiTileProps) {
  return (
    <Card>
      <CardContent className="flex flex-col gap-1.5 px-5 py-4">
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          {Icon && <Icon className="size-4" aria-hidden="true" />}
          <span>{label}</span>
        </div>
        <div className="text-2xl font-semibold tabular-nums text-foreground">{value}</div>
        {hint && (
          <div
            className={cn(
              'flex items-center gap-1 text-xs',
              status === 'good' && 'text-status-good-text',
              status === 'critical' && 'text-status-critical',
              !status && 'text-muted-foreground',
            )}
          >
            {status === 'good' && <CheckCircle2 className="size-3.5" aria-hidden="true" />}
            {status === 'critical' && <AlertTriangle className="size-3.5" aria-hidden="true" />}
            <span>{hint}</span>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
