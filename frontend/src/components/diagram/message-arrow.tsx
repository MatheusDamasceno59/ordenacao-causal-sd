import { AlertTriangle } from 'lucide-react'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'
import { formatMs } from '@/lib/format'
import type { MessageT } from '@/lib/types'
import { cn } from '@/lib/utils'

export interface MessageArrowProps {
  message: MessageT
  x1: number
  y1: number
  x2: number
  y2: number
  dimmed: boolean
  onActivate: () => void
  onDeactivate: () => void
}

const ICON_OFFSET = 16

export function MessageArrow({ message, x1, y1, x2, y2, dimmed, onActivate, onDeactivate }: MessageArrowProps) {
  const markerId = message.overtaken ? 'arrow-critical' : 'arrow-muted'
  const stroke = message.overtaken ? 'var(--status-critical)' : 'var(--viz-baseline)'
  const midX = (x1 + x2) / 2
  const midY = (y1 + y2) / 2

  // Desloca o ícone de alerta perpendicularmente à linha, para não coincidir
  // visualmente com um evento que, por acaso, esteja sobre o ponto médio da seta.
  const dx = x2 - x1
  const dy = y2 - y1
  const len = Math.hypot(dx, dy) || 1
  const iconX = midX + (-dy / len) * ICON_OFFSET
  const iconY = midY + (dx / len) * ICON_OFFSET

  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <g
          tabIndex={0}
          role="button"
          aria-label={`Mensagem ${message.msgId}, de ${message.from} para ${message.to}`}
          className={cn('group/arrow cursor-default outline-none transition-opacity duration-150', dimmed && 'opacity-20')}
          onPointerEnter={onActivate}
          onPointerLeave={onDeactivate}
          onFocus={onActivate}
          onBlur={onDeactivate}
        >
          <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="transparent" strokeWidth={14} />
          <line
            x1={x1}
            y1={y1}
            x2={x2}
            y2={y2}
            stroke="var(--ring)"
            strokeWidth={5}
            strokeLinecap="round"
            className="opacity-0 transition-opacity duration-150 group-focus-visible/arrow:opacity-100"
          />
          <line
            x1={x1}
            y1={y1}
            x2={x2}
            y2={y2}
            stroke={stroke}
            strokeWidth={2}
            strokeDasharray={message.overtaken ? '5 4' : undefined}
            markerEnd={`url(#${markerId})`}
          />
          {message.overtaken && (
            <foreignObject x={iconX - 8} y={iconY - 8} width={16} height={16} className="pointer-events-none overflow-visible">
              <AlertTriangle className="size-4 rounded-full bg-card text-status-critical" aria-hidden="true" />
            </foreignObject>
          )}
        </g>
      </TooltipTrigger>
      <TooltipContent>
        <div className="space-y-0.5 text-xs">
          <p className="font-medium">{message.msgId}</p>
          <p>
            {message.from} → {message.to} · atraso {formatMs(message.delayMs)}
          </p>
          <p className="opacity-75">{message.overtaken ? 'entregue fora da ordem de envio (ultrapassada)' : 'entregue na ordem de envio'}</p>
        </div>
      </TooltipContent>
    </Tooltip>
  )
}
