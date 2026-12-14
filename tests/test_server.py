"""Testes da API HTTP de um processo (sem subir a carga de trabalho)."""

import pytest
from fastapi.testclient import TestClient

from causal.node import ProcessNode
from causal.server import Config, create_app


def _cfg(tmp_path, **env):
    base = {"PROCESS_ID": "P2", "PROCESSES": "P1,P2,P3", "LOG_DIR": str(tmp_path)}
    return Config.from_env({**base, **env})


def test_config_padrao_usa_nomes_do_compose(tmp_path):
    cfg = _cfg(tmp_path)
    assert cfg.peers == ["P1", "P3"]
    assert cfg.peer_urls["P1"] == "http://p1:8000"


def test_config_com_peers_explicitos(tmp_path):
    cfg = _cfg(tmp_path, PEERS="P1=http://localhost:9001/,P3=http://localhost:9003", PORT="9002")
    assert cfg.peer_urls == {"P1": "http://localhost:9001", "P3": "http://localhost:9003", "P2": "http://p2:9002"}


def test_config_escolhe_carga(tmp_path, cenario_classico):
    assert len(_cfg(tmp_path, N_STEPS="4").workload()) == 4
    assert len(_cfg(tmp_path, SCENARIO=str(cenario_classico)).workload()) == 4  # roteiro de P2


@pytest.fixture
def client(tmp_path):
    app = create_app(_cfg(tmp_path), autorun=False)
    with TestClient(app) as c:
        yield c


def test_saude(client):
    assert client.get("/saude").json() == {"processo": "P2", "status": "ok"}


def test_recebimento_atualiza_relogios(client):
    _, msg = ProcessNode("P1", ["P1", "P2", "P3"]).send("P2", delay_ms=10)
    r = client.post("/mensagem", json=msg.to_dict())
    assert r.status_code == 200
    assert r.json() == {"evento": "P2-1", "lamport": 2, "vetor": [1, 1, 0]}
    estado = client.get("/estado").json()
    assert estado["lamport"] == 2 and estado["vetor"] == [1, 1, 0]
    assert estado["eventos"][0]["kind"] == "recebimento"


def test_mensagem_com_destino_errado_retorna_400(client):
    _, msg = ProcessNode("P1", ["P1", "P2", "P3"]).send("P3")
    assert client.post("/mensagem", json=msg.to_dict()).status_code == 400


def test_mensagem_malformada_retorna_422(client):
    assert client.post("/mensagem", json={"msg_id": "x"}).status_code == 422


def test_barreira_e_fim(client):
    rt = client.app.state.runtime
    for path, ev in (("/pronto", rt.all_ready), ("/fim", rt.all_done)):
        client.post(path, json={"sender": "P1"})
        assert not ev.is_set()
        client.post(path, json={"sender": "P3"})
        assert ev.is_set()
