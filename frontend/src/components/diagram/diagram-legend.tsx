import { AlertTriangle } from 'lucide-react'
import { kindLabel } from '@/lib/format'
import { useScenario } from '@/context/use-scenario'

const KIND_ORDER = ['local', 'envio', 'recebimento'] as const
const KIND_DOT_CLASS: Record<(typeof KIND_ORDER)[number], string> = {
  local: 'bg-series-local',
  envio: 'bg-series-envio',
  recebimento: 'bg-series-recebimento',
}

export function DiagramLegend() {
  const { scenario } = useScenario()
  const overtaken = scenario.messages.filter((m) => m.overtaken).length

  return (
    <div className="flex flex-wrap items-center gap-x-5 gap-y-2 border-t border-border px-4 py-3 text-sm sm:px-6">
      {KIND_ORDER.map((kind) => (
        <span key={kind} className="flex items-center gap-1.5 text-muted-foreground">
          <span className={`size-2.5 rounded-full ${KIND_DOT_CLASS[kind]}`} aria-hidden="true" />
          {kindLabel[kind]}
        </span>
      ))}
      <span className={overtaken ? 'flex items-center gap-1.5 text-status-critical' : 'flex items-center gap-1.5 text-muted-foreground'}>
        <svg width="18" height="10" aria-hidden="true" className="shrink-0">
          <line x1="0" y1="5" x2="18" y2="5" stroke="currentColor" strokeWidth="2" strokeDasharray="3 2" />
        </svg>
        <AlertTriangle className="size-3.5" aria-hidden="true" />
        Mensagem ultrapassada ({overtaken})
      </span>
    </div>
  )
}
