import { AlertTriangle, Check } from 'lucide-react'
import { Badge } from '@/components/ui/badge'

export function OvertakenBadge({ overtaken }: { overtaken: boolean }) {
  if (!overtaken) {
    return (
      <Badge variant="outline" className="gap-1 border-status-good/40 text-status-good-text">
        <Check className="size-3" aria-hidden="true" />
        Na ordem
      </Badge>
    )
  }
  return (
    <Badge variant="outline" className="gap-1 border-status-critical/40 text-status-critical">
      <AlertTriangle className="size-3" aria-hidden="true" />
      Ultrapassada
    </Badge>
  )
}
