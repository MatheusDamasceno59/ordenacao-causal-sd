import { Activity, GitCompareArrows, MessagesSquare, Network, Shuffle, Target, Users, Waypoints } from 'lucide-react'
import { KpiTile } from '@/components/overview/kpi-tile'
import { formatInt, formatRatio } from '@/lib/format'
import { useScenario } from '@/context/use-scenario'

export function KpiRow() {
  const { scenario } = useScenario()
  const s = scenario.summary

  const geral = formatRatio(s.lamportParesOrdenadosRealmenteCausais, s.lamportParesOrdenados, s.lamportParesOrdenados ? (100 * s.lamportParesOrdenadosRealmenteCausais) / s.lamportParesOrdenados : null)
  const entreProcessos = formatRatio(
    s.lamportInterprocessosCausais,
    s.lamportInterprocessosOrdenados,
    s.lamportInterprocessosOrdenados ? (100 * s.lamportInterprocessosCausais) / s.lamportInterprocessosOrdenados : null,
  )

  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
      <KpiTile label="Processos" value={formatInt(s.processos)} icon={Users} />
      <KpiTile label="Eventos" value={formatInt(s.eventos)} icon={Activity} />
      <KpiTile
        label="Mensagens"
        value={formatInt(s.mensagens)}
        hint={s.mensagensForaDeOrdem ? `${s.mensagensForaDeOrdem} ${s.mensagensForaDeOrdem === 1 ? 'ultrapassada' : 'ultrapassadas'}` : 'nenhuma ultrapassada'}
        status={s.mensagensForaDeOrdem ? undefined : 'good'}
        icon={MessagesSquare}
      />
      <KpiTile label="Pares analisados" value={formatInt(s.pares)} hint={`${formatInt(s.paresCausais)} causais · ${formatInt(s.paresConcorrentes)} concorrentes`} icon={Shuffle} />
      <KpiTile
        label="Divergências vetoriais"
        value={formatInt(s.vetorialDivergencias)}
        hint={s.vetorialDivergencias ? 'relógio vetorial divergiu da referência' : 'relógio vetorial confere com a referência'}
        status={s.vetorialDivergencias ? 'critical' : 'good'}
        icon={GitCompareArrows}
      />
      <KpiTile
        label="Violações de Lamport"
        value={formatInt(s.lamportViolacoes)}
        hint={s.lamportViolacoes ? 'a → b mas L(a) ≥ L(b)' : 'condição de relógio sempre respeitada'}
        status={s.lamportViolacoes ? 'critical' : 'good'}
        icon={Waypoints}
      />
      <KpiTile label="Precisão da heurística" value={geral} hint="menor L prevê causalidade (todos os processos)" icon={Target} />
      <KpiTile label="Precisão entre processos" value={entreProcessos} hint="mesma heurística, só pares entre processos distintos" icon={Network} />
    </div>
  )
}
