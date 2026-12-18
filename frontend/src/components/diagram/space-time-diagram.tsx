import { useCallback, useMemo, useState } from 'react'
import { EventNode } from '@/components/diagram/event-node'
import { MessageArrow } from '@/components/diagram/message-arrow'
import { ScrollX } from '@/components/ui/scroll-x'
import { useScenario } from '@/context/use-scenario'

const LANE_HEIGHT = 96
const PADDING_X = 48
const PADDING_Y = 28
const LABEL_COLUMN_WIDTH = 72
// Distância mínima entre dois eventos consecutivos da MESMA raia: evita que
// nós (raio 8 + anel de foco 13) e seus rótulos se sobreponham quando dois
// eventos acontecem muito próximos no tempo real.
const MIN_EVENT_GAP = 34

type Active = { kind: 'event' | 'message'; id: string } | null

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value))
}

export function SpaceTimeDiagram() {
  const { scenario, eventsById } = useScenario()
  const { processes, events, messages, timeScale } = scenario
  const [active, setActive] = useState<Active>(null)

  const layout = useMemo(() => {
    const maxOffset = Math.max(1, ...events.map((e) => e.tOffsetMs))
    const innerWidth = clamp(maxOffset * 0.4, 820, 3600)
    const rawX = (t: number) => PADDING_X + (t / maxOffset) * innerWidth

    // Posição proporcional ao tempo real, com um espaçamento mínimo forçado
    // dentro de cada raia (processo) — os eventos já vêm ordenados por
    // (processo, seq), então basta comparar cada um com o anterior da mesma raia.
    const xById = new Map<string, number>()
    const lastXByProcess = new Map<string, number>()
    for (const e of events) {
      let x = rawX(e.tOffsetMs)
      const prev = lastXByProcess.get(e.process)
      if (prev !== undefined && x - prev < MIN_EVENT_GAP) {
        x = prev + MIN_EVENT_GAP
      }
      xById.set(e.id, x)
      lastXByProcess.set(e.process, x)
    }

    const maxX = Math.max(innerWidth + PADDING_X, ...Array.from(xById.values()))
    const width = maxX + PADDING_X
    const height = processes.length * LANE_HEIGHT + PADDING_Y * 2
    const yScale = (process: string) => PADDING_Y + processes.indexOf(process) * LANE_HEIGHT + LANE_HEIGHT / 2
    return { width, height, xById, yScale }
  }, [events, processes])

  const { width, height, xById, yScale } = layout

  // Em foco/hover, realça o evento (ou mensagem) selecionado e tudo que ele toca
  // diretamente; o resto da tela fica esmaecido — essencial no cenário com ~47
  // eventos, onde as linhas se cruzam bastante.
  const highlighted = useMemo(() => {
    if (!active) return null
    if (active.kind === 'event') {
      const related = messages.filter((m) => m.sendEventId === active.id || m.receiveEventId === active.id)
      const eventIds = new Set<string>([active.id])
      const msgIds = new Set<string>()
      for (const m of related) {
        msgIds.add(m.msgId)
        eventIds.add(m.sendEventId)
        if (m.receiveEventId) eventIds.add(m.receiveEventId)
      }
      return { events: eventIds, messages: msgIds }
    }
    const m = messages.find((x) => x.msgId === active.id)
    if (!m) return null
    const eventIds = new Set<string>([m.sendEventId])
    if (m.receiveEventId) eventIds.add(m.receiveEventId)
    return { events: eventIds, messages: new Set([m.msgId]) }
  }, [active, messages])

  const activateEvent = useCallback((id: string) => setActive({ kind: 'event', id }), [])
  const activateMessage = useCallback((id: string) => setActive({ kind: 'message', id }), [])
  const deactivate = useCallback(() => setActive(null), [])

  return (
    <div className="flex">
      <div className="relative shrink-0 border-r border-border" style={{ width: LABEL_COLUMN_WIDTH, height }}>
        {processes.map((p) => (
          <div
            key={p}
            className="absolute flex -translate-y-1/2 items-center pl-4 text-sm font-medium text-foreground"
            style={{ top: yScale(p) }}
          >
            {p}
          </div>
        ))}
      </div>
      <ScrollX className="min-w-0 flex-1">
        <div className="overflow-x-auto">
          <svg width={width} height={height} role="img" aria-label="Diagrama espaço-tempo dos eventos">
            <defs>
              <marker id="arrow-muted" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">
                <path d="M0,0 L10,5 L0,10 z" fill="var(--viz-baseline)" />
              </marker>
              <marker id="arrow-critical" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">
                <path d="M0,0 L10,5 L0,10 z" fill="var(--status-critical)" />
              </marker>
            </defs>

            {processes.map((p) => (
              <line key={p} x1={0} y1={yScale(p)} x2={width} y2={yScale(p)} stroke="var(--viz-gridline)" strokeWidth={1} />
            ))}

            {messages.map((m) => {
              const send = eventsById.get(m.sendEventId)
              const recv = m.receiveEventId ? eventsById.get(m.receiveEventId) : undefined
              if (!send || !recv) return null
              return (
                <MessageArrow
                  key={m.msgId}
                  message={m}
                  x1={xById.get(send.id) ?? 0}
                  y1={yScale(send.process)}
                  x2={xById.get(recv.id) ?? 0}
                  y2={yScale(recv.process)}
                  dimmed={highlighted ? !highlighted.messages.has(m.msgId) : false}
                  onActivate={() => activateMessage(m.msgId)}
                  onDeactivate={deactivate}
                />
              )
            })}

            {events.map((e) => (
              <EventNode
                key={e.id}
                event={e}
                x={xById.get(e.id) ?? 0}
                y={yScale(e.process)}
                dimmed={highlighted ? !highlighted.events.has(e.id) : false}
                onActivate={() => activateEvent(e.id)}
                onDeactivate={deactivate}
              />
            ))}
          </svg>
        </div>
      </ScrollX>
      <span className="sr-only">Escala de tempo: {timeScale === 'virtual' ? 'virtual' : 'física (horário real registrado por cada processo)'}</span>
    </div>
  )
}
