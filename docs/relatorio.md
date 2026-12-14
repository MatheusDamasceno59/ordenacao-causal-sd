# Sistema Distribuído com Ordenação Causal de Eventos

**Relatório Técnico – Trabalho Final de Sistemas Distribuídos (FACOM32606)**
Universidade Federal de Uberlândia – Faculdade de Computação
Professor: Dr. Diego Nunes Molinos

Integrantes: Matheus Henrique Damasceno, Anderson de Souza Filho, Eugenio Henrique Martins

Repositório: https://github.com/MatheusDamasceno59/ordenacao-causal-sd

---

## Resumo

Este trabalho apresenta a implementação de um sistema distribuído composto por
processos independentes, cada um executando em seu próprio container Docker, que
geram eventos locais e trocam mensagens por HTTP sujeitas a atrasos de rede
simulados. Cada evento é registrado com dois timestamps lógicos: o relógio
escalar de Lamport e o relógio vetorial. Um analisador reconstrói, de forma
independente dos relógios, a relação *aconteceu-antes* da execução e verifica o
que cada relógio consegue concluir. Os resultados confirmam experimentalmente a
teoria: o relógio vetorial classificou corretamente 100% dos pares de eventos
como causais ou concorrentes, enquanto o relógio de Lamport, embora nunca
contradiga a causalidade, atribuiu uma ordem a cerca de 90% dos pares
concorrentes. Com 8 processos, apenas 32,5% dos pares com L(a) < L(b) eram de
fato causalmente relacionados. O projeto é reproduzível com um único comando
(`docker compose up`), possui 94 testes automatizados e integração contínua no
GitHub Actions.

**Palavras-chave:** relógios lógicos, Lamport, relógios vetoriais, causalidade, concorrência, Docker.

---

## 1. Introdução

Em um sistema distribuído não existe relógio global: cada processo tem seu
próprio relógio físico, sujeito a deriva, e as mensagens levam tempos
imprevisíveis para chegar. Por isso não é possível ordenar eventos de processos
diferentes apenas pelo horário em que ocorreram. Ainda assim, muitas aplicações
precisam saber se um evento pode ter influenciado outro: replicação de dados,
detecção de conflitos de escrita, depuração distribuída, *snapshots* globais e
exclusão mútua são exemplos.

Lamport (1978) definiu a relação **aconteceu-antes** (→), que captura a
causalidade potencial entre eventos, e propôs relógios lógicos escalares para
respeitá-la. Fidge e Mattern (1988) propuseram os **relógios vetoriais**, que
caracterizam essa relação de forma exata, permitindo também identificar eventos
**concorrentes**.

O objetivo deste trabalho é desenvolver um sistema distribuído que permita
identificar relações de causalidade entre eventos gerados por diferentes
processos, usando os dois tipos de relógio, e comparar experimentalmente o que
cada um é capaz de afirmar. Os requisitos atendidos são:

1. pelo menos três processos independentes;
2. geração de eventos locais e troca de mensagens entre processos;
3. relógios lógicos de Lamport;
4. relógios vetoriais;
5. identificação de eventos causalmente relacionados e concorrentes com relógios vetoriais;
6. atrasos simulados na comunicação;
7. registro dos eventos com seus timestamps lógicos.

## 2. Fundamentação teórica

### 2.1 Relação aconteceu-antes

Para eventos *a* e *b*, *a → b* se:

* *a* e *b* ocorrem no mesmo processo e *a* ocorre antes de *b*; ou
* *a* é o envio de uma mensagem e *b* é o recebimento dessa mesma mensagem; ou
* existe *c* tal que *a → c* e *c → b* (transitividade).

Se nem *a → b* nem *b → a*, os eventos são **concorrentes** (*a ‖ b*): nenhum
pode ter influenciado o outro.

### 2.2 Relógio de Lamport

Cada processo mantém um contador inteiro *L*:

* antes de um evento local ou de um envio: *L ← L + 1* (o valor vai na mensagem);
* ao receber uma mensagem com timestamp *t*: *L ← max(L, t) + 1*.

Esse esquema garante a **condição de relógio**: se *a → b*, então *L(a) < L(b)*.
A recíproca, porém, é falsa: *L(a) < L(b)* não implica *a → b*. Dois eventos
concorrentes recebem, em geral, valores diferentes, e o relógio sozinho não
distingue "causal" de "concorrente". A única conclusão segura é negativa: se
*L(a) ≥ L(b)*, então *a* não aconteceu antes de *b*. Combinando *L* com o
identificador do processo obtém-se uma **ordem total** consistente com a
causalidade, útil, por exemplo, para exclusão mútua distribuída.

### 2.3 Relógio vetorial

Em um sistema com *n* processos, o processo *Pᵢ* mantém um vetor *V* de *n*
inteiros:

* antes de um evento local ou de um envio: *V[i] ← V[i] + 1* (o vetor vai na mensagem);
* ao receber o vetor *W*: *V[k] ← max(V[k], W[k])* para todo *k*, e depois *V[i] ← V[i] + 1*.

A entrada *V[k]* indica quantos eventos de *Pₖ* "são conhecidos" (precedem
causalmente) o evento atual. Define-se *V(a) ≤ V(b)* se *V(a)[k] ≤ V(b)[k]*
para todo *k*. Vale a **condição forte**:

> *a → b* ⇔ *V(a) ≤ V(b)* e *V(a) ≠ V(b)*

Se nenhum vetor domina o outro, os eventos são concorrentes. O custo é
armazenar e transmitir *n* inteiros por mensagem, contra um único inteiro de
Lamport.

## 3. Arquitetura e decisões de projeto

### 3.1 Tecnologias

As escolhas priorizaram ferramentas amplamente usadas em infraestrutura e
sistemas distribuídos no mercado:

| Componente | Tecnologia | Justificativa |
|---|---|---|
| Linguagem | Python 3.13 | legível, permite focar nos algoritmos; tipagem com *type hints* |
| Comunicação | HTTP/JSON com FastAPI (servidor) e httpx (cliente assíncrono) | padrão REST usado em microsserviços; mensagens fáceis de inspecionar |
| Isolamento dos processos | Docker (um container por processo) | processos realmente independentes, com rede e sistema de arquivos próprios |
| Orquestração | Docker Compose | sobe o cluster, a rede virtual e o analisador com um comando |
| Testes | pytest e pytest-cov | padrão da comunidade Python |
| Qualidade de código | ruff (lint e formatação) | verificação automática de estilo |
| Integração contínua | GitHub Actions | executa lint, testes e a demonstração em Docker a cada *push* |
| Logs | JSON Lines (um evento por linha) | formato estruturado usado por ferramentas de observabilidade |

### 3.2 Visão geral

```
             docker-compose (rede "sd")
 ┌───────────┐   HTTP/JSON   ┌───────────┐   HTTP/JSON   ┌───────────┐
 │ container │ ◄──────────►  │ container │ ◄──────────►  │ container │
 │    p1     │               │    p2     │               │    p3     │
 └─────┬─────┘               └─────┬─────┘               └─────┬─────┘
       │ logs/P1.jsonl              │ logs/P2.jsonl            │ logs/P3.jsonl
       └──────────────┬─────────────┴──────────────┬───────────┘
                      ▼                            ▼
              container "analisador"  →  resultados/ (md, csv, png)
```

O sistema tem dois tipos de componente, construídos a partir da mesma imagem:

* **Processos** (`p1`, `p2`, `p3`): cada um é um servidor HTTP com seus dois
  relógios lógicos. Executa uma carga de trabalho (eventos locais e envios) e
  grava cada evento em `logs/Pi.jsonl`. Os processos não compartilham memória;
  só se comunicam por mensagens na rede do Compose.
* **Analisador**: só inicia depois que os três processos terminam com sucesso
  (`depends_on: service_completed_successfully`). Lê os logs e gera o relatório
  da execução, CSVs e o diagrama espaço-tempo.

### 3.3 Organização do código

| Módulo | Responsabilidade |
|---|---|
| `causal/clocks.py` | `LamportClock`, `VectorClock` e comparação de vetores |
| `causal/node.py` | `ProcessNode`: aplica as regras dos relógios em eventos locais, envios e recebimentos e registra os eventos |
| `causal/server.py` | processo real: API FastAPI, execução da carga, atrasos, barreira de início e término |
| `causal/workload.py` | carga aleatória com semente e cenários fixos em JSON |
| `causal/simulation.py` | simulador determinístico em memória, com tempo virtual |
| `causal/analysis.py` | reconstrução da relação →, classificação dos pares e geração das saídas |
| `causal/experimento.py` | experimento com muitas execuções variando o número de processos |

Uma decisão importante foi separar a **lógica do processo** (`ProcessNode`) do
**meio de transporte**. O servidor HTTP e o simulador usam exatamente a mesma
classe, então os testes rápidos em memória exercitam o mesmo código que roda
nos containers.

## 4. Implementação

### 4.1 Relógios

As regras da Seção 2 estão em `causal/clocks.py`. A função `compare(a, b)`
devolve `antes`, `depois`, `igual` ou `concorrente`, verificando se um vetor
domina o outro em todas as posições.

### 4.2 Eventos e mensagens

Cada evento registrado tem identificador (`P2-5` = 5º evento de P2), tipo
(`local`, `envio`, `recebimento`), valor de Lamport, vetor, horário físico (só
para referência e para desenhar o diagrama), descrição e, quando aplicável, o
identificador da mensagem, o processo par e o atraso simulado. Exemplo de linha
do log:

```json
{"id": "P3-6", "process": "P3", "seq": 6, "kind": "recebimento", "lamport": 7,
 "vector": [4, 4, 6], "wall_time": "2026-12-14T15:17:17.314+00:00",
 "description": "recebe m-P1-2 de P1", "msg_id": "m-P1-2", "peer": "P1", "delay_ms": 1500}
```

A mensagem transmitida (`POST /mensagem`) carrega o timestamp de Lamport e o
vetor do evento de envio:

```json
{"msg_id": "m-P1-2", "sender": "P1", "dest": "P3", "lamport": 3,
 "vector": [3, 0, 0], "send_event": "P1-3", "payload": "", "delay_ms": 1500}
```

As operações sobre os relógios são protegidas por um *lock*, de modo que o
incremento do relógio e o registro do evento são atômicos mesmo com
recebimentos chegando em paralelo à execução da carga.

### 4.3 Atrasos simulados

O evento de envio é registrado imediatamente (é nele que os relógios avançam),
e a entrega acontece em uma tarefa assíncrona que primeiro dorme o atraso
definido e só então faz o `POST`. Como cada mensagem tem seu próprio atraso,
mensagens podem chegar fora da ordem de envio, inclusive no mesmo canal (o
analisador detecta e marca essas "ultrapassagens"). Na carga aleatória o atraso
é sorteado entre `MIN_DELAY_MS` e `MAX_DELAY_MS` (padrão 50–2000 ms); nos
cenários ele é fixado no arquivo JSON.

### 4.4 Ciclo de vida e coordenação

1. **Inicialização:** o processo sobe a API e consulta `/saude` dos pares até
   todos responderem (com tempo limite).
2. **Barreira de início:** cada processo envia `POST /pronto` a todos os pares e
   só começa quando recebeu o aviso de todos. Sem isso, containers que sobem em
   instantes diferentes deslocariam os tempos do cenário fixo.
3. **Execução da carga.** As mensagens de controle (`/pronto`, `/fim`) não são
   eventos da aplicação e não alteram os relógios.
4. **Término:** o processo aguarda a entrega de todas as suas mensagens e avisa
   `POST /fim` aos pares. Como `/fim` só é enviado depois que todas as mensagens
   daquele processo foram confirmadas, quando um processo recebe `/fim` de todos
   os pares ele sabe que não chegarão mais mensagens e pode encerrar com
   segurança.
5. **Falhas transitórias** de rede são tratadas com novas tentativas e espera
   exponencial. Se um processo falhar, ele sai com código diferente de zero e o
   Compose não executa o analisador.

### 4.5 Analisador

O analisador não usa os relógios para decidir o que é verdade. Ele constrói um
grafo com arestas de ordem de programa (evento *k* → *k+1* de cada processo) e
de mensagem (envio → recebimento), e calcula o fecho transitivo por busca em
profundidade a partir de cada evento. Isso é a definição de → da Seção 2.1 e
serve como **referência**. Para cada par de eventos ele registra:

* a relação de referência (a→b, b→a ou concorrente);
* a relação segundo os vetores;
* a relação entre os valores de Lamport (<, > ou =).

A partir disso calcula: divergências do vetorial em relação à referência,
violações da condição de relógio de Lamport, pares concorrentes aos quais
Lamport atribui ordem e a precisão de usar *L(a) < L(b)* como indício de
causalidade. Com `--strict` o analisador termina com erro se houver qualquer
divergência ou violação, o que transforma a demonstração em um teste
automatizado no CI.

## 5. Reprodutibilidade e testes

### 5.1 Como reproduzir

```bash
git clone https://github.com/MatheusDamasceno59/ordenacao-causal-sd.git
cd ordenacao-causal-sd
make demo-classico          # ou: SCENARIO=cenarios/classico.json docker compose up --build
make demo                   # carga aleatória com SEED=42
```

A carga aleatória é gerada por um gerador pseudoaleatório com semente
(`SEED`), combinada com o identificador do processo; a mesma semente produz a
mesma sequência de ações em cada processo. O cenário clássico tem margens de
tempo de pelo menos 100 ms entre eventos dependentes, e a execução em Docker
produziu exatamente os mesmos timestamps que o simulador. Também é possível
reproduzir tudo sem Docker (`make simular`). Saídas reais estão versionadas em
`docs/exemplo/`.

### 5.2 Testes automatizados

São 94 testes (`make testes`), com 89% de cobertura de linhas no processo de
teste:

| Tipo | O que verifica |
|---|---|
| Unitários (relógios) | regras de *tick*/recebimento, comparação nos quatro casos, validação de entradas |
| Unitários (processo e API) | envio/recebimento, IDs únicos, mensagens inválidas (HTTP 400/422), barreira e término, serialização dos logs |
| Cenário | valores exatos de Lamport e vetor no cenário clássico, mensagem ultrapassada, cadeia causal entre os três processos |
| Propriedade | 40 execuções aleatórias: vetorial idêntico à referência, nenhuma violação de Lamport, *L* igual ⇒ concorrentes |
| Escala | execução com 5 processos |
| Integração | 3 processos reais do sistema operacional comunicando por HTTP, em carga aleatória e no cenário clássico |

O GitHub Actions executa, a cada *push*: lint (ruff), testes em Python 3.11 e
3.13 e a demonstração completa com Docker Compose (cenário clássico e carga
aleatória), publicando logs e resultados como artefato da execução.

## 6. Resultados

### 6.1 Cenário clássico

O cenário `cenarios/classico.json` foi desenhado para exibir os fenômenos de
interesse: uma cadeia causal que passa pelos três processos, vários eventos
concorrentes e uma mensagem ultrapassada (P1 envia `m-P1-2` com atraso de
1500 ms e logo depois `m-P1-3` com 100 ms, ambas para P3).

![Diagrama espaço-tempo do cenário clássico](exemplo/classico/diagrama.png)

Eventos registrados:

| P1 | L | V | P2 | L | V | P3 | L | V |
|---|---|---|---|---|---|---|---|---|
| P1-1 local | 1 | [1,0,0] | P2-1 local | 1 | [0,1,0] | P3-1 local | 1 | [0,0,1] |
| P1-2 envia m-P1-1→P2 | 2 | [2,0,0] | P2-2 local | 2 | [0,2,0] | P3-2 local | 2 | [0,0,2] |
| P1-3 envia m-P1-2→P3 | 3 | [3,0,0] | P2-3 recebe m-P1-1 | 3 | [2,3,0] | P3-3 local | 3 | [0,0,3] |
| P1-4 envia m-P1-3→P3 | 4 | [4,0,0] | P2-4 envia m-P2-1→P3 | 4 | [2,4,0] | P3-4 recebe m-P1-3 | 5 | [4,0,4] |
| P1-5 local | 5 | [5,0,0] | P2-5 local | 5 | [2,5,0] | P3-5 recebe m-P2-1 | 6 | [4,4,5] |
| P1-6 recebe m-P3-1 | 9 | [6,4,7] | | | | P3-6 recebe m-P1-2 | 7 | [4,4,6] |
| P1-7 local | 10 | [7,4,7] | | | | P3-7 envia m-P3-1→P1 | 8 | [4,4,7] |
| | | | | | | P3-8 local | 9 | [4,4,8] |

Observações:

* **Ultrapassagem e atrasos.** `m-P1-3` foi enviada depois de `m-P1-2`, mas
  chegou antes (P3-4 antes de P3-6). Os relógios continuam corretos porque as
  regras não dependem da ordem de chegada: ao receber `m-P1-2` com vetor
  [3,0,0], P3 já conhecia [4,0,0] e o máximo não muda a entrada de P1.
* **Cadeia causal entre três processos.** P2-1 → P2-4 (envio) → P3-5 → P3-7
  (envio) → P1-6. O vetor de P1-6, [6,4,7], mostra que P1 passou a conhecer 4
  eventos de P2 e 7 de P3 sem nunca ter recebido mensagem direta de P2.
* **Concorrência que Lamport não detecta.** P1-5 (L=5, V=[5,0,0]) e P3-8 (L=9,
  V=[4,4,8]) são concorrentes: P1-5 não precede P3-8 (5 > 4 na primeira
  posição) e P3-8 não precede P1-5 (8 > 0 na terceira). Pelo Lamport, porém,
  5 < 9 sugeriria uma ordem. O mesmo vale para P2-5 (L=5) e P1-7 (L=10).
* **Igualdade em Lamport.** P1-1, P2-1 e P3-1 têm L=1; neste caso Lamport
  conclui corretamente que são concorrentes, pois *L* igual implica que nenhum
  precede o outro.

Resumo da análise dos 190 pares de eventos:

| Verificação | Resultado |
|---|---|
| Pares causalmente relacionados | 123 |
| Pares concorrentes | 67 |
| Divergências do relógio vetorial em relação à referência | **0** |
| Violações da condição de relógio de Lamport | **0** |
| Pares concorrentes com L(a) ≠ L(b) (Lamport sugere ordem inexistente) | 53 de 67 (79%) |
| Pares com L(a) ≠ L(b) que são de fato causais | 123 de 176 (69,9%) |
| Mensagens ultrapassadas | 1 |

Ordem total de Lamport (desempate pelo índice do processo):
P1-1(1) → P2-1(1) → P3-1(1) → P1-2(2) → P2-2(2) → P3-2(2) → P1-3(3) → P2-3(3)
→ P3-3(3) → P1-4(4) → P2-4(4) → P1-5(5) → P2-5(5) → P3-4(5) → P3-5(6) →
P3-6(7) → P3-7(8) → P1-6(9) → P3-8(9) → P1-7(10). Ela respeita todas as
relações causais, mas a posição entre eventos concorrentes (por exemplo, P1-5
antes de P3-4) é arbitrária.

### 6.2 Carga aleatória em Docker (SEED=42)

Com 10 ações por processo, probabilidade de envio de 50% e atrasos entre 50 e
2000 ms, a execução nos três containers gerou 47 eventos e 17 mensagens:

| Verificação | Resultado |
|---|---|
| Pares analisados | 1081 |
| Pares causais / concorrentes | 685 / 396 |
| Divergências do vetorial | **0** |
| Violações de Lamport | **0** |
| Concorrentes que Lamport ordena | 355 de 396 (89,6%) |
| Precisão de L(a) < L(b) como indício de causalidade | 685 de 1040 (65,9%) |

O relatório completo, o diagrama e os CSVs estão em `docs/exemplo/aleatorio-seed42/`.

### 6.3 Efeito do número de processos

Para avaliar a tendência, o módulo `causal/experimento.py` executou 20
simulações aleatórias (sementes 0 a 19, 10 ações por processo) para 3, 5 e 8
processos (`make experimento`):

| Processos | Pares | Concorrentes | Concorrentes que Lamport ordena | Precisão de L(a)<L(b) | Divergências vetorial | Violações Lamport |
|---|---|---|---|---|---|---|
| 3 | 20.059 | 7.748 (38,6%) | 6.956 (89,8%) | 63,9% | 0 | 0 |
| 5 | 56.841 | 32.281 (56,8%) | 29.645 (91,8%) | 45,3% | 0 | 0 |
| 8 | 148.861 | 102.856 (69,1%) | 95.648 (93,0%) | 32,5% | 0 | 0 |

Com mais processos, a proporção de pares concorrentes cresce (cada processo
interage com uma fração menor dos demais) e a informação dada por Lamport
fica menos útil: com 8 processos, de cada três pares em que L(a) < L(b), só um
é de fato causal. O relógio vetorial manteve 0 divergências em todos os casos.

## 7. Discussão: Lamport x vetorial

| Critério | Lamport | Vetorial |
|---|---|---|
| Tamanho do timestamp | 1 inteiro | *n* inteiros (cresce com o número de processos) |
| *a → b* ⇒ relação nos timestamps | sim (L(a) < L(b)) | sim (V(a) < V(b)) |
| Relação nos timestamps ⇒ *a → b* | não | sim |
| Detecta concorrência | só quando L(a) = L(b) | sempre |
| Ordem total | sim, com desempate por processo | não diretamente (é uma ordem parcial) |
| Resultado neste trabalho | 0 violações, mas ~90% dos concorrentes "ordenados" | 0 divergências em todas as execuções |

O relógio de Lamport é suficiente quando basta uma ordem total consistente
com a causalidade, como em exclusão mútua distribuída ou ordenação de
operações replicadas, e seu custo é constante. O relógio vetorial é
necessário quando é preciso saber se dois eventos são concorrentes, por
exemplo para detectar escritas conflitantes em bancos replicados (como os
*version vectors* do Amazon Dynamo e do Riak), em CRDTs, em entrega causal de
mensagens e em depuração distribuída. O preço é o tamanho do timestamp,
proporcional ao número de processos, o que dificulta sistemas com muitos
participantes ou com entrada e saída dinâmica de processos.

## 8. Limitações e trabalhos futuros

* **Entrega causal:** o sistema detecta a causalidade, mas entrega as mensagens
  na ordem de chegada. Uma extensão natural é o protocolo de
  Birman–Schiper–Stephenson, que retém uma mensagem até que todas as suas
  dependências causais tenham sido entregues.
* **Conjunto fixo de processos:** o tamanho do vetor é definido na inicialização.
  Processos dinâmicos exigiriam vetores esparsos (mapa processo → contador) ou
  *interval tree clocks*.
* **Falhas:** a rede simulada atrasa, mas não perde mensagens, e os processos
  não falham durante a execução. Perdas e quedas poderiam ser simuladas com
  `tc netem` nos containers ou com um proxy de falhas.
* **Escala:** a análise compara todos os pares (O(e²)), adequado para dezenas
  ou poucas centenas de eventos.

## 9. Conclusão

O sistema implementado atende a todos os requisitos do enunciado: três
processos independentes em containers distintos, eventos locais e troca de
mensagens com atrasos simulados, relógios de Lamport e vetoriais, registro dos
eventos com timestamps lógicos e identificação de eventos causais e
concorrentes. A verificação contra a relação aconteceu-antes reconstruída da
execução confirmou que o relógio vetorial a caracteriza de forma exata e que o
relógio de Lamport, embora sempre consistente com a causalidade, não permite
distinguir eventos concorrentes, limitação que se acentua com o aumento do
número de processos. O uso de Docker Compose, testes automatizados e
integração contínua torna os resultados reproduzíveis com um único comando.

## Referências

1. LAMPORT, L. Time, clocks, and the ordering of events in a distributed system. *Communications of the ACM*, v. 21, n. 7, p. 558–565, 1978.
2. FIDGE, C. J. Timestamps in message-passing systems that preserve the partial ordering. *Proceedings of the 11th Australian Computer Science Conference*, p. 56–66, 1988.
3. MATTERN, F. Virtual time and global states of distributed systems. *Parallel and Distributed Algorithms*, North-Holland, p. 215–226, 1989.
4. BIRMAN, K.; SCHIPER, A.; STEPHENSON, P. Lightweight causal and atomic group multicast. *ACM Transactions on Computer Systems*, v. 9, n. 3, p. 272–314, 1991.
5. DECANDIA, G. et al. Dynamo: Amazon's highly available key-value store. *Proceedings of the 21st ACM SOSP*, p. 205–220, 2007.
6. COULOURIS, G.; DOLLIMORE, J.; KINDBERG, T.; BLAIR, G. *Sistemas Distribuídos: Conceitos e Projeto*. 5. ed. Porto Alegre: Bookman, 2013.
7. TANENBAUM, A. S.; VAN STEEN, M. *Sistemas Distribuídos: Princípios e Paradigmas*. 2. ed. São Paulo: Pearson, 2007.
