import { Monitor, Moon, Sun } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'
import type { Theme } from '@/context/theme-context'
import { useTheme } from '@/context/use-theme'

const ORDER: Theme[] = ['light', 'dark', 'system']
const ICON: Record<Theme, typeof Sun> = { light: Sun, dark: Moon, system: Monitor }
const LABEL: Record<Theme, string> = { light: 'Claro', dark: 'Escuro', system: 'Sistema' }

export function ThemeToggle() {
  const { theme, setTheme } = useTheme()
  const Icon = ICON[theme]

  const next = () => {
    const i = ORDER.indexOf(theme)
    setTheme(ORDER[(i + 1) % ORDER.length])
  }

  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <Button
          variant="outline"
          size="icon"
          onClick={next}
          aria-label={`Tema: ${LABEL[theme]}. Clique para alternar.`}
        >
          <Icon className="size-4" aria-hidden="true" />
        </Button>
      </TooltipTrigger>
      <TooltipContent>Tema: {LABEL[theme]}</TooltipContent>
    </Tooltip>
  )
}
