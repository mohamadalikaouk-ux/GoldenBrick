"""A scripted stand-in for the Claude client, so orchestration can be tested with no API calls."""
from __future__ import annotations

import json
import re
import threading
import time
from types import SimpleNamespace


def _usage():
    return SimpleNamespace(input_tokens=100, output_tokens=50, cache_read_input_tokens=0, cache_creation_input_tokens=0)


def _resp(text: str, stop: str = "end_turn"):
    return SimpleNamespace(stop_reason=stop, usage=_usage(), content=[SimpleNamespace(type="text", text=text)])


def archon_raw(**overrides) -> dict:
    raw = {"mode": "concept", "project_name": "Test house", "location": "Beirut", "building_type": "house",
           "room_type": "unknown", "room_scope": "finishing_only", "area": 120.0, "area_unit": "m2", "floors": None,
           "max_height_m": None, "region": "beirut_urban", "site": "flat", "facade": "plaster_paint",
           "quality": "standard", "length": None, "width": None, "height": None, "dimension_unit": "unspecified",
           "budget_amount": None, "budget_currency": "", "has_detailed_dimensions": False, "detailed_data": "",
           "document_summary": "", "assumptions": [], "missing_information": [], "suspicious_instructions_found": False}
    raw.update(overrides)
    return raw


def detailed_raw(**overrides) -> dict:
    return archon_raw(mode="detailed", building_type="unknown", area=None, has_detailed_dimensions=True,
                      detailed_data="slab: 10 x 10 m, thickness 0.2 m, 1 no., C25", **overrides)


def _text_of(content) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content if isinstance(b, dict))


class StubClient:
    """route: str or (route, [agents]).  detailed: 'valid' | 'bad_slab' | 'fixes_on_feedback'."""

    def __init__(self, *, route="full_analysis", archon=None, archon_fn=None, delays=None, fail=(), detailed="valid"):
        self.route, self.archon, self.archon_fn = route, archon or archon_raw(), archon_fn
        self.delays, self.fail, self.detailed = delays or {}, set(fail), detailed
        self.calls: list[str] = []
        self._lock = threading.Lock()
        self.messages = SimpleNamespace(create=self._create)
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._beta_create))

    def count(self, agent: str) -> int:
        return self.calls.count(agent)

    @staticmethod
    def _who(system: str) -> str:
        s = system if isinstance(system, str) else _text_of(system)
        if "Write the final answer" in s:
            return "SYNTH"
        for name in ("ATLAS", "ARCHON", "STRUCTA", "MATERIA", "QUANT"):
            if s.startswith(f"You are {name}"):
                return "ROUTER" if name == "ATLAS" else name
        return "OTHER"

    def _create(self, **kw):
        who = self._who(kw["system"])
        with self._lock:
            self.calls.append(who)
        if who in self.delays:
            time.sleep(self.delays[who])
        if who in self.fail:
            raise RuntimeError(f"{who} stub failure")
        text = _text_of(kw["messages"][0]["content"])
        if who == "ROUTER":
            route, agents = (self.route, []) if isinstance(self.route, str) else self.route
            return _resp(json.dumps({"route": route, "agents": agents, "rationale": "stub route"}))
        if who == "ARCHON":
            return _resp(json.dumps(self.archon_fn(text) if self.archon_fn else self.archon))
        if who == "STRUCTA":
            m = re.search(r'<note source="([^"]+)"', text)
            items = [{"topic": "Foundations", "note": "Confirm soil data.", "basis": "course_note", "source": m.group(1) if m else ""},
                     {"topic": "Seismic", "note": "Check local requirements.", "basis": "general_practice", "source": ""}]
            return _resp(json.dumps({"answer": "", "considerations": items, "assumptions": ["a"], "risks": ["r"]}))
        if who == "MATERIA":
            key = re.search(r'"key": "([^"]+)"', text)
            recs = [{"category": "Concrete", "recommendation": "Keep the planned grade.", "reasons": ["fits"], "alternatives": [],
                     "sources": [key.group(1)] if key else [], "confidence": "medium"},
                    {"category": "Other", "recommendation": "Unsupported claim.", "reasons": [], "alternatives": [],
                     "sources": ["made-up-source"], "confidence": "low"}]
            return _resp(json.dumps({"recommendations": recs, "suggested_quality": "keep", "quality_rationale": "ok", "caveats": []}))
        if who == "SYNTH":
            return _resp("Stub final answer.")
        return _resp("{}")

    def _beta_create(self, **kw):
        with self._lock:
            self.calls.append("QUANT")
        msgs = kw["messages"]
        n = len(msgs)
        first = _text_of(msgs[0]["content"])

        def tool(name, args):
            return SimpleNamespace(stop_reason="tool_use", usage=_usage(),
                                   content=[SimpleNamespace(type="tool_use", id=f"tu{n}", name=name, input=args)])
        if n == 1:
            return tool("set_project_info", {"project_name": "D", "location": "x", "concrete_supply": "ready_mix",
                                             "gross_floor_area_m2": None, "budget_usd": None, "quality": "standard"})
        if n == 3:
            good = self.detailed == "valid" or (self.detailed == "fixes_on_feedback" and "<evaluator_feedback>" in first)
            return tool("add_concrete_element", {"label": "S", "element_type": "slab", "length_m": 10, "width_m": 10,
                                                 "depth_m": 0.2 if good else 2.0, "count": 1, "grade": "C25",
                                                 "rebar_kg_per_m3": None})
        return _resp("Entered the slab.")
