# Ordenação causal de eventos com relógios de Lamport e vetoriais

**Sistemas Distribuídos · FACOM32606 · UFU/FACOM · 2026/2**  
Prof. Dr. Diego Nunes Molinos

- Matheus Henrique Damasceno Miguel — 12421BSI292
- Eugenio Henrique Marins — 11911BCC048
- Anderson de Souza Filho — 12011ECP032

[Relatório técnico em PDF](docs/relatorio.pdf) · [Fonte em Markdown](docs/relatorio.md) · [Cenário clássico](docs/exemplo/classico/relatorio_execucao.md) · [Carga com semente 42](docs/exemplo/aleatorio-seed42/relatorio_execucao.md) · [Painel web](#painel-web) · [CI](.github/workflows/ci.yml)

O Compose configura três processos independentes (P1, P2 e P3). Cada um mantém dois relógios, gera eventos locais, envia mensagens por HTTP com atrasos simulados e grava eventos em JSONL. Um quarto serviço analisa as relações causais e a concorrência após o término dos três processos. O simulador em memória também permite variar a quantidade de participantes.

![Mensagens do cenário clássico](docs/exemplo/classico/diagrama.png)

No exemplo, P1 envia `m-P1-2` antes de `m-P1-3`. P3 recebe as mensagens na ordem inversa. Para verificar o efeito nos relógios, compare P3-4 e P3-6 na [tabela de eventos](docs/exemplo/classico/eventos.csv).

## Execução distribuída

Na raiz da cópia extraída ou do repositório, use um terminal POSIX com GNU Make, Docker Engine ativo e acessível, Docker Compose com suporte a `service_completed_successfully` e Buildx. A primeira construção requer acesso à imagem Python e ao índice de pacotes. Use pastas `logs/` e `resultados/` graváveis pelo usuário atual. Os comandos reutilizam essas pastas. Copie as saídas que quiser preservar antes da próxima execução.

```bash
make demo-classico
make demo
SEED=7 N_STEPS=15 make demo
```

Sem Make, use `SCENARIO=cenarios/classico.json sh scripts/demo.sh` ou `sh scripts/demo.sh`. O script cria os diretórios, informa UID e GID ao Compose, constrói a imagem compartilhada e aguarda o código de saída do analisador. Para remover os contêineres mantendo as saídas, use `docker compose down`. O alvo `make limpar` também remove as saídas locais.

A semente controla as ações e os atrasos sorteados por processo. Em HTTP, escalonamento e latência podem mudar a ordem de chegada, inclusive no roteiro fixo. Os contêineres usam a rede privada do Compose, sem publicar portas no host.

| Variável do Compose | Padrão | Efeito |
|---|---|---|
| `SCENARIO` | vazio | Caminho do roteiro JSON na imagem. Vazio seleciona a carga aleatória. |
| `SEED` / `N_STEPS` | 42 / 10 | Semente e ações por processo na carga aleatória |
| `SEND_PROB` | 0.5 | Probabilidade de envio por ação |
| `MIN_DELAY_MS` / `MAX_DELAY_MS` | 50 / 2000 | Intervalo de atraso da carga aleatória em milissegundos |
| `STARTUP_TIMEOUT_S` / `BARRIER_TIMEOUT_S` | 60 / 60 | Prazo de descoberta e prazo de cada barreira em segundos |
| `LOG_LEVEL` | INFO | Nível de registro do servidor |

## Simulador, testes e análise sem Docker

Use Python 3.11, 3.12 ou 3.13 com `venv`, pip, Make e acesso ao índice de pacotes. Os testes de integração precisam de portas locais livres e permissão para abrir sockets. No Windows, os comandos abaixo podem ser usados pelo WSL com os mesmos pré-requisitos.

```bash
python -m venv .venv
. .venv/bin/activate
make instalar
make simular
make testes
make lint
make experimento
```

`make simular` executa o clássico em tempo virtual. `make experimento` agrega 20 sementes por tamanho (3, 5 e 8 processos). Para auditar os registros já incluídos, use, por exemplo,

```bash
python -m causal.analysis --strict --logs docs/exemplo/classico --out resultados/classico
python -m causal.analysis --strict --logs docs/exemplo/aleatorio-seed42 --out resultados/seed42
python -m causal.analysis --strict --logs docs/reexecucao/aleatorio-seed42 --out resultados/http42
```

Para outro conjunto de processos, informe os mesmos IDs na ordem dos componentes vetoriais.

```bash
python -m causal.simulation --processes P1,P2,P3,P4,P5 --seed 7 --out logs/cinco
python -m causal.analysis --strict --processes P1,P2,P3,P4,P5 --logs logs/cinco --out resultados/cinco
```

## Painel web

A pasta `frontend/` traz um painel em React, Vite e TypeScript para explorar as quatro execuções registradas em `docs/exemplo/` e `docs/reexecucao/`. Ele mostra os indicadores e a comparação Lamport × vetorial, o diagrama espaço-tempo interativo (passe o mouse ou use Tab sobre eventos e setas para ver L e V), os eventos por processo, as mensagens com as ultrapassadas em destaque e todos os pares com filtros e paginação. Os dados ficam em `frontend/src/data/` e entram na compilação, então o painel não depende dos contêineres.

Requer Node.js 20.19 ou mais recente (22.12+ na linha 22), exigência do Vite 8.

```bash
make painel        # ou: cd frontend && npm ci && npm run dev  ->  http://localhost:5173
make painel-build  # lint e build de produção em frontend/dist; sirva com: cd frontend && npm run preview
```

![Painel web: diagrama espaço-tempo do cenário clássico](docs/painel-diagrama.png)

## Como interpretar os resultados

O grafo de referência usa as arestas entre eventos locais sucessivos e entre cada envio e seu recebimento. A alcançabilidade determina a relação aconteceu-antes (→). A ordem total (≺) usa o escalar e, em caso de empate, o índice do processo. Duas posições nessa ordem podem representar eventos concorrentes.

| Evento em Pi | Lamport | Vetorial |
|---|---|---|
| Local ou envio | `L += 1` | `V[i] += 1` |
| Recebimento de (t, W) | `L = max(L, t) + 1` | Máximo componente a componente com W, seguido de `V[i] += 1` |

Para A = V(a) e B = V(b), as desigualdades abaixo são componente a componente.

| Resultado | Condição |
|---|---|
| Antes (a → b) | A ≤ B e A ≠ B |
| Depois (b → a) | B ≤ A e A ≠ B |
| Igual | A = B em todas as posições |
| Concorrente (a ‖ b) | Alguma posição tem A menor que B e outra tem A maior que B |

Se a → b, então L(a) < L(b). A heurística experimental considera cada par com L(a) ≠ L(b) uma vez e prevê causalidade do menor valor para o maior. A precisão divide os acertos de direção pelo total de pares elegíveis. Essa medida avalia a inferência. A condição do relógio é verificada separadamente.

| Execução | Pares | Precisão geral | Entre processos distintos |
|---|---:|---:|---:|
| [Clássico original](docs/exemplo/classico/) | 190 | 123/176 (69,9%) | 64/117 (54,7%) |
| [Semente 42 original](docs/exemplo/aleatorio-seed42/) | 1.081 | 685/1.040 (65,9%) | 340/695 (48,9%) |
| [Clássico HTTP local](docs/reexecucao/classico/) | 190 | 123/176 (69,9%) | 64/117 (54,7%) |
| [Semente 42 HTTP local](docs/reexecucao/aleatorio-seed42/) | 1.081 | 687/1.040 (66,1%) | 342/695 (49,2%) |

## Arquitetura e integridade

![Processos, mensagens e análise](docs/arquitetura.png)

- `causal/clocks.py` implementa os dois relógios e a comparação. `causal/node.py` registra cada evento e deduplica recebimentos por `msg_id` sob o mesmo bloqueio. Um reenvio idêntico devolve o evento anterior. Uma colisão com conteúdo diferente é rejeitada. A memória de deduplicação dura uma execução.
- `causal/server.py` expõe `/saude`, `/estado`, `/mensagem`, `/pronto` e `/fim`. Valida remetente e destino, ignora proxies de ambiente e limita as barreiras. Avisos de controle aceitam o formato anterior com apenas `sender`. Quando enviado, `dest` deve identificar o receptor. São verificações de consistência, sem autenticação de rede.
- `causal/workload.py` e [classico.json](cenarios/classico.json) definem as ações. `causal/simulation.py` usa os mesmos nós com uma fila de tempo virtual.
- `causal/integrity.py` verifica identificadores, sequência local desde 1, tipos, vetores, correspondência um a um das mensagens, canais e ciclos. `--strict` exige por padrão P1, P2 e P3, valida arquivos e contagens e retorna código diferente de zero em inconsistências estruturais, divergências vetoriais, violações escalares ou timestamps incompatíveis com as regras.
- `causal/analysis.py` produz `eventos.csv`, `pares.csv`, `relatorio_execucao.md` e `diagrama.png`. O horário físico só orienta o desenho. `causal/experimento.py` calcula as frações por tamanho usando somas antes da divisão.

Cada processo grava `logs/Pi.jsonl` e, no fechamento, `logs/Pi.count`. Se houver contagens, a análise estrita exige uma para cada arquivo e confere o número de registros. Em logs antigos sem nenhuma contagem, a perda de um sufixo local sem dependências observáveis pode passar despercebida. Nos exemplos originais, as contagens foram derivadas das linhas fornecidas.

## Validação e PDF

A suíte em `tests/` reúne 168 casos. Nas execuções locais com Python 3.11, 3.12 e 3.13, passaram os 168 e a cobertura medida foi de 95% (929 de 980 instruções executáveis no processo de teste). Há testes de propriedades com 40 sementes, falhas de protocolo, logs adulterados e integração com três processos HTTP. A CI está configurada para Python 3.11 e 3.13, seguida dos dois cenários Docker com artefatos separados, e também faz o lint e o build do painel web.

Para regenerar o PDF, instale também Pandoc, as bibliotecas de sistema do WeasyPrint (incluindo Pango) e as fontes Noto Sans e DejaVu Sans/Mono. Na raiz, com o ambiente virtual ativo, execute `python -m pip install -r requirements-docs.txt` e `make relatorio`.

As saídas de cobertura das três versões e a tabela de escala estão em [docs/validacao/](docs/validacao/).
