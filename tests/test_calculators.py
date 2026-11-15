"""Hand-verified checks of the take-off formulas and the safety lock. No API calls.

    python -m unittest discover -s tests -v
"""
import tempfile
import unittest
from pathlib import Path

from goldenbrick import calculators as calc
from goldenbrick import tools
from goldenbrick.project import Project
from goldenbrick.tools import ToolContext, run_tool


class ConcreteTests(unittest.TestCase):
    def test_footing_ready_mix(self):
        # 2 x 2 x 0.5 = 2.0 m3 net; +5% = 2.1; rebar 2.0*90*1.05 = 189 kg; formwork 2*(2+2)*0.5 = 4 m2
        m, notes = calc.concrete_element("footing", 2, 2, 0.5, 1, "C25")
        self.assertAlmostEqual(m["concrete_C25_m3"], 2.1)
        self.assertAlmostEqual(m["rebar_kg"], 189.0)
        self.assertAlmostEqual(m["binding_wire_kg"], 1.89)
        self.assertAlmostEqual(m["formwork_m2"], 4.0)
        self.assertTrue(notes)  # default rebar ratio must be surfaced as an assumption

    def test_site_mix_c20(self):
        # 1 m3 net -> 1.05 wet -> 1.617 dry; 1:2:4 => cement 1.617/7*1440/50 = 6.6528 bags
        m, _ = calc.concrete_element("footing", 1, 1, 1, 1, "C20", supply="site_mix", rebar_kg_per_m3=0)
        self.assertAlmostEqual(m["cement_bags"], 6.6528, places=4)
        self.assertAlmostEqual(m["sand_m3"], 0.462, places=4)
        self.assertAlmostEqual(m["gravel_m3"], 0.924, places=4)
        self.assertNotIn("rebar_kg", m)

    def test_formwork_rules(self):
        self.assertAlmostEqual(calc.formwork_area("beam", 6, 0.25, 0.6, 1), 8.7)        # soffit + 2 sides
        self.assertAlmostEqual(calc.formwork_area("slab", 14, 10, 0.2, 1), 149.6)       # soffit + edges
        self.assertAlmostEqual(calc.formwork_area("ground_slab", 20, 15, 0.15, 1), 10.5)  # edges only
        self.assertAlmostEqual(calc.formwork_area("wall", 25, 0.3, 3, 1), 150.0)        # both faces
        self.assertEqual(calc.formwork_area("blinding", 2, 2, 0.1, 1), 0.0)

    def test_rejects_bad_input(self):
        with self.assertRaises(calc.TakeoffError):
            calc.concrete_element("footing", 1800, 1800, 600, 1, "C25")   # millimetres, not metres
        with self.assertRaises(calc.TakeoffError):
            calc.concrete_element("footing", 1, 1, 1, 1, "C99")
        with self.assertRaises(calc.TakeoffError):
            calc.concrete_element("footing", 1, 1, 0, 1, "C25")


class MasonryAndFinishTests(unittest.TestCase):
    def test_block_wall(self):
        # 10 x 3 = 30 m2; blocks 30*12.5*1.05 = 393.75
        # mortar wet 30*7.5*0.01*0.20 = 0.45 m3 -> dry *1.33*1.10 = 0.65835 -> 1:4
        m = calc.masonry_wall(10, 3, 20)
        self.assertAlmostEqual(m["block_20_pcs"], 393.75)
        self.assertAlmostEqual(m["cement_bags"], 0.65835 / 5 * 1440 / 50, places=4)
        self.assertAlmostEqual(m["sand_m3"], 0.65835 * 0.8, places=4)

    def test_openings_deducted(self):
        m = calc.masonry_wall(10, 3, 10, openings_area_m2=10)
        self.assertAlmostEqual(m["block_10_pcs"], 20 * 12.5 * 1.05)
        with self.assertRaises(calc.TakeoffError):
            calc.masonry_wall(2, 2, 10, openings_area_m2=5)

    def test_tiles_and_paint(self):
        m, _ = calc.finish("tiles", 100)
        self.assertAlmostEqual(m["tiles_m2"], 110)
        self.assertAlmostEqual(m["tile_adhesive_bags"], 20)
        self.assertAlmostEqual(m["grout_kg"], 50)
        m, _ = calc.finish("paint", 100, coats=2)
        self.assertAlmostEqual(m["paint_l"], 21.0)
        self.assertAlmostEqual(m["primer_l"], 100 / 12 * 1.05)


class SafetyLockTests(unittest.TestCase):
    ARGS = {"supplier_name": "Test Supplier", "supplier_contact": "rfq@example.com", "message": "quote please"}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._old = tools.OUTBOX
        tools.OUTBOX = Path(self.tmp.name) / "outbox"

    def tearDown(self):
        tools.OUTBOX = self._old
        self.tmp.cleanup()

    def test_declined_sends_nothing(self):
        ctx = ToolContext(Project(), approve=lambda s: False)
        text, err = run_tool(ctx, "send_rfq_to_supplier", self.ARGS)
        self.assertIn("DECLINED", text)
        self.assertFalse(tools.OUTBOX.exists())

    def test_default_context_never_sends(self):
        ctx = ToolContext(Project())  # no approver wired -> must refuse
        run_tool(ctx, "send_rfq_to_supplier", self.ARGS)
        self.assertFalse(tools.OUTBOX.exists())

    def test_approved_writes_rfq(self):
        ctx = ToolContext(Project(), approve=lambda s: True)
        run_tool(ctx, "add_concrete_element", {"label": "F", "element_type": "footing", "length_m": 1, "width_m": 1,
                                               "depth_m": 1, "count": 1, "grade": "C25", "rebar_kg_per_m3": None})
        text, err = run_tool(ctx, "send_rfq_to_supplier", self.ARGS)
        self.assertFalse(err)
        self.assertEqual(len(list(tools.OUTBOX.glob("rfq_*.json"))), 1)

    def test_ask_engineer_is_counted(self):
        ctx = ToolContext(Project())
        run_tool(ctx, "ask_engineer", {"question": "Slab thickness?", "why_it_matters": "volume"})
        self.assertEqual(ctx.human_interventions, 1)


if __name__ == "__main__":
    unittest.main()
