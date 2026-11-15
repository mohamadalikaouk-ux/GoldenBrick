"""Explicit orchestration state. Everything ATLAS decides and every agent produces lives here."""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Optional

from ..agent import add_usage, empty_usage, usage_cost
from ..project import Project

PENDING, RUNNING, DONE, FAILED, SKIPPED = "pending", "running", "done", "failed", "skipped"


@dataclass
class Task:
    agent: str
    goal: str
    depends_on: list[str]
    required: bool                      # a failed required task stops everything that depends on it
    status: str = PENDING
    attempts: int = 0
    started: Optional[float] = None
    finished: Optional[float] = None
    error: Optional[str] = None

    def public(self, t0: float) -> dict:
        return {"agent": self.agent, "goal": self.goal, "depends_on": self.depends_on, "required": self.required,
                "status": self.status, "attempts": self.attempts, "error": self.error,
                "started_s": None if self.started is None else round(self.started - t0, 2),
                "finished_s": None if self.finished is None else round(self.finished - t0, 2)}


@dataclass
class OrgRun:
    request: str
    file_names: list[str] = field(default_factory=list)
    accepted: list = field(default_factory=list)        # files that passed the input guard
    on_event: Optional[Callable[[str, str, str], None]] = None
    t0: float = field(default_factory=time.time)
    status: str = "running"             # running | complete | partial | needs_clarification | rejected | failed
    route: dict = field(default_factory=dict)
    tasks: dict[str, Task] = field(default_factory=dict)
    levels: list[list[str]] = field(default_factory=list)
    spec: Optional[dict] = None
    project: Optional[Project] = None
    outputs: dict[str, dict] = field(default_factory=dict)
    events: list[dict] = field(default_factory=list)
    evaluation: Optional[dict] = None
    revisions: int = 0
    missing: list[str] = field(default_factory=list)
    usage: dict[str, dict] = field(default_factory=dict)
    final: str = ""
    drawing: Optional[str] = None
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    # ---- thread-safe recording (workers run in parallel)
    def emit(self, agent: str, kind: str, text: str) -> None:
        ev = {"t": round(time.time() - self.t0, 2), "agent": agent, "kind": kind, "text": str(text)[:600]}
        with self._lock:
            self.events.append(ev)
        if self.on_event:
            self.on_event(agent, kind, ev["text"])

    def add_usage(self, agent: str, usage: dict) -> None:
        with self._lock:
            add_usage(self.usage.setdefault(agent, empty_usage()), usage)

    def total_usage(self) -> dict:
        total = empty_usage()
        for u in self.usage.values():
            add_usage(total, u)
        return total

    def cost_usd(self) -> float:
        return usage_cost(self.total_usage())

    def public(self) -> dict:
        with self._lock:
            return {
                "status": self.status, "route": self.route,
                "tasks": [t.public(self.t0) for t in self.tasks.values()], "levels": self.levels,
                "evaluation": self.evaluation, "revisions": self.revisions, "missing": list(self.missing),
                "spec": self.spec,
                "outputs": {k: v for k, v in self.outputs.items() if k in ("MATERIA", "STRUCTA", "COSTA", "VISTA")},
                "cost_by_agent": {a: usage_cost(u) for a, u in self.usage.items()},
            }
