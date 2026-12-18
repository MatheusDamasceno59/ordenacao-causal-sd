import type { ComparisonData, ScenarioData } from '@/lib/types'
import aleatorioSeed42 from './aleatorio-seed42.json'
import classico from './classico.json'
import comparacaoJson from './comparacao.json'
import reexecucaoAleatorioSeed42 from './reexecucao-aleatorio-seed42.json'
import reexecucaoClassico from './reexecucao-classico.json'

export const scenarios: ScenarioData[] = [
  classico as ScenarioData,
  aleatorioSeed42 as ScenarioData,
  reexecucaoClassico as ScenarioData,
  reexecucaoAleatorioSeed42 as ScenarioData,
]

export const comparacao: ComparisonData = comparacaoJson as ComparisonData

export const defaultScenarioId = classico.id

export function findScenario(id: string): ScenarioData {
  return scenarios.find((s) => s.id === id) ?? scenarios[0]
}
