import { Database, Server } from 'lucide-react'
import { scenarios } from '@/data/scenarios'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { useScenario } from '@/context/use-scenario'

export function ScenarioSwitcher() {
  const { scenarioId, setScenarioId } = useScenario()

  return (
    <Select value={scenarioId} onValueChange={setScenarioId}>
      <SelectTrigger className="w-full sm:w-72" aria-label="Selecionar cenário">
        <SelectValue placeholder="Selecione um cenário" />
      </SelectTrigger>
      <SelectContent>
        {scenarios.map((s) => (
          <SelectItem key={s.id} value={s.id}>
            <span className="flex items-center gap-2">
              {s.ambiente === 'docker' ? (
                <Server className="size-4 text-muted-foreground" aria-hidden="true" />
              ) : (
                <Database className="size-4 text-muted-foreground" aria-hidden="true" />
              )}
              {s.label}
            </span>
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  )
}
