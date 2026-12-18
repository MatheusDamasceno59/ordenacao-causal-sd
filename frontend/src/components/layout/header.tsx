import { GitBranch } from 'lucide-react'
import { ScenarioSwitcher } from '@/components/layout/scenario-switcher'
import { ThemeToggle } from '@/components/layout/theme-toggle'

export function Header() {
  return (
    <header className="border-b border-border">
      <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 py-4 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <div className="flex items-center gap-3">
          <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-foreground">
            <GitBranch className="size-5" aria-hidden="true" />
          </span>
          <div>
            <h1 className="text-base font-semibold leading-tight text-foreground sm:text-lg">
              Ordenação causal de eventos
            </h1>
            <p className="text-xs text-muted-foreground sm:text-sm">Relógios de Lamport e vetoriais · FACOM32606</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <ScenarioSwitcher />
          <ThemeToggle />
        </div>
      </div>
    </header>
  )
}
