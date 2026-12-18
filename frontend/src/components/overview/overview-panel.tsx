import { ComparisonTable } from '@/components/overview/comparison-table'
import { KpiRow } from '@/components/overview/kpi-row'
import { useScenario } from '@/context/use-scenario'

export function OverviewPanel() {
  const { scenario } = useScenario()

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h2 className="text-lg font-semibold text-foreground">{scenario.label}</h2>
        <p className="text-sm text-muted-foreground">{scenario.description}</p>
      </div>
      <KpiRow />
      <ComparisonTable />
    </div>
  )
}
