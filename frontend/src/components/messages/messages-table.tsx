import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { ScrollX } from '@/components/ui/scroll-x'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { OvertakenBadge } from '@/components/messages/overtaken-badge'
import { formatMs, formatVector } from '@/lib/format'
import { useScenario } from '@/context/use-scenario'

export function MessagesTable() {
  const { scenario, eventsById } = useScenario()

  return (
    <Card className="gap-0 overflow-hidden py-0">
      <CardHeader className="gap-1 border-b border-border py-5">
        <CardTitle>Mensagens trocadas</CardTitle>
        <CardDescription>
          Mensagens "ultrapassadas" chegaram fora da ordem de envio no mesmo canal — efeito dos atrasos simulados,
          não um erro do relógio.
        </CardDescription>
      </CardHeader>
      <CardContent className="px-0 py-0">
       <ScrollX variant="hint">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Mensagem</TableHead>
              <TableHead>De → Para</TableHead>
              <TableHead className="text-right">Atraso</TableHead>
              <TableHead>Envio (L, V)</TableHead>
              <TableHead>Recebimento (L, V)</TableHead>
              <TableHead>Status</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {scenario.messages.map((m) => {
              const send = eventsById.get(m.sendEventId)
              const recv = m.receiveEventId ? eventsById.get(m.receiveEventId) : undefined
              return (
                <TableRow key={m.msgId}>
                  <TableCell className="font-medium text-foreground">{m.msgId}</TableCell>
                  <TableCell>
                    {m.from} → {m.to}
                  </TableCell>
                  <TableCell className="text-right tabular-nums">{formatMs(m.delayMs)}</TableCell>
                  <TableCell className="font-mono text-xs tabular-nums">
                    {send ? `${send.id} (L=${send.lamport}, ${formatVector(send.vector)})` : '—'}
                  </TableCell>
                  <TableCell className="font-mono text-xs tabular-nums">
                    {recv ? `${recv.id} (L=${recv.lamport}, ${formatVector(recv.vector)})` : 'não entregue'}
                  </TableCell>
                  <TableCell>
                    <OvertakenBadge overtaken={m.overtaken} />
                  </TableCell>
                </TableRow>
              )
            })}
          </TableBody>
        </Table>
       </ScrollX>
      </CardContent>
    </Card>
  )
}
