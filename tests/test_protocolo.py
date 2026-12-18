"""Regressões do protocolo HTTP e das transições dos relógios."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from causal.node import ProcessNode, load_events
from causal.server import Config, Runtime, create_app
from tests.test_integracao import _run_cluster

PROCS = ["P1", "P2", "P3"]


def config(path):
    return Config.from_env({"PROCESS_ID": "P2", "LOG_DIR": str(path), "BARRIER_TIMEOUT_S": "0.05"})


def message():
    return ProcessNode("P1", PROCS).send("P2")[1]


def test_reenvios_concorrentes_somente_um_registro():
    receiver = ProcessNode("P2", PROCS)
    msg = message()
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(receiver.receive, [msg] * 25))
    assert all(r is results[0] for r in results)
    assert receiver.events == [results[0]]
    assert (receiver.lamport.time, receiver.vclock.vector) == (2, [1, 1, 0])


def test_reenvio_apos_outro_evento_e_colisao(tmp_path):
    with TestClient(create_app(config(tmp_path), autorun=False)) as c:
        body = message().to_dict()
        first = c.post("/mensagem", json=body)
        assert first.status_code == 200
        c.app.state.runtime.node.local_event()
        state = c.get("/estado").json()
        assert c.post("/mensagem", json=body).json() == first.json()
        assert c.post("/mensagem", json={**body, "payload": "alterado"}).status_code == 400
        assert c.get("/estado").json() == state
    assert len(load_events([tmp_path / "P2.jsonl"])) == 2


@pytest.mark.parametrize(
    "invalid",
    [
        {"vector": [1]},
        {"vector": [1, -1, 0]},
        {"vector": [True, 0, 0]},
        {"vector": [1, 0, 0.5]},
        {"vector": [1, 2, 0]},
        {"vector": [2, 0, 0]},
        {"vector": [0, 0, 0]},
        {"lamport": -1},
        {"lamport": True},
        {"sender": "P9"},
        {"sender": "P2"},
        {"dest": "P3"},
        {"msg_id": " "},
        {"send_event": "P3-1"},
        {"delay_ms": -1},
        {"payload": None},
    ],
)
def test_entrada_invalida_nao_muda_estado(invalid):
    receiver = ProcessNode("P2", PROCS)
    first = receiver.local_event()
    with pytest.raises(ValueError):
        receiver.receive(replace(message(), **invalid))
    assert (receiver.lamport.time, receiver.vclock.vector, receiver.events) == (1, [0, 1, 0], [first])
    assert receiver.receive(message()).id == "P2-2"


@pytest.mark.parametrize("path", ["/pronto", "/fim", "/mensagem"])
@pytest.mark.parametrize("bad", [{"sender": "P0"}, {"sender": "P2"}, {"dest": "P1"}])
def test_origem_destino_http(tmp_path, path, bad):
    with TestClient(create_app(config(tmp_path), autorun=False)) as c:
        rt = c.app.state.runtime
        body = message().to_dict() if path == "/mensagem" else {"sender": "P1", "dest": "P2"}
        assert c.post(path, json={**body, **bad}).status_code == 400
        assert not rt.ready_peers and not rt.done_peers and not rt.node.events


def test_http_nao_converte_booleano_em_inteiro(tmp_path):
    with TestClient(create_app(config(tmp_path), autorun=False)) as c:
        body = {**message().to_dict(), "vector": [True, 0, 0]}
        assert c.post("/mensagem", json=body).status_code == 422
        assert c.get("/estado").json()["lamport"] == 0


@pytest.mark.parametrize(("method", "path"), [("barrier", "/pronto"), ("finish_barrier", "/fim")])
@pytest.mark.parametrize("blocked", [True, False])
def test_timeout_inclui_envio_e_espera(tmp_path, method, path, blocked):
    async def hang(*args):
        await asyncio.sleep(10)

    rt = Runtime(config(tmp_path))
    rt._post = hang if blocked else AsyncMock()
    try:
        with pytest.raises(TimeoutError, match=f"{path}.*P1.*P3"):
            asyncio.run(getattr(rt, method)())
    finally:
        rt.sink.close()


@pytest.mark.parametrize("timeout", ["nan", "inf", "0", "-1"])
def test_timeout_deve_ser_finito_e_positivo(timeout):
    with pytest.raises(ValueError):
        Config.from_env({"PROCESS_ID": "P2", "BARRIER_TIMEOUT_S": timeout})


@pytest.mark.integracao
def test_cluster_ignora_proxy_inacessivel(tmp_path):
    env = {key: "http://127.0.0.1:1" for key in ("HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy")}
    env.update(
        NO_PROXY="",
        no_proxy="",
        SCENARIO="",
        N_STEPS="2",
        SEND_PROB="1",
        MIN_WAIT_MS="5",
        MAX_WAIT_MS="10",
        MIN_DELAY_MS="1",
        MAX_DELAY_MS="4",
        STARTUP_TIMEOUT_S="5",
    )
    an = _run_cluster(tmp_path, env)
    assert len(an.messages) == 6 and all(m["recebimento"] for m in an.messages)
    assert not an.vector_mismatches and not an.lamport_violations


def test_cliente_sem_proxy_e_ciclo_local(tmp_path, monkeypatch):
    import httpx

    real = httpx.AsyncClient

    def checked(**kwargs):
        assert kwargs["trust_env"] is False
        return real(**kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", checked)
    cfg = Config.from_env({"PROCESS_ID": "P2", "PROCESSES": "P2", "N_STEPS": "1", "MIN_WAIT_MS": "0", "MAX_WAIT_MS": "0", "LOG_DIR": str(tmp_path)})
    rt = Runtime(cfg)
    asyncio.run(rt.run())
    assert rt.finished.is_set() and len(rt.node.events) == 1


def test_reenvio_real_apos_perda_da_resposta(tmp_path):
    import httpx

    receiver = ProcessNode("P1", PROCS)
    rt = Runtime(config(tmp_path))
    _, msg = rt.node.send("P1")
    attempts = []

    def response(request):
        import json

        from causal.node import Message

        ev = receiver.receive(Message.from_dict(json.loads(request.content)))
        attempts.append(ev.id)
        if len(attempts) == 1:
            raise httpx.ReadTimeout("resposta perdida", request=request)
        return httpx.Response(200)

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(response), trust_env=False) as rt.client:
            await rt.deliver(msg)

    try:
        asyncio.run(run())
    finally:
        rt.sink.close()
    assert attempts == ["P1-1", "P1-1"] and len(receiver.events) == 1


@pytest.mark.parametrize("status", [400, 503])
def test_post_limita_tentativas(tmp_path, status):
    import httpx

    rt = Runtime(config(tmp_path))
    seen = []

    def response(request):
        seen.append(request)
        return httpx.Response(status)

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(response), trust_env=False) as rt.client:
            await rt._post("P1", "/pronto", {}, attempts=2)

    try:
        with pytest.raises(httpx.HTTPStatusError):
            asyncio.run(run())
    finally:
        rt.sink.close()
    assert len(seen) == (1 if status == 400 else 2)


@pytest.mark.parametrize("kwargs", [{"delay_ms": -1}, {"payload": 123}])
def test_envio_invalido_nao_incrementa(kwargs):
    node = ProcessNode("P1", PROCS)
    with pytest.raises(ValueError):
        node.send("P2", **kwargs)
    assert node.lamport.time == 0 and node.vclock.vector == [0, 0, 0]
    assert node.send("P2")[1].msg_id == "m-P1-1"
