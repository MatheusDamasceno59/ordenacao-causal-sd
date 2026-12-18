import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { formatInt } from '@/lib/format'

export type PairFilter = 'todos' | 'causais' | 'concorrentes' | 'heuristica-errada'

export interface PairsFilterProps {
  value: PairFilter
  onChange: (v: PairFilter) => void
  counts: Record<PairFilter, number>
}

const OPTIONS: { value: PairFilter; label: string }[] = [
  { value: 'todos', label: 'Todos' },
  { value: 'causais', label: 'Causais' },
  { value: 'concorrentes', label: 'Concorrentes' },
  { value: 'heuristica-errada', label: 'Heurística errou' },
]

export function PairsFilter({ value, onChange, counts }: PairsFilterProps) {
  return (
    <ToggleGroup type="single" value={value} onValueChange={(v) => v && onChange(v as PairFilter)} variant="outline" className="flex-wrap justify-start">
      {OPTIONS.map((opt) => (
        <ToggleGroupItem key={opt.value} value={opt.value}>
          {opt.label} ({formatInt(counts[opt.value])})
        </ToggleGroupItem>
      ))}
    </ToggleGroup>
  )
}
