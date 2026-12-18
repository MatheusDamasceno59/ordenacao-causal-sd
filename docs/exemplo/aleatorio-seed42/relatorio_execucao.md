# Relatório da execução

Processos: P1, P2, P3 · eventos: 47 · mensagens: 17 · pares de eventos analisados: 1081

![Diagrama espaço-tempo](diagrama.png)

## Resumo

| Verificação | Resultado |
|---|---|
| Pares causalmente relacionados (a → b ou b → a) | 685 |
| Pares concorrentes (a ‖ b) | 396 |
| Divergências entre relógio vetorial e a referência | **0** |
| Violações da condição de relógio de Lamport (a → b mas L(a) ≥ L(b)) | **0** |
| Pares concorrentes com escalares distintos | 355 de 396 |
| Precisão da heurística, todos os processos | 685/1040 (65,9%) |
| Precisão da heurística, somente entre processos distintos | 340/695 (48,9%) |
| Mensagens ultrapassadas por outra do mesmo canal | 0 |

A heurística considera cada par com L(a) ≠ L(b) uma vez e prevê causalidade do menor para o maior valor. A precisão é a fração de previsões que coincidem com a direção do grafo. Não é uma taxa de erro do algoritmo de Lamport.

Em 1081 pares, o vetorial divergiu da referência em 0. Dos 685 pares causais, 0 violaram a condição de Lamport. Houve 355 pares concorrentes com escalares distintos.

## Eventos por processo

### P1

| Evento | Tipo | Descrição | Lamport | Vetor |
|---|---|---|---|---|
| P1-1 | local | computação local #1 | 1 | [1,0,0] |
| P1-2 | recebimento | recebe m-P3-1 de P3 | 2 | [2,0,1] |
| P1-3 | envio | envia m-P1-1 para P3 | 3 | [3,0,1] |
| P1-4 | local | computação local #3 | 4 | [4,0,1] |
| P1-5 | recebimento | recebe m-P2-1 de P2 | 5 | [5,1,1] |
| P1-6 | envio | envia m-P1-2 para P2 | 6 | [6,1,1] |
| P1-7 | envio | envia m-P1-3 para P2 | 7 | [7,1,1] |
| P1-8 | recebimento | recebe m-P3-2 de P3 | 8 | [8,1,2] |
| P1-9 | envio | envia m-P1-4 para P2 | 9 | [9,1,2] |
| P1-10 | local | computação local #7 | 10 | [10,1,2] |
| P1-11 | envio | envia m-P1-5 para P3 | 11 | [11,1,2] |
| P1-12 | recebimento | recebe m-P3-4 de P3 | 12 | [12,2,6] |
| P1-13 | local | computação local #9 | 13 | [13,2,6] |
| P1-14 | recebimento | recebe m-P3-5 de P3 | 14 | [14,2,9] |
| P1-15 | local | computação local #10 | 15 | [15,2,9] |
| P1-16 | recebimento | recebe m-P2-4 de P2 | 16 | [16,10,9] |

### P2

| Evento | Tipo | Descrição | Lamport | Vetor |
|---|---|---|---|---|
| P2-1 | envio | envia m-P2-1 para P1 | 1 | [0,1,0] |
| P2-2 | envio | envia m-P2-2 para P3 | 2 | [0,2,0] |
| P2-3 | local | computação local #3 | 3 | [0,3,0] |
| P2-4 | envio | envia m-P2-3 para P3 | 4 | [0,4,0] |
| P2-5 | recebimento | recebe m-P1-2 de P1 | 7 | [6,5,1] |
| P2-6 | local | computação local #5 | 8 | [6,6,1] |
| P2-7 | local | computação local #6 | 9 | [6,7,1] |
| P2-8 | local | computação local #7 | 10 | [6,8,1] |
| P2-9 | recebimento | recebe m-P1-3 de P1 | 11 | [7,9,1] |
| P2-10 | envio | envia m-P2-4 para P1 | 12 | [7,10,1] |
| P2-11 | recebimento | recebe m-P3-3 de P3 | 13 | [7,11,5] |
| P2-12 | envio | envia m-P2-5 para P3 | 14 | [7,12,5] |
| P2-13 | local | computação local #10 | 15 | [7,13,5] |
| P2-14 | recebimento | recebe m-P3-6 de P3 | 16 | [11,14,11] |
| P2-15 | recebimento | recebe m-P1-4 de P1 | 17 | [11,15,11] |
| P2-16 | recebimento | recebe m-P3-7 de P3 | 18 | [11,16,14] |

### P3

| Evento | Tipo | Descrição | Lamport | Vetor |
|---|---|---|---|---|
| P3-1 | envio | envia m-P3-1 para P1 | 1 | [0,0,1] |
| P3-2 | envio | envia m-P3-2 para P1 | 2 | [0,0,2] |
| P3-3 | local | computação local #3 | 3 | [0,0,3] |
| P3-4 | recebimento | recebe m-P2-2 de P2 | 4 | [0,2,4] |
| P3-5 | envio | envia m-P3-3 para P2 | 5 | [0,2,5] |
| P3-6 | envio | envia m-P3-4 para P1 | 6 | [0,2,6] |
| P3-7 | recebimento | recebe m-P1-1 de P1 | 7 | [3,2,7] |
| P3-8 | local | computação local #6 | 8 | [3,2,8] |
| P3-9 | envio | envia m-P3-5 para P1 | 9 | [3,2,9] |
| P3-10 | recebimento | recebe m-P1-5 de P1 | 12 | [11,2,10] |
| P3-11 | envio | envia m-P3-6 para P2 | 13 | [11,2,11] |
| P3-12 | local | computação local #9 | 14 | [11,2,12] |
| P3-13 | recebimento | recebe m-P2-3 de P2 | 15 | [11,4,13] |
| P3-14 | envio | envia m-P3-7 para P2 | 16 | [11,4,14] |
| P3-15 | recebimento | recebe m-P2-5 de P2 | 17 | [11,12,15] |

## Mensagens

| Mensagem | De → Para | Atraso (ms) | Envio (L, V) | Recebimento (L, V) | Ultrapassada |
|---|---|---|---|---|---|
| m-P1-1 | P1 → P3 | 1687 | P1-3 (3, [3,0,1]) | P3-7 (7, [3,2,7]) | não |
| m-P1-2 | P1 → P2 | 693 | P1-6 (6, [6,1,1]) | P2-5 (7, [6,5,1]) | não |
| m-P1-3 | P1 → P2 | 916 | P1-7 (7, [7,1,1]) | P2-9 (11, [7,9,1]) | não |
| m-P1-4 | P1 → P2 | 1668 | P1-9 (9, [9,1,2]) | P2-15 (17, [11,15,11]) | não |
| m-P1-5 | P1 → P3 | 67 | P1-11 (11, [11,1,2]) | P3-10 (12, [11,2,10]) | não |
| m-P2-1 | P2 → P1 | 451 | P2-1 (1, [0,1,0]) | P1-5 (5, [5,1,1]) | não |
| m-P2-2 | P2 → P3 | 481 | P2-2 (2, [0,2,0]) | P3-4 (4, [0,2,4]) | não |
| m-P2-3 | P2 → P3 | 1680 | P2-4 (4, [0,4,0]) | P3-13 (15, [11,4,13]) | não |
| m-P2-4 | P2 → P1 | 1705 | P2-10 (12, [7,10,1]) | P1-16 (16, [16,10,9]) | não |
| m-P2-5 | P2 → P3 | 1908 | P2-12 (14, [7,12,5]) | P3-15 (17, [11,12,15]) | não |
| m-P3-1 | P3 → P1 | 117 | P3-1 (1, [0,0,1]) | P1-2 (2, [2,0,1]) | não |
| m-P3-2 | P3 → P1 | 1085 | P3-2 (2, [0,0,2]) | P1-8 (8, [8,1,2]) | não |
| m-P3-3 | P3 → P2 | 1111 | P3-5 (5, [0,2,5]) | P2-11 (13, [7,11,5]) | não |
| m-P3-4 | P3 → P1 | 1020 | P3-6 (6, [0,2,6]) | P1-12 (12, [12,2,6]) | não |
| m-P3-5 | P3 → P1 | 330 | P3-9 (9, [3,2,9]) | P1-14 (14, [14,2,9]) | não |
| m-P3-6 | P3 → P2 | 81 | P3-11 (13, [11,2,11]) | P2-14 (16, [11,14,11]) | não |
| m-P3-7 | P3 → P2 | 1958 | P3-14 (16, [11,4,14]) | P2-16 (18, [11,16,14]) | não |

## Pares concorrentes no grafo com valores distintos de Lamport

| a | b | L(a) | L(b) | V(a) | V(b) | Vetorial |
|---|---|---|---|---|---|---|
| P1-15 | P2-3 | 15 | 3 | [15,2,9] | [0,3,0] | concorrente |
| P1-14 | P2-3 | 14 | 3 | [14,2,9] | [0,3,0] | concorrente |
| P1-15 | P2-4 | 15 | 4 | [15,2,9] | [0,4,0] | concorrente |
| P2-3 | P3-12 | 3 | 14 | [0,3,0] | [11,2,12] | concorrente |
| P1-13 | P2-3 | 13 | 3 | [13,2,6] | [0,3,0] | concorrente |
| P1-14 | P2-4 | 14 | 4 | [14,2,9] | [0,4,0] | concorrente |
| P2-3 | P3-11 | 3 | 13 | [0,3,0] | [11,2,11] | concorrente |
| P2-4 | P3-12 | 4 | 14 | [0,4,0] | [11,2,12] | concorrente |
| P2-10 | P3-2 | 12 | 2 | [7,10,1] | [0,0,2] | concorrente |
| P1-11 | P2-2 | 11 | 2 | [11,1,2] | [0,2,0] | concorrente |

## Exemplos de pares causais entre processos diferentes

| a | b | Relação | L(a) | L(b) | V(a) | V(b) |
|---|---|---|---|---|---|---|
| P1-1 | P2-5 | P1-1 → P2-5 | 1 | 7 | [1,0,0] | [6,5,1] |
| P1-1 | P2-6 | P1-1 → P2-6 | 1 | 8 | [1,0,0] | [6,6,1] |
| P1-1 | P2-7 | P1-1 → P2-7 | 1 | 9 | [1,0,0] | [6,7,1] |
| P1-1 | P2-8 | P1-1 → P2-8 | 1 | 10 | [1,0,0] | [6,8,1] |
| P1-1 | P2-9 | P1-1 → P2-9 | 1 | 11 | [1,0,0] | [7,9,1] |
| P1-1 | P2-10 | P1-1 → P2-10 | 1 | 12 | [1,0,0] | [7,10,1] |
| P1-1 | P2-11 | P1-1 → P2-11 | 1 | 13 | [1,0,0] | [7,11,5] |
| P1-1 | P2-12 | P1-1 → P2-12 | 1 | 14 | [1,0,0] | [7,12,5] |
| P1-1 | P2-13 | P1-1 → P2-13 | 1 | 15 | [1,0,0] | [7,13,5] |
| P1-1 | P2-14 | P1-1 → P2-14 | 1 | 16 | [1,0,0] | [11,14,11] |

## Ordem total de Lamport (L, processo)

P1-1(1) ≺ P2-1(1) ≺ P3-1(1) ≺ P1-2(2) ≺ P2-2(2) ≺ P3-2(2) ≺ P1-3(3) ≺ P2-3(3) ≺ P3-3(3) ≺ P1-4(4) ≺ P2-4(4) ≺ P3-4(4) ≺ P1-5(5) ≺ P3-5(5) ≺ P1-6(6) ≺ P3-6(6) ≺ P1-7(7) ≺ P2-5(7) ≺ P3-7(7) ≺ P1-8(8) ≺ P2-6(8) ≺ P3-8(8) ≺ P1-9(9) ≺ P2-7(9) ≺ P3-9(9) ≺ P1-10(10) ≺ P2-8(10) ≺ P1-11(11) ≺ P2-9(11) ≺ P1-12(12) ≺ P2-10(12) ≺ P3-10(12) ≺ P1-13(13) ≺ P2-11(13) ≺ P3-11(13) ≺ P1-14(14) ≺ P2-12(14) ≺ P3-12(14) ≺ P1-15(15) ≺ P2-13(15) ≺ P3-13(15) ≺ P1-16(16) ≺ P2-14(16) ≺ P3-14(16) ≺ P2-15(17) ≺ P3-15(17) ≺ P2-16(18)

O símbolo ≺ indica posição na ordenação por escalar e depois por processo. Não implica aconteceu-antes (→).
Pares causais invertidos nessa ordem total: 0 de 685.
