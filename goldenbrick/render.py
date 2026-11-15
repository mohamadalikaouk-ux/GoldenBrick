"""Concept visual: an isometric SVG drawn from the estimate's own numbers.

Buildings: massing with the right footprint, floors, storey height, facade
material, window ratio and roof type. Rooms: a cut-away with the right size,
floor/wall finishes, window, door and typical furniture. Because it is drawn
from the same scheme as the quantities, the picture always matches the BOQ.
It is an illustration for the client, not a construction drawing.
"""
from __future__ import annotations

import html
import math

C30, S30 = math.cos(math.radians(30)), 0.5
VIEW_W, VIEW_H, MARGIN, LABEL_H = 820, 560, 36, 54

FACADE = {   # light face, dark face, texture line colour
    "plaster_paint":   ("#f1ebe1", "#d9cfc0", None),
    "local_stone":     ("#dcc6a0", "#c1a982", "#b59c74"),
    "glass_and_stone": ("#d8cbb2", "#bfb096", "#ad9d80"),
    "metal_cladding":  ("#c6ccd3", "#a7afb9", "#97a0ab"),
}
GLASS, GLASS_DARK, FRAME = "#9cc0d6", "#7ea6bf", "#5d6b75"
INK = "#4a443c"


def _f(v: float) -> str:
    return f"{v:.1f}"


class _Iso:
    """Isometric projection fitted to the view box."""

    def __init__(self, pts3d: list[tuple[float, float, float]]):
        raw = [self._raw(*p) for p in pts3d]
        xs, ys = [p[0] for p in raw], [p[1] for p in raw]
        w, h = max(xs) - min(xs) or 1, max(ys) - min(ys) or 1
        self.s = min((VIEW_W - 2 * MARGIN) / w, (VIEW_H - 2 * MARGIN - LABEL_H) / h)
        self.ox = MARGIN - min(xs) * self.s + ((VIEW_W - 2 * MARGIN) - w * self.s) / 2
        self.oy = MARGIN - min(ys) * self.s + ((VIEW_H - 2 * MARGIN - LABEL_H) - h * self.s) / 2
        self.out: list[str] = []

    @staticmethod
    def _raw(x, y, z):
        return (x - y) * C30, (x + y) * S30 - z

    def p(self, x, y, z) -> str:
        rx, ry = self._raw(x, y, z)
        return f"{_f(self.ox + rx * self.s)},{_f(self.oy + ry * self.s)}"

    def poly(self, pts, fill, stroke=INK, sw=1.0, opacity=1.0):
        self.out.append(f'<polygon points="{" ".join(self.p(*q) for q in pts)}" fill="{fill}" stroke="{stroke}" '
                        f'stroke-width="{sw}" stroke-linejoin="round" fill-opacity="{opacity}"/>')

    def line(self, a, b, stroke=INK, sw=1.0, opacity=1.0):
        (x1, y1), (x2, y2) = (map(float, self.p(*a).split(","))), (map(float, self.p(*b).split(",")))
        self.out.append(f'<line x1="{_f(x1)}" y1="{_f(y1)}" x2="{_f(x2)}" y2="{_f(y2)}" stroke="{stroke}" '
                        f'stroke-width="{sw}" stroke-opacity="{opacity}"/>')

    def box(self, x, y, z, dx, dy, dz, top, side_x, side_y):
        """Solid box: draws the three faces visible from the viewer (top, +x, +y)."""
        x1, y1, z1 = x + dx, y + dy, z + dz
        self.poly([(x, y1, z), (x1, y1, z), (x1, y1, z1), (x, y1, z1)], side_y, sw=0.8)
        self.poly([(x1, y, z), (x1, y1, z), (x1, y1, z1), (x1, y, z1)], side_x, sw=0.8)
        self.poly([(x, y, z1), (x1, y, z1), (x1, y1, z1), (x, y1, z1)], top, sw=0.8)


def _wrap(body: list[str], title: str, caption: str) -> str:
    t, c = html.escape(title), html.escape(caption)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {VIEW_W} {VIEW_H}" role="img" aria-label="{t}" '
            f'font-family="system-ui, Segoe UI, sans-serif">'
            f'<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#eef4f8"/>'
            f'<stop offset="1" stop-color="#fbfaf7"/></linearGradient></defs>'
            f'<rect width="{VIEW_W}" height="{VIEW_H}" fill="url(#sky)"/>'
            + "".join(body)
            + f'<text x="{VIEW_W/2}" y="{VIEW_H-30}" text-anchor="middle" font-size="16" font-weight="700" fill="#2b2722">{t}</text>'
            f'<text x="{VIEW_W/2}" y="{VIEW_H-12}" text-anchor="middle" font-size="11.5" fill="#6b645a">{c}</text></svg>')


# ---------------------------------------------------------------- building
def building_svg(L, W, floors, storey, facade="plaster_paint", open_frac=0.2, structure="rc",
                 building_type="building", title="", caption="") -> str:
    Ht = floors * storey
    g = max(L, W) * 0.18
    ridge = W * 0.12 if structure == "steel" else 0
    iso = _Iso([(-g, -g, 0), (L + g, W + g, 0), (0, 0, Ht + ridge), (L, W, Ht + ridge)])
    light, dark, tex = FACADE.get(facade, FACADE["plaster_paint"])

    # site and entrance path
    iso.poly([(-g, -g, 0), (L + g, -g, 0), (L + g, W + g, 0), (-g, W + g, 0)], "#d6e6c8", "#b9cfa6")
    iso.poly([(L * 0.4, W, 0), (L * 0.4 + 1.6, W, 0), (L * 0.4 + 1.6, W + g, 0), (L * 0.4, W + g, 0)], "#e9e2d4", "#d5ccba")

    # main volume: the two faces nearest the viewer (+y and +x) and the roof
    iso.poly([(0, W, 0), (L, W, 0), (L, W, Ht), (0, W, Ht)], light, sw=1.4)
    iso.poly([(L, W, 0), (L, 0, 0), (L, 0, Ht), (L, W, Ht)], dark, sw=1.4)

    # facade texture: stone courses or metal ribs
    if tex and facade != "metal_cladding":
        step = max(0.6, Ht / 40)
        z = step
        while z < Ht:
            iso.line((0, W, z), (L, W, z), tex, 0.6, 0.7)
            iso.line((L, W, z), (L, 0, z), tex, 0.6, 0.7)
            z += step
    elif tex:
        step = max(0.9, (L + W) / 70)
        x = step
        while x < L:
            iso.line((x, W, 0), (x, W, Ht), tex, 0.6, 0.8)
            x += step
        y = step
        while y < W:
            iso.line((L, y, 0), (L, y, Ht), tex, 0.6, 0.8)
            y += step

    # floor slab lines
    for f in range(1, floors):
        z = f * storey
        iso.line((0, W, z), (L, W, z), INK, 1.6, 0.55)
        iso.line((L, W, z), (L, 0, z), INK, 1.6, 0.55)

    def opening(face, a0, a1, z0, z1, fill=GLASS):
        if face == "front":
            pts = [(a0, W, z0), (a1, W, z0), (a1, W, z1), (a0, W, z1)]
        else:
            pts = [(L, W - a0, z0), (L, W - a1, z0), (L, W - a1, z1), (L, W - a0, z1)]
        iso.poly(pts, fill, FRAME, 1.0)

    if structure == "steel":
        dw, dh = (0.9, 2.0) if building_type == "shed" else (min(4.5, L * 0.3), min(4.5, Ht * 0.6))
        opening("front", L * 0.5 - dw / 2, L * 0.5 + dw / 2, 0, dh, "#9aa3ad")
        z = 0.4
        while z < dh:
            iso.line((L * 0.5 - dw / 2, W, z), (L * 0.5 + dw / 2, W, z), "#7d8792", 0.6)
            z += 0.4
        if building_type != "shed":
            opening("front", L * 0.1, L * 0.9, Ht - 1.0, Ht - 0.4, GLASS)       # high-level glazing strip
        # gable roof in sheeting
        iso.poly([(0, W, Ht), (L, W, Ht), (L, W / 2, Ht + ridge), (0, W / 2, Ht + ridge)], "#b3bac3", sw=1.2)
        iso.poly([(L, W, Ht), (L, 0, Ht), (L, W / 2, Ht + ridge)], "#9ea6b0", sw=1.2)
    else:
        glass_facade = facade == "glass_and_stone"
        for face, length in (("front", L), ("side", W)):
            bays = max(1, round(length / 3.2))
            bay = length / bays
            for f in range(floors):
                z0 = f * storey
                store_front = building_type == "retail" and f == 0
                ww, wh = (0.82, 0.72) if glass_facade or store_front else (0.42, 0.48)
                for i in range(bays):
                    cx = (i + 0.5) * bay
                    if face == "front" and f == 0 and i == bays // 2 and not store_front:
                        opening(face, cx - 0.6, cx + 0.6, 0, min(2.4, storey * 0.8), "#8a6a4c")   # entrance door
                        continue
                    w, h = bay * ww, storey * wh
                    bottom = z0 + (storey * 0.12 if store_front else storey * 0.32)
                    opening(face, cx - w / 2, cx + w / 2, bottom, bottom + h)
        # flat roof with parapet
        iso.poly([(0, 0, Ht), (L, 0, Ht), (L, W, Ht), (0, W, Ht)], "#c9c2b6", sw=1.4)
        p = 0.35
        iso.poly([(p, p, Ht), (L - p, p, Ht), (L - p, W - p, Ht), (p, W - p, Ht)], "#b7afa1", "#a39a8b", 0.8)

    # two trees on the front corners of the site, clear of the building
    r = min(1.2, g * 0.4)
    for tx, ty in ((-g * 0.6, W + g * 0.6), (L + g * 0.6, -g * 0.6)):
        iso.box(tx - 0.12, ty - 0.12, 0, 0.24, 0.24, r * 1.6, "#8b6b4a", "#7a5c3e", "#8b6b4a")
        iso.box(tx - r, ty - r, r * 1.6, 2 * r, 2 * r, r * 1.8, "#9cc48a", "#7fa96e", "#8db87b")
    return _wrap(iso.out, title, caption)


# ---------------------------------------------------------------- room
def room_svg(L, W, H, room_type="living_room", window_m2=1.44, quality="standard", title="", caption="") -> str:
    t = 0.15
    iso = _Iso([(-t, -t, 0), (L, W, 0), (-t, -t, H), (L, 0, H), (0, W, H)])
    wet = room_type in ("bathroom", "kitchen")
    floor_col = {"premium": "#ece7df", "economy": "#d3cabd"}.get(quality, "#e2d6c3" if not wet else "#e4e1dc")
    grid_col = "#c9bca6" if not wet else "#c8c4bd"

    # floor with tile grid
    iso.poly([(0, 0, 0), (L, 0, 0), (L, W, 0), (0, W, 0)], floor_col, sw=1.2)
    tile = max(0.6, max(L, W) / 30)
    x = tile
    while x < L:
        iso.line((x, 0, 0), (x, W, 0), grid_col, 0.6)
        x += tile
    y = tile
    while y < W:
        iso.line((0, y, 0), (L, y, 0), grid_col, 0.6)
        y += tile

    # back walls (seen from inside) + cut edges
    wall_a, wall_b = ("#f4efe7", "#e9e2d7") if room_type != "bathroom" else ("#eef1f2", "#e1e6e8")
    iso.poly([(0, 0, 0), (L, 0, 0), (L, 0, H), (0, 0, H)], wall_a, sw=1.2)
    iso.poly([(0, 0, 0), (0, W, 0), (0, W, H), (0, 0, H)], wall_b, sw=1.2)
    if room_type == "bathroom":                       # full-height wall tiles
        z = 0.3
        while z < H:
            iso.line((0, 0, z), (L, 0, z), "#c3cbd0", 0.5)
            iso.line((0, 0, z), (0, W, z), "#c3cbd0", 0.5)
            z += 0.3
    if room_type == "kitchen":                        # backsplash band
        iso.poly([(0, 0, 0.9), (L * 0.75, 0, 0.9), (L * 0.75, 0, 1.5), (0, 0, 1.5)], "#dfe7ea", "#b9c4c9", 0.6)
    iso.poly([(0, -t, H), (L, -t, H), (L, 0, H), (0, 0, H)], "#b9ae9e", sw=0.8)
    iso.poly([(L, -t, 0), (L, 0, 0), (L, 0, H), (L, -t, H)], "#a99d8c", sw=0.8)
    iso.poly([(-t, -t, H), (0, -t, H), (0, W, H), (-t, W, H)], "#b9ae9e", sw=0.8)
    iso.poly([(-t, W, 0), (0, W, 0), (0, W, H), (-t, W, H)], "#a99d8c", sw=0.8)

    # window on wall A, door on wall B
    ww = min(L * 0.45, max(0.6, math.sqrt(window_m2 * 1.3)))
    wh = min(H * 0.55, window_m2 / ww)
    wz = 1.6 if room_type == "bathroom" else 0.9
    wx = L * 0.55
    iso.poly([(wx - ww / 2, 0, wz), (wx + ww / 2, 0, wz), (wx + ww / 2, 0, wz + wh), (wx - ww / 2, 0, wz + wh)], GLASS, FRAME, 1.4)
    iso.line((wx, 0, wz), (wx, 0, wz + wh), FRAME, 1.0)
    dy = min(W * 0.75, W - 1.0)
    iso.poly([(0, dy, 0), (0, dy + 0.9, 0), (0, dy + 0.9, 2.1), (0, dy, 2.1)], "#a47b52", "#6e5034", 1.2)

    # furniture, scaled to fit the room, drawn back-to-front
    k = min(1.0, min(L, W) / 3.0)
    items: list[tuple] = []
    if room_type == "bedroom":
        items += [(0.05, W * 0.15, 0, 2.0 * k, 1.6 * k, 0.45, "#efeaf3", "#cfc6d8", "#ddd5e6"),
                  (0.05, W * 0.15, 0.45, 0.25, 1.6 * k, 0.5, "#8a6a4c", "#6e5034", "#7b5c40"),
                  (0.05, W * 0.15 + 1.65 * k, 0, 0.45, 0.45, 0.5, "#a47b52", "#8a6440", "#966f48")]
    elif room_type == "living_room":
        items += [(L * 0.2, 0.05, 0, 2.2 * k, 0.9 * k, 0.45, "#7f93a6", "#667b8f", "#73879b"),
                  (L * 0.2, 0.05, 0.45, 2.2 * k, 0.22, 0.4, "#7f93a6", "#667b8f", "#73879b"),
                  (L * 0.25, 1.4 * k, 0, 1.0 * k, 0.6 * k, 0.4, "#a47b52", "#8a6440", "#966f48")]
    elif room_type == "kitchen":
        items += [(0, 0, 0, L * 0.75, 0.6, 0.9, "#e9e6e1", "#c9c4bc", "#d9d4cc"),
                  (L * 0.35, W * 0.45, 0, 1.2 * k, 0.8 * k, 0.75, "#a47b52", "#8a6440", "#966f48")]
    elif room_type == "bathroom":
        items += [(0.1, 0, 0, 0.8 * k, 0.5, 0.85, "#f2f2f0", "#d0d0cc", "#e2e2de"),
                  (L - 0.9 * k, 0, 0, 0.9 * k, 0.9 * k, 0.08, "#dfe7ea", "#c3ccd0", "#d0d8dc"),
                  (0.0, W * 0.45, 0, 0.6, 0.4, 0.42, "#f7f7f5", "#d6d6d2", "#e7e7e3")]
    elif room_type == "office_room":
        items += [(L * 0.3, 0.1, 0, 1.4 * k, 0.7 * k, 0.75, "#b08a64", "#8f6c4a", "#a07d58"),
                  (L * 0.3 + 0.5 * k, 0.9 * k, 0, 0.5, 0.5, 0.5, "#4f5a66", "#3f4852", "#47515c")]
    else:  # shop
        items += [(L * 0.25, W * 0.35, 0, 2.0 * k, 0.6, 1.0, "#e9e6e1", "#c9c4bc", "#d9d4cc"),
                  (0, 0.4, 0, 0.4, W * 0.6, 2.0, "#a47b52", "#8a6440", "#966f48")]
    for it in sorted(items, key=lambda b: b[0] + b[1]):
        iso.box(*it)
    return _wrap(iso.out, title, caption)


# ---------------------------------------------------------------- entry point
def render_svg(project) -> str | None:
    """Pick the right visual for the project, or None if there is nothing to draw."""
    if project.room:
        r = project.room
        return room_svg(r["length_m"], r["width_m"], r["height_m"], r["room_type"], r["window_m2"], project.quality,
                        title=f"{r['room_type'].replace('_', ' ').title()} - {r['area_m2']:.0f} m2",
                        caption=f"{r['length_m']:.1f} x {r['width_m']:.1f} m, {r['height_m']} m high, "
                                f"{project.quality} finishes - concept visual from the estimate, not a construction drawing")
    if project.concept:
        c = project.concept
        return building_svg(c["length_m"], c["width_m"], c["floors_used"], c["storey_m"], c["facade"], c["open_frac"],
                            c["structure"], c["building_type"],
                            title=f"{c['building_type'].replace('_', ' ').title()} - {c['gross_floor_area_m2']:.0f} m2",
                            caption=f"{c['floors_used']} floor(s), {c['length_m']:.1f} x {c['width_m']:.1f} m, "
                                    f"{c['facade'].replace('_', ' ')} facade - concept visual from the estimate")
    # detailed take-off: infer the massing from the slabs and columns entered
    slabs = [e for e in project.elements if e.inputs.get("element_type") in ("slab", "hourdi_slab")]
    if not slabs:
        return None
    big = max(slabs, key=lambda e: e.inputs["length_m"] * e.inputs["width_m"])
    floors = sum(e.inputs["count"] for e in slabs)
    cols = [e for e in project.elements if e.inputs.get("element_type") == "column"]
    storey = max((e.inputs["depth_m"] for e in cols), default=3.0)
    L, W = big.inputs["length_m"], big.inputs["width_m"]
    return building_svg(L, W, floors, storey, title=project.name[:70],
                        caption=f"{floors} floor(s), {L:g} x {W:g} m, storey {storey:g} m - massing from the take-off")
