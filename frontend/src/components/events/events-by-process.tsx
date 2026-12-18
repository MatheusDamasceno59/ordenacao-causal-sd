import { useMemo, useState } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { ScrollX } from '@/components/ui/scroll-x'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { EventsTable } from '@/components/events/events-table'
import { formatInt } from '@/lib/format'
import { useScenario } from '@/context/use-scenario'

const ALL = 'todos'

export function EventsByProcess() {
  const { scenario } = useScenario()
  const [filter, setFilter] = useState<string>(ALL)

  const events = useMemo(() => (filter === ALL ? scenario.events : scenario.events.filter((e) => e.process === filter)), [scenario, filter])

  const countFor = (process: string) => scenario.events.filter((e) => e.process === process).length

  return (
    <Card className="gap-0 overflow-hidden py-0">
      <CardHeader className="gap-3 border-b border-border py-5">
        <div>
          <CardTitle>Eventos por processo</CardTitle>
          <CardDescription>Todos os eventos registrados, na ordem local de cada processo.</CardDescription>
        </div>
        <ToggleGroup
          type="single"
          value={filter}
          onValueChange={(v) => v && setFilter(v)}
          variant="outline"
          className="flex-wrap justify-start"
        >
          <ToggleGroupItem value={ALL}>Todos ({formatInt(scenario.events.length)})</ToggleGroupItem>
          {scenario.processes.map((p) => (
            <ToggleGroupItem key={p} value={p}>
              {p} ({formatInt(countFor(p))})
            </ToggleGroupItem>
          ))}
        </ToggleGroup>
      </CardHeader>
      <CardContent className="px-0 py-0">
        <ScrollX variant="hint">
          <EventsTable events={events} />
        </ScrollX>
      </CardContent>
    </Card>
  )
}
