"""Lógica de um processo, independente do meio de transporte.

A classe :class:`ProcessNode` concentra as regras dos relógios e o registro dos
eventos. O servidor HTTP (``causal.server``) e o simulador em memória
(``causal.simulation``) usam exatamente esta mesma classe, o que garante que o
que é testado é o que roda nos containers.
"""

from __future__ import annotations

import json
import threading
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

from .clocks import LamportClock, VectorClock, validate_vector

LOCAL = "local"
SEND = "envio"
RECEIVE = "recebimento"


@dataclass
class Event:
    id: str  # ex.: "P2-5" (5º evento do processo P2)
    process: str
    seq: int
    kind: str  # local | envio | recebimento
    lamport: int
    vector: list[int]
    wall_time: str  # horário físico (só para referência)
    description: str = ""
    msg_id: Optional[str] = None
    peer: Optional[str] = None  # destino (envio) ou origem (recebimento)
    delay_ms: Optional[int] = None  # atraso simulado aplicado ao envio

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict) -> "Event":
        return cls(**data)


@dataclass
class Message:
    msg_id: str
    sender: str
    dest: str
    lamport: int
    vector: list[int]
    send_event: str
    payload: str = ""
    delay_ms: int = 0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Message":
        return cls(**data)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


@dataclass
class ProcessNode:
    """Um processo do sistema distribuído com seus dois relógios lógicos."""

    pid: str
    processes: list[str]
    sink: Optional[Callable[[Event], None]] = None
    clock_fn: Callable[[], str] = _now
    events: list[Event] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.pid not in self.processes:
            raise ValueError(f"{self.pid} não está na lista de processos")
        if len(set(self.processes)) != len(self.processes):
            raise ValueError("identificadores de processo repetidos")
        self.index = self.processes.index(self.pid)
        self.lamport = LamportClock()
        self.vclock = VectorClock(self.index, len(self.processes))
        self._seq = 0
        self._msg_seq = 0
        self._received: dict[str, tuple[Message, Event]] = {}
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ util
    def _record(self, kind: str, lamport: int, vector: list[int], **extra) -> Event:
        self._seq += 1
        ev = Event(
            id=f"{self.pid}-{self._seq}",
            process=self.pid,
            seq=self._seq,
            kind=kind,
            lamport=lamport,
            vector=vector,
            wall_time=self.clock_fn(),
            **extra,
        )
        self.events.append(ev)
        if self.sink is not None:
            self.sink(ev)
        return ev

    # ------------------------------------------------------------- eventos
    def local_event(self, description: str = "evento local") -> Event:
        with self._lock:
            return self._record(LOCAL, self.lamport.tick(), self.vclock.tick(), description=description)

    def send(self, dest: str, payload: str = "", delay_ms: int = 0) -> tuple[Event, Message]:
        """Registra o evento de envio e devolve a mensagem a ser transmitida."""
        if dest not in self.processes or dest == self.pid:
            raise ValueError(f"destino inválido: {dest}")
        if type(delay_ms) is not int or delay_ms < 0 or not isinstance(payload, str):
            raise ValueError("atraso ou conteúdo inválido")
        with self._lock:
            self._msg_seq += 1
            msg_id = f"m-{self.pid}-{self._msg_seq}"
            lam = self.lamport.tick()
            vec = self.vclock.tick()
            ev = self._record(SEND, lam, vec, description=f"envia {msg_id} para {dest}", msg_id=msg_id, peer=dest, delay_ms=delay_ms)
            msg = Message(
                msg_id=msg_id, sender=self.pid, dest=dest, lamport=lam, vector=vec.copy(), send_event=ev.id, payload=payload, delay_ms=delay_ms
            )
            return ev, msg

    def _validate(self, msg: Message) -> None:
        if msg.dest != self.pid:
            raise ValueError(f"mensagem para {msg.dest} entregue a {self.pid}")
        if msg.sender not in self.processes or msg.sender == self.pid:
            raise ValueError(f"remetente inválido: {msg.sender}")
        if any(not isinstance(x, str) or not x.strip() for x in (msg.msg_id, msg.send_event)):
            raise ValueError("identificador vazio ou inválido")
        if not isinstance(msg.payload, str) or type(msg.delay_ms) is not int or msg.delay_ms < 0:
            raise ValueError("atraso ou conteúdo inválido")
        if type(msg.lamport) is not int or msg.lamport < 1:
            raise ValueError("Lamport inválido")
        validate_vector(msg.vector, len(self.processes))
        if max(msg.vector) > msg.lamport or msg.vector[self.index] > self._seq:
            raise ValueError("vetor incompatível com os relógios")
        origin_seq = msg.vector[self.processes.index(msg.sender)]
        if not origin_seq or msg.send_event != f"{msg.sender}-{origin_seq}":
            raise ValueError("evento de envio incompatível com o vetor")

    def receive(self, msg: Message) -> Event:
        """Valida, deduplica e registra sob o mesmo lock, inclusive em retries concorrentes."""
        with self._lock:
            msg = Message.from_dict(msg.to_dict())
            self._validate(msg)
            previous = self._received.get(msg.msg_id)
            if previous is not None:
                original, event = previous
                if msg != original:
                    raise ValueError(f"msg_id reutilizado com dados diferentes: {msg.msg_id}")
                return event
            lam = self.lamport.update(msg.lamport)
            vec = self.vclock.update(msg.vector)
            event = self._record(
                RECEIVE, lam, vec, description=f"recebe {msg.msg_id} de {msg.sender}", msg_id=msg.msg_id, peer=msg.sender, delay_ms=msg.delay_ms
            )
            self._received[msg.msg_id] = (msg, event)
            return event


class JsonlSink:
    """Grava cada evento como uma linha JSON (formato fácil de processar)."""

    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.count_path = self.path.with_suffix(".count")
        self.count_path.unlink(missing_ok=True)
        self._count = 0
        self._fh = self.path.open("w", encoding="utf-8")
        self._lock = threading.Lock()

    def __call__(self, ev: Event) -> None:
        with self._lock:
            self._fh.write(ev.to_json() + "\n")
            self._fh.flush()
            self._count += 1

    def close(self) -> None:
        with self._lock:
            if not self._fh.closed:
                self._fh.close()
                self.count_path.write_text(f"{self._count}\n", encoding="utf-8")


def load_events(paths) -> list[Event]:
    """Lê um ou mais arquivos ``.jsonl`` gerados pelos processos."""
    events: list[Event] = []
    for p in paths:
        with open(p, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    events.append(Event.from_dict(json.loads(line)))
    return events
