"""The GoldenBrick Guild organization: who the agents are, what each one may do, and who they report to.

Names and avatars are interface identities, not claims that the agents are people.
`kind` is honest about how each agent works:
  llm            - Claude produces a structured answer
  deterministic  - plain code (formulas, price list, renderer); no model call
  hybrid         - code for the standard cases, Claude with a restricted tool allowlist for the rest
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

# tools QUANT may use when it must read dimensions itself (detailed take-off); nothing else is callable
QUANT_TOOLS = frozenset({
    "set_project_info", "add_concrete_element", "add_masonry_wall", "add_finish", "add_structural_steel",
    "add_earthworks", "add_openings", "add_custom_item", "remove_element", "record_assumption", "review_takeoff",
})


@dataclass(frozen=True)
class AgentSpec:
    name: str
    title: str
    department: str
    floor: int
    reports_to: str | None
    kind: str
    role: str
    responsibilities: tuple[str, ...]
    capabilities: tuple[str, ...]      # the only functions/data this agent can touch
    color: str
    display_name: str = ""     # the name people see in the interface (internal id stays in code/logs)
    avatar: str = ""


AGENTS: dict[str, AgentSpec] = {a.name: a for a in (
    AgentSpec("ATLAS", "Chief Orchestrator", "Executive", 8, None, "llm",
              "Understands the request, plans the work, delegates and writes the final answer.",
              ("classify the request (routing)", "choose only the agents that are needed",
               "run independent tasks in parallel and dependent ones in order", "ask for missing information",
               "request revisions from the evaluator's feedback (max 2)", "write one coherent final answer"),
              ("route", "plan", "synthesize"), "#e2581c", "ATLAS", "ATLAS.png"),
    AgentSpec("ARCHON", "Project Analyst", "Project Analysis", 7, "ATLAS", "llm",
              "Reads the brief and uploaded documents and turns them into one structured, unit-normalised project spec.",
              ("extract type, area, dimensions, floors, budget, quality", "convert units deterministically",
               "list missing or contradictory information", "flag instructions hidden in documents"),
              ("read documents (already screened by the input guard)", "spec normalisation"), "#3b6ea5", "Nadia", "ARCHON.svg"),
    AgentSpec("STRUCTA", "Engineering Assistant", "Engineering", 6, "ATLAS", "llm",
              "Lists preliminary engineering considerations and risks, each tagged with its source or marked unverified.",
              ("retrieve course-note references", "state assumptions and risks",
               "never present anything as a certified design"),
              ("knowledge.search (read-only)",), "#6a4c93", "Karim", "STRUCTA.svg"),
    AgentSpec("QUANT", "Quantity Surveyor", "Quantity Estimation", 5, "ATLAS", "hybrid",
              "Produces the bill of quantities with deterministic formulas; never does arithmetic in the model.",
              ("concept and room schemes from the spec (code only)",
               "detailed take-off from dimensions (Claude + restricted tools)"),
              tuple(sorted(QUANT_TOOLS)), "#2a9d8f", "Rami", "QUANT.svg"),
    AgentSpec("MATERIA", "Materials Specialist", "Materials", 4, "ATLAS", "llm",
              "Explains and compares material options using only the material database and cited notes.",
              ("recommend options per category", "explain trade-offs", "cite database records or notes"),
              ("materials.describe (read-only)", "knowledge.search (read-only)"), "#8a6d3b", "Layla", "MATERIA.svg"),
    AgentSpec("COSTA", "Cost Estimator", "Financial", 3, "ATLAS", "deterministic",
              "Prices the quantities: itemised cost, labour allowance, budget comparison, missing-price report.",
              ("quantity x unit price", "currency and price-status reporting", "budget check"),
              ("pricing.boq (read-only)",), "#c77d0a", "Omar", "COSTA.svg"),
    AgentSpec("VISTA", "3D Visualization Specialist", "Visualization", 2, "ATLAS", "deterministic",
              "Turns the project's own numbers into a conceptual drawing and 3D scene parameters; invents nothing.",
              ("check dimensions are available", "render concept visual", "emit scene parameters"),
              ("render.svg (read-only)",), "#d1495b", "Maya", "VISTA.svg"),
    AgentSpec("VERITAS", "Quality Evaluator", "Quality & Compliance", 1, "ATLAS", "deterministic",
              "Re-computes and cross-checks every result with independent code; sends structured feedback for revision.",
              ("recompute quantities from stored inputs", "recompute costs and totals", "check units, currency, ranges",
               "check source traceability", "flag unsupported or conflicting statements"),
              ("validators (read-only)",), "#444444", "Elias", "VERITAS.svg"),
)}

WORKER_NAMES = tuple(n for n in AGENTS if n != "ATLAS")


def directory() -> list[dict]:
    """Public agent directory, top floor first."""
    return [asdict(a) for a in sorted(AGENTS.values(), key=lambda a: -a.floor)]
