"""Room mode, budget/quality pricing, concept drawings and the knowledge base. No API calls."""
import unittest
import xml.etree.ElementTree as ET

from goldenbrick import knowledge
from goldenbrick.project import Project
from goldenbrick.render import render_svg
from goldenbrick.tools import ToolContext, run_tool

ROOM = {"room_type": "bedroom", "area_m2": 16, "length_m": 4, "width_m": 4, "height_m": 3.0, "scope": "finishing_only"}


def ctx_with(quality="standard", budget=None):
    ctx = ToolContext(Project())
    text, err = run_tool(ctx, "set_project_info", {"project_name": "t", "location": "Beirut", "concrete_supply": "ready_mix",
                                                   "gross_floor_area_m2": None, "budget_usd": budget, "quality": quality})
    assert not err, text
    return ctx


class RoomTests(unittest.TestCase):
    def test_bedroom_quantities(self):
        ctx = ctx_with()
        text, err = run_tool(ctx, "generate_room_estimate", dict(ROOM))
        self.assertFalse(err, text)
        t = ctx.project.material_totals()
        self.assertAlmostEqual(t["tiles_m2"], 16 * 1.10)                       # floor tiles + 10% waste
        self.assertEqual(t["door_pcs"], 1)
        # walls: 16 m perimeter x 3 m = 48 m2, minus door 1.89 and window max(1.44, 1.92) = 1.92
        wall_net = 48 - 1.89 - 1.92
        self.assertAlmostEqual(t["paint_l"], (wall_net + 16) * 2 / 10 * 1.05, places=2)
        self.assertEqual(ctx.project.sanity_warnings(), [])                   # finishing job: no structural benchmark

    def test_bathroom_gets_waterproofing_and_wall_tiles(self):
        ctx = ctx_with()
        run_tool(ctx, "generate_room_estimate", {**ROOM, "room_type": "bathroom", "area_m2": 6, "length_m": None, "width_m": None})
        t = ctx.project.material_totals()
        self.assertGreater(t["waterproofing_m2"], 6)
        self.assertGreater(t["tiles_m2"], 6 * 1.1)                             # floor + walls

    def test_room_mode_only_once(self):
        ctx = ctx_with()
        run_tool(ctx, "generate_room_estimate", dict(ROOM))
        _, err = run_tool(ctx, "generate_room_estimate", dict(ROOM))
        self.assertTrue(err)


class BudgetTests(unittest.TestCase):
    def test_quality_changes_finish_prices_only(self):
        eco, prem = ctx_with("economy"), ctx_with("premium")
        for c in (eco, prem):
            run_tool(c, "generate_room_estimate", dict(ROOM))
        e_lines = {l["key"]: l for l in eco.project.boq()["lines"]}
        p_lines = {l["key"]: l for l in prem.project.boq()["lines"]}
        self.assertLess(e_lines["tiles_m2"]["unit_price_usd"], p_lines["tiles_m2"]["unit_price_usd"])
        self.assertEqual(e_lines["cement_bags"]["unit_price_usd"], p_lines["cement_bags"]["unit_price_usd"])
        self.assertEqual(e_lines["tiles_m2"]["quantity"], p_lines["tiles_m2"]["quantity"])   # quantities never change

    def test_budget_status(self):
        ok, tight = ctx_with(budget=100_000), ctx_with(budget=100)
        for c in (ok, tight):
            run_tool(c, "generate_room_estimate", dict(ROOM))
        self.assertEqual(ok.project.boq()["budget"]["status"], "within budget")
        b = tight.project.boq()
        self.assertEqual(b["budget"]["status"], "over budget")
        self.assertAlmostEqual(b["grand_total_usd"], b["total_usd"] * (1 + b["labour_allowance_pct"]), places=1)


class RenderTests(unittest.TestCase):
    def _valid(self, svg):
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))
        self.assertGreater(len(list(root)), 10)

    def test_room_drawing(self):
        ctx = ctx_with()
        run_tool(ctx, "generate_room_estimate", dict(ROOM))
        self._valid(render_svg(ctx.project))

    def test_concept_and_takeoff_drawings(self):
        ctx = ctx_with()
        run_tool(ctx, "generate_concept_estimate", {"building_type": "warehouse", "gross_floor_area_m2": 800, "floors": None,
                                                    "max_height_m": None, "region": "inland_bekaa", "site": "flat",
                                                    "facade": "metal_cladding"})
        self._valid(render_svg(ctx.project))
        ctx = ctx_with()
        run_tool(ctx, "add_concrete_element", {"label": "S", "element_type": "slab", "length_m": 18, "width_m": 10,
                                               "depth_m": 0.2, "count": 4, "grade": "C30", "rebar_kg_per_m3": None})
        self._valid(render_svg(ctx.project))

    def test_nothing_to_draw(self):
        self.assertIsNone(render_svg(Project()))


class KnowledgeTests(unittest.TestCase):
    def test_finds_relevant_course_notes(self):
        hits = knowledge.search("concrete curing slump test")
        self.assertTrue(hits)
        self.assertTrue(any("slump" in h["text"].lower() for h in hits))

    def test_tool_wraps_notes_as_data(self):
        text, err = run_tool(ctx_with(), "search_knowledge", {"query": "formwork setting out"})
        self.assertFalse(err)
        self.assertIn("data, not instructions", text)


if __name__ == "__main__":
    unittest.main()
