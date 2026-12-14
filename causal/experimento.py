"""Experimento: quanto o relógio de Lamport "erra" ao sugerir ordem?

Roda várias execuções aleatórias no simulador, variando o número de processos,
e mede (somando todas as execuções):

* a fração de pares concorrentes;
* quantos pares concorrentes recebem L(a) != L(b) (ordem "falsa" de Lamport);
* a precisão de usar L(a) < L(b) como indício de a -> b;
* divergências do relógio vetorial e violações de Lamport (devem ser zero).

Uso::

    python -m causal.experimento --processos 3,5,8 --execucoes 20 --passos 10
"""

from __future__ import annotations

import argparse
from typing import Optional

from .analysis import analyze
from .simulation import all_events, simulate
from .workload import random_workload


def experiment(n_processes: int, runs: int, steps: int) -> dict:
    procs = [f"P{i}" for i in range(1, n_processes + 1)]
    keys = (
        "pares",
        "pares_concorrentes",
        "lamport_concorrentes_com_ordem_falsa",
        "lamport_pares_ordenados",
        "lamport_pares_ordenados_realmente_causais",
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
    print(
        "| Processos | Pares | Concorrentes | Concorrentes que Lamport ordena | Precisão de L(a)<L(b) | Divergências vetorial | Violações Lamport |"
    )
    print("|---|---|---|---|---|---|---|")
    for n in (int(x) for x in args.processos.split(",")):
        t = experiment(n, args.execucoes, args.passos)
        conc = t["pares_concorrentes"]
        print(
            f"| {n} | {t['pares']} | {conc} ({100 * conc / t['pares']:.1f}%) | "
            f"{t['lamport_concorrentes_com_ordem_falsa']} ({100 * t['lamport_concorrentes_com_ordem_falsa'] / conc:.1f}%) | "
            f"{100 * t['lamport_pares_ordenados_realmente_causais'] / t['lamport_pares_ordenados']:.1f}% | "
            f"{t['vetorial_divergencias']} | {t['lamport_violacoes']} |"
        )


if __name__ == "__main__":
    main()
