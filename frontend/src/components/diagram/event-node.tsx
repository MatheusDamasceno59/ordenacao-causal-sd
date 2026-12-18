import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'
import { formatVector, kindLabel } from '@/lib/format'
import type { EventT } from '@/lib/types'
import { cn } from '@/lib/utils'

const KIND_VAR: Record<string, string> = {
  local: 'var(--series-local)',
  envio: 'var(--series-envio)',
  recebimento: 'var(--series-recebimento)',
}

export interface EventNodeProps {
  event: EventT
  x: number
  y: number
  dimmed: boolean
  onActivate: () => void
  onDeactivate: () => void
}

export function EventNode({ event, x, y, dimmed, onActivate, onDeactivate }: EventNodeProps) {
  const labelAbove = event.seq % 2 === 1
  const color = KIND_VAR[event.kind] ?? 'var(--muted-foreground)'

  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <g
          tabIndex={0}
          role="button"
          aria-label={`${event.id}: ${kindLabel[event.kind]}, ${event.description}`}
          className={cn('group/node cursor-default outline-none transition-opacity duration-150', dimmed && 'opacity-20')}
          onPointerEnter={onActivate}
          onPointerLeave={onDeactivate}
          onFocus={onActivate}
          onBlur={onDeactivate}
        >
          <circle
            cx={x}
            cy={y}
            r={13}
            fill="none"
            stroke="var(--ring)"
            strokeWidth={2}
            className="opacity-0 transition-opacity duration-150 group-focus-visible/node:opacity-100"
          />
          <circle cx={x} cy={y} r={8} fill={color} stroke="var(--card)" strokeWidth={2} />
          <text
            x={x}
            y={labelAbove ? y - 14 : y + 22}
            textAnchor="middle"
            className="select-none fill-muted-foreground text-[11px]"
          >
            {event.id}
          </text>
        </g>
      </TooltipTrigger>
      <TooltipContent>
        <div className="space-y-0.5 text-xs">
          <p className="font-medium">
            {event.id} · {kindLabel[event.kind]}
          </p>
          <p>L = {event.lamport} · V = {formatVector(event.vector)}</p>
          <p className="opacity-75">{event.description}</p>
        </div>
      </TooltipContent>
    </Tooltip>
  )
}
