"""Geração da carga de trabalho de cada processo.

Uma carga é uma lista de :class:`Step`. Cada passo espera ``wait_ms`` e depois
executa uma ação: um evento local ou o envio de uma mensagem com atraso
simulado. A mesma carga é usada pelo servidor HTTP e pelo simulador.

Há duas fontes de carga:

* ``random_workload``: aleatória, mas reproduzível a partir de uma semente.
* ``load_scenario``: roteiro fixo descrito em JSON (pasta ``cenarios/``).
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class Step:
    action: str  # "local" ou "enviar"
    wait_ms: int = 0
    dest: Optional[str] = None
    delay_ms: int = 0
    description: str = ""


def random_workload(
    pid: str,
    processes: list[str],
    *,
    n_steps: int = 10,
    send_prob: float = 0.5,
    min_wait_ms: int = 100,
    max_wait_ms: int = 600,
    min_delay_ms: int = 50,
    max_delay_ms: int = 2000,
    seed: int = 42,
) -> list[Step]:
    """Gera passos aleatórios para ``pid``.

    A semente é combinada com o identificador do processo, de modo que cada
    processo tem uma sequência diferente, repetível com a mesma configuração.
    A ordem de chegada na rede pode variar.
    """
    if not 0 <= send_prob <= 1:
        raise ValueError("send_prob deve estar entre 0 e 1")
    if min(min_delay_ms, min_wait_ms, n_steps) < 0:
        raise ValueError("tempos e número de passos devem ser não negativos")
    if min_delay_ms > max_delay_ms or min_wait_ms > max_wait_ms:
        raise ValueError("intervalos mínimos maiores que os máximos")
    rng = random.Random(f"{seed}:{pid}")
    peers = [p for p in processes if p != pid]
    steps: list[Step] = []
    for i in range(n_steps):
        wait = rng.randint(min_wait_ms, max_wait_ms)
        if peers and rng.random() < send_prob:
            dest = rng.choice(peers)
            delay = rng.randint(min_delay_ms, max_delay_ms)
            steps.append(Step("enviar", wait, dest, delay))
        else:
            steps.append(Step("local", wait, description=f"computação local #{i + 1}"))
    return steps


def load_scenario(path: Path | str, pid: str) -> list[Step]:
    """Lê o roteiro de ``pid`` em um arquivo de cenário JSON.

    Formato::

        {"processos": ["P1", "P2", "P3"],
         "passos": {"P1": [{"acao": "local", "esperar_ms": 0, "descricao": "a"},
                           {"acao": "enviar", "para": "P2", "atraso_ms": 1500}]}}
    """
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    raw = data.get("passos", {}).get(pid, [])
    steps = []
    for item in raw:
        action = item["acao"]
        if action not in ("local", "enviar"):
            raise ValueError(f"ação desconhecida no cenário: {action}")
        steps.append(
            Step(
                action=action,
                wait_ms=int(item.get("esperar_ms", 0)),
                dest=item.get("para"),
                delay_ms=int(item.get("atraso_ms", 0)),
                description=item.get("descricao", ""),
            )
        )
    return steps


def scenario_processes(path: Path | str) -> list[str]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return list(data["processos"])
