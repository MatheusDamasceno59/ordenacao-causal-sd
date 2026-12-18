import { useMemo, useState } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { ScrollX } from '@/components/ui/scroll-x'
import { Pagination } from '@/components/pairs/pagination'
import { PairsFilter, type PairFilter } from '@/components/pairs/pairs-filter'
import { PairsTable } from '@/components/pairs/pairs-table'
import { useScenario } from '@/context/use-scenario'

const PAGE_SIZE = 25

export function PairsPanel() {
  const { scenario } = useScenario()
  const [filter, setFilter] = useState<PairFilter>('todos')
  const [page, setPage] = useState(1)

  const counts = useMemo(() => {
    const pairs = scenario.pairs
    return {
      todos: pairs.length,
      causais: pairs.filter((p) => p.truth !== 'concorrente').length,
      concorrentes: pairs.filter((p) => p.truth === 'concorrente').length,
      'heuristica-errada': pairs.filter((p) => p.lamportAcertou === false).length,
    }
  }, [scenario])

  const filtered = useMemo(() => {
    const pairs = scenario.pairs
    switch (filter) {
      case 'causais':
        return pairs.filter((p) => p.truth !== 'concorrente')
      case 'concorrentes':
        return pairs.filter((p) => p.truth === 'concorrente')
      case 'heuristica-errada':
        return pairs.filter((p) => p.lamportAcertou === false)
      default:
        return pairs
    }
  }, [scenario, filter])

  const pageCount = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE))
  const safePage = Math.min(page, pageCount)
  const pageItems = filtered.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE)

  const changeFilter = (v: PairFilter) => {
    setFilter(v)
    setPage(1)
  }

  return (
    <Card className="gap-0 overflow-hidden py-0">
      <CardHeader className="gap-3 border-b border-border py-5">
        <div>
          <CardTitle>Pares causais e concorrentes</CardTitle>
          <CardDescription>
            Todo par de eventos, com a relação de referência (sem usar relógios), o resultado do relógio vetorial e
            se a heurística "menor L vem antes" acertou a direção.
          </CardDescription>
        </div>
        <PairsFilter value={filter} onChange={changeFilter} counts={counts} />
      </CardHeader>
      <CardContent className="px-0 py-0">
        <ScrollX variant="hint">
          <PairsTable pairs={pageItems} />
        </ScrollX>
      </CardContent>
      <Pagination page={safePage} pageCount={pageCount} onPageChange={setPage} total={filtered.length} />
    </Card>
  )
}
