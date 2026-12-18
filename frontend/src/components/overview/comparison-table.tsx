import { AlertTriangle, CheckCircle2 } from 'lucide-react'
import type { KeyboardEvent } from 'react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { ScrollX } from '@/components/ui/scroll-x'
import { comparacao } from '@/data/scenarios'
import { formatInt, formatRatio } from '@/lib/format'
import { cn } from '@/lib/utils'
import { useScenario } from '@/context/use-scenario'

export function ComparisonTable() {
  const { scenarioId, setScenarioId } = useScenario()

  const activate = (id: string) => () => setScenarioId(id)
  const activateOnKey = (id: string) => (e: KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      setScenarioId(id)
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Lamport × vetorial nas 4 execuções</CardTitle>
        <CardDescription>
          A mesma heurística ("menor L vem antes") aplicada às 4 execuções já registradas. Clique numa linha para
          abrir essa execução nas outras abas.
        </CardDescription>
      </CardHeader>
      <CardContent className="px-0 sm:px-6">
       <ScrollX variant="hint">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Execução</TableHead>
              <TableHead className="text-right">Pares</TableHead>
              <TableHead className="text-right">Precisão geral</TableHead>
              <TableHead className="text-right">Entre processos distintos</TableHead>
              <TableHead className="text-right">Divergências vetoriais</TableHead>
              <TableHead className="text-right">Violações de Lamport</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {comparacao.rows.map((row) => (
              <TableRow
                key={row.scenarioId}
                data-active={row.scenarioId === scenarioId}
                onClick={activate(row.scenarioId)}
                onKeyDown={activateOnKey(row.scenarioId)}
                tabIndex={0}
                aria-current={row.scenarioId === scenarioId ? 'true' : undefined}
                aria-label={`Ver execução ${row.label} nas outras abas`}
                className={cn(
                  'cursor-pointer outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-inset',
                  row.scenarioId === scenarioId && 'bg-accent',
                )}
              >
                <TableCell className="font-medium text-foreground">{row.label}</TableCell>
                <TableCell className="text-right tabular-nums">{formatInt(row.pares)}</TableCell>
                <TableCell className="text-right tabular-nums">
                  {formatRatio(row.precisaoGeral.num, row.precisaoGeral.den, row.precisaoGeral.pct)}
                </TableCell>
                <TableCell className="text-right tabular-nums">
                  {formatRatio(row.precisaoInterprocessos.num, row.precisaoInterprocessos.den, row.precisaoInterprocessos.pct)}
                </TableCell>
                <TableCell className="text-right">
                  <span
                    className={cn(
                      'inline-flex items-center gap-1 tabular-nums',
                      row.vetorialDivergencias ? 'text-status-critical' : 'text-status-good-text',
                    )}
                  >
                    {row.vetorialDivergencias ? (
                      <AlertTriangle className="size-3.5" aria-hidden="true" />
                    ) : (
                      <CheckCircle2 className="size-3.5" aria-hidden="true" />
                    )}
                    {formatInt(row.vetorialDivergencias)}
                  </span>
                </TableCell>
                <TableCell className="text-right">
                  <span
                    className={cn(
                      'inline-flex items-center gap-1 tabular-nums',
                      row.lamportViolacoes ? 'text-status-critical' : 'text-status-good-text',
                    )}
                  >
                    {row.lamportViolacoes ? (
                      <AlertTriangle className="size-3.5" aria-hidden="true" />
                    ) : (
                      <CheckCircle2 className="size-3.5" aria-hidden="true" />
                    )}
                    {formatInt(row.lamportViolacoes)}
                  </span>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
       </ScrollX>
      </CardContent>
    </Card>
  )
}
