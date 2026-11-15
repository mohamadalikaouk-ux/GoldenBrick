"""The team's 20 real-world programme cases (area + type + location + context).

There is no single "correct" quantity for a building with no drawings, so each
case is graded on what an engineer would check:
  - the agent understood the case (building type, area, region, facade, site)
  - required materials for that context are present (steel frame, stone, glass,
    retaining walls, coastal C30 concrete...)
  - quantities per m2 fall inside normal ranges (no sanity warnings)
`params` is the reference reading of each case; offline mode replays it.
"""


def case(n, area, kind, location, notes, *, types, regions, facades=None, site=None, params, require=(), max_floors=None):
    return {
        "id": f"{n:02d}_{kind.lower().replace(' ', '_').replace('(', '').replace(')', '')}",
        "brief": f"{area} m2 {kind}. Location: {location}. Context: {notes}.",
        "area": area, "types": set(types), "regions": set(regions),
        "facades": set(facades) if facades else None, "site": site,
        "require": list(require), "max_floors": max_floors,
        "params": {"gross_floor_area_m2": area, "floors": None, "max_height_m": None, "site": "flat",
                   "facade": "plaster_paint", **params},
    }


COASTAL_C30 = "concrete_C30_m3"

CASES = [
    case(1, 60, "Single house", "Beirut city center",
         "Zoning: max 8m height, strict setbacks; urban density; narrow plot",
         types=["house"], regions=["beirut_urban", "coastal"], max_floors=2,
         params={"building_type": "house", "region": "beirut_urban", "max_height_m": 8}),
    case(2, 120, "Family house", "Haret Hreik / Rawda",
         "Suburban, private garden, family privacy, quiet surroundings",
         types=["house"], regions=["beirut_urban"],
         params={"building_type": "house", "region": "beirut_urban"}),
    case(3, 250, "3-bedroom apartment", "Tripoli (North)",
         "Hot dry summers, mild wet winters; courtyard style, sea breeze access",
         types=["apartment_unit", "house"], regions=["coastal"], require=[COASTAL_C30],
         params={"building_type": "apartment_unit", "region": "coastal"}),
    case(4, 400, "Retail store", "Beirut Marina",
         "High foot traffic, street frontage required, signage space",
         types=["retail"], regions=["coastal"], require=[COASTAL_C30],
         params={"building_type": "retail", "region": "coastal"}),
    case(5, 600, "Office space", "Beirut Central District",
         "Dense urban, mixed-use potential, glass + stone facade",
         types=["office"], regions=["beirut_urban", "coastal"], facades=["glass_and_stone"],
         require=["curtain_wall_m2", "stone_cladding_m2"],
         params={"building_type": "office", "region": "beirut_urban", "facade": "glass_and_stone"}),
    case(6, 800, "Warehouse", "Bekaa Valley",
         "Flat land, high clear height, wide open span, minimal columns",
         types=["warehouse"], regions=["inland_bekaa"], require=["structural_steel_kg", "metal_sheeting_m2"],
         params={"building_type": "warehouse", "region": "inland_bekaa", "facade": "metal_cladding"}),
    case(7, 1000, "Mixed-use building", "Sidon (South)",
         "Coastal, community-oriented, durability to salt air",
         types=["mixed_use"], regions=["coastal"], require=[COASTAL_C30, "waterproofing_m2"],
         params={"building_type": "mixed_use", "region": "coastal"}),
    case(8, 35, "Micro-apartment", "Beirut city",
         "Tiny, studio layout, sliding partitions, storage optimization",
         types=["apartment_unit"], regions=["beirut_urban", "coastal"],
         params={"building_type": "apartment_unit", "region": "beirut_urban"}),
    case(9, 200, "Rural farmhouse", "Bekaa Valley",
         "Flat, agricultural, simple design, local stone",
         types=["farmhouse", "house"], regions=["inland_bekaa"], facades=["local_stone"], require=["stone_cladding_m2"],
         params={"building_type": "farmhouse", "region": "inland_bekaa", "facade": "local_stone"}),
    case(10, 350, "Clinic", "Beirut",
         "Medical requirements, ventilation, hygiene, accessibility",
         types=["clinic"], regions=["beirut_urban", "coastal"],
         params={"building_type": "clinic", "region": "beirut_urban"}),
    case(11, 500, "Restaurant", "Byblos (North)",
         "Coastal, traditional Lebanese architecture, courtyard dining",
         types=["restaurant"], regions=["coastal"], facades=["local_stone"], require=[COASTAL_C30, "stone_cladding_m2"],
         params={"building_type": "restaurant", "region": "coastal", "facade": "local_stone"}),
    case(12, 150, "Cafe", "Beirut city",
         "Outdoor seating, small footprint, urban cafe culture",
         types=["cafe", "restaurant"], regions=["beirut_urban", "coastal"],
         params={"building_type": "cafe", "region": "beirut_urban"}),
    case(13, 1200, "Apartment complex (5 units)", "Matn district (Mount Lebanon)",
         "Suburban, family-oriented, sloped land",
         types=["apartment_building"], regions=["mountain"], site="sloped", require=["backfill_m3"],
         params={"building_type": "apartment_building", "region": "mountain", "site": "sloped"}),
    case(14, 90, "Studio apartment", "Beirut Remada",
         "Budget-constrained, max 2 rooms, compact layout",
         types=["apartment_unit"], regions=["beirut_urban", "coastal"],
         params={"building_type": "apartment_unit", "region": "beirut_urban"}),
    case(15, 300, "Guest house", "Byblos",
         "Historic area, traditional Lebanese materials, privacy",
         types=["guest_house", "house"], regions=["coastal", "mountain"], facades=["local_stone"],
         require=["stone_cladding_m2"],
         params={"building_type": "guest_house", "region": "coastal", "facade": "local_stone"}),
    case(16, 700, "Auto repair shop", "Zahle (Bekaa)",
         "Mountain city, durable materials, ventilation",
         types=["workshop"], regions=["mountain", "inland_bekaa"], require=["structural_steel_kg"],
         params={"building_type": "workshop", "region": "mountain"}),
    case(17, 180, "Family home", "Batroun (North)",
         "Coastal, terraced, traditional Lebanese stone + wood",
         types=["house"], regions=["coastal"], facades=["local_stone"], require=[COASTAL_C30, "stone_cladding_m2"],
         params={"building_type": "house", "region": "coastal", "facade": "local_stone", "site": "sloped"}),
    case(18, 450, "School", "Beirut suburbs",
         "Educational, multi-use, rooftop terrace",
         types=["school"], regions=["beirut_urban"],
         params={"building_type": "school", "region": "beirut_urban"}),
    case(19, 550, "Data center", "Beirut",
         "Security, temperature control, redundancy, urban",
         types=["data_center"], regions=["beirut_urban", "coastal"],
         params={"building_type": "data_center", "region": "beirut_urban"}),
    case(20, 25, "Garden shed", "Rural Bekaa",
         "Small, economical, minimal materials, easy assembly",
         types=["shed"], regions=["inland_bekaa"], require=["structural_steel_kg"],
         params={"building_type": "shed", "region": "inland_bekaa", "facade": "metal_cladding"}),
]


def grade_concept(case: dict, project) -> list[str]:
    """Return a list of problems (empty list = PASS)."""
    problems = []
    c = project.concept
    if project.rejected:
        return [f"brief was rejected: {project.rejected}"]
    if not c:
        return ["no concept estimate was generated"]
    if c["building_type"] not in case["types"]:
        problems.append(f"building_type {c['building_type']} not in {sorted(case['types'])}")
    if abs(c["gross_floor_area_m2"] - case["area"]) > 0.01 * case["area"]:
        problems.append(f"area {c['gross_floor_area_m2']} != {case['area']}")
    if c["region"] not in case["regions"]:
        problems.append(f"region {c['region']} not in {sorted(case['regions'])}")
    if case["facades"] and c["facade"] not in case["facades"]:
        problems.append(f"facade {c['facade']} not in {sorted(case['facades'])}")
    if case["site"] and c["site"] != case["site"]:
        problems.append(f"site {c['site']} != {case['site']}")
    if case["max_floors"] and c["floors_used"] > case["max_floors"]:
        problems.append(f"{c['floors_used']} floors exceeds the limit of {case['max_floors']}")
    totals = project.material_totals()
    for key in case["require"]:
        if totals.get(key, 0) <= 0:
            problems.append(f"missing required material {key}")
    if c["region"] == "coastal" and totals.get("concrete_C25_m3", 0) > 0:
        problems.append("coastal site but C25 concrete used")
    problems += [f"sanity: {w}" for w in project.sanity_warnings()]
    return problems
