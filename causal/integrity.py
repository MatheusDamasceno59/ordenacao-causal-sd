"""Validação dos registros antes de construir o grafo de referência."""

from collections import defaultdict
from graphlib import CycleError, TopologicalSorter

from .clocks import validate_vector
from .node import LOCAL, RECEIVE, SEND, Event


def validate_log(events: list[Event], expected: list[str], *, replay: bool = False) -> None:
    """Verifica estrutura. Opcionalmente recalcula cada timestamp na ordem local."""
    if not expected or not all(expected) or len(set(expected)) != len(expected):
        raise ValueError("lista de processos esperados inválida")
    ids = set()
    groups = defaultdict(list)
    sends, receives = {}, {}
    graph = TopologicalSorter()
    for e in events:
        if e.process not in expected:
            raise ValueError(f"processo inesperado: {e.process}")
        if type(e.seq) is not int or e.seq <= 0 or e.id != f"{e.process}-{e.seq}" or e.id in ids:
            raise ValueError(f"ID repetido ou sequência inválida: {e.id}")
        ids.add(e.id)
        groups[e.process].append(e)
        validate_vector(e.vector, len(expected))
        if type(e.lamport) is not int or e.lamport <= 0:
            raise ValueError(f"Lamport inválido em {e.id}")
        if e.kind == LOCAL:
            if any(x is not None for x in (e.peer, e.msg_id, e.delay_ms)):
                raise ValueError(f"evento local com dados de mensagem: {e.id}")
            continue
        if e.kind not in (SEND, RECEIVE) or e.peer not in expected or e.peer == e.process:
            raise ValueError(f"tipo ou par inválido: {e.id}")
        index = sends if e.kind == SEND else receives
        if not isinstance(e.msg_id, str) or not e.msg_id.strip() or e.msg_id in index:
            raise ValueError(f"{e.kind} com msg_id repetido ou vazio: {e.msg_id}")
        if type(e.delay_ms) is not int or e.delay_ms < 0:
            raise ValueError(f"atraso inválido em {e.id}")
        index[e.msg_id] = e

    missing = set(expected) - groups.keys()
    if missing:
        raise ValueError(f"processos sem eventos: {sorted(missing)}")
    if sends.keys() != receives.keys():
        raise ValueError(f"sem recebimento: {sorted(sends.keys() - receives.keys())}, sem envio: {sorted(receives.keys() - sends.keys())}")
    for mid, send in sends.items():
        recv = receives[mid]
        if (send.process, send.peer, send.delay_ms) != (recv.peer, recv.process, recv.delay_ms):
            raise ValueError(f"origem, destino ou atraso incoerente em {mid}")
        graph.add(recv.id, send.id)

    for process, group in groups.items():
        prev = None
        for seq, event in enumerate(group, 1):
            if event.seq != seq:
                raise ValueError(f"sequência incompleta ou fora de ordem em {process}, esperado {seq}")
            if prev:
                graph.add(event.id, prev)
            prev = event.id
    try:
        graph.prepare()
    except CycleError as exc:
        raise ValueError("ciclo na relação aconteceu-antes") from exc

    if replay:
        for i, pid in enumerate(expected):
            lam, vec = 0, [0] * len(expected)
            for e in groups[pid]:
                if e.kind == RECEIVE:
                    src = sends[e.msg_id]
                    lam = max(lam, src.lamport)
                    vec = [max(x, y) for x, y in zip(vec, src.vector, strict=True)]
                lam += 1
                vec[i] += 1
                if (lam, vec) != (e.lamport, e.vector):
                    raise ValueError(f"timestamp incompatível com as regras em {e.id}, esperado L={lam}, V={vec}")
