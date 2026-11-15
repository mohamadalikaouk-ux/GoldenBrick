"""GoldenBrick Guild multi-agent organization (ATLAS + 7 specialist agents)."""
from .orchestrator import run_org
from .registry import AGENTS, directory

__all__ = ["run_org", "AGENTS", "directory"]
