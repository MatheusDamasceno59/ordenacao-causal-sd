"""Análise dos logs: causalidade, concorrência e Lamport x vetorial.

Lê os arquivos ``.jsonl`` gerados pelos processos e:

1. reconstrói a relação "aconteceu-antes" (``->``) de forma independente dos
   relógios, a partir da ordem de programa de cada processo e dos pares
   envio/recebimento (fecho transitivo). Esta é a *verdade de referência*;
2. classifica cada par de eventos pelo relógio vetorial e confere que o
   resultado coincide com a referência;
3. mostra o que o relógio de Lamport consegue e o que não consegue afirmar:
   ``a -> b`` implica ``L(a) < L(b)``, mas ``L(a) < L(b)`` não implica ``a -> b``;
4. gera relatório em Markdown, CSVs e o diagrama espaço-tempo.

Uso::

    python -m causal.analysis --logs logs/ --out resultados/
"""

from __future__ import annotations

import argparse
import csv
import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from itertools import combinations
from pathlib import Path
from typing import Iterable, Optional

from .clocks import Ordering, compare, format_vector
from .integrity import validate_log
from .node import RECEIVE, SEND, Event, load_events

CAUSAL = "causal"
CONCURRENT = "concorrente"


@dataclass
class PairResult:
    a: Event
    b: Event
    truth: str  # "a->b", "b->a" ou "concorrente"
    vector: str  # idem, segundo o relógio vetorial
    lamport: str  # "L(a)<L(b)", "L(a)>L(b)" ou "L(a)=L(b)"


@dataclass
class Analysis:
    events: list[Event]
    processes: list[str]
    pairs: list[PairResult] = field(default_factory=list)
    messages: list[dict] = field(default_factory=list)

    # ---------------------------------------------------------- métricas
    @property
    def causal_pairs(self) -> list[PairResult]:
        return [p for p in self.pairs if p.truth != CONCURRENT]

    @property
    def concurrent_pairs(self) -> list[PairResult]:
        return [p for p in self.pairs if p.truth == CONCURRENT]

    @property
    def vector_mismatches(self) -> list[PairResult]:
        return [p for p in self.pairs if p.vector != p.truth]

    @property
    def lamport_violations(self) -> list[PairResult]:
        """Pares causais em que Lamport NÃO respeita a ordem (deve ser vazio)."""
        out = []
        for p in self.causal_pairs:
            first, second = (p.a, p.b) if p.truth == "a->b" else (p.b, p.a)
            if not first.lamport < second.lamport:
                out.append(p)
        return out

    @property
    def lamport_false_order(self) -> list[PairResult]:
        """Pares concorrentes com escalares distintos (L diferentes)."""
        return [p for p in self.concurrent_pairs if p.lamport != "L(a)=L(b)"]

    @property
    def lamport_ordered_pairs(self) -> list[PairResult]:
        return [p for p in self.pairs if p.lamport != "L(a)=L(b)"]

    def summary(self) -> dict:
        ordered = self.lamport_ordered_pairs
        cross = [p for p in ordered if p.a.process != p.b.process]

        def correct(p: PairResult) -> bool:
            return p.truth == ("a->b" if p.a.lamport < p.b.lamport else "b->a")

        return {
            "processos": len(self.processes),
            "eventos": len(self.events),
            "mensagens": len(self.messages),
            "mensagens_fora_de_ordem": sum(1 for m in self.messages if m["ultrapassada"]),
            "pares": len(self.pairs),
            "pares_causais": len(self.causal_pairs),
            "pares_concorrentes": len(self.concurrent_pairs),
            "vetorial_divergencias": len(self.vector_mismatches),
            "lamport_violacoes": len(self.lamport_violations),
            "lamport_concorrentes_com_ordem_falsa": len(self.lamport_false_order),
            "lamport_pares_ordenados": len(ordered),
            "lamport_pares_ordenados_realmente_causais": sum(map(correct, ordered)),
            "lamport_interprocessos_ordenados": len(cross),
            "lamport_interprocessos_causais": sum(map(correct, cross)),
        }


# ------------------------------------------------------------------ núcleo
def happens_before_closure(events: Iterable[Event]) -> dict[str, set[str]]:
    """Para cada evento, o conjunto de eventos que ele precede (``e -> x``).

    Calculado só com a estrutura da execução (ordem local + mensagens), sem
    olhar para os relógios.
    """
    events = list(events)
    succ: dict[str, list[str]] = defaultdict(list)
    by_proc: dict[str, list[Event]] = defaultdict(list)
    for e in events:
        by_proc[e.process].append(e)
    for evs in by_proc.values():
        evs.sort(key=lambda e: e.seq)
        for x, y in zip(evs, evs[1:], strict=False):
            succ[x.id].append(y.id)
    sends = {e.msg_id: e for e in events if e.kind == SEND}
    for e in events:
        if e.kind == RECEIVE and e.msg_id in sends:
            succ[sends[e.msg_id].id].append(e.id)

    reach: dict[str, set[str]] = {}
    for e in events:
        seen: set[str] = set()
        stack = list(succ[e.id])
        while stack:
            x = stack.pop()
            if x not in seen:
                seen.add(x)
                stack.extend(succ[x])
        reach[e.id] = seen
    return reach


def _vector_label(o: Ordering) -> str:
    return {Ordering.BEFORE: "a->b", Ordering.AFTER: "b->a", Ordering.CONCURRENT: CONCURRENT, Ordering.EQUAL: "igual"}[o]


def _lamport_label(a: Event, b: Event) -> str:
    if a.lamport < b.lamport:
        return "L(a)<L(b)"
    if a.lamport > b.lamport:
        return "L(a)>L(b)"
    return "L(a)=L(b)"


def _parse_time(s: str) -> float:
    m = re.fullmatch(r"t=(\d+)ms", s)
    if m:
        return float(m.group(1))
    return datetime.fromisoformat(s).timestamp() * 1000


def analyze(events: list[Event]) -> Analysis:
    processes = sorted({e.process for e in events}, key=lambda p: (len(p), p))
    events = sorted(events, key=lambda e: (processes.index(e.process), e.seq))
    reach = happens_before_closure(events)
    result = Analysis(events=events, processes=processes)

    for a, b in combinations(events, 2):
        if b.id in reach[a.id]:
            truth = "a->b"
        elif a.id in reach[b.id]:
            truth = "b->a"
        else:
            truth = CONCURRENT
        result.pairs.append(PairResult(a, b, truth, _vector_label(compare(a.vector, b.vector)), _lamport_label(a, b)))

    # Mensagens e detecção de ultrapassagem (entrega fora da ordem de envio
    # no mesmo canal origem->destino), causada pelos atrasos simulados.
    sends = {e.msg_id: e for e in events if e.kind == SEND}
    recvs = {e.msg_id: e for e in events if e.kind == RECEIVE}
    for mid, s in sends.items():
        r = recvs.get(mid)
        result.messages.append(
            {"msg_id": mid, "de": s.process, "para": s.peer, "atraso_ms": s.delay_ms, "envio": s, "recebimento": r, "ultrapassada": False}
        )
    channel: dict[tuple, list[dict]] = defaultdict(list)
    for m in result.messages:
        channel[(m["de"], m["para"])].append(m)
    for msgs in channel.values():
        for x, y in combinations(sorted(msgs, key=lambda m: m["envio"].seq), 2):
            if x["recebimento"] and y["recebimento"] and y["recebimento"].seq < x["recebimento"].seq:
                x["ultrapassada"] = True
    return result


# ------------------------------------------------------------------ saídas
def lamport_total_order(events: list[Event], processes: list[str]) -> list[Event]:
    """Ordem total de Lamport: (L, índice do processo)."""
    return sorted(events, key=lambda e: (e.lamport, processes.index(e.process), e.seq))


def write_csvs(an: Analysis, out: Path) -> None:
    with open(out / "eventos.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["evento", "processo", "seq", "tipo", "lamport", "vetor", "msg_id", "par", "atraso_ms", "horario", "descricao"])
        for e in an.events:
            w.writerow(
                [
                    e.id,
                    e.process,
                    e.seq,
                    e.kind,
                    e.lamport,
                    format_vector(e.vector),
                    e.msg_id or "",
                    e.peer or "",
                    e.delay_ms if e.delay_ms is not None else "",
                    e.wall_time,
                    e.description,
                ]
            )
    with open(out / "pares.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["a", "b", "referencia", "vetorial", "lamport", "L(a)", "L(b)", "V(a)", "V(b)"])
        for p in an.pairs:
            w.writerow([p.a.id, p.b.id, p.truth, p.vector, p.lamport, p.a.lamport, p.b.lamport, format_vector(p.a.vector), format_vector(p.b.vector)])


def ratio(num: int, den: int) -> str:
    if not den:
        return "não aplicável (0 pares elegíveis)"
    return f"{num}/{den} ({100 * num / den:.1f}%)".replace(".", ",")


def render_markdown(an: Analysis, max_examples: int = 10, diagram: Optional[str] = None) -> str:
    s = an.summary()
    L: list[str] = []
    add = L.append
    add("# Relatório da execução\n")
    add(f"Processos: {', '.join(an.processes)} · eventos: {s['eventos']} · mensagens: {s['mensagens']} · pares de eventos analisados: {s['pares']}\n")
    if diagram:
        add(f"![Diagrama espaço-tempo]({diagram})\n")

    add("## Resumo\n")
    add("| Verificação | Resultado |")
    add("|---|---|")
    add(f"| Pares causalmente relacionados (a → b ou b → a) | {s['pares_causais']} |")
    add(f"| Pares concorrentes (a ‖ b) | {s['pares_concorrentes']} |")
    add(f"| Divergências entre relógio vetorial e a referência | **{s['vetorial_divergencias']}** |")
    add(f"| Violações da condição de relógio de Lamport (a → b mas L(a) ≥ L(b)) | **{s['lamport_violacoes']}** |")
    add(f"| Pares concorrentes com escalares distintos | {s['lamport_concorrentes_com_ordem_falsa']} de {s['pares_concorrentes']} |")
    ordered = s["lamport_pares_ordenados"]
    general = ratio(s["lamport_pares_ordenados_realmente_causais"], ordered)
    cross_ratio = ratio(s["lamport_interprocessos_causais"], s["lamport_interprocessos_ordenados"])
    add(f"| Precisão da heurística, todos os processos | {general} |")
    add(f"| Precisão da heurística, somente entre processos distintos | {cross_ratio} |")
    add(f"| Mensagens ultrapassadas por outra do mesmo canal | {s['mensagens_fora_de_ordem']} |")
    add("")
    add(
        "A heurística considera cada par com L(a) ≠ L(b) uma vez e prevê causalidade do menor para o maior valor. "
        "A precisão é a fração de previsões que coincidem com a direção do grafo. Não é uma taxa de erro do algoritmo de Lamport.\n"
    )
    if not an.pairs:
        add("Sem pares para comparação.\n")
    else:
        add(
            f"Em {len(an.pairs)} pares, o vetorial divergiu da referência em {len(an.vector_mismatches)}. "
            f"Dos {len(an.causal_pairs)} pares causais, {len(an.lamport_violations)} violaram a condição de Lamport. "
            f"Houve {len(an.lamport_false_order)} pares concorrentes com escalares distintos.\n"
        )
    if an.vector_mismatches or an.lamport_violations:
        add("**Atenção.** Há inconsistências nos timestamps. Confira as relações em `pares.csv`.\n")

    add("## Eventos por processo\n")
    for p in an.processes:
        add(f"### {p}\n")
        add("| Evento | Tipo | Descrição | Lamport | Vetor |")
        add("|---|---|---|---|---|")
        for e in (e for e in an.events if e.process == p):
            add(f"| {e.id} | {e.kind} | {e.description} | {e.lamport} | {format_vector(e.vector)} |")
        add("")

    add("## Mensagens\n")
    add("| Mensagem | De → Para | Atraso (ms) | Envio (L, V) | Recebimento (L, V) | Ultrapassada |")
    add("|---|---|---|---|---|---|")
    for m in an.messages:
        s_ev, r_ev = m["envio"], m["recebimento"]
        recv = f"{r_ev.id} ({r_ev.lamport}, {format_vector(r_ev.vector)})" if r_ev else "não entregue"
        add(
            f"| {m['msg_id']} | {m['de']} → {m['para']} | {m['atraso_ms']} | "
            f"{s_ev.id} ({s_ev.lamport}, {format_vector(s_ev.vector)}) | {recv} | "
            f"{'sim' if m['ultrapassada'] else 'não'} |"
        )
    add("")

    add("## Pares concorrentes no grafo com valores distintos de Lamport\n")
    add("| a | b | L(a) | L(b) | V(a) | V(b) | Vetorial |")
    add("|---|---|---|---|---|---|---|")
    examples = [p for p in an.lamport_false_order if p.a.process != p.b.process]
    examples.sort(key=lambda p: -abs(p.a.lamport - p.b.lamport))
    for p in examples[:max_examples]:
        add(f"| {p.a.id} | {p.b.id} | {p.a.lamport} | {p.b.lamport} | {format_vector(p.a.vector)} | {format_vector(p.b.vector)} | {p.vector} |")
    add("")

    add("## Exemplos de pares causais entre processos diferentes\n")
    add("| a | b | Relação | L(a) | L(b) | V(a) | V(b) |")
    add("|---|---|---|---|---|---|---|")
    cross = [p for p in an.causal_pairs if p.a.process != p.b.process]
    for p in cross[:max_examples]:
        first, second = (p.a, p.b) if p.truth == "a->b" else (p.b, p.a)
        add(
            f"| {first.id} | {second.id} | {first.id} → {second.id} | {first.lamport} | "
            f"{second.lamport} | {format_vector(first.vector)} | {format_vector(second.vector)} |"
        )
    add("")

    add("## Ordem total de Lamport (L, processo)\n")
    add(" ≺ ".join(f"{e.id}({e.lamport})" for e in lamport_total_order(an.events, an.processes)))
    add("")
    add("O símbolo ≺ indica posição na ordenação por escalar e depois por processo. Não implica aconteceu-antes (→).")
    if an.pairs:
        position = {e.id: i for i, e in enumerate(lamport_total_order(an.events, an.processes))}
        inversions = sum((position[p.a.id] < position[p.b.id]) != (p.truth == "a->b") for p in an.causal_pairs)
        add(f"Pares causais invertidos nessa ordem total: {inversions} de {len(an.causal_pairs)}.\n")
    return "\n".join(L)


def draw_diagram(an: Analysis, path: Path) -> bool:
    """Desenha o diagrama espaço-tempo. Devolve False se matplotlib faltar."""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:  # pragma: no cover
        return False

    times = {e.id: _parse_time(e.wall_time) for e in an.events}
    t0 = min(times.values()) if times else 0
    xs = {k: (v - t0) / 1000 for k, v in times.items()}
    ys = {p: len(an.processes) - 1 - i for i, p in enumerate(an.processes)}
    colors = {"local": "#4C72B0", SEND: "#DD8452", RECEIVE: "#55A868"}

    width = max(10, min(40, 2 + len(an.events) * 0.45))
    fig, ax = plt.subplots(figsize=(width, 1.9 * len(an.processes) + 1.2))
    xmax = max(xs.values(), default=1) * 1.03 + 0.1
    for p, y in ys.items():
        ax.hlines(y, 0, xmax, color="#888", lw=1)
        ax.text(-0.02 * xmax, y, p, ha="right", va="center", fontsize=12, weight="bold")
    for m in an.messages:
        s, r = m["envio"], m["recebimento"]
        if r is None:
            continue
        ax.annotate(
            "",
            xy=(xs[r.id], ys[r.process]),
            xytext=(xs[s.id], ys[s.process]),
            arrowprops=dict(arrowstyle="->", color="#c44" if m["ultrapassada"] else "#666", lw=1.2),
        )
    for e in an.events:
        x, y = xs[e.id], ys[e.process]
        ax.plot(x, y, "o", color=colors.get(e.kind, "k"), ms=8, zorder=3)
        dy = 0.22 if e.seq % 2 else -0.22
        ax.text(
            x,
            y + dy,
            f"{e.id}\nL={e.lamport}\n{format_vector(e.vector)}",
            ha="center",
            va="bottom" if dy > 0 else "top",
            fontsize=8,
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.7, "alpha": 0.94},
        )
    for kind, c in colors.items():
        ax.plot([], [], "o", color=c, label=kind)
    ax.legend(loc="upper right", fontsize=8, ncol=3)
    ax.set_xlim(-0.06 * xmax, xmax)
    ax.set_ylim(-0.8, len(an.processes) - 0.2)
    ax.set_yticks([])
    scale = "virtual" if all(e.wall_time.startswith("t=") for e in an.events) else "físico"
    ax.set_xlabel(f"Tempo {scale} desde o primeiro registro (s)")
    ax.set_title("Mensagens no tempo" + (" • Em vermelho, mensagens ultrapassadas" if any(m["ultrapassada"] for m in an.messages) else ""))
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return True


def run(log_dir: Path, out: Path, quiet: bool = False, *, expected: list[str] | None = None, strict: bool = False) -> Analysis:
    files = sorted(Path(log_dir).glob("*.jsonl"))
    if not files:
        raise SystemExit(f"nenhum log .jsonl encontrado em {log_dir}")
    events = []
    try:
        # Arquivos históricos sem contagens continuam legíveis. Em novos logs,
        # conferir também a cauda de cada sequência, mesmo após o último envio.
        counts = set(Path(log_dir).glob("*.count")) if strict else set()
        if counts and counts != {f.with_suffix(".count") for f in files}:
            raise ValueError("conjunto incompleto de contagens de eventos")
        for path in files:
            batch = load_events([path])
            if counts and len(batch) != int(path.with_suffix(".count").read_text(encoding="utf-8")):
                raise ValueError(f"contagem de eventos divergente: {path.name}")
            if strict and (not batch or any(e.process != path.stem for e in batch)):
                raise ValueError(f"arquivo vazio ou processo incompatível: {path.name}")
            for event in batch:
                _parse_time(event.wall_time)
            events.extend(batch)
        processes = expected if expected is not None else (["P1", "P2", "P3"] if strict else sorted({e.process for e in events}))
        validate_log(events, processes)
        an = analyze(events)
        if strict:
            an.processes = processes
            if not an.vector_mismatches and not an.lamport_violations:
                validate_log(events, processes, replay=True)
    except (ValueError, TypeError, OverflowError, OSError) as exc:
        raise SystemExit(f"log inválido: {exc}") from exc
    out.mkdir(parents=True, exist_ok=True)
    write_csvs(an, out)
    has_diagram = draw_diagram(an, out / "diagrama.png")
    md = render_markdown(an, diagram="diagrama.png" if has_diagram else None)
    (out / "relatorio_execucao.md").write_text(md, encoding="utf-8")
    if not quiet:
        s = an.summary()
        print("=" * 64)
        print(f" Eventos: {s['eventos']}  Mensagens: {s['mensagens']}  Pares: {s['pares']}")
        print(f" Causais: {s['pares_causais']}  Concorrentes: {s['pares_concorrentes']}")
        print(f" Vetorial x referência: {s['vetorial_divergencias']} divergências")
        print(f" Lamport: {s['lamport_violacoes']} violações da condição de relógio")
        print(f" Escalares distintos em {s['lamport_concorrentes_com_ordem_falsa']} de {s['pares_concorrentes']} pares concorrentes")
        print(f" Mensagens ultrapassadas: {s['mensagens_fora_de_ordem']}")
        print(f" Saídas em {out}/: relatorio_execucao.md, eventos.csv, pares.csv" + (", diagrama.png" if has_diagram else ""))
        print("=" * 64)
        print(" Precisão geral:", ratio(s["lamport_pares_ordenados_realmente_causais"], s["lamport_pares_ordenados"]))
        print(" Precisão entre processos distintos:", ratio(s["lamport_interprocessos_causais"], s["lamport_interprocessos_ordenados"]))
    if strict and (an.vector_mismatches or an.lamport_violations):
        raise SystemExit(1)
    return an


def main(argv: Optional[list[str]] = None) -> None:
    ap = argparse.ArgumentParser(description="Analisa os logs dos processos")
    ap.add_argument("--logs", default="logs")
    ap.add_argument("--out", default="resultados")
    ap.add_argument("--strict", action="store_true", help="exige logs íntegros, processos esperados e relógios coerentes")
    ap.add_argument("--processes", help="IDs na ordem dos vetores (padrão em --strict: P1,P2,P3)")
    args = ap.parse_args(argv)
    expected = [p.strip() for p in args.processes.split(",")] if args.processes is not None else None
    run(Path(args.logs), Path(args.out), strict=args.strict, expected=expected)


if __name__ == "__main__":
    main()
