"""Simulador determinístico em memória (tempo virtual).

Executa a mesma lógica de :class:`causal.node.ProcessNode`, mas sem rede: os
envios e as entregas são agendados em uma fila de prioridade por tempo virtual.
Serve para os testes automatizados e para rodar a demonstração sem Docker.

Uso::

    python -m causal.simulation --seed 7 --steps 8 --out logs/
    python -m causal.simulation --scenario cenarios/classico.json --out logs/
"""

from __future__ import annotations

import argparse
import heapq
import itertools
from pathlib import Path
from typing import Optional

from .node import Event, JsonlSink, ProcessNode
from .workload import Step, load_scenario, random_workload, scenario_processes


def simulate(workloads: dict[str, list[Step]], processes: list[str], out_dir: Optional[Path] = None) -> dict[str, ProcessNode]:
    """Executa as cargas e devolve os nós (cada um com seus eventos)."""
    sinks: dict[str, JsonlSink] = {}
    nodes: dict[str, ProcessNode] = {}
    for pid in processes:
        sink = None
        if out_dir is not None:
            sink = sinks[pid] = JsonlSink(Path(out_dir) / f"{pid}.jsonl")
        vt = {"t": 0}
        nodes[pid] = ProcessNode(pid, processes, sink=sink, clock_fn=lambda vt=vt: f"t={vt['t']}ms")
        nodes[pid]._vt = vt  # tempo virtual exibido no log

    queue: list = []
    tie = itertools.count()
    # Agenda o primeiro passo de cada processo; os seguintes são agendados
    # quando o anterior é executado (um processo é sequencial).
    for pid in processes:
        steps = workloads.get(pid, [])
        if steps:
            heapq.heappush(queue, (steps[0].wait_ms, next(tie), "passo", pid, 0))

    while queue:
        t, _, kind, pid, data = heapq.heappop(queue)
        node = nodes[pid]
        node._vt["t"] = t
        if kind == "passo":
            step = workloads[pid][data]
            if step.action == "local":
                node.local_event(step.description or "evento local")
            else:
                _, msg = node.send(step.dest, payload=step.description, delay_ms=step.delay_ms)
                heapq.heappush(queue, (t + step.delay_ms, next(tie), "entrega", step.dest, msg))
            nxt = data + 1
            if nxt < len(workloads[pid]):
                heapq.heappush(queue, (t + workloads[pid][nxt].wait_ms, next(tie), "passo", pid, nxt))
        else:
            node.receive(data)

    for s in sinks.values():
        s.close()
    return nodes


def all_events(nodes: dict[str, ProcessNode]) -> list[Event]:
    return [e for n in nodes.values() for e in n.events]


def main(argv: Optional[list[str]] = None) -> None:
    ap = argparse.ArgumentParser(description="Simulação em memória (sem Docker)")
    ap.add_argument("--scenario", help="arquivo de cenário JSON")
    ap.add_argument("--processes", default="P1,P2,P3")
    ap.add_argument("--steps", type=int, default=10)
    ap.add_argument("--send-prob", type=float, default=0.5)
    ap.add_argument("--min-delay", type=int, default=50)
    ap.add_argument("--max-delay", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="logs")
    args = ap.parse_args(argv)

    if args.scenario:
        processes = scenario_processes(args.scenario)
        workloads = {p: load_scenario(args.scenario, p) for p in processes}
    else:
        processes = [p.strip() for p in args.processes.split(",")]
        workloads = {
            p: random_workload(
                p, processes, n_steps=args.steps, send_prob=args.send_prob, min_delay_ms=args.min_delay, max_delay_ms=args.max_delay, seed=args.seed
            )
            for p in processes
        }
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.jsonl"):
        old.with_suffix(".count").unlink(missing_ok=True)
        old.unlink()
    nodes = simulate(workloads, processes, out)
    total = sum(len(n.events) for n in nodes.values())
    print(f"simulação concluída: {total} eventos em {len(nodes)} processos -> {out}/")


if __name__ == "__main__":
    main()
