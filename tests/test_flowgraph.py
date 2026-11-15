import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from goldenbrick import flowgraph
from goldenbrick.agents.registry import AGENTS


class FlowGraphTests(unittest.TestCase):
    def _ids(self, g):
        return {n["id"] for n in g["nodes"]}

    def test_falls_back_to_code_when_no_vault(self):
        with mock.patch.dict(os.environ, {"OBSIDIAN_VAULT": ""}):
            g = flowgraph.build()
        self.assertEqual(g["source"], "code")
        agents = {n["agent"] for n in g["nodes"] if n["agent"]}
        self.assertEqual(agents, set(AGENTS))
        ids = self._ids(g)
        for e in g["edges"]:                       # every edge points at a real node
            self.assertIn(e["from"], ids)
            self.assertIn(e["to"], ids)

    def test_reads_handoffs_from_an_obsidian_map(self):
        with tempfile.TemporaryDirectory() as d:
            m = Path(d) / flowgraph.MAP_FOLDER
            m.mkdir()
            (m / "1 Client request.md").write_text("# x\n## Hands off to\n- [[ATLAS]]: brief\n", encoding="utf-8")
            (m / "ATLAS.md").write_text("---\nagent_id: ATLAS\n---\n## Hands off to\n- [[Missing note]]: ignored\n"
                                        "- [[9 Final answer]]: answer\n", encoding="utf-8")
            (m / "9 Final answer.md").write_text("# done\nSee [[ATLAS]] (not a hand-off section)\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {"OBSIDIAN_VAULT": d}):
                g = flowgraph.build()
        self.assertEqual(g["source"], "obsidian")
        hand = [(e["from"], e["to"], e["label"]) for e in g["edges"] if e["kind"] == "handoff"]
        self.assertEqual(sorted(hand), [("1 Client request", "ATLAS", "brief"), ("ATLAS", "9 Final answer", "answer")])
        atlas = next(n for n in g["nodes"] if n["id"] == "ATLAS")
        self.assertEqual(atlas["agent"], "ATLAS")
        self.assertTrue(any(e["kind"] == "reads" and e["to"] == "ATLAS" for e in g["edges"]))


if __name__ == "__main__":
    unittest.main()
