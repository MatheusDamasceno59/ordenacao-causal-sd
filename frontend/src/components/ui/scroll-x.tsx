import { ChevronLeft, ChevronRight } from 'lucide-react'
import { useEffect, useRef, useState, type ReactNode, type RefObject } from 'react'
import { cn } from '@/lib/utils'

export interface ScrollXProps {
  children: ReactNode
  className?: string
  fadeClassName?: string
  /**
   * "fade": degradê sutil nas bordas (bom para containers curtos e sempre
   * visíveis, como a lista de abas e o diagrama, onde a barra de rolagem
   * nativa já ajuda). "hint": linha de texto com setas acima do conteúdo —
   * necessária para tabelas longas, cujo fim (e a barra de rolagem nativa)
   * fica fora da tela.
   */
  variant?: 'fade' | 'hint'
}

function useHorizontalOverflow(wrapperRef: RefObject<HTMLDivElement | null>) {
  const [canLeft, setCanLeft] = useState(false)
  const [canRight, setCanRight] = useState(false)

  useEffect(() => {
    const wrapper = wrapperRef.current
    if (!wrapper) return
    const target =
      (wrapper.querySelector('[data-slot="table-container"]') as HTMLElement | null) ?? (wrapper.querySelector('[data-scroll-x-target]') as HTMLElement | null) ?? (wrapper.firstElementChild as HTMLElement | null)
    if (!target) return

    const update = () => {
      setCanLeft(target.scrollLeft > 2)
      setCanRight(target.scrollLeft + target.clientWidth < target.scrollWidth - 2)
    }
    update()
    target.addEventListener('scroll', update, { passive: true })
    const ro = new ResizeObserver(update)
    ro.observe(target)
    return () => {
      target.removeEventListener('scroll', update)
      ro.disconnect()
    }
  })

  return { canLeft, canRight }
}

export function ScrollX({ children, className, fadeClassName = 'from-card', variant = 'fade' }: ScrollXProps) {
  const wrapperRef = useRef<HTMLDivElement>(null)
  const { canLeft, canRight } = useHorizontalOverflow(wrapperRef)

  if (variant === 'hint') {
    return (
      <div ref={wrapperRef} className={className}>
        {(canLeft || canRight) && (
          <div className="flex items-center justify-end gap-1 px-4 pb-2 text-xs text-muted-foreground sm:px-6">
            <ChevronLeft className={cn('size-3.5 transition-opacity', !canLeft && 'opacity-0')} aria-hidden="true" />
            <span>role para o lado para ver mais colunas</span>
            <ChevronRight className={cn('size-3.5 transition-opacity', !canRight && 'opacity-0')} aria-hidden="true" />
          </div>
        )}
        {children}
      </div>
    )
  }

  return (
    <div ref={wrapperRef} className={cn('relative', className)}>
      {children}
      <div
        aria-hidden="true"
        className={cn(
          'pointer-events-none absolute inset-y-0 left-0 w-8 bg-gradient-to-r to-transparent opacity-0 transition-opacity duration-150',
          fadeClassName,
          canLeft && 'opacity-100',
        )}
      />
      <div
        aria-hidden="true"
        className={cn(
          'pointer-events-none absolute inset-y-0 right-0 w-8 bg-gradient-to-l to-transparent opacity-0 transition-opacity duration-150',
          fadeClassName,
          canRight && 'opacity-100',
        )}
      />
    </div>
  )
}
