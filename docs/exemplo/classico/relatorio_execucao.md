# Relatório da execução

Processos: P1, P2, P3 · eventos: 20 · mensagens: 5 · pares de eventos analisados: 190

![Diagrama espaço-tempo](diagrama.png)

## Resumo

| Verificação | Resultado |
|---|---|
| Pares causalmente relacionados (a → b ou b → a) | 123 |
| Pares concorrentes (a ‖ b) | 67 |
| Divergências entre relógio vetorial e a referência | **0** |
| Violações da condição de relógio de Lamport (a → b mas L(a) ≥ L(b)) | **0** |
| Pares concorrentes com escalares distintos | 53 de 67 |
| Precisão da heurística, todos os processos | 123/176 (69,9%) |
| Precisão da heurística, somente entre processos distintos | 64/117 (54,7%) |
| Mensagens ultrapassadas por outra do mesmo canal | 1 |

A heurística considera cada par com L(a) ≠ L(b) uma vez e prevê causalidade do menor para o maior valor. A precisão é a fração de previsões que coincidem com a direção do grafo. Não é uma taxa de erro do algoritmo de Lamport.

Em 190 pares, o vetorial divergiu da referência em 0. Dos 123 pares causais, 0 violaram a condição de Lamport. Houve 53 pares concorrentes com escalares distintos.

## Eventos por processo

### P1

| Evento | Tipo | Descrição | Lamport | Vetor |
|---|---|---|---|---|
| P1-1 | local | P1 inicia o cálculo | 1 | [1,0,0] |
| P1-2 | envio | envia m-P1-1 para P2 | 2 | [2,0,0] |
| P1-3 | envio | envia m-P1-2 para P3 | 3 | [3,0,0] |
| P1-4 | envio | envia m-P1-3 para P3 | 4 | [4,0,0] |
| P1-5 | local | P1 grava resultado parcial | 5 | [5,0,0] |
| P1-6 | recebimento | recebe m-P3-1 de P3 | 9 | [6,4,7] |
| P1-7 | local | P1 consolida resposta de P3 | 10 | [7,4,7] |

### P2

| Evento | Tipo | Descrição | Lamport | Vetor |
|---|---|---|---|---|
| P2-1 | local | P2 lê configuração | 1 | [0,1,0] |
| P2-2 | local | P2 valida dados | 2 | [0,2,0] |
| P2-3 | recebimento | recebe m-P1-1 de P1 | 3 | [2,3,0] |
| P2-4 | envio | envia m-P2-1 para P3 | 4 | [2,4,0] |
| P2-5 | local | P2 finaliza | 5 | [2,5,0] |

### P3

| Evento | Tipo | Descrição | Lamport | Vetor |
|---|---|---|---|---|
| P3-1 | local | P3 carrega cache | 1 | [0,0,1] |
| P3-2 | local | P3 indexa | 2 | [0,0,2] |
| P3-3 | local | P3 compacta | 3 | [0,0,3] |
| P3-4 | recebimento | recebe m-P1-3 de P1 | 5 | [4,0,4] |
| P3-5 | recebimento | recebe m-P2-1 de P2 | 6 | [4,4,5] |
| P3-6 | recebimento | recebe m-P1-2 de P1 | 7 | [4,4,6] |
| P3-7 | envio | envia m-P3-1 para P1 | 8 | [4,4,7] |
| P3-8 | local | P3 finaliza | 9 | [4,4,8] |

## Mensagens

| Mensagem | De → Para | Atraso (ms) | Envio (L, V) | Recebimento (L, V) | Ultrapassada |
|---|---|---|---|---|---|
| m-P1-1 | P1 → P2 | 300 | P1-2 (2, [2,0,0]) | P2-3 (3, [2,3,0]) | não |
| m-P1-2 | P1 → P3 | 1500 | P1-3 (3, [3,0,0]) | P3-6 (7, [4,4,6]) | sim |
| m-P1-3 | P1 → P3 | 100 | P1-4 (4, [4,0,0]) | P3-4 (5, [4,0,4]) | não |
| m-P2-1 | P2 → P3 | 200 | P2-4 (4, [2,4,0]) | P3-5 (6, [4,4,5]) | não |
| m-P3-1 | P3 → P1 | 300 | P3-7 (8, [4,4,7]) | P1-6 (9, [6,4,7]) | não |

## Pares concorrentes no grafo com valores distintos de Lamport

| a | b | L(a) | L(b) | V(a) | V(b) | Vetorial |
|---|---|---|---|---|---|---|
| P1-7 | P2-5 | 10 | 5 | [7,4,7] | [2,5,0] | concorrente |
| P1-5 | P2-1 | 5 | 1 | [5,0,0] | [0,1,0] | concorrente |
| P1-5 | P3-1 | 5 | 1 | [5,0,0] | [0,0,1] | concorrente |
| P1-5 | P3-8 | 5 | 9 | [5,0,0] | [4,4,8] | concorrente |
| P1-6 | P2-5 | 9 | 5 | [6,4,7] | [2,5,0] | concorrente |
| P2-1 | P3-4 | 1 | 5 | [0,1,0] | [4,0,4] | concorrente |
| P2-5 | P3-1 | 5 | 1 | [2,5,0] | [0,0,1] | concorrente |
| P2-5 | P3-8 | 5 | 9 | [2,5,0] | [4,4,8] | concorrente |
| P1-4 | P2-1 | 4 | 1 | [4,0,0] | [0,1,0] | concorrente |
| P1-4 | P3-1 | 4 | 1 | [4,0,0] | [0,0,1] | concorrente |

## Exemplos de pares causais entre processos diferentes

| a | b | Relação | L(a) | L(b) | V(a) | V(b) |
|---|---|---|---|---|---|---|
| P1-1 | P2-3 | P1-1 → P2-3 | 1 | 3 | [1,0,0] | [2,3,0] |
| P1-1 | P2-4 | P1-1 → P2-4 | 1 | 4 | [1,0,0] | [2,4,0] |
| P1-1 | P2-5 | P1-1 → P2-5 | 1 | 5 | [1,0,0] | [2,5,0] |
| P1-1 | P3-4 | P1-1 → P3-4 | 1 | 5 | [1,0,0] | [4,0,4] |
| P1-1 | P3-5 | P1-1 → P3-5 | 1 | 6 | [1,0,0] | [4,4,5] |
| P1-1 | P3-6 | P1-1 → P3-6 | 1 | 7 | [1,0,0] | [4,4,6] |
| P1-1 | P3-7 | P1-1 → P3-7 | 1 | 8 | [1,0,0] | [4,4,7] |
| P1-1 | P3-8 | P1-1 → P3-8 | 1 | 9 | [1,0,0] | [4,4,8] |
| P1-2 | P2-3 | P1-2 → P2-3 | 2 | 3 | [2,0,0] | [2,3,0] |
| P1-2 | P2-4 | P1-2 → P2-4 | 2 | 4 | [2,0,0] | [2,4,0] |

## Ordem total de Lamport (L, processo)

P1-1(1) ≺ P2-1(1) ≺ P3-1(1) ≺ P1-2(2) ≺ P2-2(2) ≺ P3-2(2) ≺ P1-3(3) ≺ P2-3(3) ≺ P3-3(3) ≺ P1-4(4) ≺ P2-4(4) ≺ P1-5(5) ≺ P2-5(5) ≺ P3-4(5) ≺ P3-5(6) ≺ P3-6(7) ≺ P3-7(8) ≺ P1-6(9) ≺ P3-8(9) ≺ P1-7(10)

O símbolo ≺ indica posição na ordenação por escalar e depois por processo. Não implica aconteceu-antes (→).
Pares causais invertidos nessa ordem total: 0 de 123.
