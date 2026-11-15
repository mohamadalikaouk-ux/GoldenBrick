"""20 take-off cases with a golden answer.

Each golden answer is the list of tool calls a careful engineer would make.
Expected material totals are produced by running those calls through the same
calculators, so the eval tests what the AI is responsible for: reading the
brief correctly and not missing or double counting anything. The calculators
themselves are checked by hand in tests/test_calculators.py.

REPLACE / EXTEND these with real briefs from real Lebanese engineers - the
judges score "out of your 20 real cases".
"""

P = lambda name, supply="ready_mix": ("set_project_info", {"project_name": name, "location": "Lebanon", "concrete_supply": supply})


def C(label, t, L, W, D, n, grade, rebar=None):
    return ("add_concrete_element", {"label": label, "element_type": t, "length_m": L, "width_m": W, "depth_m": D,
                                     "count": n, "grade": grade, "rebar_kg_per_m3": rebar})


def M(label, L, H, t, openings=0.0, n=1):
    return ("add_masonry_wall", {"label": label, "length_m": L, "height_m": H, "thickness_cm": t,
                                 "openings_area_m2": openings, "count": n})


def F(label, kind, area, thick=None, coats=None):
    return ("add_finish", {"label": label, "finish_type": kind, "area_m2": area, "thickness_mm": thick, "coats": coats})


CASES = [
    {"id": "01_isolated_footings",
     "brief": "12 isolated footings, each 1.8 m x 1.8 m x 0.6 m deep, concrete C25, ready-mix.",
     "golden": [P("Footings"), C("F1", "footing", 1.8, 1.8, 0.6, 12, "C25")]},

    {"id": "02_columns",
     "brief": "Ground floor columns: 16 columns 30x60 cm, height 3.2 m, concrete C30.",
     "golden": [P("Columns"), C("C1", "column", 0.3, 0.6, 3.2, 16, "C30")]},

    {"id": "03_solid_slab",
     "brief": "Solid suspended slab 14 m x 10 m, 20 cm thick, C25.",
     "golden": [P("Slab"), C("S1", "slab", 14, 10, 0.2, 1, "C25")]},

    {"id": "04_beams",
     "brief": "Beams in C25: 8 beams 25x60 cm (width x depth), each 6 m long, and 4 beams 25x50 cm, each 4.5 m long.",
     "golden": [P("Beams"), C("B1", "beam", 6, 0.25, 0.6, 8, "C25"), C("B2", "beam", 4.5, 0.25, 0.5, 4, "C25")]},

    {"id": "05_boundary_wall",
     "brief": "Boundary wall, 45 m long and 2.2 m high, built with 20 cm hollow blocks, sitting on a C20 strip footing "
              "0.6 m wide and 0.4 m deep along its full length.",
     "golden": [P("Boundary wall"), C("SF", "strip_footing", 45, 0.6, 0.4, 1, "C20"), M("Wall", 45, 2.2, 20)]},

    {"id": "06_partitions",
     "brief": "Apartment partitions: total 62 m of 10 cm block walls, 2.9 m high. Deduct 9 doors of 0.9 x 2.1 m.",
     "golden": [P("Partitions"), M("Partitions", 62, 2.9, 10, 9 * 0.9 * 2.1)]},

    {"id": "07_retaining_wall",
     "brief": "RC retaining wall 25 m long, 3 m high, 30 cm thick, C30 with 120 kg/m3 of reinforcement. "
              "It sits on a C25 strip footing 2.0 m wide and 0.5 m deep, full length.",
     "golden": [P("Retaining wall"), C("W", "wall", 25, 0.3, 3, 1, "C30", 120), C("SF", "strip_footing", 25, 2.0, 0.5, 1, "C25")]},

    {"id": "08_ground_slab",
     "brief": "Slab on grade 20 m x 15 m, 15 cm thick, C25, laid on a polyethylene sheet (DPM) over the full area.",
     "golden": [P("Ground slab"), C("GS", "ground_slab", 20, 15, 0.15, 1, "C25"), F("DPM", "dpm", 300)]},

    {"id": "09_plaster",
     "brief": "Plaster both faces of an internal wall 40 m long and 3 m high, plaster 20 mm thick.",
     "golden": [P("Plaster"), F("Plaster", "plaster", 240, 20)]},

    {"id": "10_floor_tiling",
     "brief": "Tile a 120 m2 apartment floor with porcelain tiles over a 5 cm cement screed.",
     "golden": [P("Tiling"), F("Screed", "screed", 120, 50), F("Tiles", "tiles", 120)]},

    {"id": "11_painting",
     "brief": "Paint 350 m2 of internal walls: one primer coat and 2 finish coats.",
     "golden": [P("Painting"), F("Paint", "paint", 350, None, 2)]},

    {"id": "12_water_tank",
     "brief": "Underground RC water tank, all C30: base slab cast on ground 5 m x 4 m x 0.3 m; walls 25 cm thick and "
              "2.5 m high - two walls 5 m long and two walls 3.4 m long; top slab 5 m x 4 m, 20 cm thick. "
              "Waterproof the internal faces of walls and floor: 52 m2.",
     "golden": [P("Water tank"), C("Base", "ground_slab", 5, 4, 0.3, 1, "C30"), C("W1", "wall", 5, 0.25, 2.5, 2, "C30"),
                C("W2", "wall", 3.4, 0.25, 2.5, 2, "C30"), C("Top", "slab", 5, 4, 0.2, 1, "C30"),
                F("WP", "waterproofing", 52)]},

    {"id": "13_site_mix_footings",
     "brief": "Small job, concrete will be mixed on site: 6 footings 1.2 m x 1.2 m x 0.5 m in C20.",
     "golden": [P("Site mix footings", "site_mix"), C("F", "footing", 1.2, 1.2, 0.5, 6, "C20")]},

    {"id": "14_villa_ground_floor",
     "brief": "Villa ground floor structure, all C25: 9 footings 1.5 x 1.5 x 0.5 m; 9 columns 30x30 cm, 3 m high; "
              "beams 25 cm wide x 50 cm deep, total length 48 m; slab 12 m x 12 m, 18 cm thick.",
     "golden": [P("Villa GF"), C("F", "footing", 1.5, 1.5, 0.5, 9, "C25"), C("C", "column", 0.3, 0.3, 3, 9, "C25"),
                C("B", "beam", 48, 0.25, 0.5 - 0.18, 1, "C25"),   # drop below the slab
                C("S", "slab", 12, 12, 0.18, 1, "C25")]},

    {"id": "15_roof_waterproofing",
     "brief": "Roof 18 m x 12 m: lay a 5 cm screed to falls, then a waterproofing membrane over the whole roof.",
     "golden": [P("Roof"), F("Screed", "screed", 216, 50), F("WP", "waterproofing", 216)]},

    {"id": "16_core_walls",
     "brief": "Two RC shear walls for the stair core, each 6 m long, 25 cm thick and 3 m high, C30, "
              "reinforcement 140 kg/m3.",
     "golden": [P("Core walls"), C("SW", "wall", 6, 0.25, 3, 2, "C30", 140)]},

    {"id": "17_bathroom",
     "brief": "Bathroom renovation: 6 m2 floor - 5 cm screed, waterproofing membrane, then floor tiles. "
              "Wall tiles 28 m2.",
     "golden": [P("Bathroom"), F("Screed", "screed", 6, 50), F("WP", "waterproofing", 6),
                F("Floor tiles", "tiles", 6), F("Wall tiles", "tiles", 28)]},

    {"id": "18_footings_with_blinding",
     "brief": "10 footings 2 x 2 x 0.7 m in C25, each on 10 cm of C15 blinding that extends 10 cm beyond the footing "
              "on every side.",
     "golden": [P("Footings + blinding"), C("F", "footing", 2, 2, 0.7, 10, "C25"),
                C("Blinding", "blinding", 2.2, 2.2, 0.1, 10, "C15")]},

    {"id": "19_facade",
     "brief": "Facade wall 30 m long, 6 m high, 15 cm hollow blocks, with 6 windows of 1.5 x 1.4 m. "
              "External plaster 25 mm on the net wall area, then 2 coats of paint over the same area.",
     "golden": [P("Facade"), M("Facade", 30, 6, 15, 6 * 1.5 * 1.4), F("Plaster", "plaster", 180 - 12.6, 25),
                F("Paint", "paint", 180 - 12.6, None, 2)]},

    {"id": "20_three_storey",
     "brief": "3-storey building, C25 throughout. Each floor has a 12 m x 9 m slab, 18 cm thick, and 9 columns "
              "40x40 cm with a clear height of 2.82 m.",
     "golden": [P("3 storey"), C("S", "slab", 12, 9, 0.18, 3, "C25"), C("C", "column", 0.4, 0.4, 2.82, 27, "C25")]},
]
