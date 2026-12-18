# Sistema distribuído com ordenação causal de eventos

**Relatório técnico do trabalho final**  
Universidade Federal de Uberlândia · Faculdade de Computação  
FACOM32606 · Sistemas Distribuídos · 2026/2  
Prof. Dr. Diego Nunes Molinos

**Matheus Henrique Damasceno Miguel** — 12421BSI292  
**Eugenio Henrique Marins** — 11911BCC048  
**Anderson de Souza Filho** — 12011ECP032

Uberlândia · 18 de dezembro de 2026

[Repositório do projeto no GitHub](https://github.com/MatheusDamasceno59/ordenacao-causal-sd)

## 1. Introdução

### Resumo

O sistema registra eventos de três processos independentes que trocam mensagens HTTP com atrasos simulados. Cada evento recebe um escalar de Lamport e um vetor de três componentes. Para avaliar os relógios, o analisador reconstrói a relação aconteceu-antes usando apenas a ordem local e os pares de envio e recebimento. Um painel web apresenta essas análises de forma interativa, com o diagrama espaço-tempo e a classificação de cada par.

Nos dois exemplos originais, a classificação vetorial coincidiu com o grafo em 1.271 de 1.271 pares. Nenhum par causal violou a condição de Lamport. Entre eventos de processos distintos com escalares diferentes, inferir causalidade do menor para o maior acertou 54,7% no cenário clássico e 48,9% na carga com semente 42. Uma nova execução HTTP desta carga atingiu 49,2%. A mudança de dois pares mostra por que a semente, sozinha, não fixa a ordem de chegada das mensagens.

**Palavras-chave** — sistemas distribuídos, relógios lógicos, causalidade, concorrência, mensagens.

### 1.1 Problema e objetivo

Quando uma réplica recebe uma atualização, o horário físico de outra máquina não basta para determinar se uma operação remota já podia ter influenciado aquela atualização. Há diferenças entre relógios físicos e variações no tempo de trânsito. A pergunta relevante é se existe um caminho de influência entre os eventos.

Lamport (1978) formalizou essa relação e propôs um relógio escalar que respeita sua direção. Os trabalhos de Fidge (1988) e Mattern (1989) fundamentam a representação vetorial, que também permite identificar concorrência.

O objetivo é implementar os dois mecanismos e comparar suas conclusões com a estrutura observada da execução. O sistema deve registrar eventos locais, envios e recebimentos com atrasos variáveis, demonstrar uma cadeia causal envolvendo três processos e distinguir uma mensagem atrasada de um evento concorrente.

### 1.2 Escopo da comparação

A unidade de análise é um par de eventos distintos. Mensagens de controle coordenam o início e o término, fora do conjunto de eventos da aplicação. Os resultados distinguem a execução distribuída, sujeita à latência e ao escalonamento, da simulação em tempo virtual, usada para variar o número de participantes.

## 2. Relógios e relações entre eventos

### 2.1 Aconteceu-antes

A relação **a → b** é a menor relação transitiva que contém a ordem dos eventos de cada processo e liga cada envio ao recebimento da mesma mensagem (Lamport, 1978). Se a → c e c → b, há também um caminho de a até b. Para eventos distintos, **a ‖ b** indica que nenhum deles alcança o outro. Essa concorrência diz respeito à ausência de dependência no modelo, mesmo que os horários físicos sejam diferentes.

### 2.2 Relógio de Lamport

Cada processo inicia o contador L em zero. Antes de registrar um evento local ou um envio, soma uma unidade. O envio carrega o novo valor. Ao receber o escalar t, o processo atualiza L para max(L, t) + 1.

> Se a → b, então L(a) < L(b). A recíproca pode falhar.

A condição vale nas arestas locais e nas arestas de mensagem. Pela transitividade da desigualdade estrita, vale também nos caminhos. Para eventos distintos, L(a) = L(b) exclui ambas as direções causais. Valores diferentes, isoladamente, admitem tanto causalidade quanto concorrência.

A ordenação lexicográfica por (L, índice do processo) produz uma ordem total. Usamos **a ≺ b** para a posição de a antes de b nessa ordenação. O desempate define uma sequência de apresentação, sem criar uma dependência entre os eventos.

### 2.3 Relógio vetorial

Com n participantes fixos, cada processo mantém n contadores iniciados em zero. Um evento local ou envio em Pi incrementa V[i]. No recebimento do vetor W, Pi calcula V[k] = max(V[k], W[k]) em cada posição e depois incrementa V[i]. O componente próprio inclui o evento atual. Os demais resumem os eventos remotos conhecidos até aquele ponto.

Para A = V(a) e B = V(b), a comparação é componente a componente (Fidge, 1988 e Mattern, 1989).

| Resultado | Critério de comparação |
|---|---|
| Antes | A ≤ B em todas as posições e A ≠ B. Logo, a → b. |
| Depois | B ≤ A em todas as posições e A ≠ B. Logo, b → a. |
| Igual | Todos os componentes são iguais. Dois eventos distintos com o mesmo vetor indicam inconsistência neste modelo. |
| Concorrente | Há um índice i com A[i] < B[i] e um índice j com A[j] > B[j]. |

## 3. Arquitetura do sistema

![Figura 1. Comunicação entre os três processos e fluxo dos registros até o analisador.](arquitetura.png)

**Figura 1.** As linhas laranjas representam mensagens HTTP. As linhas cinzas indicam o fluxo dos arquivos. O analisador usa os registros após o encerramento dos três processos.

### 3.1 Componentes

O Compose cria os serviços p1, p2 e p3 com a mesma imagem Python 3.13. Cada serviço executa uma instância independente do servidor FastAPI com Uvicorn, mantém seus relógios em memória e grava seu próprio arquivo. O diretório de logs é compartilhado para análise posterior. Os nós não consultam os arquivos dos pares para tomar decisões.

O serviço analisador depende do término bem-sucedido dos três processos. Ele monta os logs somente para leitura, compara os eventos e grava tabelas CSV, um relatório Markdown e um diagrama em PNG. A simulação em memória usa a mesma classe de processo e substitui o transporte HTTP por uma fila de prioridade em tempo virtual.

### 3.2 Organização do código

| Módulo em `causal/` | Responsabilidade |
|---|---|
| `clocks.py` | Atualização dos dois relógios e comparação de vetores |
| `node.py` | Eventos, mensagens, deduplicação e gravação em JSONL |
| `server.py` | API, cliente HTTP assíncrono, barreiras e entregas |
| `workload.py` | Roteiro JSON e geração de ações por semente |
| `simulation.py` | Agendamento de passos e entregas em tempo virtual |
| `integrity.py` | Integridade estrutural e recálculo dos timestamps |
| `analysis.py` | Grafo, fecho transitivo, pares, métricas e arquivos de saída |
| `experimento.py` | Agregação das execuções com 3, 5 e 8 processos |

### 3.3 Painel de visualização

O diretório `frontend/` contém um painel web feito com React, Vite e TypeScript, com componentes Radix UI e Tailwind CSS. Ele apresenta as quatro execuções registradas no repositório: os dois exemplos originais em Docker e as duas novas execuções HTTP. Os resultados do analisador para essas execuções ficam em arquivos JSON em `frontend/src/data/` e entram na compilação. Por isso, o painel não depende dos contêineres nem de um servidor de aplicação.

| Aba | Conteúdo |
|---|---|
| Visão geral | Indicadores da execução escolhida e comparação das precisões nas quatro execuções |
| Diagrama | Diagrama espaço-tempo interativo. Sobre um evento, mostra tipo, L, V e descrição. Sobre uma seta, mostra o atraso e se a mensagem foi ultrapassada |
| Eventos | Eventos de cada processo na ordem local, com tipo, L e V |
| Mensagens | Origem, destino, atraso, timestamps do envio e do recebimento e ultrapassagens |
| Pares | Todos os pares com a referência, o resultado vetorial, a relação entre escalares e o acerto da heurística, com filtros e paginação |

O filtro **Heurística errou** lista os pares em que orientar do menor para o maior escalar contradiz o grafo, o que torna visível a diferença entre os dois relógios. Na verificação feita para este relatório, os eventos, as mensagens, os 2.542 pares e os indicadores das quatro execuções no painel coincidiram com a saída do analisador para os mesmos logs. A interface também foi conferida em navegador nas cinco abas, nos quatro cenários, nos temas claro e escuro e em tela de celular.

## 4. Implementação e coordenação

### 4.1 Eventos e mensagens

O identificador P3-6 designa o sexto evento de P3. A mensagem enviada em P1-3 inclui o identificador do envio, o destino, os dois timestamps, o conteúdo e o atraso. Abaixo está o corpo correspondente ao envio de `m-P1-2` no roteiro clássico.

```json
{
  "msg_id": "m-P1-2", "sender": "P1", "dest": "P3",
  "lamport": 3, "vector": [3, 0, 0], "send_event": "P1-3",
  "payload": "", "delay_ms": 1500
}
```

O registro de recebimento abaixo vem de `exemplo/classico/P3.jsonl`. As quebras de linha foram acrescentadas para leitura.

```json
{
  "id": "P3-6", "process": "P3", "seq": 6,
  "kind": "recebimento", "lamport": 7, "vector": [4, 4, 6],
  "wall_time": "2026-12-14T15:17:42.214+00:00",
  "description": "recebe m-P1-2 de P1",
  "msg_id": "m-P1-2", "peer": "P1", "delay_ms": 1500
}
```

### 4.2 Ciclo de vida

1. Cada servidor consulta `/saude` dos pares e troca avisos em `/pronto`. A barreira reduz a diferença de início entre os processos.
2. O executor realiza eventos locais e envios. Cada envio gera uma tarefa que aguarda o atraso configurado e chama `POST /mensagem`. A carga aleatória sorteia atrasos de 50 a 2.000 ms por padrão.
3. Após confirmar as próprias entregas, cada processo envia `/fim` aos pares e aguarda os avisos deles. Cada barreira tem prazo padrão de 60 segundos, incluindo tentativas de envio. Em caso de expiração, o erro identifica a barreira, o nó e os pares pendentes.

### 4.3 Retransmissões e estado

O cliente HTTP ignora proxies de ambiente. No recebimento, uma seção crítica valida remetente, destino, identificadores, tipos, atraso e vetor antes de avançar qualquer relógio. Se a resposta se perder, a repetição da mesma mensagem devolve o evento já registrado. O uso do mesmo `msg_id` com dados diferentes gera erro. A deduplicação vale durante a vida do processo. Os avisos de controle também exigem pares conhecidos e conferem o destino quando informado.

## 5. Método de avaliação

### 5.1 Referência independente

O analisador liga eventos consecutivos de cada processo e o envio de cada mensagem ao respectivo recebimento. Uma busca em profundidade a partir de cada evento calcula o fecho transitivo. Para cada par, a referência é a → b, b → a ou a ‖ b. O horário físico e os timestamps lógicos não participam dessa decisão.

A análise compara a referência com a classificação vetorial. Em separado, conta as violações de Lamport, isto é, pares com a → b e L(a) ≥ L(b), considerando a direção causal correta.

### 5.2 Precisão da heurística escalar

Para N eventos, o conjunto inicial contém N(N − 1)/2 pares sem repetição. A heurística exclui os empates e orienta cada par com **L(a) ≠ L(b)** do menor para o maior escalar. Há acerto apenas quando existe um caminho no grafo nessa mesma direção. Prever uma direção para eventos concorrentes conta como erro da inferência.

> Precisão = 100 × pares com direção causal prevista corretamente / pares com escalares distintos.

A **precisão geral** inclui os pares locais. A **precisão entre processos** filtra os dois termos da fração para manter apenas eventos de processos diferentes. A segunda medida elimina o efeito da ordem local, que já é conhecida. Sem pares elegíveis, a precisão é indefinida. Esta é uma avaliação da heurística de inferência, não uma taxa de erro do algoritmo de Lamport.

### 5.3 Integridade dos registros

O modo `--strict` verifica o conjunto esperado de processos, arquivos por processo, identificadores de evento únicos, sequências locais consecutivas desde 1, tipos e dimensões. Exige exatamente um envio e um recebimento por mensagem, com origem, destino e atraso correspondentes. Rejeita ciclos e retorna erro diante de divergências vetoriais ou violações de Lamport. Se as comparações passarem, ainda recalcula os timestamps a partir das regras de atualização.

Os nós gravam uma contagem final em `Pi.count`. Quando presentes, as contagens devem cobrir todos os logs e coincidir com as linhas lidas. Isso permite detectar inclusive a perda do último evento local. Para os exemplos originais, essas contagens foram obtidas das linhas fornecidas. Elas só permitem verificar alterações posteriores à sua criação.

## 6. Reprodutibilidade e testes

### 6.1 Como executar

Use a raiz da versão entregue, terminal POSIX, GNU Make e diretórios de saída graváveis. A construção inicial requer acesso às dependências. Para o modo distribuído, são necessários Docker Engine acessível, Compose com dependências por conclusão bem-sucedida e Buildx.

```bash
make demo-classico
make demo
```

O script prepara `logs/` e `resultados/`, usa o UID e o GID locais e propaga a saída do analisador. Cada execução reutiliza as pastas. Preserve os arquivos antes de executar o cenário seguinte. Sem Docker, use Python 3.11 a 3.13 com venv e pip. Os testes de integração abrem portas locais.

```bash
python -m venv .venv
. .venv/bin/activate
make instalar
make simular
make testes
make lint
make experimento
```

O painel web requer Node.js 20.19 ou mais recente e abre com `make painel`, em `http://localhost:5173`.

Para reanalisar os dados originais sem depender de uma nova ordem de chegada, execute o comando abaixo. Substitua `classico` por `aleatorio-seed42` para a segunda carga.

```bash
python -m causal.analysis --strict --logs docs/exemplo/classico --out resultados
```

### 6.2 Verificação automatizada

A suíte passou nos 168 casos em Python 3.11.18, 3.12.16 e 3.13.5. A cobertura de linhas reportada pelo pytest-cov foi de 95% em cada versão. Foram exercitadas 929 de 980 instruções executáveis no processo de teste. Essa medição não inclui a execução interna dos servidores em subprocessos.

| Grupo | Evidência procurada |
|---|---|
| Unidade e protocolo | Quatro relações vetoriais, envio, recebimento, repetição concorrente, perda de resposta e rejeição sem alteração de estado |
| Cenários e propriedades | Valores do clássico, ordem total, 40 sementes e frações agregadas por tamanho |
| Integridade | Lacunas, duplicatas, órfãos, ciclos, contagens, processos ausentes e timestamps inconsistentes |
| Integração | Três processos HTTP em cenário clássico, carga aleatória e ambiente com proxy inacessível |

A CI executa os testes em Python 3.11 e 3.13, os dois cenários Docker e a compilação do painel web. Nesta validação local, as configurações do Compose passaram na verificação sintática. O serviço Docker estava inacessível. As novas execuções distribuídas utilizaram três processos do sistema operacional em rede local.

## 7. Resultados do cenário clássico

O roteiro contém 15 ações programadas e cinco entregas. Os 20 eventos formam 20 × 19 / 2 = 190 pares. A tabela reproduz o registro original de `docs/exemplo/classico/eventos.csv` na ordem local de cada processo. Os vetores seguem a ordem P1, P2 e P3.

| Evento | Ação | L | V |
|---|---|---:|---|
| P1-1 | Local | 1 | [1,0,0] |
| P1-2 | Envia m-P1-1 para P2 (300 ms) | 2 | [2,0,0] |
| P1-3 | Envia m-P1-2 para P3 (1.500 ms) | 3 | [3,0,0] |
| P1-4 | Envia m-P1-3 para P3 (100 ms) | 4 | [4,0,0] |
| P1-5 | Local | 5 | [5,0,0] |
| P1-6 | Recebe m-P3-1 de P3 | 9 | [6,4,7] |
| P1-7 | Local | 10 | [7,4,7] |
| P2-1 | Local | 1 | [0,1,0] |
| P2-2 | Local | 2 | [0,2,0] |
| P2-3 | Recebe m-P1-1 de P1 | 3 | [2,3,0] |
| P2-4 | Envia m-P2-1 para P3 (200 ms) | 4 | [2,4,0] |
| P2-5 | Local | 5 | [2,5,0] |
| P3-1 | Local | 1 | [0,0,1] |
| P3-2 | Local | 2 | [0,0,2] |
| P3-3 | Local | 3 | [0,0,3] |
| P3-4 | Recebe m-P1-3 de P1 | 5 | [4,0,4] |
| P3-5 | Recebe m-P2-1 de P2 | 6 | [4,4,5] |
| P3-6 | Recebe m-P1-2 de P1 | 7 | [4,4,6] |
| P3-7 | Envia m-P3-1 para P1 (300 ms) | 8 | [4,4,7] |
| P3-8 | Local | 9 | [4,4,8] |

Os tempos da tabela são atrasos configurados. O grafo tem 123 pares causais e 67 concorrentes. Destes últimos, 53 têm escalares distintos (79,1%) e 14 têm empate. A precisão geral é 123/(190 − 14) = **69,9%**.

Os 7 eventos de P1, 5 de P2 e 8 de P3 produzem 21 + 10 + 28 = 59 pares locais. Todos são causais e elegíveis. Entre processos distintos, a precisão é (123 − 59)/(176 − 59) = **64/117 = 54,7%**. Não houve divergência vetorial nem violação de Lamport.

## 8. O que a ordem de chegada revela

![Figura 2. Diagrama espaço-tempo do cenário clássico.](exemplo/classico/diagrama.png)

**Figura 2.** A seta vermelha liga o envio P1-3 ao recebimento P3-6. A mensagem seguinte no mesmo canal chega primeiro, em P3-4. O eixo horizontal usa o tempo físico registrado.

**Ultrapassagem.** A primeira mensagem para P3 tem atraso de 1.500 ms e a segunda, de 100 ms. Antes de P3-6, o vetor local já é [4,4,5]. Ao receber [3,0,0], o máximo conserva [4,4,5]. O incremento de P3 resulta em [4,4,6]. O escalar passa de 6 para max(6, 3) + 1 = 7.

**Cadeia causal.** P2-1 → P2-4 → P3-5 → P3-7 → P1-6. O vetor [6,4,7] em P1-6 registra quatro eventos de P2 conhecidos indiretamente por meio de P3.

**Concorrência.** P1-5 tem L = 5 e V = [5,0,0]. P3-8 tem L = 9 e V = [4,4,8]. O primeiro vetor é maior na primeira posição e menor na terceira. Logo, P1-5 ‖ P3-8, embora 5 < 9. Já P1-1, P2-1 e P3-1 são eventos distintos com L = 1, o que basta para excluir precedência causal entre eles.

**No painel.** A aba Diagrama mostra o mesmo cenário de forma interativa (Seção 3.3). Ao selecionar P3-6, os eventos e mensagens sem ligação direta com ele ficam esmaecidos, e a caixa de detalhes exibe L = 7 e V = [4,4,6].

![Figura 3. Painel web com o diagrama espaço-tempo do cenário clássico.](painel-diagrama.png)

**Figura 3.** Painel web com o evento P3-6 selecionado. A seta tracejada vermelha é a mensagem ultrapassada `m-P1-2`.

### Ordem total por escalar e processo

P1-1 ≺ P2-1 ≺ P3-1 ≺ P1-2 ≺ P2-2 ≺ P3-2 ≺ P1-3 ≺ P2-3 ≺ P3-3 ≺ P1-4 ≺ P2-4 ≺ P1-5 ≺ P2-5 ≺ P3-4 ≺ P3-5 ≺ P3-6 ≺ P3-7 ≺ P1-6 ≺ P3-8 ≺ P1-7.

O desempate coloca P1-5 antes de P3-4, ambos com L = 5. Eles permanecem concorrentes. A simulação e a nova execução HTTP do clássico coincidiram com os timestamps lógicos originais. Outras condições de escalonamento podem alterar o resultado.

## 9. Carga aleatória e escala

### 9.1 Semente 42 em três processos

Com 10 ações por processo, probabilidade de envio de 0,5 e atrasos de 50 a 2.000 ms, houve 17 envios. As 30 ações mais 17 recebimentos geraram 47 eventos e 47 × 46 / 2 = 1.081 pares. Os dados originais estão em `docs/exemplo/aleatorio-seed42/` e os da nova execução em `docs/reexecucao/aleatorio-seed42/`.

| Medida | Original | HTTP local |
|---|---:|---:|
| Causais / concorrentes | 685 / 396 | 687 / 394 |
| Concorrentes com escalares distintos | 355/396 (89,6%) | 353/394 (89,6%) |
| Precisão geral | 685/1.040 (65,9%) | 687/1.040 (66,1%) |
| Precisão entre processos | 340/695 (48,9%) | 342/695 (49,2%) |
| Divergências vetoriais / violações de Lamport | 0 / 0 | 0 / 0 |

Os 41 empates deixam 1.040 pares elegíveis. Os processos registraram 16, 16 e 15 eventos, com 120 + 120 + 105 = 345 pares locais. Ao removê-los, restam 1.040 − 345 = 695 pares. O numerador original é 685 − 345 = 340.

Na nova execução, o recebimento de `m-P2-3` passou de P3-13 para P3-12, antes da computação local de número 9. O segundo componente de P3-12 passou de 2 para 4. Apenas os pares de P3-12 com P2-3 e P2-4 mudaram de concorrentes para causais. O novo numerador é 340 + 2 = 342.

### 9.2 Variação do número de processos

O simulador executou 20 sementes (0 a 19) por tamanho, com 10 ações por processo e os parâmetros aleatórios padrão. Cada linha soma os numeradores e os denominadores das 20 execuções antes de calcular os percentuais.

| Nós | Pares | Concorrentes | Precisão geral | Entre processos |
|---:|---:|---:|---:|---:|
| 3 | 20.059 | 7.748 (38,6%) | 12.311/19.267 (63,9%) | 5.860/12.816 (45,7%) |
| 5 | 56.841 | 32.281 (56,8%) | 24.560/54.205 (45,3%) | 13.616/43.261 (31,5%) |
| 8 | 148.861 | 102.856 (69,1%) | 46.005/141.653 (32,5%) | 28.113/123.761 (22,7%) |

Entre os concorrentes, tiveram escalares distintos 6.956/7.748 (89,8%), 29.645/32.281 (91,8%) e 95.648/102.856 (93,0%), respectivamente. Nas 60 simulações houve zero divergências vetoriais e zero violações de Lamport.

## 10. Discussão e conclusão

### 10.1 Escolha do relógio

O escalar custa um inteiro por mensagem. Quando basta obter uma sequência compatível com a causalidade, a ordenação por Lamport e índice do processo é uma opção econômica. Para saber se duas operações podem ser concorrentes, os vetores acrescentam a informação de quanto cada processo conhece dos demais. O armazenamento e a comparação custam O(n) para n participantes.

No Dynamo, DeCandia et al. (2007) descrevem o uso de relógios vetoriais para acompanhar versões de objetos e identificar conflitos. O exemplo ajuda a interpretar P1-5 e P3-8. Se representassem atualizações, escolher apenas a de maior escalar poderia descartar uma escrita concorrente.

### 10.2 Limitações e continuidade

- **Entrega.** O sistema classifica eventos depois da execução e aceita mensagens na ordem de chegada. Uma extensão seria reter mensagens até satisfazer dependências causais, como nos protocolos de comunicação em grupo estudados por Birman, Schiper e Stephenson (1991).
- **Falhas.** Os atrasos são simulados por mensagem. Não há recuperação durável do estado, autenticação de remetente ou simulação sistemática de partições. O bloqueio local protege as transições em memória, sem garantia de transação com o disco em caso de falha de escrita.
- **Escala.** A composição dos processos permanece fixa. Para E eventos e A arestas, as buscas custam O(E × (E + A)). O armazenamento de pares pode ocupar O(E²) e as comparações vetoriais custam O(nE²).
- **Painel.** O painel exibe as quatro execuções versionadas. Para incluir uma nova execução, é preciso exportar seus resultados para o formato JSON do painel e compilar novamente.
- **Generalização.** A proporção de concorrência aumentou nos três tamanhos estudados. A tendência depende da carga, do padrão de comunicação e dos atrasos. Os resultados de escala vieram do simulador.

### 10.3 Conclusão

Os eventos registrados permitem reconstruir uma cadeia causal entre três processos e identificar concorrência mesmo com escalares diferentes. Nos casos medidos, os vetores reproduziram a classificação do grafo e os escalares respeitaram todas as relações causais. A precisão da inferência entre processos caiu de 45,7% com três participantes para 22,7% com oito nas cargas simuladas. Essa diferença mostra por que convém separar a capacidade de ordenar eventos da capacidade de determinar sua dependência.

## Referências

Birman, K., Schiper, A. e Stephenson, P. (1991). Lightweight causal and atomic group multicast. *ACM Transactions on Computer Systems*, 9(3), 272–314.

DeCandia, G. et al. (2007). Dynamo: Amazon’s highly available key-value store. *Proceedings of the 21st ACM Symposium on Operating Systems Principles*, 205–220.

Fidge, C. J. (1988). Timestamps in message-passing systems that preserve the partial ordering. *Proceedings of the 11th Australian Computer Science Conference*, 56–66.

Lamport, L. (1978). Time, clocks, and the ordering of events in a distributed system. *Communications of the ACM*, 21(7), 558–565.

Mattern, F. (1989). Virtual time and global states of distributed systems. *Parallel and Distributed Algorithms*, 215–226. North-Holland.
