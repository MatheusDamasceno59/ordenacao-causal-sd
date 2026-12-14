"""Processo distribuído real: servidor HTTP (FastAPI) + executor da carga.

Cada container roda ``python -m causal.server``. O processo:

1. sobe uma API HTTP para receber mensagens de outros processos;
2. espera todos os pares responderem em ``/saude``;
3. executa sua carga (eventos locais e envios com atraso simulado);
4. espera todas as suas mensagens serem entregues e avisa os pares (``/fim``);
5. quando todos os pares também terminaram, encerra e deixa o log em disco.

Configuração por variáveis de ambiente (veja ``Config.from_env``).
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import httpx
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .node import JsonlSink, Message, ProcessNode
from .workload import Step, load_scenario, random_workload

log = logging.getLogger("causal")


@dataclass
class Config:
    pid: str
    processes: list[str]
    peer_urls: dict[str, str]
    port: int = 8000
    log_dir: Path = Path("logs")
    scenario: Optional[str] = None
    n_steps: int = 10
    send_prob: float = 0.5
    min_wait_ms: int = 100
    max_wait_ms: int = 600
    min_delay_ms: int = 50
    max_delay_ms: int = 2000
    seed: int = 42
    startup_timeout_s: float = 60.0
    extra: dict = field(default_factory=dict)

    @classmethod
    def from_env(cls, env: Optional[dict] = None) -> "Config":
        env = dict(os.environ if env is None else env)
        pid = env["PROCESS_ID"]
        processes = [p.strip() for p in env.get("PROCESSES", "P1,P2,P3").split(",") if p.strip()]
        port = int(env.get("PORT", "8000"))
        # PEERS="P1=http://p1:8000,P2=http://p2:8000"; se ausente, usa o nome do
        # serviço do docker-compose (pid em minúsculas).
        peer_urls: dict[str, str] = {}
        for item in filter(None, env.get("PEERS", "").split(",")):
            name, url = item.split("=", 1)
            peer_urls[name.strip()] = url.strip().rstrip("/")
        for p in processes:
            peer_urls.setdefault(p, f"http://{p.lower()}:{port}")
        return cls(
            pid=pid,
            processes=processes,
            peer_urls=peer_urls,
            port=port,
            log_dir=Path(env.get("LOG_DIR", "logs")),
            scenario=env.get("SCENARIO") or None,
            n_steps=int(env.get("N_STEPS", "10")),
            send_prob=float(env.get("SEND_PROB", "0.5")),
            min_wait_ms=int(env.get("MIN_WAIT_MS", "100")),
            max_wait_ms=int(env.get("MAX_WAIT_MS", "600")),
            min_delay_ms=int(env.get("MIN_DELAY_MS", "50")),
            max_delay_ms=int(env.get("MAX_DELAY_MS", "2000")),
            seed=int(env.get("SEED", "42")),
            startup_timeout_s=float(env.get("STARTUP_TIMEOUT_S", "60")),
        )

    def workload(self) -> list[Step]:
        if self.scenario:
            return load_scenario(self.scenario, self.pid)
        return random_workload(
            self.pid,
            self.processes,
            n_steps=self.n_steps,
            send_prob=self.send_prob,
            min_wait_ms=self.min_wait_ms,
            max_wait_ms=self.max_wait_ms,
            min_delay_ms=self.min_delay_ms,
            max_delay_ms=self.max_delay_ms,
            seed=self.seed,
        )

    @property
    def peers(self) -> list[str]:
        return [p for p in self.processes if p != self.pid]


class MessageIn(BaseModel):
    msg_id: str
    sender: str
    dest: str
    lamport: int
    vector: list[int]
    send_event: str
    payload: str = ""
    delay_ms: int = 0


class DoneIn(BaseModel):
    sender: str


class Runtime:
    """Estado de um processo em execução."""

    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self.sink = JsonlSink(cfg.log_dir / f"{cfg.pid}.jsonl")
        self.node = ProcessNode(cfg.pid, cfg.processes, sink=self._emit)
        self.ready_peers: set[str] = set()
        self.all_ready = asyncio.Event()
        self.done_peers: set[str] = set()
        self.all_done = asyncio.Event()
        self.finished = asyncio.Event()
        self.client: Optional[httpx.AsyncClient] = None
        if not cfg.peers:  # execução com um único processo
            self.all_ready.set()
            self.all_done.set()

    def _emit(self, ev) -> None:
        self.sink(ev)
        log.info("%s %-11s L=%-3d V=%s %s", ev.id, ev.kind, ev.lamport, ev.vector, ev.description)

    # ------------------------------------------------------------ rede
    async def _post(self, peer: str, path: str, body: dict, attempts: int = 20) -> None:
        assert self.client is not None
        url = self.cfg.peer_urls[peer] + path
        for i in range(attempts):
            try:
                r = await self.client.post(url, json=body)
                r.raise_for_status()
                return
            except (httpx.TransportError, httpx.HTTPStatusError) as exc:
                if i == attempts - 1:
                    raise
                log.warning("falha ao enviar para %s (%s); nova tentativa", peer, exc)
                await asyncio.sleep(min(0.2 * 2**i, 2.0))

    async def wait_for_peers(self) -> None:
        assert self.client is not None
        loop = asyncio.get_running_loop()
        deadline = loop.time() + self.cfg.startup_timeout_s
        pending = set(self.cfg.peers)
        while pending:
            for peer in list(pending):
                try:
                    r = await self.client.get(self.cfg.peer_urls[peer] + "/saude")
                    if r.status_code == 200:
                        pending.discard(peer)
                except httpx.TransportError:
                    pass
            if pending:
                if loop.time() > deadline:
                    raise TimeoutError(f"pares indisponíveis: {sorted(pending)}")
                await asyncio.sleep(0.1)
        log.info("todos os pares estão no ar: %s", self.cfg.peers)

    async def barrier(self) -> None:
        """Barreira de início: todos começam a carga praticamente juntos.

        Cada processo avisa ``/pronto`` aos pares e só começa quando recebeu o
        aviso de todos. Assim os tempos do cenário fixo valem para todos.
        """
        await asyncio.gather(*(self._post(p, "/pronto", {"sender": self.cfg.pid}) for p in self.cfg.peers))
        await self.all_ready.wait()

    async def deliver(self, msg: Message) -> None:
        """Simula o atraso de rede e então entrega a mensagem."""
        await asyncio.sleep(msg.delay_ms / 1000)
        await self._post(msg.dest, "/mensagem", msg.to_dict())

    # ------------------------------------------------------------ execução
    async def run(self) -> None:
        async with httpx.AsyncClient(timeout=10.0) as client:
            self.client = client
            await self.wait_for_peers()
            await self.barrier()
            log.info("%s iniciando a carga de trabalho", self.cfg.pid)
            deliveries = []
            for step in self.cfg.workload():
                await asyncio.sleep(step.wait_ms / 1000)
                if step.action == "local":
                    self.node.local_event(step.description or "evento local")
                else:
                    _, msg = self.node.send(step.dest, payload=step.description, delay_ms=step.delay_ms)
                    deliveries.append(asyncio.create_task(self.deliver(msg)))
            await asyncio.gather(*deliveries)
            for peer in self.cfg.peers:
                await self._post(peer, "/fim", {"sender": self.cfg.pid})
            log.info("%s terminou; aguardando os demais processos", self.cfg.pid)
            await self.all_done.wait()
        self.sink.close()
        log.info("%s encerrado com %d eventos", self.cfg.pid, len(self.node.events))
        self.finished.set()

    def mark_ready(self, sender: str) -> None:
        self.ready_peers.add(sender)
        if self.ready_peers >= set(self.cfg.peers):
            self.all_ready.set()

    def mark_done(self, sender: str) -> None:
        self.done_peers.add(sender)
        if self.done_peers >= set(self.cfg.peers):
            self.all_done.set()


def create_app(cfg: Config, *, autorun: bool = True, on_finish=None) -> FastAPI:
    rt_holder: dict[str, Runtime] = {}

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        rt = Runtime(cfg)
        rt_holder["rt"] = rt
        app.state.runtime = rt
        task = None
        if autorun:

            async def _main():
                try:
                    await rt.run()
                except Exception:
                    log.exception("falha na execução de %s", cfg.pid)
                    app.state.failed = True
                finally:
                    if on_finish:
                        on_finish()

            task = asyncio.create_task(_main())
        yield
        if task and not task.done():
            task.cancel()

    app = FastAPI(title=f"Processo {cfg.pid}", lifespan=lifespan)
    app.state.failed = False

    @app.get("/saude")
    async def saude():
        return {"processo": cfg.pid, "status": "ok"}

    @app.get("/estado")
    async def estado():
        rt = rt_holder["rt"]
        return {
            "processo": cfg.pid,
            "lamport": rt.node.lamport.time,
            "vetor": rt.node.vclock.vector,
            "eventos": [json.loads(e.to_json()) for e in rt.node.events],
        }

    @app.post("/mensagem")
    async def mensagem(body: MessageIn):
        rt = rt_holder["rt"]
        try:
            ev = rt.node.receive(Message(**body.model_dump()))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"evento": ev.id, "lamport": ev.lamport, "vetor": ev.vector}

    @app.post("/pronto")
    async def pronto(body: DoneIn):
        rt_holder["rt"].mark_ready(body.sender)
        return {"ok": True}

    @app.post("/fim")
    async def fim(body: DoneIn):
        rt_holder["rt"].mark_done(body.sender)
        return {"ok": True}

    return app


def main() -> None:
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    cfg = Config.from_env()
    server: Optional[uvicorn.Server] = None

    def stop() -> None:
        if server is not None:
            server.should_exit = True

    app = create_app(cfg, on_finish=stop)
    server = uvicorn.Server(uvicorn.Config(app, host="0.0.0.0", port=cfg.port, log_level="warning"))
    server.run()
    if app.state.failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
