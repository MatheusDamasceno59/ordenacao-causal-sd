"""Teste de integração: três processos reais (sistema operacional) trocando
mensagens via HTTP na máquina local, com atrasos simulados."""

import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from causal.analysis import analyze
from causal.node import load_events

ROOT = Path(__file__).resolve().parent.parent
PROCS = ["P1", "P2", "P3"]


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _run_cluster(tmp_path, extra_env):
    ports = {p: _free_port() for p in PROCS}
    peers = ",".join(f"{p}=http://127.0.0.1:{ports[p]}" for p in PROCS)
    procs = []
    for p in PROCS:
        env = {
            **os.environ,
            "PROCESS_ID": p,
            "PROCESSES": ",".join(PROCS),
            "PEERS": peers,
            "PORT": str(ports[p]),
            "LOG_DIR": str(tmp_path),
            "LOG_LEVEL": "WARNING",
            **extra_env,
        }
        procs.append(
            subprocess.Popen([sys.executable, "-m", "causal.server"], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        )
    outputs = []
    for pr in procs:
        try:
            out, _ = pr.communicate(timeout=60)
        except subprocess.TimeoutExpired:
            for q in procs:
                q.kill()
            pytest.fail("cluster não terminou a tempo")
        outputs.append(out)
        assert pr.returncode == 0, out
    return analyze(load_events(sorted(tmp_path.glob("*.jsonl"))))


@pytest.mark.integracao
def test_cluster_aleatorio(tmp_path):
    an = _run_cluster(
        tmp_path,
        {"N_STEPS": "8", "SEND_PROB": "0.6", "MIN_WAIT_MS": "20", "MAX_WAIT_MS": "80", "MIN_DELAY_MS": "10", "MAX_DELAY_MS": "300", "SEED": "5"},
    )
    assert an.processes == PROCS
    assert all(m["recebimento"] is not None for m in an.messages), "mensagem perdida"
    assert len(an.events) == 3 * 8 + len(an.messages)
    assert an.vector_mismatches == [] and an.lamport_violations == []


@pytest.mark.integracao
def test_cluster_cenario_classico(tmp_path):
    an = _run_cluster(tmp_path, {"SCENARIO": str(ROOT / "cenarios" / "classico.json")})
    ev = {e.id: e for e in an.events}
    assert ev["P3-6"].vector == [4, 4, 6]
    assert ev["P1-6"].lamport == 9
    assert [m["msg_id"] for m in an.messages if m["ultrapassada"]] == ["m-P1-2"]
