import { createContext, useMemo, useState, type ReactNode } from 'react'
import { defaultScenarioId, findScenario, scenarios } from '@/data/scenarios'
import type { EventT, ScenarioData } from '@/lib/types'

const STORAGE_KEY = 'ordenacao-causal:cenario'

export interface ScenarioContextValue {
  scenario: ScenarioData
  scenarioId: string
  setScenarioId: (id: string) => void
  eventsById: Map<string, EventT>
}

export const ScenarioContext = createContext<ScenarioContextValue | null>(null)

function readStoredId(): string {
  if (typeof window === 'undefined') return defaultScenarioId
  const stored = window.localStorage.getItem(STORAGE_KEY)
  return stored && scenarios.some((s) => s.id === stored) ? stored : defaultScenarioId
}

export function ScenarioProvider({ children }: { children: ReactNode }) {
  const [scenarioId, setScenarioIdState] = useState<string>(readStoredId)

  const setScenarioId = (id: string) => {
    setScenarioIdState(id)
    window.localStorage.setItem(STORAGE_KEY, id)
  }

  const scenario = useMemo(() => findScenario(scenarioId), [scenarioId])
  const eventsById = useMemo(() => new Map(scenario.events.map((e) => [e.id, e])), [scenario])

  return (
    <ScenarioContext.Provider value={{ scenario, scenarioId, setScenarioId, eventsById }}>
      {children}
    </ScenarioContext.Provider>
  )
}
