export type EventKind = 'local' | 'envio' | 'recebimento'

export interface EventT {
  id: string
  process: string
  seq: number
  kind: EventKind
  lamport: number
  vector: number[]
  wallTime: string
  description: string
  msgId: string | null
  peer: string | null
  delayMs: number | null
  tOffsetMs: number
}

export interface MessageT {
  msgId: string
  from: string
  to: string
  delayMs: number
  sendEventId: string
  receiveEventId: string | null
  overtaken: boolean
}

export type PairTruth = 'a->b' | 'b->a' | 'concorrente'
export type VectorLabel = 'a->b' | 'b->a' | 'concorrente' | 'igual'
export type LamportLabel = 'L(a)<L(b)' | 'L(a)>L(b)' | 'L(a)=L(b)'

export interface PairT {
  aId: string
  bId: string
  truth: PairTruth
  vector: VectorLabel
  lamport: LamportLabel
  lamportAcertou: boolean | null
}

export interface SummaryT {
  processos: number
  eventos: number
  mensagens: number
  mensagensForaDeOrdem: number
  pares: number
  paresCausais: number
  paresConcorrentes: number
  vetorialDivergencias: number
  lamportViolacoes: number
  lamportConcorrentesComOrdemFalsa: number
  lamportParesOrdenados: number
  lamportParesOrdenadosRealmenteCausais: number
  lamportInterprocessosOrdenados: number
  lamportInterprocessosCausais: number
}

export type Ambiente = 'docker' | 'http-local'
export type Workload = 'classico' | 'aleatorio-seed42'

export interface ScenarioData {
  id: string
  label: string
  description: string
  ambiente: Ambiente
  workload: Workload
  sourceDir: string
  timeScale: 'virtual' | 'fisico'
  processes: string[]
  events: EventT[]
  messages: MessageT[]
  pairs: PairT[]
  summary: SummaryT
}

export interface ComparisonRow {
  scenarioId: string
  label: string
  pares: number
  precisaoGeral: { num: number; den: number; pct: number | null }
  precisaoInterprocessos: { num: number; den: number; pct: number | null }
  vetorialDivergencias: number
  lamportViolacoes: number
  mensagensForaDeOrdem: number
}

export interface ComparisonData {
  rows: ComparisonRow[]
}
