"""Task-flow graph for the front end, read from the Obsidian vault map ("GoldenBrick Guild" folder).

Each note is a node; every `- [[Target]]: what is handed over` line under "## Hands off to" is an edge.
The data sources (knowledge notes, material database, price list...) are added from code, because they are
facts about the code, not about the vault. If the vault or the map is missing, the same flow is built from
the orchestrator's dependency table so the graph never shows something the system does not do.
"""
from __future__ import annotations

import re

from . import knowledge, materials
from .agents.registry import AGENTS

MAP_FOLDER = "GoldenBrick Guild"
_LINK = re.compile(r"^\s*-\s*\[\[([^\]|#]+)(?:\|[^\]]*)?\]\]\s*:?\s*(.*)$")
_AGENT_ID = re.compile(r"^agent_id:\s*(\w+)\s*$", re.M)

# which data each agent reads (mirrors workers.py; kept here so the graph and the code stay honest together)
SOURCES = {
    "src_documents": ("Client brief & drawings", "screened by the input guard", ["ARCHON"]),
    "src_knowledge": ("Knowledge base", None, ["ATLAS", "STRUCTA", "MATERIA"]),
    "src_materials": ("Material database", None, ["MATERIA"]),
    "src_formulas": ("Quantity formulas", "deterministic calculators", ["QUANT", "VERITAS"]),
    "src_prices": ("Price list", "placeholder prices (USD)", ["COSTA"]),
}


def _from_vault() -> tuple[list[dict], list[dict]] | None:
    vault = knowledge._vault_dir()
    folder = vault / MAP_FOLDER if vault else None
    if not folder or not folder.is_dir():
        return None
    by_title = {a.display_name or k: k for k, a in AGENTS.items()}
    nodes, edges = [], []
    for path in sorted(folder.glob("*.md")):
        text = path.read_text(encoding="utf-8", errors="replace")
        m = _AGENT_ID.search(text)
        agent = m.group(1) if m and m.group(1) in AGENTS else by_title.get(path.stem)
        nodes.append({"id": path.stem, "label": path.stem, "agent": agent, "kind": "agent" if agent else "step"})
        in_handoffs = False
        for line in text.splitlines():
            if line.startswith("## "):
                in_handoffs = line.strip().lower() == "## hands off to"
                continue
            lm = _LINK.match(line) if in_handoffs else None
            if lm:
                edges.append({"from": path.stem, "to": lm.group(1).strip(), "label": lm.group(2).strip(), "kind": "handoff"})
    ids = {n["id"] for n in nodes}
    edges = [e for e in edges if e["to"] in ids]          # ignore links to notes that do not exist
    return (nodes, edges) if nodes and edges else None


def _from_code() -> tuple[list[dict], list[dict]]:
    from .agents.orchestrator import REQUIRES
    name = {k: a.display_name or k for k, a in AGENTS.items()}
    nodes = [{"id": "1 Client request", "label": "1 Client request", "agent": None, "kind": "step"},
             {"id": "9 Final answer", "label": "9 Final answer", "agent": None, "kind": "step"}]
    nodes += [{"id": name[k], "label": name[k], "agent": k, "kind": "agent"} for k in AGENTS]
    edges = [{"from": "1 Client request", "to": name["ATLAS"], "label": "brief", "kind": "handoff"},
             {"from": name["ATLAS"], "to": name["ARCHON"], "label": "plan", "kind": "handoff"}]
    for agent, deps in REQUIRES.items():
        edges += [{"from": name[d], "to": name[agent], "label": "", "kind": "handoff"} for d in deps]
    edges += [{"from": name[k], "to": name["VERITAS"], "label": "result", "kind": "handoff"}
              for k in ("STRUCTA", "MATERIA", "COSTA", "VISTA")]
    edges += [{"from": name["VERITAS"], "to": name["ATLAS"], "label": "quality report", "kind": "handoff"},
              {"from": name["ATLAS"], "to": "9 Final answer", "label": "final answer", "kind": "handoff"}]
    return nodes, edges


def build() -> dict:
    found = _from_vault()
    source = "obsidian" if found else "code"
    nodes, edges = found or _from_code()
    inv = knowledge.inventory()
    detail = {"src_knowledge": f"{inv['course_notes']} course notes + {inv['vault_notes']} Obsidian notes",
              "src_materials": f"{len(materials.records())} material records"}
    agent_node = {n["agent"]: n["id"] for n in nodes if n["agent"]}
    for sid, (label, note, users) in SOURCES.items():
        nodes.append({"id": sid, "label": label, "agent": None, "kind": "source", "detail": detail.get(sid, note)})
        edges += [{"from": sid, "to": agent_node[u], "label": "reads", "kind": "reads"} for u in users if u in agent_node]
    return {"source": source, "nodes": nodes, "edges": edges}
