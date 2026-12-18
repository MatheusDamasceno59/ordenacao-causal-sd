"""Relógios lógicos: Lamport (escalar) e vetorial.

Os dois relógios seguem as regras clássicas:

* Lamport (1978): cada evento local ou envio incrementa o contador; ao receber
  uma mensagem com timestamp ``t`` o processo faz ``L = max(L, t) + 1``.
* Vetorial (Fidge, 1988 e Mattern, 1989): cada processo ``i`` mantém um vetor ``V`` com
  uma entrada por processo. Eventos locais e envios fazem ``V[i] += 1``; ao
  receber ``W`` o processo faz ``V[k] = max(V[k], W[k])`` para todo ``k`` e
  depois ``V[i] += 1``.
"""

from __future__ import annotations

from enum import Enum
from typing import Mapping, Sequence


class LamportClock:
    """Relógio lógico escalar de Lamport."""

    def __init__(self, initial: int = 0) -> None:
        if type(initial) is not int or initial < 0:
            raise ValueError("o relógio de Lamport não pode ser negativo")
        self._time = initial

    @property
    def time(self) -> int:
        return self._time

    def tick(self) -> int:
        """Evento local ou envio: incrementa e devolve o novo valor."""
        self._time += 1
        return self._time

    def update(self, received: int) -> int:
        """Recebimento: ``max(local, recebido) + 1``."""
        if type(received) is not int or received < 0:
            raise ValueError("timestamp de Lamport inválido")
        self._time = max(self._time, received) + 1
        return self._time


class Ordering(str, Enum):
    """Resultado da comparação entre dois vetores."""

    BEFORE = "antes"  # a -> b  (a aconteceu-antes de b)
    AFTER = "depois"  # b -> a
    EQUAL = "igual"  # mesmo evento
    CONCURRENT = "concorrente"  # a || b


def validate_vector(values: Sequence[int], size: int) -> None:
    if not isinstance(values, (list, tuple)) or len(values) != size:
        raise ValueError("vetor com tamanho errado")
    if any(type(x) is not int or x < 0 for x in values):
        raise ValueError("o vetor deve conter inteiros não negativos")


class VectorClock:
    """Relógio vetorial para ``n`` processos, identificados por índice 0..n-1."""

    def __init__(self, process_index: int, n_processes: int, initial: Sequence[int] | None = None) -> None:
        if n_processes <= 0:
            raise ValueError("é preciso pelo menos um processo")
        if not 0 <= process_index < n_processes:
            raise ValueError("índice de processo fora do intervalo")
        self.index = process_index
        self.n = n_processes
        if initial is None:
            self._v = [0] * n_processes
        else:
            validate_vector(initial, n_processes)
            self._v = list(initial)

    @property
    def vector(self) -> list[int]:
        return list(self._v)

    def tick(self) -> list[int]:
        """Evento local ou envio: incrementa a própria entrada."""
        self._v[self.index] += 1
        return self.vector

    def update(self, received: Sequence[int]) -> list[int]:
        """Recebimento: máximo componente a componente e depois incrementa."""
        validate_vector(received, self.n)
        self._v = [max(a, b) for a, b in zip(self._v, received, strict=True)]
        self._v[self.index] += 1
        return self.vector


def compare(a: Sequence[int], b: Sequence[int]) -> Ordering:
    """Compara dois timestamps vetoriais.

    ``a -> b`` se e somente se ``a <= b`` em todas as posições e ``a != b``.
    Se nenhum dos dois domina o outro, os eventos são concorrentes.
    """
    if len(a) != len(b):
        raise ValueError("vetores de tamanhos diferentes")
    le = all(x <= y for x, y in zip(a, b, strict=True))
    ge = all(x >= y for x, y in zip(a, b, strict=True))
    if le and ge:
        return Ordering.EQUAL
    if le:
        return Ordering.BEFORE
    if ge:
        return Ordering.AFTER
    return Ordering.CONCURRENT


def happened_before(a: Sequence[int], b: Sequence[int]) -> bool:
    return compare(a, b) is Ordering.BEFORE


def concurrent(a: Sequence[int], b: Sequence[int]) -> bool:
    return compare(a, b) is Ordering.CONCURRENT


def format_vector(v: Sequence[int] | Mapping[str, int]) -> str:
    values = v.values() if isinstance(v, Mapping) else v
    return "[" + ",".join(str(x) for x in values) + "]"
