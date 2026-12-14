"""Testes da análise de causalidade, usando o simulador determinístico."""

import pytest

from causal.analysis import CONCURRENT, analyze, happens_before_closure, lamport_total_order, run
from causal.simulation import all_events, simulate
from causal.workload import Step, load_scenario, random_workload, scenario_processes

PROCS = ["P1", "P2", "P3"]


def _scenario(path):
    procs = scenario_processes(path)
    return simulate({p: load_scenario(path, p) for p in procs}, procs)


def _by_id(nodes):
    return {e.id: e for e in all_events(nodes)}


class TestCenarioClassico:
    def test_valores_dos_relogios(self, cenario_classico):
        ev = _by_id(_scenario(cenario_classico))
        assert (ev["P2-3"].lamport, ev["P2-3"].vector) == (3, [2, 3, 0])
        assert (ev["P3-6"].lamport, ev["P3-6"].vector) == (7, [4, 4, 6])
        assert (ev["P1-6"].lamport, ev["P1-6"].vector) == (9, [6, 4, 7])

    def test_mensagem_ultrapassada(self, cenario_classico):
        an = analyze(all_events(_scenario(cenario_classico)))
        overtaken = [m["msg_id"] for m in an.messages if m["ultrapassada"]]
        assert overtaken == ["m-P1-2"]

    def test_lamport_ordena_eventos_concorrentes(self, cenario_classico):
        """P1-5 (L=5) e P3-8 (L=9) são concorrentes, mas L sugere uma ordem."""
        an = analyze(all_events(_scenario(cenario_classico)))
        pair = next(p for p in an.pairs if {p.a.id, p.b.id} == {"P1-5", "P3-8"})
        assert pair.truth == CONCURRENT
        assert pair.vector == CONCURRENT
        assert pair.lamport != "L(a)=L(b)"

    def test_cadeia_causal_entre_tres_processos(self, cenario_classico):
        """P2-1 -> P2-4 (envio) -> P3-5 -> P3-7 (envio) -> P1-6."""
        reach = happens_before_closure(all_events(_scenario(cenario_classico)))
        assert "P1-6" in reach["P2-1"]
        assert "P2-1" not in reach["P1-6"]


def test_fecho_transitivo_simples():
    wl = {"P1": [Step("enviar", 0, "P2", 10)], "P2": [Step("local", 50), Step("enviar", 1, "P3", 10)], "P3": [Step("local", 100)]}
    reach = happens_before_closure(all_events(simulate(wl, PROCS)))
    # A mensagem de P1 chega a P2 em t=10, antes do evento local de P2 (t=50).
    # Cadeia: P1-1 (envio) -> P2-1 (receb.) -> P2-2 -> P2-3 (envio) -> P3-1 (receb.) -> P3-2
    assert "P3-2" in reach["P1-1"]
    assert "P1-1" not in reach["P3-2"]


@pytest.mark.parametrize("seed", range(40))
def test_propriedades_em_execucoes_aleatorias(seed):
    """Para qualquer execução:
    * o relógio vetorial caracteriza exatamente a relação aconteceu-antes;
    * a -> b implica L(a) < L(b) (condição de relógio de Lamport).
    """
    wl = {p: random_workload(p, PROCS, n_steps=12, send_prob=0.6, seed=seed) for p in PROCS}
    an = analyze(all_events(simulate(wl, PROCS)))
    assert an.vector_mismatches == []
    assert an.lamport_violations == []
    for p in an.pairs:
        if p.lamport == "L(a)=L(b)":
            assert p.truth == CONCURRENT  # L igual => certamente concorrentes


def test_mais_de_tres_processos():
    procs = [f"P{i}" for i in range(1, 6)]
    wl = {p: random_workload(p, procs, n_steps=8, seed=11) for p in procs}
    an = analyze(all_events(simulate(wl, procs)))
    assert an.processes == procs
    assert not an.vector_mismatches and not an.lamport_violations


def test_ordem_total_de_lamport_respeita_causalidade(cenario_classico):
    events = all_events(_scenario(cenario_classico))
    order = [e.id for e in lamport_total_order(events, PROCS)]
    reach = happens_before_closure(events)
    for i, a in enumerate(order):
        for b in order[:i]:
            assert a not in reach or b not in reach[a]


def test_saidas_geradas(tmp_path, cenario_classico):
    procs = scenario_processes(cenario_classico)
    simulate({p: load_scenario(cenario_classico, p) for p in procs}, procs, tmp_path / "logs")
    an = run(tmp_path / "logs", tmp_path / "out", quiet=True)
    for f in ("relatorio_execucao.md", "eventos.csv", "pares.csv", "diagrama.png"):
        assert (tmp_path / "out" / f).stat().st_size > 0
    md = (tmp_path / "out" / "relatorio_execucao.md").read_text(encoding="utf-8")
    assert "Lamport" in md and "P3-6" in md
    assert an.summary()["pares"] == len(an.events) * (len(an.events) - 1) // 2


def test_analise_sem_logs(tmp_path):
    with pytest.raises(SystemExit):
        run(tmp_path, tmp_path / "out", quiet=True)


def test_linhas_de_comando(tmp_path, capsys):
    from causal import analysis, simulation

    simulation.main(["--seed", "3", "--steps", "6", "--out", str(tmp_path / "logs")])
    analysis.main(["--logs", str(tmp_path / "logs"), "--out", str(tmp_path / "out"), "--strict"])
    out = capsys.readouterr().out
    assert "simulação concluída" in out and "0 divergências" in out


def test_experimento(capsys):
    from causal import experimento

    t = experimento.experiment(4, runs=3, steps=6)
    assert t["vetorial_divergencias"] == 0 and t["lamport_violacoes"] == 0
    experimento.main(["--processos", "3", "--execucoes", "2", "--passos", "5"])
    assert "| 3 |" in capsys.readouterr().out
