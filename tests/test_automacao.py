"""Contratos de configuração e propagação de erros. Não requer um daemon Docker."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_ci_publica_classico_antes_da_limpeza():
    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    steps = workflow["jobs"]["docker"]["steps"]
    uploads = [i for i, step in enumerate(steps) if step.get("uses", "").startswith("actions/upload-artifact@")]
    first, second = uploads
    assert len({steps[i]["with"]["name"] for i in uploads}) == 2
    assert all(set(steps[i]["with"]["path"].split()) == {"logs/", "resultados/"} for i in uploads)
    assert steps[first - 1]["run"] == "make demo-classico"
    assert not any("rm -" in s.get("run", "") for s in steps[:first])
    assert any("SEED=42 make demo" in s.get("run", "") for s in steps[first + 1 : second])


def test_compose_tres_nos_e_analise_estrita():
    services = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))["services"]
    analyzer = services["analisador"]
    assert "--strict" in analyzer["command"]
    assert set(analyzer["depends_on"]) == {"p1", "p2", "p3"}
    for name, dep in analyzer["depends_on"].items():
        node = services[name]
        assert node["environment"]["PROCESS_ID"] == name.upper()
        assert node["environment"]["PROCESSES"] == "P1,P2,P3"
        assert dep["condition"] == "service_completed_successfully"
        assert node["user"] == analyzer["user"] and "HOST_UID" in node["user"]
        assert node["image"] == analyzer["image"]


@pytest.mark.skipif(os.name != "posix" or not shutil.which("sh"), reason="o script de execução usa shell POSIX")
@pytest.mark.parametrize("exit_code", [0, 7])
def test_script_repassa_resultado_do_analisador(tmp_path, exit_code):
    # Dublê da CLI para testar somente a lógica do script.
    double = tmp_path / "docker"
    double.write_text(
        """#!/bin/sh
test -d logs && test -d resultados && test "$HOST_UID" = "$(id -u)" && test "$HOST_GID" = "$(id -g)" || exit 8
case "$1 $2" in
  "compose build"|"compose up"|"compose logs") exit 0 ;;
  "compose ps") echo id-analisador ;;
  "wait id-analisador") echo "$TEST_STATUS" ;;
  *) exit 9 ;;
esac
""",
        encoding="utf-8",
    )
    double.chmod(0o700)
    result = subprocess.run(
        ["sh", str(ROOT / "scripts/demo.sh")],
        cwd=tmp_path,
        timeout=10,
        check=False,
        env={**os.environ, "PATH": str(tmp_path) + os.pathsep + os.environ["PATH"], "TEST_STATUS": str(exit_code)},
    )
    assert result.returncode == exit_code
