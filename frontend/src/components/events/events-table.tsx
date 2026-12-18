import { Badge } from '@/components/ui/badge'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { formatVector, kindLabel } from '@/lib/format'
import type { EventT } from '@/lib/types'

const KIND_BADGE_CLASS: Record<string, string> = {
  local: 'border-series-local/40 text-series-local',
  envio: 'border-series-envio/40 text-series-envio',
  recebimento: 'border-series-recebimento/40 text-series-recebimento',
}

export function EventsTable({ events }: { events: EventT[] }) {
  if (events.length === 0) {
    return <p className="px-6 py-8 text-center text-sm text-muted-foreground">Nenhum evento para este processo.</p>
  }

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Evento</TableHead>
          <TableHead>Tipo</TableHead>
          <TableHead>Descrição</TableHead>
          <TableHead className="text-right">Lamport</TableHead>
          <TableHead className="text-right">Vetor</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {events.map((e) => (
          <TableRow key={e.id}>
            <TableCell className="font-medium text-foreground">{e.id}</TableCell>
            <TableCell>
              <Badge variant="outline" className={KIND_BADGE_CLASS[e.kind]}>
                {kindLabel[e.kind]}
              </Badge>
            </TableCell>
            <TableCell className="text-muted-foreground">{e.description}</TableCell>
            <TableCell className="text-right tabular-nums">{e.lamport}</TableCell>
            <TableCell className="text-right font-mono text-xs tabular-nums">{formatVector(e.vector)}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
