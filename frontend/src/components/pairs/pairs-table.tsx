import { AlertTriangle, CheckCircle2, Minus } from 'lucide-react'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { truthLabel } from '@/lib/format'
import type { PairT } from '@/lib/types'
import { cn } from '@/lib/utils'

export function PairsTable({ pairs }: { pairs: PairT[] }) {
  if (pairs.length === 0) {
    return <p className="px-6 py-8 text-center text-sm text-muted-foreground">Nenhum par nessa categoria.</p>
  }

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>a</TableHead>
          <TableHead>b</TableHead>
          <TableHead>Referência (a → b)</TableHead>
          <TableHead>Vetorial</TableHead>
          <TableHead>Lamport</TableHead>
          <TableHead>Heurística "menor L"</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {pairs.map((p) => (
          <TableRow key={`${p.aId}-${p.bId}`}>
            <TableCell className="font-medium text-foreground">{p.aId}</TableCell>
            <TableCell className="font-medium text-foreground">{p.bId}</TableCell>
            <TableCell className="text-muted-foreground">{truthLabel[p.truth]}</TableCell>
            <TableCell className={cn('text-muted-foreground', p.vector !== p.truth && 'font-medium text-status-critical')}>
              {truthLabel[p.vector]}
            </TableCell>
            <TableCell className="font-mono text-xs text-muted-foreground">{p.lamport}</TableCell>
            <TableCell>
              {p.lamportAcertou === null ? (
                <span className="inline-flex items-center gap-1 text-muted-foreground">
                  <Minus className="size-3.5" aria-hidden="true" />
                  empate
                </span>
              ) : p.lamportAcertou ? (
                <span className="inline-flex items-center gap-1 text-status-good-text">
                  <CheckCircle2 className="size-3.5" aria-hidden="true" />
                  acertou
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 text-status-warning-text">
                  <AlertTriangle className="size-3.5" aria-hidden="true" />
                  errou
                </span>
              )}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
