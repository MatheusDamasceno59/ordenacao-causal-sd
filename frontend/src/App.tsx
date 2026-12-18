import { Activity, LayoutDashboard, MessagesSquare, Shuffle, Workflow } from 'lucide-react'
import { Header } from '@/components/layout/header'
import { ScrollX } from '@/components/ui/scroll-x'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { TooltipProvider } from '@/components/ui/tooltip'
import { DiagramPanel } from '@/components/diagram/diagram-panel'
import { EventsByProcess } from '@/components/events/events-by-process'
import { MessagesTable } from '@/components/messages/messages-table'
import { OverviewPanel } from '@/components/overview/overview-panel'
import { PairsPanel } from '@/components/pairs/pairs-panel'
import { ScenarioProvider } from '@/context/scenario-context'
import { ThemeProvider } from '@/context/theme-context'

function App() {
  return (
    <ThemeProvider>
      <ScenarioProvider>
        <TooltipProvider>
          <div className="min-h-svh bg-background">
            <Header />
            <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6">
              <Tabs defaultValue="visao-geral">
                <ScrollX className="w-full sm:w-fit" fadeClassName="from-muted">
                  <TabsList className="w-full justify-start overflow-x-auto overflow-y-hidden sm:w-auto">
                    <TabsTrigger value="visao-geral">
                      <LayoutDashboard className="size-4" aria-hidden="true" />
                      Visão geral
                    </TabsTrigger>
                    <TabsTrigger value="diagrama">
                      <Workflow className="size-4" aria-hidden="true" />
                      Diagrama
                    </TabsTrigger>
                    <TabsTrigger value="eventos">
                      <Activity className="size-4" aria-hidden="true" />
                      Eventos
                    </TabsTrigger>
                    <TabsTrigger value="mensagens">
                      <MessagesSquare className="size-4" aria-hidden="true" />
                      Mensagens
                    </TabsTrigger>
                    <TabsTrigger value="pares">
                      <Shuffle className="size-4" aria-hidden="true" />
                      Pares
                    </TabsTrigger>
                  </TabsList>
                </ScrollX>
                <TabsContent value="visao-geral" className="mt-6">
                  <OverviewPanel />
                </TabsContent>
                <TabsContent value="diagrama" className="mt-6">
                  <DiagramPanel />
                </TabsContent>
                <TabsContent value="eventos" className="mt-6">
                  <EventsByProcess />
                </TabsContent>
                <TabsContent value="mensagens" className="mt-6">
                  <MessagesTable />
                </TabsContent>
                <TabsContent value="pares" className="mt-6">
                  <PairsPanel />
                </TabsContent>
              </Tabs>
            </main>
          </div>
        </TooltipProvider>
      </ScenarioProvider>
    </ThemeProvider>
  )
}

export default App
