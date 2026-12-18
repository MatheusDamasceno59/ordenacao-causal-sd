import { useContext } from 'react'
import { ScenarioContext, type ScenarioContextValue } from './scenario-context'

export function useScenario(): ScenarioContextValue {
  const ctx = useContext(ScenarioContext)
  if (!ctx) throw new Error('useScenario precisa estar dentro de <ScenarioProvider>')
  return ctx
}
