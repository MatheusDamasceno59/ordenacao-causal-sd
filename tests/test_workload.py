import json

import pytest

from causal.workload import load_scenario, random_workload, scenario_processes

PROCS = ["P1", "P2", "P3"]


def test_carga_aleatoria_e_reproduzivel():
    a = random_workload("P1", PROCS, seed=7)
    b = random_workload("P1", PROCS, seed=7)
    c = random_workload("P1", PROCS, seed=8)
    assert a == b
    assert a != c


def test_processos_diferentes_tem_cargas_diferentes():
    assert random_workload("P1", PROCS, seed=1) != random_workload("P2", PROCS, seed=1)


def test_carga_respeita_limites():
    steps = random_workload("P2", PROCS, n_steps=200, send_prob=0.7, min_delay_ms=10, max_delay_ms=20, seed=3)
    assert len(steps) == 200
    for s in steps:
        if s.action == "enviar":
            assert s.dest in ("P1", "P3")
            assert 10 <= s.delay_ms <= 20
    assert {s.action for s in steps} == {"local", "enviar"}


@pytest.mark.parametrize("kwargs", [{"send_prob": 1.5}, {"min_delay_ms": 10, "max_delay_ms": 5}])
def test_parametros_invalidos(kwargs):
    with pytest.raises(ValueError):
        random_workload("P1", PROCS, **kwargs)


def test_cenario_classico(cenario_classico):
    assert scenario_processes(cenario_classico) == PROCS
    steps = load_scenario(cenario_classico, "P1")
    assert steps[2].dest == "P3" and steps[2].delay_ms == 1500


def test_cenario_com_acao_invalida(tmp_path):
    f = tmp_path / "c.json"
    f.write_text(json.dumps({"processos": ["P1"], "passos": {"P1": [{"acao": "voar"}]}}))
    with pytest.raises(ValueError):
        load_scenario(f, "P1")
