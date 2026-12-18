export function formatVector(v: number[]): string {
  return `[${v.join(',')}]`
}

export function formatRatio(num: number, den: number, pct: number | null): string {
  if (!den || pct === null) return 'não aplicável'
  const pctStr = pct.toFixed(1).replace('.', ',')
  return `${num}/${den} (${pctStr}%)`
}

export function formatInt(n: number): string {
  return n.toLocaleString('pt-BR')
}

export function formatMs(ms: number): string {
  return `${formatInt(Math.round(ms))} ms`
}

export const kindLabel: Record<string, string> = {
  local: 'Local',
  envio: 'Envio',
  recebimento: 'Recebimento',
}

export const truthLabel: Record<string, string> = {
  'a->b': 'a → b',
  'b->a': 'b → a',
  concorrente: 'Concorrente',
  igual: 'Igual',
}
