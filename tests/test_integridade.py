"""A análise estrita deve rejeitar até falhas que não mudam comparações de pares."""

from dataclasses import replace
from pathlib import Path

import pytest

from causal import analysis
from causal.experimento import experiment
from causal.node import ProcessNode, load_events
from causal.simulation import simulate
from causal.workload import Step

PROCS = ["P1", "P2", "P3"]
EXAMPLES = Path(__file__).resolve().parents[1] / "docs" / "exemplo"


def strict(path):
    analysis.main(["--logs", str(path), "--out", str(path / "out"), "--strict"])


def records():
    a, b, c = [ProcessNode(p, PROCS) for p in PROCS]
    send, msg = a.send("P2")
    recv = b.receive(msg)
    return send, recv, c.local_event()


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (lambda a, b, c: [a, b, c, c], "ID repetido"),
        (lambda a, b, c: [a, b, c, replace(a, id="P1-2", seq=2)], "envio com msg_id repetido"),
        (lambda a, b, c: [a, b, c, replace(b, id="P2-2", seq=2)], "recebimento com msg_id repetido"),
        (lambda a, b, c: [a, replace(b, kind="local", peer=None, msg_id=None, delay_ms=None), c], "sem recebimento"),
        (lambda a, b, c: [replace(a, kind="local", peer=None, msg_id=None, delay_ms=None), b, c], "sem envio"),
        (lambda a, b, c: [a, b, replace(c, id="P3-2", seq=2)], "incompleta"),
        (lambda a, b, c: [a, b], "sem eventos"),
        (lambda a, b, c: [a, b, replace(c, process="P4", id="P4-1")], "inesperado"),
        (lambda a, b, c: [a, replace(b, peer="P3"), c], "incoerente"),
        (lambda a, b, c: [a, b, replace(c, vector=[0, 1])], "tamanho"),
        (lambda a, b, c: [a, b, replace(c, lamport=20)], "timestamp incompatível"),
        (lambda a, b, c: [a, b, replace(c, kind="erro")], "tipo"),
        (lambda a, b, c: [a, b, replace(c, msg_id="extra")], "local"),
    ],
)
def test_estrutura(tmp_path, change, reason):
    for ev in change(*records()):
        with (tmp_path / f"{ev.process}.jsonl").open("a", encoding="utf-8") as fh:
            print(ev.to_json(), file=fh)
    with pytest.raises(SystemExit, match=reason):
        strict(tmp_path)


def test_ciclo_de_mensagens():
    a, b, c = records()
    x = replace(b, process="P1", peer="P2", msg_id="y", id="P1-1")
    y = replace(a, process="P2", peer="P1", msg_id="y", id="P2-2", seq=2)
    with pytest.raises(ValueError, match="ciclo"):
        analysis.validate_log([x, replace(a, id="P1-2", seq=2), b, y, c], PROCS)


@pytest.mark.parametrize("mode", ["tail", "count", "json", "empty", "name"])
def test_arquivos_invalidos(tmp_path, mode):
    simulate({p: [Step("local"), Step("local")] for p in PROCS}, PROCS, tmp_path)
    f = tmp_path / "P2.jsonl"
    if mode == "tail":
        f.write_text(f.read_text().splitlines()[0] + "\n")
    elif mode == "count":
        f.with_suffix(".count").unlink()
    elif mode == "json":
        f.write_text("{")
    elif mode == "empty":
        f.write_text("")
    else:
        f.write_text((tmp_path / "P1.jsonl").read_text())
    with pytest.raises(SystemExit, match="log inválido"):
        strict(tmp_path)


def test_processos_explicitos(tmp_path):
    simulate({"A": [Step("local")], "B": [Step("local")]}, ["B", "A"], tmp_path)
    analysis.main(["--logs", str(tmp_path), "--out", str(tmp_path / "out"), "--strict", "--processes", "B,A"])
    assert "não aplicável" in (tmp_path / "out/relatorio_execucao.md").read_text(encoding="utf-8")


def test_conclusoes_com_falhas(tmp_path):
    a, b, c = records()
    for event in (a, replace(b, lamport=1, vector=[0, 1, 0]), c):
        (tmp_path / f"{event.process}.jsonl").write_text(event.to_json(), encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        strict(tmp_path)
    assert exc.value.code == 1
    md = (tmp_path / "out/relatorio_execucao.md").read_text(encoding="utf-8")
    assert "inconsistências" in md and "divergiu da referência em 1" in md and "1 violaram" in md
    assert "nunca contradiz" not in md


def test_heuristica_rejeita_sentido_invertido():
    a, b, _ = records()
    an = analysis.analyze([replace(a, lamport=3), b])
    assert an.summary()["lamport_pares_ordenados_realmente_causais"] == 0
    assert "invertidos nessa ordem total: 1 de 1" in analysis.render_markdown(an)


@pytest.mark.parametrize(
    ("folder", "general", "cross"),
    [
        ("classico", "123/176 (69,9%)", "64/117 (54,7%)"),
        ("aleatorio-seed42", "685/1040 (65,9%)", "340/695 (48,9%)"),
    ],
)
def test_exemplos_versionados(folder, general, cross, tmp_path):
    path = EXAMPLES / folder
    an = analysis.run(path, tmp_path, strict=True)
    assert an.events == load_events(sorted(path.glob("*.jsonl")))
    for name in ("relatorio_execucao.md", "pares.csv", "eventos.csv"):
        assert (tmp_path / name).read_text(encoding="utf-8") == (path / name).read_text(encoding="utf-8")
    md = (tmp_path / "relatorio_execucao.md").read_text(encoding="utf-8")
    assert general in md and cross in md
    order = md.split("## Ordem total")[1].splitlines()[2]
    assert order.count("≺") == len(an.events) - 1 and "→" not in order


@pytest.mark.parametrize(("n", "num", "den"), [(3, 5860, 12816), (5, 13616, 43261), (8, 28113, 123761)])
def test_escala(n, num, den):
    s = experiment(n, 20, 10)
    assert (s["lamport_interprocessos_causais"], s["lamport_interprocessos_ordenados"]) == (num, den)
    assert s["vetorial_divergencias"] == s["lamport_violacoes"] == 0
