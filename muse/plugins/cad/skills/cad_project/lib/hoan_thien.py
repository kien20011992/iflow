"""Floor finish plan and reflected ceiling plan of one floor, from the number
table's `finishes` part (references/khau/hoan-thien.md).

`kiem` checks that part, `gan` gives every room its floor code, ceiling code
and ceiling height, and `ve_lat_san` / `ve_tran` draw the two sheets onto a
`Lenh`. Codes, materials, tile sizes and heights come from the table; what it
leaves open comes from the data by building type (du_lieu.lay, the craft file
names each key), and each default used is listed in what the drawing functions
return, for the handover.
"""
import math

import build_mau  # noqa: F401  (puts scripts/ on the path, as for a project's build.py)
import du_lieu
from bang_so import Floor
from hinh import Cells, area, bbox, inside, room_outline
from ky_hieu import _arrow
from lenh import text_width
from mat_bang import bang, box, grow, overlaps, segment_hits
import mat_cat
from params_check import ROOM_USES, SOURCES, by_ok

PATTERNS = ("tile", "plank", "lines", "dots", "sand", "none")
MODULE_LEN = {"tile": 2, "plank": 2, "lines": 1}
# Room uses each default applies to; the numbers come from du_lieu.lay.
DROP_USES, CURTAIN_USES, ACCESS_USES = ("wet", "outdoor"), ("private", "shared"), ("wet",)
DOT_PAPER, SAND_PAPER = 2.0, 0.8  # mm on paper between dots


# ---- the table ---------------------------------------------------------------

def kiem(d):
    """Errors in the table's `finishes` part, each "path: what is wrong"."""
    errs = []
    fin = d.get("finishes")
    if not isinstance(fin, dict):
        return ["finishes: thiếu bảng mã hoàn thiện (quyết định ở trạm 5)"]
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
            elif mod is None and pat in MODULE_LEN:  # the default module must hold this pattern
                try:
                    sizes = du_lieu.lay(d, "tile_sizes")
                except ValueError as e:
                    sizes = {}
                    errs.append(f"{p}.module: thiếu khổ, và {e}")
                dm = sizes.get(pat) if isinstance(sizes, dict) else None
                if sizes and not (isinstance(dm, list) and len(dm) == MODULE_LEN[pat]
                                  and all(isinstance(v, int) and v > 0 for v in dm)):
                    errs.append(f"{p}.module: thiếu khổ, và khổ mặc định (tile_sizes) không có mẫu {pat!r}")
            for u in c.get("uses", []):
                if u not in ROOM_USES:
                    errs.append(f"{p}.uses: {u!r} không phải công năng phòng")
                elif u in claimed:
                    errs.append(f"{p}.uses: {u!r} đã thuộc mã {claimed[u]}")
                else:
                    claimed[u] = code
            if "by" not in c:
                errs.append(f"{p}.by: thiếu by, ghi ai chốt mã này")
            elif not by_ok(c["by"]):
                errs.append(f"{p}.by: {c['by']!r} không thuộc {', '.join(SOURCES)}")
            elif c["by"] == "discipline" and not c.get("discipline"):
                errs.append(f"{p}.discipline: by: discipline cần tên bên làm bộ môn")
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
        h, st, top = e.get("ceiling_height"), e.get("step"), None
        if h is not None or st is not None or "beam" in e:
            try:
                top = lv["height"] - _ket_cau(d)[0]  # the underside of the slab above
            except ValueError:  # an existing slab not measured yet: the ceiling sheet asks for it
                pass
        if h is not None and not (isinstance(h, int) and 0 < h and (top is None or h < top)):
            errs.append(f"{p}.ceiling_height: {h!r} phải là milimét dương, dưới đáy sàn trên ({top})")
        if st is not None:
            ok = isinstance(st, dict) and all(isinstance(st.get(k), int) and st[k] > 0 for k in ("inset", "rise"))
            if not ok:
                errs.append(f"{p}.step: cần inset và rise là milimét dương")
            elif h is not None and top is not None and h + st["rise"] >= top:
                errs.append(f"{p}.step.rise: trần giữa {h + st['rise']} chạm đáy sàn trên ({top})")
        cv = e.get("cove")
        if cv is not None:
            if not (isinstance(cv, int) and not isinstance(cv, bool) and cv > 0):
                errs.append(f"{p}.cove: {cv!r} phải là milimét dương")
            elif st is None:
                errs.append(f"{p}.cove: khe hắt sáng cần step (giật cấp trần) đi kèm")
            elif isinstance(st, dict) and isinstance(st.get("inset"), int) and cv >= st["inset"]:
                errs.append(f"{p}.cove: {cv} phải nhỏ hơn step.inset ({st['inset']}), không thì ra ngoài phòng")
        if "drop" in e and not (isinstance(e["drop"], int) and e["drop"] >= 0):
            errs.append(f"{p}.drop: phải là milimét không âm")
        b = e.get("beam")
        if "beam" in e and not (isinstance(b, int) and not isinstance(b, bool) and b >= 0 and (top is None or b < top)):
            errs.append(f"{p}.beam: {b!r} phải là milimét không âm, dưới đáy sàn trên ({top}): "
                        "cao dầm thấp nhất trên phòng, 0 khi phòng không có dầm")
        if "drain" in e and not (isinstance(e["drain"], list) and len(e["drain"]) == 2
                                 and all(isinstance(v, (int, float)) for v in e["drain"])):
            errs.append(f"{p}.drain: cần [x, y] milimét của phễu đo được")
        if "by" not in e:
            errs.append(f"{p}.by: thiếu by, ghi ai chốt các số của dòng này")
        elif not by_ok(e["by"]):
            errs.append(f"{p}.by: {e['by']!r} không thuộc {', '.join(SOURCES)}")
        elif e["by"] == "discipline" and not e.get("discipline"):
            errs.append(f"{p}.discipline: by: discipline cần tên bên làm bộ môn")
    return errs


def _ket_cau(d, mac=None):
    return mat_cat.so(d, "slab", mac), mat_cat.so(d, "beam", mac)[1]


def tran_mac_dinh(d, level, mac=None, beam=None):
    """Flat ceiling height under the lowest beam: the floor height less slab,
    beam and the gap, rounded down. `beam` is the depth of the lowest beam over
    one room (0: none); without it, the building's beam from `structure`."""
    lv = next(x for x in d["levels"] if x["name"] == level)
    if d["project"]["work"] in du_lieu.CO_SAN and not du_lieu.ket_cau_do(d):
        raise ValueError(f"{level}: kết cấu có sẵn: trần phẳng cần bề dày sàn và cao dầm đo tại chỗ (structure, by của người đo), "
                         "hay ceiling_height đo được của từng phòng")
    slab = mat_cat.so(d, "slab", mac)
    beam = mat_cat.so(d, "beam", mac)[1] if beam is None else beam  # a room's own beam: the building's unread
    r = du_lieu.lay(d, "ceiling_round_down", mac)
    h = (lv["height"] - slab - beam - du_lieu.lay(d, "ceiling_service_gap", mac)) // r * r
    if h <= 0:
        raise ValueError(f"{level}: trần phẳng tính ra {h} mm: dầm {beam} quá sâu cho tầng cao {lv['height']}, "
                         "xem lại beam hay ghi ceiling_height của phòng")
    return h


def ke_qua_cua(f, outlines=None):
    """{room id: ids of the rooms its doors open onto}: each door's two sides,
    a hand past the wall faces, in the rooms' outlines ({id: outline}, traced
    here when the caller has none)."""
    if outlines is None:
        cells = Cells(f)
        outlines = {r["id"]: o["outline"] for r in f.rooms for o in [room_outline(cells, r["at"])] if o}
    out = {rid: set() for rid in outlines}
    for op in f.openings:
        if op.kind not in ("door", "opening"):
            continue
        c, n, reach = op.centre, op.wall.n, op.wall.t / 2 + 100
        sides = [next((rid for rid, o in outlines.items() if inside(p, o)), None)
                 for p in ((c[0] + n[0] * reach, c[1] + n[1] * reach), (c[0] - n[0] * reach, c[1] - n[1] * reach))]
        if None not in sides and sides[0] != sides[1]:
            out[sides[0]].add(sides[1])
            out[sides[1]].add(sides[0])
    return out


def gan(d, f, mac=None, tran=True, outlines=None):
    """{room id: {floor, ceiling, ceiling_height, step, drop}} for floor `f`,
    and the notes saying which value came from where when not from the table;
    data defaults go into `mac` (du_lieu.lay). With `tran` false (the floor
    sheet) ceiling heights are left as the table gives them, so a floor sheet
    never waits on a ceiling measurement."""
    fin = d["finishes"]
    by_use = {fam: {u: c for c, x in fin[fam].items() for u in x.get("uses", [])} for fam in ("floor", "ceiling")}
    explicit = {}
    for e in fin.get("rooms", []):
        if e["level"] == f.level:
            for rid in e.get("rooms", [e.get("room")]):
                row = explicit.setdefault(rid, {})
                for k, v in e.items():
                    if k not in ("level", "room", "rooms", "by"):
                        row[k] = v
                        row.setdefault("_by", {})[k] = e.get("by")  # who chose this field, row by row
    out, notes, by_rule = {}, [], {}
    flat = None
    open_ = [explicit.get(r["id"], {}) for r in f.rooms if "ceiling_height" not in explicit.get(r["id"], {})]
    if tran and open_:
        if any(x.get("beam") is None for x in open_):  # a room under the building's beam
            flat = tran_mac_dinh(d, f.level, mac)
        if not du_lieu.ket_cau_do(d):
            slab, beam = _ket_cau(d)
            used = f"sàn dày {slab}" + (f", dầm cao {beam}" if flat is not None else "")
            notes.append(f"{f.level}: {used} theo số mặc định của mặt cắt, chưa đo")
    for r in f.rooms:
        x = explicit.get(r["id"], {})
        a = {fam: x.get(fam, by_use[fam].get(r["use"])) for fam in ("floor", "ceiling")}
        for fam in ("floor", "ceiling"):
            if fam not in x and a[fam]:
                by_rule.setdefault(a[fam], []).append(r["name"])
        a["step"], a["cove"] = x.get("step"), x.get("cove")
        a["drop"] = x["drop"] if "drop" in x else (
            du_lieu.lay(d, "wet_floor_drop", mac) if r["use"] in DROP_USES else 0)
        a["ceiling_height"], a["drain"] = x.get("ceiling_height"), x.get("drain")
        a["ceiling_user"] = "ceiling_height" in x and du_lieu.nguoi_dua(x["_by"]["ceiling_height"])
        a["drop_user"] = "drop" in x and du_lieu.nguoi_dua(x["_by"]["drop"])
        out[r["id"]] = a
    def phang(rid):  # the flat ceiling under the room's own beam, or the building's
        beam = explicit.get(rid, {}).get("beam")
        return flat if beam is None else tran_mac_dinh(d, f.level, mac, beam)
    use = {r["id"]: r["use"] for r in f.rooms}
    near = ke_qua_cua(f, outlines) if tran and any(use[k] == "wet" and a["ceiling_height"] is None for k, a in out.items()) else {}
    for r in f.rooms:
        a = out[r["id"]]
        if tran and a["ceiling_height"] is None:  # a wet room: below the dry rooms its doors open onto
            dry = [out[k]["ceiling_height"] or phang(k) for k in near.get(r["id"], ()) if use[k] != "wet"]
            h = min([phang(r["id"])] + dry) - du_lieu.lay(d, "wet_ceiling_drop", mac) if r["use"] == "wet" \
                else phang(r["id"])
            a["ceiling_height"] = h
            notes.append(f"{f.level} {r['name']}: trần +{h / 1000:.3f} theo mặc định")
    notes[:0] = [f"{f.level}: {code} theo công năng phòng: {', '.join(names)}" for code, names in by_rule.items()]
    return out, notes


def _nen(L, d, level, origin, floor, title):
    """The floor plan under the finish marks: no room names, tags or furniture;
    each room as (room, outline info), and the boxes the marks avoid."""
    f = floor or Floor(d, level)
    todo, ext, nen = build_mau.ve_tang(L, d, level, origin, floor=f, phong=False, nhan=False, noi_that=False,
                                       title=title)
    if nen is None:  # an empty level: ve_tang has said so in todo
        return f, {}, todo, None, [], []
    rooms = {r["id"]: (r, nen["rooms"][r["id"]]) for r in f.rooms if r["id"] in nen["rooms"]}
    return f, rooms, todo, ext, nen["obstacles"], nen["soft"]


# ---- patterns and tags --------------------------------------------------------

def _mau(L, d, c, outline, room_centre, mac):
    """Hatch the room outline just drawn ({last}) with the code's pattern, on A-PATT.
    Joints are set out from the room's centre; planks and long tiles run along
    the room's long side. Returns the module used and whether it was the default."""
    pat = c["pattern"]
    if pat == "none":
        return None, False
    x0, y0, x1, y1 = bbox(outline)
    turn = 90 if (y1 - y0) > (x1 - x0) else 0
    mod = c.get("module") or (du_lieu.lay(d, "tile_sizes", mac).get(pat) if pat in MODULE_LEN else None)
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


def _phieu(L, d, f, room, info, obstacles, label, mac, at=None):
    """The floor drain where it was measured (`at`), or else at the corner
    furthest from the room's doors, and an arrow with the fall toward it from
    a clear point of the room. Returns (drain drawn, arrow drawn)."""
    doors = [op.hinge_point for op in f.openings if op.kind in ("door", "shutter", "opening")]
    poly = info["outline"]
    if at is not None:
        cands = [tuple(at)] if inside(tuple(at), poly) else []
    else:
        k = du_lieu.lay(d, "drain_inset", mac)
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
    f, rooms, todo, ext, obstacles, soft = _nen(L, d, level, origin, floor,
                                                "MẶT BẰNG LÁT SÀN {name} - TL 1:{scale}")
    if ext is None:
        return todo, None
    mac = {}
    codes, notes = gan(d, f, mac, tran=False)
    slope = du_lieu.lay(d, "floor_slope", mac)
    fl = d["finishes"]["floor"]
    used = {}
    for rid, (r, info) in rooms.items():
        L.pline(info["outline"], "X-AREA")
        code = codes[rid]["floor"]
        if code is None:
            todo.append(f"{level}: {r['name']} chưa có mã sàn")
            continue
        x0, y0, x1, y1 = bbox(info["outline"])
        mod, dflt = _mau(L, d, fl[code], info["outline"], ((x0 + x1) / 2, (y0 + y1) / 2), mac)
        used[code] = (mod, dflt)
    z = next(lv["elevation"] for lv in d["levels"] if lv["name"] == level)
    marked = False
    for rid, (r, info) in rooms.items():
        a = codes[rid]
        lines = [a["floor"]] + ([f"{(z - a['drop']) / 1000:+.3f}" + ("" if a["drop_user"] else " *")] if a["drop"] else [])
        marked = marked or bool(a["floor"] and a["drop"] and not a["drop_user"])
        if a["floor"] and _nhan(L, r, info, lines, obstacles, soft) is None:
            todo.append(f"{level}: nhãn mã sàn của {r['name']} không có chỗ")
    for rid, (r, info) in rooms.items():
        drop, at = codes[rid]["drop"], codes[rid]["drain"]
        if drop or r["use"] in DROP_USES:  # a wet or outdoor floor drains even when it is not lowered
            drain, arrow = _phieu(L, d, f, r, info, obstacles, slope, mac, at)
            if not drain:
                todo.append(f"{level}: phễu thu của {r['name']} không có chỗ" + (" (drain đo được nằm ngoài phòng)" if at else ""))
            elif not arrow:
                todo.append(f"{level}: mũi tên dốc của {r['name']} không có chỗ")
            if at is None and d["project"]["work"] in du_lieu.CO_SAN:
                todo.append(f"{level}: phễu {r['name']} do AI đặt chỗ; phễu có sẵn thì đo, ghi `drain` của dòng phòng, không dời")
            notes.append(f"{level} {r['name']}: " + (f"hạ {drop}, " if drop else "sàn không hạ, ") + f"dốc {slope} về phễu")
    rows = []
    for code, c in fl.items():
        mod, dflt = used.get(code, (c.get("module"), False))
        size = "×".join(map(str, mod)) + (" (mặc định)" if dflt else "") if mod and c["pattern"] != "lines" else "-"
        rows.append([code, c["what"], size])
        if dflt and size != "-":
            notes.append(f"{code}: khổ {size}")
    leg = bang(L, ext[0], ext[1] - 2 * L.size("title"), "BẢNG MÃ VẬT LIỆU SÀN",
               [("MÃ", 20), ("VẬT LIỆU", 95), ("KHỔ VIÊN", 40)], rows,
               [f"Số dưới mã: cốt hoàn thiện của phòng hạ cốt (m). Vòng chữ thập: phễu thu; mũi tên "
                f"{slope}: dốc về phễu.", "Mẫu tô chia từ tâm phòng; ván gỗ lát theo chiều dài phòng."]
               + (["Số có dấu *: AI chọn hay lấy mặc định, chưa có nguồn; KTS xem khi duyệt."] if marked else []))
    todo.append(f"{level}: chưa vẽ len chân tường, nẹp chuyển vật liệu, ngạch cửa")
    return todo + [f"mặc định: {n}" for n in notes] + du_lieu.dong(mac), (ext[0], leg[1], max(ext[2], leg[2]), ext[3])


def ve_tran(L, d, level, origin, floor=None):
    """Reflected ceiling plan: each room hatched with its ceiling code's
    pattern, a tag with the code and the finished ceiling height above the
    floor, steps and coves as hidden lines, curtain slots at windows of dry
    rooms, access hatches in wet rooms, the legend below. Returns (todo, extent)."""
    errs = kiem(d)
    if errs:
        raise ValueError("; ".join(errs))
    f, rooms, todo, ext, obstacles, soft = _nen(L, d, level, origin, floor,
                                                "MẶT BẰNG TRẦN {name} - TL 1:{scale}")
    if ext is None:
        return todo, None
    mac = {}
    codes, notes = gan(d, f, mac, outlines={rid: info["outline"] for rid, (r, info) in rooms.items()})
    cl = d["finishes"]["ceiling"]
    for rid, (r, info) in rooms.items():
        L.pline(info["outline"], "X-AREA")
        code = codes[rid]["ceiling"]
        if code is None:
            todo.append(f"{level}: {r['name']} chưa có mã trần")
            continue
        x0, y0, x1, y1 = bbox(info["outline"])
        _mau(L, d, cl[code], info["outline"], ((x0 + x1) / 2, (y0 + y1) / 2), mac)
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
    slot = None
    n_slot = 0
    for op in f.openings:
        if op.kind != "window":
            continue
        for s, rid in _hai_ben(op, rooms):
            if rid and rooms[rid][0]["use"] in CURTAIN_USES:
                slot = slot or du_lieu.lay(d, "curtain_slot", mac)
                w = op.wall
                across = (w.hi + slot) if s > 0 else (w.lo - slot)
                a, b = w.at(op.offset - 100, across), w.at(op.offset + op.width + 100, across)
                L.line(a, b, "A-OVHD")
                obstacles.append(grow([a, b], thin))
                n_slot += 1
    # Tags with code and heights; access hatches in wet rooms.
    k, marked = None, False
    for rid, (r, info) in rooms.items():
        a = codes[rid]
        if not a["ceiling"]:
            continue
        star = "" if a["ceiling_user"] else " *"
        marked = marked or bool(star)
        lines = [a["ceiling"], f"+{a['ceiling_height'] / 1000:.3f}{star}"]
        if a["step"]:
            lines.append(f"+{(a['ceiling_height'] + a['step']['rise']) / 1000:.3f}{star}")
        if _nhan(L, r, info, lines, obstacles, soft) is None:
            todo.append(f"{level}: nhãn trần của {r['name']} không có chỗ")
        if r["use"] in ACCESS_USES:
            k = k or du_lieu.lay(d, "access_panel", mac)
            spot = _cho(info["outline"], k + 200, k + 200, obstacles, r["at"], 100)
            if spot is None:
                todo.append(f"{level}: cửa thăm trần {r['name']} không có chỗ")
                continue
            sq = box(spot[0], spot[1], k, k)
            L.pline(sq, "A-OVHD")
            L.line(sq[0], sq[2], "A-OVHD")
            L.line(sq[1], sq[3], "A-OVHD")
            obstacles.append(grow(sq, 100))
    # Doors and windows taller than the ceiling of a room they open into: a question when both
    # numbers are the user's; otherwise the model's own number moves first (references/luat-hoi.md).
    for op in f.openings:
        t = d["types"]["openings"][op.label]
        top = t.get("height", 0) + t.get("sill", 0)
        for _, rid in _hai_ben(op, rooms):
            if rid and top > codes[rid]["ceiling_height"]:
                ask = codes[rid]["ceiling_user"] and du_lieu.nguoi_dua(t.get("by"))
                todo.append(f"{level}: {'thắc mắc' if ask else 'kiểm chéo'}: {op.id} cao tới {top}, trên trần "
                            f"{codes[rid]['ceiling_height']} của {rooms[rid][0]['name']} — "
                            + ("hạ cửa hay giật trần quanh cửa" if ask else "sửa số AI chọn trước khi trình, không hỏi"))
    rows = [[code, c["what"]] for code, c in cl.items()]
    foot = ["Số dưới mã: cao độ hoàn thiện trần (CHT), tính từ mặt sàn hoàn thiện của tầng."]
    if n_slot:
        foot.append(f"Nét đứt cách mặt tường {slot} dọc cửa sổ: khe rèm.")
    if k:
        foot.append(f"Ô {k}×{k} gạch chéo: cửa thăm trần.")
    if any(codes[rid]["step"] for rid in rooms):
        foot.append("Nét đứt khép kín trong phòng: mép giật cấp trần; số dưới cùng: cao độ phần giữa.")
    if marked:
        foot.append("Số có dấu *: AI chọn hay lấy mặc định, chưa có nguồn; KTS xem khi duyệt.")
    leg = bang(L, ext[0], ext[1] - 2 * L.size("title"), "BẢNG MÃ VẬT LIỆU TRẦN",
               [("MÃ", 20), ("VẬT LIỆU", 135)], rows, foot)
    if n_slot:
        notes.append(f"{level}: {n_slot} khe rèm rộng {slot}")
    return todo + [f"mặc định: {n}" for n in notes] + du_lieu.dong(mac), (ext[0], leg[1], max(ext[2], leg[2]), ext[3])


__all__ = ["kiem", "gan", "tran_mac_dinh", "ve_lat_san", "ve_tran", "PATTERNS"]
