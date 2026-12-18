import { ChevronLeft, ChevronRight, ChevronsLeft, ChevronsRight } from 'lucide-react'
import type { FocusEvent, KeyboardEvent } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { formatInt } from '@/lib/format'

export interface PaginationProps {
  page: number
  pageCount: number
  onPageChange: (page: number) => void
  total: number
}

function clampPage(n: number, pageCount: number): number {
  return Math.min(Math.max(1, Math.round(n)), Math.max(1, pageCount))
}

export function Pagination({ page, pageCount, onPageChange, total }: PaginationProps) {
  // Valor inválido volta para a página atual; valor fora do intervalo é limitado.
  // O campo é reescrito sempre, pois o key só muda quando a página muda.
  const commit = (input: HTMLInputElement) => {
    const n = Number(input.value)
    const next = Number.isFinite(n) && n > 0 ? clampPage(n, pageCount) : page
    input.value = String(next)
    if (next !== page) onPageChange(next)
  }
  const onBlur = (e: FocusEvent<HTMLInputElement>) => commit(e.target)
  const onKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter') commit(e.currentTarget)
  }

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border px-4 py-3 text-sm text-muted-foreground sm:px-6">
      <span>{formatInt(total)} pares</span>
      <div className="flex items-center gap-1">
        <Button variant="outline" size="icon" disabled={page <= 1} onClick={() => onPageChange(1)} aria-label="Primeira página">
          <ChevronsLeft className="size-4" aria-hidden="true" />
        </Button>
        <Button variant="outline" size="icon" disabled={page <= 1} onClick={() => onPageChange(page - 1)} aria-label="Página anterior">
          <ChevronLeft className="size-4" aria-hidden="true" />
        </Button>
        <span className="flex items-center gap-1.5 px-1 tabular-nums">
          Página
          {/* key=page: reinicia o campo não-controlado quando a página muda por fora (botões) */}
          <Input
            key={page}
            defaultValue={String(page)}
            onBlur={onBlur}
            onKeyDown={onKeyDown}
            inputMode="numeric"
            aria-label="Ir para a página"
            className="h-7 w-12 px-1.5 text-center tabular-nums"
          />
          de {formatInt(Math.max(1, pageCount))}
        </span>
        <Button variant="outline" size="icon" disabled={page >= pageCount} onClick={() => onPageChange(page + 1)} aria-label="Próxima página">
          <ChevronRight className="size-4" aria-hidden="true" />
        </Button>
        <Button variant="outline" size="icon" disabled={page >= pageCount} onClick={() => onPageChange(pageCount)} aria-label="Última página">
          <ChevronsRight className="size-4" aria-hidden="true" />
        </Button>
      </div>
    </div>
  )
}
