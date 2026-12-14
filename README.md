# Ordenação causal de eventos com relógios de Lamport e vetoriais

[![CI](https://github.com/MatheusDamasceno59/ordenacao-causal-sd/actions/workflows/ci.yml/badge.svg)](https://github.com/MatheusDamasceno59/ordenacao-causal-sd/actions/workflows/ci.yml)

Trabalho final de **Sistemas Distribuídos (FACOM32606 – UFU)**.

Sistema distribuído com três (ou mais) processos independentes, cada um em seu
próprio container Docker, que geram eventos locais e trocam mensagens por HTTP
com **atrasos de rede simulados**. Cada evento é registrado com o timestamp do
**relógio de Lamport** e do **relógio vetorial**. Ao final, um analisador
identifica quais pares de eventos são **causalmente relacionados** e quais são
**concorrentes**, e compara o que cada relógio consegue concluir.

![Diagrama espaço-tempo do cenário clássico](docs/exemplo/classico/diagrama.png)

## Requisitos atendidos

| Requisito do enunciado | Onde está |
|---|---|
| Pelo menos três processos independentes | `docker-compose.yml`: serviços `p1`, `p2`, `p3` (um container e um processo do SO cada) |
| Eventos locais e troca de mensagens | `causal/node.py` (`local_event`, `send`, `receive`) e API HTTP em `causal/server.py` |
| Relógios de Lamport | `causal/clocks.py` → `LamportClock` |
| Relógios vetoriais | `causal/clocks.py` → `VectorClock` e `compare` |
| Identificar eventos causais e concorrentes | `causal/analysis.py` (compara com a relação aconteceu-antes reconstruída da execução) |
| Atrasos na comunicação | cada envio espera um atraso aleatório (ou definido no cenário) antes de ser entregue |
| Registrar eventos com timestamps lógicos | `logs/P*.jsonl` (uma linha JSON por evento) e `resultados/eventos.csv` |
| Demonstração comparando Lamport e vetorial | `resultados/relatorio_execucao.md` e `diagrama.png` |

## Como executar

Pré-requisito: **Docker** com o plugin **Compose** (Docker Desktop já inclui).

```bash
git clone https://github.com/MatheusDamasceno59/ordenacao-causal-sd.git
cd ordenacao-causal-sd

# Cenário fixo (sempre o mesmo resultado, usado no relatório)
make demo-classico

# Carga aleatória e reproduzível (troque SEED para outra execução)
make demo
SEED=7 N_STEPS=15 make demo
```

Sem `make`, os comandos equivalentes são:

```bash
mkdir -p logs resultados
SCENARIO=cenarios/classico.json docker compose up --build --exit-code-from analisador
```

Ao terminar, os três processos saem com código 0 e o serviço `analisador` imprime
o resumo:

```
 Eventos: 20  Mensagens: 5  Pares: 190
 Causais: 123  Concorrentes: 67
 Vetorial x referência: 0 divergências
 Lamport: 0 violações da condição de relógio
 Lamport ordena 53 de 67 pares concorrentes (não detecta concorrência)
 Mensagens ultrapassadas: 1
```

Os arquivos gerados ficam em:

* `logs/P1.jsonl`, `logs/P2.jsonl`, `logs/P3.jsonl`: eventos de cada processo;
* `resultados/relatorio_execucao.md`: tabelas de eventos, mensagens e comparação;
* `resultados/eventos.csv` e `resultados/pares.csv`: dados para planilha;
* `resultados/diagrama.png`: diagrama espaço-tempo.

Exemplos já gerados estão em [`docs/exemplo/`](docs/exemplo/).

### Sem Docker

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
make simular      # simulador em memória, mesma lógica dos containers
make testes       # 94 testes automatizados
make experimento  # tabela Lamport x vetorial com 3, 5 e 8 processos
```

### Parâmetros

| Variável | Padrão | Significado |
|---|---|---|
| `SCENARIO` | vazio | arquivo de cenário JSON; vazio = carga aleatória |
| `SEED` | 42 | semente da carga aleatória (reprodutibilidade) |
| `N_STEPS` | 10 | ações por processo |
| `SEND_PROB` | 0.5 | probabilidade de uma ação ser envio |
| `MIN_DELAY_MS` / `MAX_DELAY_MS` | 50 / 2000 | faixa do atraso simulado de rede |
| `LOG_LEVEL` | INFO | nível do log no terminal |

## Arquitetura

```
             docker-compose (rede "sd")
 ┌───────────┐   HTTP/JSON   ┌───────────┐   HTTP/JSON   ┌───────────┐
 │ container │ ◄──────────►  │ container │ ◄──────────►  │ container │
 │    p1     │               │    p2     │               │    p3     │
 │ FastAPI + │ ◄───────────────────────────────────────► │ FastAPI + │
 │ relógios  │                                           │ relógios  │
 └─────┬─────┘               └─────┬─────┘               └─────┬─────┘
       │ logs/P1.jsonl              │ logs/P2.jsonl            │ logs/P3.jsonl
       └──────────────┬─────────────┴──────────────┬───────────┘
                      ▼                            ▼
              container "analisador"  →  resultados/ (md, csv, png)
```

Ciclo de vida de cada processo (`causal/server.py`):

1. sobe a API (`/saude`, `/mensagem`, `/pronto`, `/fim`, `/estado`);
2. espera os pares responderem em `/saude` e passa por uma barreira (`/pronto`) para todos começarem juntos;
3. executa a carga: eventos locais e envios; cada envio dorme o atraso simulado antes do `POST /mensagem`;
4. espera suas mensagens serem entregues, avisa `/fim` aos pares e encerra quando todos terminaram.

Regras dos relógios (`causal/clocks.py`):

| Evento | Lamport | Vetorial (processo *i*) |
|---|---|---|
| local ou envio | `L = L + 1` | `V[i] = V[i] + 1` |
| recebimento de (`t`, `W`) | `L = max(L, t) + 1` | `V[k] = max(V[k], W[k])` para todo *k*; `V[i] += 1` |
| comparação | `a → b ⇒ L(a) < L(b)` (só uma direção) | `a → b ⇔ V(a) ≤ V(b)` e `V(a) ≠ V(b)`; senão, concorrentes |

O analisador não confia nos relógios para decidir a verdade: ele reconstrói a
relação aconteceu-antes pelo fecho transitivo da ordem local de cada processo e
dos pares envio/recebimento, e só então confere o que cada relógio diz.

## Estrutura do repositório

```
causal/
  clocks.py       relógios de Lamport e vetorial, comparação de vetores
  node.py         processo (eventos, envio, recebimento) e log JSONL
  server.py       processo real: API FastAPI + execução da carga
  workload.py     carga aleatória com semente e cenários JSON
  simulation.py   simulador determinístico em memória (testes e uso sem Docker)
  analysis.py     causalidade, concorrência, Lamport x vetorial, relatório e diagrama
  experimento.py  experimento com várias execuções e números de processos
cenarios/classico.json   cenário fixo da demonstração
tests/                   testes unitários, de propriedade e de integração
docs/relatorio.md        relatório técnico
docs/exemplo/            saídas de execuções reais via docker compose
Dockerfile, docker-compose.yml, Makefile, .github/workflows/ci.yml
```

## Testes e integração contínua

`make testes` roda 94 testes:

* **unitários** dos relógios, do processo, da carga e da API HTTP;
* **de propriedade**: 40 execuções aleatórias confirmam que o relógio vetorial
  classifica todos os pares exatamente como a relação aconteceu-antes e que
  nenhum par causal viola `L(a) < L(b)`;
* **de cenário**: valores exatos de Lamport e vetor no cenário clássico;
* **de integração**: três processos reais do sistema operacional trocando mensagens por HTTP.

O GitHub Actions (`.github/workflows/ci.yml`) roda lint (ruff), testes em
Python 3.11 e 3.13 e a demonstração completa com `docker compose`, publicando
logs e resultados como artefato.

## Relatório técnico

Veja [`docs/relatorio.md`](docs/relatorio.md).
