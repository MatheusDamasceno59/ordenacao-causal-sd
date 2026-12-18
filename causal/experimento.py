"""Precisão de inferir causalidade do menor para o maior valor de Lamport.

Soma os numeradores e denominadores das simulações antes de dividir.
Exclui empates. A comparação é feita com todos os pares e entre processos distintos.

Uso::

    python -m causal.experimento --processos 3,5,8 --execucoes 20 --passos 10
"""

from __future__ import annotations

import argparse
from typing import Optional

from .analysis import analyze, ratio
from .simulation import all_events, simulate
from .workload import random_workload


def experiment(n_processes: int, runs: int, steps: int) -> dict:
    if min(n_processes, runs, steps) < 1:
        raise ValueError("processos, execuções e passos devem ser positivos")
    procs = [f"P{i}" for i in range(1, n_processes + 1)]
    keys = (
        "pares",
        "pares_concorrentes",
        "lamport_concorrentes_com_ordem_falsa",
        "lamport_pares_ordenados",
        "lamport_pares_ordenados_realmente_causais",
        "lamport_interprocessos_ordenados",
        "lamport_interprocessos_causais",
        "vetorial_divergencias",
        "lamport_violacoes",
    )
    tot = dict.fromkeys(keys, 0)
    for seed in range(runs):
        wl = {p: random_workload(p, procs, n_steps=steps, seed=seed) for p in procs}
        s = analyze(all_events(simulate(wl, procs))).summary()
        for k in keys:
            tot[k] += s[k]
    tot["processos"] = n_processes
    return tot


def main(argv: Optional[list[str]] = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--processos", default="3,5,8")
    ap.add_argument("--execucoes", type=int, default=20)
    ap.add_argument("--passos", type=int, default=10)
    args = ap.parse_args(argv)
    print("| Processos | Pares | Concorrentes | L distintos entre concorrentes | Precisão geral | Entre processos distintos | Div. V | Viol. L |")
    print("|---|---|---|---|---|---|---|---|")
    for n in (int(x) for x in args.processos.split(",")):
        t = experiment(n, args.execucoes, args.passos)
        conc = t["pares_concorrentes"]
        print(
            f"| {n} | {t['pares']} | {ratio(conc, t['pares'])} | "
            f"{ratio(t['lamport_concorrentes_com_ordem_falsa'], conc)} | "
            f"{ratio(t['lamport_pares_ordenados_realmente_causais'], t['lamport_pares_ordenados'])} | "
            f"{ratio(t['lamport_interprocessos_causais'], t['lamport_interprocessos_ordenados'])} | "
            f"{t['vetorial_divergencias']} | {t['lamport_violacoes']} |"
        )


if __name__ == "__main__":
    main()
