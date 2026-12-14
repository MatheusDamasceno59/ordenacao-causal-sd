import json

import pytest

from causal.node import LOCAL, RECEIVE, SEND, JsonlSink, Message, ProcessNode, load_events

PROCS = ["P1", "P2", "P3"]


def test_evento_local_avanca_os_dois_relogios():
    n = ProcessNode("P2", PROCS)
    ev = n.local_event("x")
    assert (ev.kind, ev.lamport, ev.vector, ev.id) == (LOCAL, 1, [0, 1, 0], "P2-1")


def test_envio_e_recebimento_seguem_as_regras():
    p1, p2 = ProcessNode("P1", PROCS), ProcessNode("P2", PROCS)
    for _ in range(3):
        p2.local_event()
    send_ev, msg = p1.send("P2", delay_ms=250)
    assert send_ev.kind == SEND and msg.lamport == 1 and msg.vector == [1, 0, 0]
    assert msg.delay_ms == 250 and msg.send_event == "P1-1"
    recv = p2.receive(msg)
    assert recv.kind == RECEIVE
    assert recv.lamport == max(3, 1) + 1
    assert recv.vector == [1, 4, 0]
    assert recv.msg_id == msg.msg_id and recv.peer == "P1"


def test_ids_de_mensagem_sao_unicos():
    p1 = ProcessNode("P1", PROCS)
    ids = {p1.send("P2")[1].msg_id for _ in range(5)}
    assert len(ids) == 5


@pytest.mark.parametrize("dest", ["P1", "P9"])
def test_destino_invalido(dest):
    with pytest.raises(ValueError):
        ProcessNode("P1", PROCS).send(dest)


def test_mensagem_para_outro_processo_e_rejeitada():
    _, msg = ProcessNode("P1", PROCS).send("P3")
    with pytest.raises(ValueError):
        ProcessNode("P2", PROCS).receive(msg)


def test_configuracao_invalida():
    with pytest.raises(ValueError):
        ProcessNode("P4", PROCS)
    with pytest.raises(ValueError):
        ProcessNode("P1", ["P1", "P1"])


def test_mensagem_serializa_e_desserializa():
    _, msg = ProcessNode("P1", PROCS).send("P2", payload="oi")
    assert Message.from_dict(json.loads(json.dumps(msg.to_dict()))) == msg


def test_log_jsonl_ida_e_volta(tmp_path):
    sink = JsonlSink(tmp_path / "P1.jsonl")
    n = ProcessNode("P1", PROCS, sink=sink)
    n.local_event("a")
    n.send("P2")
    sink.close()
    loaded = load_events([tmp_path / "P1.jsonl"])
    assert loaded == n.events
