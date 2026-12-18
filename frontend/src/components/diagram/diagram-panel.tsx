import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { DiagramLegend } from '@/components/diagram/diagram-legend'
import { SpaceTimeDiagram } from '@/components/diagram/space-time-diagram'
import { useScenario } from '@/context/use-scenario'

export function DiagramPanel() {
  const { scenario } = useScenario()

  return (
    <Card className="gap-0 overflow-hidden py-0">
      <CardHeader className="gap-1 border-b border-border py-5">
        <CardTitle>Diagrama espaço-tempo</CardTitle>
        <CardDescription>
          Cada raia é um processo; eventos avançam da esquerda para a direita no tempo{' '}
          {scenario.timeScale === 'virtual' ? 'virtual' : 'físico registrado por cada processo'}. Passe o mouse (ou
          use Tab) sobre um evento ou uma seta para ver detalhes.
        </CardDescription>
      </CardHeader>
      <CardContent className="px-0 py-4">
        <SpaceTimeDiagram />
      </CardContent>
      <DiagramLegend />
    </Card>
  )
}
