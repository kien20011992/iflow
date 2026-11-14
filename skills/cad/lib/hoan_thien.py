"""Floor finish plan and reflected ceiling plan of one floor, from the number
table's `finishes` part (references/khau/hoan-thien.md).

`kiem` checks that part, `gan` gives every room its floor code, ceiling code
and ceiling height, and `ve_lat_san` / `ve_tran` draw the two sheets onto a
`Lenh`. Codes, materials, tile sizes and heights come from the table; what it
leaves open takes a default named in MAC_DINH, and each default used is listed
in what the drawing functions return, for the handover.
"""
import math

import build_mau  # noqa: F401  (puts scripts/ on the path, as for a project's build.py)
from bang_so import Floor, resolve
from hinh import Cells, area, bbox, inside, room_outline
from ky_hieu import Stair, _arrow, cao_do, cao_do_size, duong_cat, free_spot, gieng_troi, hop_ky_thuat, \
    lan_can, thang
from lenh import text_width
from mat_bang import box, cot, grow, hang_kich_thuoc, overlaps, segment_hits, tieu_de, truc, tuong, \
    tuong_giai_doan, ve_o_cua
from mat_cat import DEFAULTS as KET_CAU
from params_check import ROOM_USES, SOURCES

PATTERNS = ("tile", "plank", "lines", "dots", "sand", "none")
MODULE_LEN = {"tile": 2, "plank": 2, "lines": 1}
# Defaults for what the table leaves open; the craft file names each one.
MAC_DINH = {
    "module": {"tile": [600, 600], "plank": [1200, 190], "lines": [150]},
    "drop": {"wet": 50, "outdoor": 50},   # mm below the floor's level
    "slope": "i=1%",                      # fall toward the drain
    "drain_inset": 400,                   # mm from the room's corner
    "ceiling_gap": 100, "ceiling_round": 50, "wet_lower": 300,
    "curtain_slot": 200, "curtain_uses": ("private", "shared"),
    "access_hatch": 600, "access_uses": ("wet",),
}
DOT_PAPER, SAND_PAPER = 2.0, 0.8  # mm on paper between dots


# ---- the table ---------------------------------------------------------------

def kiem(d):
    """Errors in the table's `finishes` part, each "path: what is wrong"."""
    errs = []
    fin = d.get("finishes")
    if not isinstance(fin, dict):
        return ["finishes: thiếu bảng mã hoàn thiện (quyết định ở trạm vật liệu)"]
    levels = {lv["name"]: lv for lv in d["levels"]}
    for fam in ("floor", "ceiling"):
        codes = fin.get(fam)
        if not isinstance(codes, dict) or not codes:
            errs.append(f"finishes.{fam}: cần ít nhất một mã")
            continue
        claimed = {}
        for code, c in codes.items():
            p = f"finishes.{fam}.{code}"
            if not isinstance(c, dict):
                errs.append(f"{p}: phải là một bảng")
                continue
            if not (isinstance(c.get("what"), str) and c["what"]):
                errs.append(f"{p}.what: thiếu tên vật liệu")
            pat = c.get("pattern")
            if pat not in PATTERNS:
                errs.append(f"{p}.pattern: {pat!r} không thuộc {', '.join(PATTERNS)}")
            mod = c.get("module")
            if mod is not None and not (isinstance(mod, list) and len(mod) == MODULE_LEN.get(pat, -1)
                                        and all(isinstance(v, int) and v > 0 for v in mod)):
                errs.append(f"{p}.module: {mod!r} không hợp với mẫu {pat!r}")
            for u in c.get("uses", []):
                if u not in ROOM_USES:
                    errs.append(f"{p}.uses: {u!r} không phải công năng phòng")
                elif u in claimed:
                    errs.append(f"{p}.uses: {u!r} đã thuộc mã {claimed[u]}")
                else:
                    claimed[u] = code
            if "by" in c and c["by"] not in SOURCES:
                errs.append(f"{p}.by: {c['by']!r} không thuộc {', '.join(SOURCES)}")
    floors = {}
    for i, e in enumerate(fin.get("rooms", [])):
        p = f"finishes.rooms[{i}]"
        lv = levels.get(e.get("level"))
        if lv is None:
            errs.append(f"{p}.level: không có tầng {e.get('level')!r}")
            continue
        if e["level"] not in floors:
            floors[e["level"]] = {r["id"] for r in Floor(d, e["level"]).rooms}
        ids = e.get("rooms", [e.get("room")] if "room" in e else [])
        if not ids:
            errs.append(f"{p}: cần room hay rooms")
        errs += [f"{p}: tầng {e['level']} không có phòng {r!r}" for r in ids if r not in floors[e["level"]]]
        for fam in ("floor", "ceiling"):
            if fam in e and e[fam] not in fin.get(fam, {}):
                errs.append(f"{p}.{fam}: không có mã {e[fam]!r} trong finishes.{fam}")
        top = lv["height"] - _ket_cau(d)[0]  # the underside of the slab above
        h = e.get("ceiling_height")
        if h is not None and not (isinstance(h, int) and 0 < h < top):
            errs.append(f"{p}.ceiling_height: {h!r} phải dưới đáy sàn trên ({top})")
        st = e.get("step")
        if st is not None:
            ok = isinstance(st, dict) and all(isinstance(st.get(k), int) and st[k] > 0 for k in ("inset", "rise"))
            if not ok:
                errs.append(f"{p}.step: cần inset và rise là milimét dương")
            elif h is not None and h + st["rise"] >= top:
                errs.append(f"{p}.step.rise: trần giữa {h + st['rise']} chạm đáy sàn trên ({top})")
        if "drop" in e and not (isinstance(e["drop"], int) and e["drop"] >= 0):
            errs.append(f"{p}.drop: phải là milimét không âm")
        if "by" in e and e["by"] not in SOURCES:
            errs.append(f"{p}.by: {e['by']!r} không thuộc {', '.join(SOURCES)}")
    return errs


def _ket_cau(d):
    s = d.get("structure", {})
    slab = s.get("slab", {}).get("value", KET_CAU["slab"])
    beam = s.get("beam", {}).get("value", KET_CAU["beam"])
    return slab, beam[1]


def tran_mac_dinh(d, level):
    """Flat ceiling height under the lowest beam: the floor height less slab,
    beam and the gap, rounded down."""
    lv = next(x for x in d["levels"] if x["name"] == level)
    slab, beam = _ket_cau(d)
    r = MAC_DINH["ceiling_round"]
    return (lv["height"] - slab - beam - MAC_DINH["ceiling_gap"]) // r * r


def gan(d, f):
    """{room id: {floor, ceiling, ceiling_height, step, drop}} for floor `f`,
    and the notes saying which value came from where when not from the table."""
    fin = d["finishes"]
    by_use = {fam: {u: c for c, x in fin[fam].items() for u in x.get("uses", [])} for fam in ("floor", "ceiling")}
    explicit = {}
    for e in fin.get("rooms", []):
        if e["level"] == f.level:
            for rid in e.get("rooms", [e.get("room")]):
                explicit.setdefault(rid, {}).update({k: v for k, v in e.items() if k not in ("level", "room", "rooms")})
    out, notes, by_rule = {}, [], {}
    flat = tran_mac_dinh(d, f.level)
    for r in f.rooms:
        x = explicit.get(r["id"], {})
        a = {fam: x.get(fam, by_use[fam].get(r["use"])) for fam in ("floor", "ceiling")}
        for fam in ("floor", "ceiling"):
            if fam not in x and a[fam]:
                by_rule.setdefault(a[fam], []).append(r["name"])
        a["step"], a["cove"] = x.get("step"), x.get("cove")
        a["drop"] = x.get("drop", MAC_DINH["drop"].get(r["use"], 0))
        a["ceiling_height"] = x.get("ceiling_height")
        out[r["id"]] = a
    dry = [a["ceiling_height"] or flat for rid, a in out.items()
           if next(r for r in f.rooms if r["id"] == rid)["use"] != "wet"]
    for r in f.rooms:
        a = out[r["id"]]
        if a["ceiling_height"] is None:
            h = (min(dry + [flat]) - MAC_DINH["wet_lower"]) if r["use"] == "wet" else flat
            a["ceiling_height"] = h
            notes.append(f"{f.level} {r['name']}: trần +{h / 1000:.3f} theo mặc định")
    notes[:0] = [f"{f.level}: {code} theo công năng phòng: {', '.join(names)}" for code, names in by_rule.items()]
    return out, notes


# ---- the plan under the marks ------------------------------------------------

def _nen(L, d, level, origin, f):
    """Walls, columns, openings, stairs, voids, railings and shafts: the plan
    under the finish marks, without names, tags or furniture. Returns the
    obstacles later text avoids and, apart, the stair footprints a tag may
    cover when nothing else is free (the code of a stair room sits on it)."""
    L.origin = origin
    m = Cells(f)
    todo = [f"{level}: tường xiên {w.id}" for w in m.skipped]
    loops = m.loops(m.wall_cells())
    tuong(L, loops)
    tuong_giai_doan(L, f.other_walls)
    cot(L, f.columns)
    obstacles = []
    for op in f.openings:
        got, why = ve_o_cua(L, op)
        obstacles += got
        if why:
            todo.append(f"{level}: {why}")
    for sec in d.get("sections", []):
        path = [resolve(p, d["grid"]) for p in sec["path"]]
        if all(a[0] == b[0] or a[1] == b[1] for a, b in zip(path, path[1:])):
            obstacles += duong_cat(L, sec, path)
    arrivals = [st for lv in d["levels"] if lv["name"] != level
                for st in Floor(d, lv["name"]).stairs if st["up_to"] == level]
    soft = []
    for st, role in build_mau.stair_roles(f.stairs, arrivals):
        stair = Stair(st, d["types"])
        if stair.supported:
            soft += thang(L, stair, role)
        else:
            todo.append(f"{level}: thang {st['id']} ({stair.kind}) chưa vẽ")
    for v in f.voids:
        obstacles += gieng_troi(L, v)
    for rl in f.railings:
        obstacles += lan_can(L, rl)
    for sh in f.shafts:
        obstacles += hop_ky_thuat(L, sh)
    rooms = {}
    for r in f.rooms:
        info = room_outline(m, r["at"])
        if info is None:
            todo.append(f"{level}: phòng {r['name']} không khép kín, chưa tô")
        else:
            rooms[r["id"]] = (r, info)
    return loops, rooms, obstacles + soft, soft, todo


def _vien(L, d, level, pts, obstacles, title):
    """Grid dimensions and overall size below and left, grid rings, the title.
    `pts`: every point of walls and rooms, so rows clear balconies too."""
    X0, Y0, X1, Y1 = bbox(pts)
    first, gap = L.size("first_dim"), L.size("dim_gap")
    grid = d["grid"]
    rows = {"bottom": Y0 - first, "left": X0 - first}
    for side, face, axis in (("bottom", Y0, "x"), ("left", X0, "y")):
        lines = sorted(grid[axis].values())
        at = rows[side]
        if len(lines) > 1:
            obstacles += hang_kich_thuoc(L, axis, lines, at, face, obstacles)
            at -= gap
        ends = [X0, X1] if axis == "x" else [Y0, Y1]
        obstacles += hang_kich_thuoc(L, axis, ends, at, face, obstacles)
        rows[side] = at - gap
    r = L.size("grid_circle") / 2
    y_ring = (rows["bottom"] - r, Y1 + gap + r)
    x_ring = (rows["left"] - r, X1 + gap + r)
    truc(L, grid, x_ring, y_ring)
    ty = y_ring[0] - r - 2 * L.size("title")
    obstacles.append(tieu_de(L, ((X0 + X1) / 2, ty), title.format(
        name=build_mau.level_title(d, level), scale=d["project"]["scale"])))
    return x_ring[0] - r, ty - L.size("title"), x_ring[1] + r, y_ring[1] + r


def _bang(L, x0, y_top, title, cols, rows, notes=()):
    """A legend drawn with lines and one MTEXT per line of text: `cols` is
    [(header, width in paper mm)], `rows` lists of cell texts, `notes` lines
    spanning the whole width. Returns its box."""
    s, h = L.scale, L.size("text")
    m = L.size("margin")
    widths = [w * s for _, w in cols]
    W = sum(widths)

    def wrap(text, w):
        n = max(1, int((w - 2 * m) / (0.95 * h)))  # rendered fonts run wider than the 0.7 the checks assume
        out, cur = [], ""
        for word in str(text).split():
            if cur and len(cur) + 1 + len(word) > n:
                out.append(cur)
                cur = word
            else:
                cur = f"{cur} {word}".strip()
        return out + [cur] if cur else out or [""]
    L.mtext((x0, y_top + 1.2 * L.size("room")), title, L.size("room"), "A-TEXT", attach=4)
    y = y_top
    body = [[c for c, _ in cols]] + rows
    for row in body + [[n] for n in notes]:
        cells = [wrap(t, w if len(row) > 1 else W) for t, w in zip(row, widths)]
        rh = max(len(c) for c in cells) * 1.4 * h + 2 * m
        x = x0
        for k, lines in enumerate(cells):
            for j, line in enumerate(lines):
                L.mtext((x + m, y - m - (j + 0.5) * 1.4 * h), line, h, "A-TEXT", attach=4)
            x += widths[k] if len(row) > 1 else W
        if len(row) > 1:
            xs = [x0]
            for w in widths:
                xs.append(xs[-1] + w)
            for xv in xs:
                L.line((xv, y), (xv, y - rh), "A-ANNO")
        else:
            L.line((x0, y), (x0, y - rh), "A-ANNO")
            L.line((x0 + W, y), (x0 + W, y - rh), "A-ANNO")
        L.line((x0, y), (x0 + W, y), "A-ANNO")
        y -= rh
    L.line((x0, y), (x0 + W, y), "A-ANNO")
    return (x0, y, x0 + W, y_top + 2 * L.size("room"))


# ---- patterns and tags --------------------------------------------------------

def _mau(L, c, outline, room_centre):
    """Hatch the room outline just drawn ({last}) with the code's pattern, on A-PATT.
    Joints are set out from the room's centre; planks and long tiles run along
    the room's long side. Returns the module used and whether it was the default."""
    pat = c["pattern"]
    if pat == "none":
        return None, False
    x0, y0, x1, y1 = bbox(outline)
    turn = 90 if (y1 - y0) > (x1 - x0) else 0
    mod = c.get("module") or MAC_DINH["module"].get(pat)
    if pat == "tile":
        a, b = mod
        name, text = f"VIEN{a}X{b}", f"*VIEN{a}X{b}\n0, 0,0, 0,{b}\n90, 0,0, 0,{a}"
    elif pat == "plank":
        a, b = mod
        name, text = f"VAN{a}X{b}", f"*VAN{a}X{b}\n0, 0,0, 0,{b}\n90, 0,0, {b},{a // 2}, {b},-{b}"
    elif pat == "lines":
        name, text = f"THANH{mod[0]}", f"*THANH{mod[0]}\n0, 0,0, 0,{mod[0]}"
    else:  # dots or sand: staggered dots, coarse or fine
        g = round((DOT_PAPER if pat == "dots" else SAND_PAPER) * L.scale)
        name, text = f"CHAM{g}", f"*CHAM{g}\n0, 0,0, {g // 2},{g}, 0,-{g}"
        mod, turn = None, 0
    L.c("hatch", handles=["{last}"], pattern=name, patternText=text, scale=1, angle=turn,
        origin=L.p(room_centre))
    L.c("properties.set", handles=["{last}"], layer="A-PATT")
    return mod, mod is not None and not c.get("module")


def _cho(outline, w, h, obstacles, start, step):
    """The free w x h spot nearest `start` on a lattice of `step` inside the outline."""
    x0, y0, x1, y1 = bbox(outline)
    cands = [(x0 + w / 2 + i * step, y0 + h / 2 + j * step)
             for i in range(int((x1 - x0 - w) // step) + 1) for j in range(int((y1 - y0 - h) // step) + 1)]
    for p in sorted(cands, key=lambda q: math.dist(q, start)):
        b = box(p[0], p[1], w, h)
        if all(inside(v, outline) for v in b) and not any(overlaps(b, o) for o in obstacles):
            return p
    return None


def _nhan(L, room, info, lines, obstacles, soft=()):
    """A tag: the lines of text in a box masked from the hatch, the first line
    the code, placed in the room clear of what is drawn — level, else turned
    along a narrow room, else over a stair, else all again in the small text
    the stair numbers use. Returns its box or None."""
    hard = [o for o in obstacles if not any(o is s_ for s_ in soft)]
    for k_h in (1.0, 0.72):
        h, m = L.size("text") * k_h, L.size("margin") * k_h
        w = max(text_width(t, h) for t in lines) + 2 * m
        ht = len(lines) * 1.4 * h + m
        for obs, turned in ((obstacles, False), (obstacles, True), (hard, False), (hard, True)):
            bw, bh = (ht, w) if turned else (w, ht)
            spot = _cho(info["outline"], bw + m, bh + m, obs, room["at"], L.size("text"))
            if spot is not None:
                break
        if spot is not None:
            break
    else:
        return None
    b = box(spot[0], spot[1], bw, bh)
    L.layer("A-ANNO")
    L.c("wipeout", points=[L.p(q) for q in b])
    L.pline(b, "A-ANNO")
    for j, t in enumerate(lines):
        k = ht / 2 - m / 2 - (j + 0.5) * 1.4 * h  # from the block's middle toward its top
        if turned:
            L.mtext((spot[0] - k, spot[1]), t, h, "A-ANNO", rotation=90)
        else:
            L.mtext((spot[0], spot[1] + k), t, h, "A-ANNO")
    obstacles.append(grow(b, m))
    return b


def _cao_do(L, info, room, z, obstacles):
    w, h = cao_do_size(L, z)
    spot = free_spot(info, w, h, obstacles, room["at"])
    if spot is None:
        return False
    s = L.size("text")
    obstacles += cao_do(L, (spot[0] - (w - s) / 2 + 0.6 * s, spot[1] - 1.1 * s), z)
    return True


def _phieu(L, f, room, info, obstacles):
    """The floor drain at the corner furthest from the room's doors, and an
    arrow with the fall toward it from a clear point of the room. Returns
    (drain drawn, arrow drawn)."""
    doors = [op.hinge_point for op in f.openings if op.kind in ("door", "shutter", "opening")]
    poly, k = info["outline"], MAC_DINH["drain_inset"]
    cands = []
    for i, p in enumerate(poly):
        a, b = poly[i - 1], poly[(i + 1) % len(poly)]
        q = (p[0] + k * ((a[0] - p[0]) / (math.dist(a, p) or 1) + (b[0] - p[0]) / (math.dist(b, p) or 1)),
             p[1] + k * ((a[1] - p[1]) / (math.dist(a, p) or 1) + (b[1] - p[1]) / (math.dist(b, p) or 1)))
        if inside(q, poly) and not any(inside(q, o) for o in obstacles):
            cands.append(q)
    if not cands:
        return False, False
    q = max(cands, key=lambda c: min([math.dist(c, dp) for dp in doors] or [0]))
    r = L.size("text") * 0.6
    L.circle(q, r, "A-FLOR")
    L.line((q[0] - r, q[1]), (q[0] + r, q[1]), "A-FLOR")
    L.line((q[0], q[1] - r), (q[0], q[1] + r), "A-FLOR")
    obstacles.append(box(q[0], q[1], 2.4 * r, 2.4 * r))
    h = L.size("text")
    label = MAC_DINH["slope"]
    for a in sorted(info["centres"] + [room["at"]], key=lambda c: abs(math.dist(c, q) - 6 * h)):
        dist = math.dist(a, q)
        if not 4 * h <= dist <= 12 * h:
            continue
        end = (q[0] + (a[0] - q[0]) * 2.2 * r / dist, q[1] + (a[1] - q[1]) * 2.2 * r / dist)
        ux, uy = (a[0] - q[0]) / dist, (a[1] - q[1]) / dist
        side = abs(uy) * text_width(label, h) / 2 + abs(ux) * h / 2 + h / 2  # clear of the arrow, either way
        mid = ((a[0] + end[0]) / 2 - uy * side, (a[1] + end[1]) / 2 + ux * side)
        tb = box(mid[0], mid[1], text_width(label, h), h)
        if any(segment_hits(a, end, o) for o in obstacles) or not all(inside(v, poly) for v in tb) \
                or any(overlaps(grow(tb, h / 4), o) for o in obstacles):
            continue
        _arrow(L, a, end, "A-ANNO")
        L.mtext(mid, label, h, "A-ANNO")
        obstacles += [grow([a, end], h / 3), tb]
        return True, True
    return True, False


def _lui(poly, by):
    """The outline moved inward by `by` (an orthogonal, counter-clockwise loop),
    or None when it no longer fits."""
    n = len(poly)

    def off(i):
        a, b = poly[i % n], poly[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy)
        return (a[0] - dy / ln * by, a[1] + dx / ln * by), (dx, dy)
    out = []
    for i in range(n):
        (p1, d1), (p2, d2) = off(i - 1), off(i)
        den = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(den) < 1e-9:
            continue
        t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den
        out.append((p1[0] + t * d1[0], p1[1] + t * d1[1]))
    ok = len(out) >= 3 and area(out) > 0 and all(inside(p, poly) for p in out)
    return out if ok else None


def _hai_ben(op, rooms):
    """[(side, room id or None)] on the left (+1) and right (-1) of an opening's wall."""
    w, mid = op.wall, op.offset + op.width / 2
    out = []
    for s in (1, -1):
        p = w.at(mid, (w.hi + 100) if s > 0 else (w.lo - 100))
        out.append((s, next((k for k, (_, info) in rooms.items() if inside(p, info["outline"])), None)))
    return out


# ---- the two sheets -------------------------------------------------------------

def ve_lat_san(L, d, level, origin, floor=None):
    """Floor finish plan: each room hatched with its floor code's pattern, the
    code in a tag, lowered rooms with their level and a fall to the drain, and
    the legend of codes below. Returns (todo, extent)."""
    errs = kiem(d)
    if errs:
        raise ValueError("; ".join(errs))
    f = floor or Floor(d, level)
    loops, rooms, obstacles, soft, todo = _nen(L, d, level, origin, f)
    codes, notes = gan(d, f)
    fl = d["finishes"]["floor"]
    used = {}
    for rid, (r, info) in rooms.items():
        L.pline(info["outline"], "X-AREA")
        code = codes[rid]["floor"]
        if code is None:
            todo.append(f"{level}: {r['name']} chưa có mã sàn")
            continue
        x0, y0, x1, y1 = bbox(info["outline"])
        mod, dflt = _mau(L, fl[code], info["outline"], ((x0 + x1) / 2, (y0 + y1) / 2))
        used[code] = (mod, dflt)
    z = next(lv["elevation"] for lv in d["levels"] if lv["name"] == level)
    for rid, (r, info) in rooms.items():
        a = codes[rid]
        lines = [a["floor"]] + ([f"{(z - a['drop']) / 1000:+.3f}"] if a["drop"] else [])
        if a["floor"] and _nhan(L, r, info, lines, obstacles, soft) is None:
            todo.append(f"{level}: nhãn mã sàn của {r['name']} không có chỗ")
    halls = sorted(rooms.values(), key=lambda ri: (ri[0]["use"] != "circulation", -ri[1]["area"]))
    if halls and not _cao_do(L, halls[0][1], halls[0][0], z, obstacles):
        todo.append(f"{level}: cốt sàn không có chỗ")
    for rid, (r, info) in rooms.items():
        drop = codes[rid]["drop"]
        if drop:
            drain, arrow = _phieu(L, f, r, info, obstacles)
            if not drain:
                todo.append(f"{level}: phễu thu của {r['name']} không có chỗ")
            elif not arrow:
                todo.append(f"{level}: mũi tên dốc của {r['name']} không có chỗ")
            notes.append(f"{level} {r['name']}: hạ {drop}, dốc {MAC_DINH['slope']} về phễu (mặc định)")
    pts = [p for q in loops for p in q] + [p for _, i in rooms.values() for p in i["outline"]]
    ext = _vien(L, d, level, pts, obstacles, "MẶT BẰNG LÁT SÀN {name} - TL 1:{scale}")
    rows = []
    for code, c in fl.items():
        mod, dflt = used.get(code, (c.get("module"), False))
        size = "×".join(map(str, mod)) + (" (mặc định)" if dflt else "") if mod and c["pattern"] != "lines" else "-"
        rows.append([code, c["what"], size])
        if dflt:
            notes.append(f"{code}: khổ {size}")
    leg = _bang(L, ext[0], ext[1] - 2 * L.size("title"), "BẢNG MÃ VẬT LIỆU SÀN",
                [("MÃ", 20), ("VẬT LIỆU", 95), ("KHỔ VIÊN", 40)], rows,
                [f"Số dưới mã: cốt hoàn thiện của phòng hạ cốt (m). Vòng chữ thập: phễu thu; mũi tên "
                 f"{MAC_DINH['slope']}: dốc về phễu.", "Mẫu tô chia từ tâm phòng; ván gỗ lát theo chiều dài phòng."])
    return todo + [f"mặc định: {n}" for n in notes], (ext[0], leg[1], max(ext[2], leg[2]), ext[3])


def ve_tran(L, d, level, origin, floor=None):
    """Reflected ceiling plan: each room hatched with its ceiling code's
    pattern, a tag with the code and the finished ceiling height above the
    floor, steps and coves as hidden lines, curtain slots at windows of dry
    rooms, access hatches in wet rooms, the legend below. Returns (todo, extent)."""
    errs = kiem(d)
    if errs:
        raise ValueError("; ".join(errs))
    f = floor or Floor(d, level)
    loops, rooms, obstacles, soft, todo = _nen(L, d, level, origin, f)
    codes, notes = gan(d, f)
    cl = d["finishes"]["ceiling"]
    for rid, (r, info) in rooms.items():
        L.pline(info["outline"], "X-AREA")
        code = codes[rid]["ceiling"]
        if code is None:
            todo.append(f"{level}: {r['name']} chưa có mã trần")
            continue
        x0, y0, x1, y1 = bbox(info["outline"])
        _mau(L, cl[code], info["outline"], ((x0 + x1) / 2, (y0 + y1) / 2))
    # Steps and coves first: tags keep off their lines.
    thin = L.size("text") / 10
    for rid, (r, info) in rooms.items():
        st = codes[rid]["step"]
        if not st:
            continue
        inner = _lui(info["outline"], st["inset"])
        if inner is None:
            todo.append(f"{level}: giật cấp trần {r['name']} lùi {st['inset']} không lọt phòng")
            continue
        L.pline(inner, "A-OVHD")
        obstacles += [grow([a, b], thin) for a, b in zip(inner, inner[1:] + inner[:1])]
        cove = codes[rid]["cove"]
        if cove:
            outer = _lui(info["outline"], st["inset"] - cove)
            if outer:
                L.pline(outer, "A-OVHD")
                obstacles += [grow([a, b], thin) for a, b in zip(outer, outer[1:] + outer[:1])]
    # Curtain slots: a hidden line at the slot's width off the inner face, along each window of a dry room.
    slot = d["finishes"].get("curtain_slot", MAC_DINH["curtain_slot"])
    n_slot = 0
    for op in f.openings:
        if op.kind != "window":
            continue
        for s, rid in _hai_ben(op, rooms):
            if rid and rooms[rid][0]["use"] in MAC_DINH["curtain_uses"]:
                w = op.wall
                across = (w.hi + slot) if s > 0 else (w.lo - slot)
                a, b = w.at(op.offset - 100, across), w.at(op.offset + op.width + 100, across)
                L.line(a, b, "A-OVHD")
                obstacles.append(grow([a, b], thin))
                n_slot += 1
    # Tags with code and heights; access hatches in wet rooms.
    k = MAC_DINH["access_hatch"]
    for rid, (r, info) in rooms.items():
        a = codes[rid]
        if not a["ceiling"]:
            continue
        lines = [a["ceiling"], f"+{a['ceiling_height'] / 1000:.3f}"]
        if a["step"]:
            lines.append(f"+{(a['ceiling_height'] + a['step']['rise']) / 1000:.3f}")
        if _nhan(L, r, info, lines, obstacles, soft) is None:
            todo.append(f"{level}: nhãn trần của {r['name']} không có chỗ")
        if r["use"] in MAC_DINH["access_uses"]:
            spot = _cho(info["outline"], k + 200, k + 200, obstacles, r["at"], 100)
            if spot is None:
                todo.append(f"{level}: cửa thăm trần {r['name']} không có chỗ")
                continue
            sq = box(spot[0], spot[1], k, k)
            L.pline(sq, "A-OVHD")
            L.line(sq[0], sq[2], "A-OVHD")
            L.line(sq[1], sq[3], "A-OVHD")
            obstacles.append(grow(sq, 100))
    # Doors and windows taller than the ceiling of a room they open into: a question, not a choice.
    for op in f.openings:
        t = d["types"]["openings"][op.label]
        top = t.get("height", 0) + t.get("sill", 0)
        for _, rid in _hai_ben(op, rooms):
            if rid and top > codes[rid]["ceiling_height"]:
                todo.append(f"{level}: thắc mắc: {op.id} cao tới {top}, trên trần {codes[rid]['ceiling_height']} "
                            f"của {rooms[rid][0]['name']} — hạ cửa hay giật trần quanh cửa")
    pts = [p for q in loops for p in q] + [p for _, i in rooms.values() for p in i["outline"]]
    ext = _vien(L, d, level, pts, obstacles, "MẶT BẰNG TRẦN {name} - TL 1:{scale}")
    rows = [[code, c["what"]] for code, c in cl.items()]
    foot = ["Số dưới mã: cao độ hoàn thiện trần (CHT), tính từ mặt sàn hoàn thiện của tầng."]
    if n_slot:
        foot.append(f"Nét đứt cách mặt tường {slot} dọc cửa sổ: khe rèm.")
    if any(r["use"] in MAC_DINH["access_uses"] for r, _ in rooms.values()):
        foot.append(f"Ô {k}×{k} gạch chéo: cửa thăm trần.")
    if any(codes[rid]["step"] for rid in rooms):
        foot.append("Nét đứt khép kín trong phòng: mép giật cấp trần; số dưới cùng: cao độ phần giữa.")
    leg = _bang(L, ext[0], ext[1] - 2 * L.size("title"), "BẢNG MÃ VẬT LIỆU TRẦN",
                [("MÃ", 20), ("VẬT LIỆU", 135)], rows, foot)
    if n_slot:
        notes.append(f"{level}: {n_slot} khe rèm rộng {slot} (mặc định)")
    return todo + [f"mặc định: {n}" for n in notes], (ext[0], leg[1], max(ext[2], leg[2]), ext[3])


__all__ = ["kiem", "gan", "tran_mac_dinh", "ve_lat_san", "ve_tran", "MAC_DINH", "PATTERNS"]
