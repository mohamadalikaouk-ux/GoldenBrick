"""Concept mode, new calculators and false-data checks. No API calls."""
import unittest

from goldenbrick import calculators as calc
from goldenbrick.project import Project
from goldenbrick.tools import ToolContext, run_tool

HOUSE = {"building_type": "house", "gross_floor_area_m2": 120, "floors": None, "max_height_m": None,
         "region": "beirut_urban", "site": "flat", "facade": "plaster_paint"}


def concept_project(params=HOUSE, area=None):
    ctx = ToolContext(Project())
    run_tool(ctx, "set_project_info", {"project_name": "t", "location": "x", "concrete_supply": "ready_mix",
                                       "gross_floor_area_m2": area})
    text, err = run_tool(ctx, "generate_concept_estimate", dict(params))
    return ctx, text, err


class NewCalculatorTests(unittest.TestCase):
    def test_hourdi_slab(self):
        # 10x10 m, 27 cm (20 cm block + 7 topping): concrete/m2 = 0.07 + 0.10*0.20/0.50 = 0.11 -> 11 m3 net
        m, _ = calc.concrete_element("hourdi_slab", 10, 10, 0.27, 1, "C25")
        self.assertAlmostEqual(m["concrete_C25_m3"], 11 * 1.05)
        self.assertAlmostEqual(m["hourdi_block_20_pcs"], 100 * 10 * 1.05)
        self.assertAlmostEqual(m["rebar_kg"], 11 * 100 * 1.05)
        self.assertAlmostEqual(m["formwork_m2"], 100 + 2 * 20 * 0.27)
        with self.assertRaises(calc.TakeoffError):
            calc.concrete_element("hourdi_slab", 10, 10, 0.30, 1, "C25")   # no 23 cm hourdi block

    def test_steel_stone_earthworks(self):
        self.assertAlmostEqual(calc.structural_steel(1000)["structural_steel_kg"], 1050)
        m, _ = calc.finish("stone_cladding", 100)
        self.assertAlmostEqual(m["stone_cladding_m2"], 110)
        self.assertIn("cement_bags", m)                     # mortar bed
        self.assertEqual(calc.earthworks(100, 30), {"excavation_m3": 100, "backfill_m3": 30})
        with self.assertRaises(calc.TakeoffError):
            calc.earthworks(10, 100)


class FalseDataTests(unittest.TestCase):
    def test_implausible_slab_is_flagged(self):
        ctx = ToolContext(Project())
        text, err = run_tool(ctx, "add_concrete_element", {"label": "S", "element_type": "slab", "length_m": 10,
                                                           "width_m": 10, "depth_m": 2.0, "count": 1, "grade": "C25",
                                                           "rebar_kg_per_m3": None})
        self.assertFalse(err)                                # accepted, but...
        self.assertIn("WARNING", text)                       # ...the agent is told to re-check
        self.assertTrue(ctx.project.sanity_warnings())       # ...and it appears on the BOQ

    def test_area_that_contradicts_elements_is_flagged(self):
        # brief claims 1000 m2 but only a 10x10 slab was entered -> way below normal concrete per m2
        ctx = ToolContext(Project())
        run_tool(ctx, "set_project_info", {"project_name": "t", "location": "x", "concrete_supply": "ready_mix",
                                           "gross_floor_area_m2": 1000})
        run_tool(ctx, "add_concrete_element", {"label": "S", "element_type": "slab", "length_m": 10, "width_m": 10,
                                               "depth_m": 0.2, "count": 1, "grade": "C25", "rebar_kg_per_m3": None})
        self.assertTrue(any("outside the normal" in w for w in ctx.project.sanity_warnings()))

    def test_rejected_brief_blocks_further_entries(self):
        ctx = ToolContext(Project())
        run_tool(ctx, "reject_brief", {"reason": "asked for a poem"})
        text, err = run_tool(ctx, "add_finish", {"label": "p", "finish_type": "paint", "area_m2": 10,
                                                 "thickness_mm": None, "coats": None})
        self.assertTrue(err)
        self.assertEqual(ctx.project.boq()["rejected"], "asked for a poem")


class ConceptTests(unittest.TestCase):
    def test_same_input_same_answer(self):
        a = concept_project()[0].project.material_totals()
        b = concept_project()[0].project.material_totals()
        self.assertEqual(a, b)

    def test_house_is_complete_and_sane(self):
        ctx, text, err = concept_project()
        self.assertFalse(err, text)
        t = ctx.project.material_totals()
        for key in ("concrete_C25_m3", "rebar_kg", "formwork_m2", "hourdi_block_20_pcs", "block_20_pcs",
                    "block_10_pcs", "tiles_m2", "paint_l", "waterproofing_m2", "excavation_m3"):
            self.assertGreater(t.get(key, 0), 0, key)
        self.assertEqual(ctx.project.sanity_warnings(), [])

    def test_height_limit_caps_floors(self):
        ctx, _, _ = concept_project({**HOUSE, "gross_floor_area_m2": 400, "floors": 4, "max_height_m": 8})
        self.assertEqual(ctx.project.concept["floors_used"], 2)

    def test_coastal_uses_c30(self):
        t = concept_project({**HOUSE, "region": "coastal"})[0].project.material_totals()
        self.assertGreater(t.get("concrete_C30_m3", 0), 0)
        self.assertNotIn("concrete_C25_m3", t)

    def test_sloped_adds_retaining_wall(self):
        ctx, _, _ = concept_project({**HOUSE, "site": "sloped"})
        self.assertTrue(any(e.inputs.get("element_type") == "wall" for e in ctx.project.elements))

    def test_warehouse_is_steel(self):
        p = {**HOUSE, "building_type": "warehouse", "gross_floor_area_m2": 800, "region": "inland_bekaa",
             "facade": "metal_cladding"}
        t = concept_project(p)[0].project.material_totals()
        self.assertGreater(t["structural_steel_kg"], 0)
        self.assertGreater(t["metal_sheeting_m2"], 0)

    def test_cannot_double_count(self):
        ctx, _, _ = concept_project()
        text, err = run_tool(ctx, "generate_concept_estimate", dict(HOUSE))
        self.assertTrue(err)


if __name__ == "__main__":
    unittest.main()
