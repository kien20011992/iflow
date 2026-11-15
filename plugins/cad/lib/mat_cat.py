"""A section through the building, in two halves.

`lat_cat` builds the section's profile from the number table: what the cut meets along its
path, storey by storey — walls with their openings, floor plates with their holes and beams,
stairs cut along or across their flights, the rooms and voids it passes through, the codes of
the floor build-ups. A section whose table entry names a drawing (`from`) takes what the cut meets
from the architect's own drawing, read by scripts/doc_ban_ve.py: `tu_ban_ve` turns that part of
the reading into a cut-down table, and `lat_cat` builds the same profile from it. `ve_lat_cat`
draws a profile; `mat_cat` does both.

The cut runs along grid-square segments; segments parallel to the look direction are the jogs
of a broken cut and draw nothing. Along the cutting segments, s is the horizontal position on
the sheet (left to right as seen looking the way `look` says) and z the elevation. The drafting
rules are written where they are applied. Structure sizes the structural engineer has not given
are estimates for drawing, marked "*"; a strip footing is drawn only from the engineer's numbers.
"""
import math

import du_lieu
from bang_so import Floor, level_title, resolve
from hinh import Cells, bbox, inside, room_outline
from ky_hieu import Stair, cao_do, cao_do_size
from lenh import text_width
from mat_bang import bang, box, grow, hang_kich_thuoc, overlaps

KET_CAU = ("slab", "beam", "parapet", "footing_depth", "footing_width", "stair_waist", "rail_height")
FOOTING = ("footing_depth", "footing_width")  # read only under a strip foundation the engineer sized
MONG = {"strip": "móng băng", "pile": "móng cọc", "raft": "móng bè", "none": None}  # `foundation` values
EARTH_BAND = 400  # mm of cut earth hatched below the ground line
SAO = "Số có dấu *: AI chọn hay lấy mặc định, chưa có nguồn; KTS xem khi duyệt."
# What the section reads: the data keys (through du_lieu.lay) and the parts of the number table.
# The plot is not among them: the ground line runs past the building when the table has none.
# scripts/params_check.NEEDS["section"] is the checker's own copy; tests/cad/mat_cat_test.py
# holds the two to the same answer.
DOC = {"data": KET_CAU + ("foundation", "riser_target", "wet_floor_drop"),
       "table": ("levels", "grid", "floors", "types.stairs", "sections")}
ALWAYS_MISSING = ("chưa vẽ: phần nhìn thấy phía sau nhát cắt (thang, cửa, tường ở xa)",
                  "chưa vẽ: kích thước ngang chi tiết (tờ chỉ có khoảng trục và tổng)")


def so(d, k, mac=None):
    """A structure size: the table's `structure`, or else the data by building type
    (du_lieu.lay, which stops on an existing structure's unmeasured slab or beam)."""
    entry = d.get("structure", {}).get(k)
    return entry["value"] if entry is not None else du_lieu.lay(d, k, mac)


def nguoi(d, k):
    """The size `k` was given by a person (the architect, the owner, the structural engineer),
    in `structure` or in the table's own `defaults`."""
    e = d.get("structure", {}).get(k) or d.get("defaults", {}).get(k)
    return isinstance(e, dict) and (du_lieu.nguoi_dua(e.get("by")) or e.get("by") == "office")  # office: nodded, not "*"


def tren_dat(d):
    """False for a flat (type apartment): it stands on the floors below it, with
    no ground and no foundation of its own."""
    return d["project"]["type"] != "apartment"


def structure(d, todo):
    """Structure sizes, the foundation kind (MONG), whether its footings are drawn (only from a
    person's numbers), and the sizes no person gave (`stars`)."""
    mac = {}
    kind = so(d, "foundation", mac) if tren_dat(d) else "none"
    if kind not in MONG:
        raise ValueError(f"kiểu móng {kind!r} không thuộc {', '.join(MONG)}")
    drawn = kind == "strip" and all(nguoi(d, k) for k in FOOTING)
    out = {k: so(d, k, mac) for k in KET_CAU if k not in FOOTING or drawn}
    out["foundation"] = kind
    out["footings_drawn"] = drawn
    out["stars"] = {k for k in KET_CAU + ("foundation",) if k in out and not nguoi(d, k)}
    todo += [f"mặt cắt: {what} lấy mặc định {du_lieu.chu(v)} ({src})" for what, v, src in mac.values()]
    return out


class Cut:
    """Maps plan points on the cut to (s, z) on the sheet."""

    def __init__(self, section, grid):
        self.name = section["name"]
        pts = [resolve(p, grid) for p in section["path"]]
        look = section["look"]
        self.axis = 1 if look in ("+x", "-x") else 0      # plan axis the cut runs along
        self.flip = look in ("+x", "-y")                   # sheet runs against that axis
        self.segments = []                                 # (fixed coordinate, s0, s1)
        for a, b in zip(pts, pts[1:]):
            if a[1 - self.axis] == b[1 - self.axis] and a[self.axis] != b[self.axis]:
                lo, hi = sorted((self.s(a), self.s(b)))
                self.segments.append((a[1 - self.axis], lo, hi))

    def s(self, p):
        v = p[self.axis]
        return -v if self.flip else v

    def at(self, s):
        """The cutting segment covering s, as its fixed plan coordinate, or None."""
        return next((c for c, lo, hi in self.segments if lo <= s <= hi), None)

    def crosses(self, poly):
        """The s range where a plan polygon meets the cut, or None."""
        best = None
        for c, lo, hi in self.segments:
            x0, y0, x1, y1 = bbox(poly)
            fixed_lo, fixed_hi = (x0, x1) if self.axis == 1 else (y0, y1)
            if not fixed_lo < c < fixed_hi:
                continue
            along = [self.s(p) for p in poly]
            a, b = max(min(along), lo), min(max(along), hi)
            if a < b:
                best = (a, b) if best is None else (min(best[0], a), max(best[1], b))
        return best


def rect(s0, z0, s1, z1):
    return [(s0, z0), (s1, z0), (s1, z1), (s0, z1)]


# ---- the first half: the profile, from the number table ------------------------

def lat_cat(d, section, floors, todo):
    """The section's profile from the number table, as a dict (see `ve_lat_cat`), or None when it
    cannot be built; the reason, and every number taken by default, go to `todo`."""
    try:
        S = structure(d, todo)
    except ValueError as e:  # an existing slab or beam (renovation, fit_out) not measured yet: ask, do not guess
        todo.append(f"mặt cắt {section['name']}: chưa vẽ, {e}")
        return None
    cut = Cut(section, d["grid"])
    if not cut.segments:
        todo.append(f"mặt cắt {section['name']}: đường cắt không đi theo trục")
        return None
    levels = d["levels"]
    names = [lv["name"] for lv in levels]
    z_of = {lv["name"]: lv["elevation"] for lv in levels}
    on_ground = tren_dat(d)
    slab, (bw, bh) = S["slab"], S["beam"]

    # The building's extent along the cut, from the walls the cut crosses.
    spans = [cut.crosses(w.rect()) for f in floors.values() for w in f.walls if w.t > 0]
    spans = [x for x in spans if x]
    if not spans:
        todo.append(f"mặt cắt {section['name']}: đường cắt không qua tường nào")
        return None
    s_min, s_max = min(a for a, _ in spans), max(b for _, b in spans)
    lowest = levels[0]["name"]
    if on_ground and "ground_elevation" not in d.get("site", {}):
        todo.append("mặt cắt: chưa có cao độ sân (site.ground_elevation): mặt đất vẽ ngang cốt ±0.000")
    lat = {"name": section["name"], "cut": cut, "S": S, "s_min": s_min, "s_max": s_max, "on_ground": on_ground,
           "ground": d.get("site", {}).get("ground_elevation", 0) if on_ground else None,
           "levels": [{"name": lv["name"], "z": lv["elevation"], "kind": lv["kind"], "assembly": lv.get("assembly")}
                      for lv in levels],
           "plates": [], "walls": [], "parapets": [], "footings": [], "stairs": [], "rooms": [], "voids": [],
           "tags": [], "site": None}

    # Holes in each floor plate where the cut meets a void or a stair coming up.
    def holes(name):
        out, glass = [], []
        for v in floors[name].voids:
            r = cut.crosses(v["rect"])
            if r:
                (glass if v["floor"] == "glass" else out).append(r)
        for lower in floors.values():
            for st in lower.stairs:
                if st["up_to"] != name:
                    continue
                stair = Stair(st, d["types"])
                r = cut.crosses(stair.footprint())  # the stair well: flights and landing
                if r and stair.supported:
                    out.append(r)
        return out, glass

    grid_s = sorted(cut.s((v, 0) if cut.axis == 0 else (0, v)) for v in d["grid"]["xy"[cut.axis]].values())
    labels = {cut.s((v, 0) if cut.axis == 0 else (0, v)): n_ for n_, v in d["grid"]["xy"[cut.axis]].items()}
    lat["grid"] = [(g, labels[g]) for g in grid_s if s_min - 1 <= g <= s_max + 1]
    for lv in levels:  # floor plates; beams under the suspended ones, on the grid lines the plate spans
        z = z_of[lv["name"]]
        gaps, glass = holes(lv["name"])
        beams = []
        if lv["name"] != lowest or not on_ground:
            beams = [g for g in grid_s if s_min <= g <= s_max and not any(a < g < b for a, b in gaps + glass)]
        lat["plates"].append({"level": lv["name"], "z": z, "gaps": gaps, "glass": glass, "beams": beams})
    roof = next((lv for lv in levels if lv["kind"] == "roof"), None)
    if roof:
        zr = z_of[roof["name"]]
        lat["parapets"] = [(s0, zr, s0 + 200, zr + S["parapet"]) for s0 in (s_min, s_max - 200)]

    # Walls the cut crosses, storey by storey, broken by their openings.
    for k, lv in enumerate(levels):
        if lv["kind"] == "roof":
            continue
        name = lv["name"]
        z0 = z_of[name]
        z_next = z_of[names[k + 1]] if k + 1 < len(names) else z0 + lv["height"]
        z_top = z_next - slab - bh
        f = floors[name]
        for w in f.walls:
            if w.t == 0:
                continue
            r = cut.crosses(w.rect())
            if not r or r[1] - r[0] > w.t + 1:
                continue  # not crossing the cut, or running along it
            c = cut.at((r[0] + r[1]) / 2)
            openings = []
            for op in f.openings:
                if op.wall is not w:
                    continue
                pos = [op.wall.at(s_, 0)[1 - cut.axis] for s_ in op.span]
                if not (min(pos) < c < max(pos)):
                    continue
                t = d["types"]["openings"][op.label]
                lack = [x for x in ("height",) + (("sill",) if op.kind == "window" else ()) if x not in t]
                if lack:  # never a made-up size for an opening on the cut
                    todo.append(f"mặt cắt {section['name']}: chưa vẽ, cửa {op.label} ({name} {op.id}) trên đường "
                                f"cắt thiếu {' và '.join({'height': 'cao (height)', 'sill': 'bệ (sill)'}[x] for x in lack)}"
                                f": xin KTS rồi ghi vào types.openings.{op.label}")
                    return None
                lo = z0 + t.get("sill", 0)
                openings.append({"id": op.id, "label": op.label, "kind": op.kind, "lo": lo, "hi": lo + t["height"]})
            lat["walls"].append({"level": name, "s0": r[0], "s1": r[1], "z0": z0, "z_top": z_top, "openings": openings})
            if name == lowest and S["footings_drawn"]:
                lat["footings"].append((round(r[0]), round(r[1])))
    lat["footings"] = sorted(set(lat["footings"]))
    site = d.get("site", {}).get("outline")
    if not on_ground:
        lat["site"] = (s_min, s_max)
    elif site:
        lat["site"] = (min(cut.s(p) for p in site), max(cut.s(p) for p in site))
    else:
        lat["site"] = (s_min - 2000, s_max + 2000)

    # Stairs: each flight the cut passes, cut along its run or across it.
    for name, f in floors.items():
        for st in f.stairs:
            stair = Stair(st, d["types"])
            span = cut.crosses(stair.footprint()) if stair.risers else None
            if st["up_to"] not in z_of or not stair.risers:
                if span or stair.risers is None:
                    todo.append(f"chưa vẽ: thang {st['id']} ({name}) chưa có tầng trên (up_to) hay số bậc để chia")
                continue
            if not span:
                continue
            z0, z_up = z_of[name], z_of[st["up_to"]]
            h = (z_up - z0) / stair.risers
            if not stair.supported:
                todo.append(f"chưa vẽ: thang {st['id']} ({name}) loại {stair.kind}, thư viện chưa vẽ được trên mặt cắt")
                continue
            c = cut.at((span[0] + span[1]) / 2)  # the segment that passes through this stair
            along = (0 if st["dir"] in ("+x", "-x") else 1) == cut.axis
            one = {"id": st["id"], "level": name, "along": along, "cut": [], "seen": [], "rails": [],
                   "landing_z": [], "risers": stair.risers, "flights": stair.flights,
                   "by": st.get("risers_by", st.get("by")), "tread_h": h}
            if stair.kind == "u_turn":
                one["landing_z"].append(z0 + (stair.f1 + 1) * h)
            (_doc_theo if along else _cat_ngang)(one, stair, cut, c, h, z0, S)
            lat["stairs"].append(one)

    # Every space the cut passes through: where, for its name, and its build-up's code.
    drop = None
    for lv in levels:
        if lv["kind"] == "roof":
            continue
        f = floors[lv["name"]]
        cells = Cells(f)
        if cells.empty:
            continue
        for room in f.rooms:
            info = room_outline(cells, room["at"])
            if info is None:
                continue
            spots = []
            for c, lo, hi in cut.segments:
                step = 100
                for k_ in range(int((hi - lo) // step) + 1):
                    s_ = lo + k_ * step
                    plan = (s_ if not cut.flip else -s_, c) if cut.axis == 0 else (c, s_ if not cut.flip else -s_)
                    if inside(plan, info["outline"]):
                        spots.append(s_)
            if not spots or max(spots) - min(spots) < 1000:
                continue  # the cut only grazes this room
            lat["rooms"].append({"id": room["id"], "name": room["name"], "level": lv["name"], "z0": z_of[lv["name"]],
                                 "spots": spots, "use": room["use"],
                                 "assembly": room.get("assembly") or lv.get("assembly")})
            if room["use"] == "wet" and drop is None:
                try:
                    drop = du_lieu.lay(d, "wet_floor_drop")
                except ValueError:
                    drop = 0
                if drop:
                    todo.append(f"chưa vẽ: sàn hạ cốt khu ướt ({room['name']}, {lv['name']}: {drop} mm dưới sàn tầng); "
                                "tấm sàn vẽ phẳng")
    for lv in levels:  # a void the cut passes through, at mid height of each storey it opens
        if lv["kind"] == "roof":
            continue
        for v in floors[lv["name"]].voids:
            span = cut.crosses(v["rect"])
            if span and v["floor"] == "none":
                lat["voids"].append({"level": lv["name"], "span": span, "z": z_of[lv["name"]] + 1500})

    # Build-up codes: one tag for each floor plate under each room the cut passes (its code, or the
    # level's), one for the roof, one for each flight and landing cut.
    assemblies = d.get("assemblies") or {}
    for r_ in lat["rooms"]:
        code = r_["assembly"]
        if code in assemblies:
            lat["tags"].append({"s": sum(r_["spots"]) / len(r_["spots"]), "z": r_["z0"], "code": code})
    if roof and roof.get("assembly") in assemblies:
        lat["tags"].append({"s": (s_min + s_max) / 2, "z": z_of[roof["name"]], "code": roof["assembly"]})
    for one in lat["stairs"]:
        t = d["types"]["stairs"][next(st["type"] for st in floors[one["level"]].stairs if st["id"] == one["id"])]
        for code, polys in ((t.get("assembly"), one["cut"][:1]), (t.get("landing_assembly"), one.get("landing", []))):
            if code in assemblies and polys:
                p = polys[0]
                lat["tags"].append({"s": sum(q[0] for q in p) / len(p), "z": max(q[1] for q in p), "code": code})
    if not assemblies:
        todo.append("mặt cắt: chưa có bảng cấu tạo (assemblies) — xin KTS các lớp của sàn, mái, nền, khu ướt; "
                    "tờ không bịa")
    return lat


# ---- the first half, from the architect's drawing ---------------------------------

DIR_OF = {(1, 0): "+x", (-1, 0): "-x", (0, 1): "+y", (0, -1): "-y"}
GOC = "_O"  # the axis at a reading's origin: no grid line is named with "_" (doc_ban_ve.GRID_LABEL)
DIRS_V = {v: k for k, v in DIR_OF.items()}


def tu_ban_ve(d, section, reading, todo):
    """The number table cut down to what the section's cut meets on the architect's drawing, and
    its floors: (table, {level: Floor}), or None with the reason in `todo`.
    - Each wall the cut crosses on a plan becomes a wall 2 m long across the cut, where the drawing
      has it and as thick (`by: drawing`).
    - An opening in it becomes an opening of the kind, height and sill the architect gave in the
      section's `openings` (matched by level and by `at`, the position along the cut's axis, within
      300 mm); without an answer the sheet stops, as for any opening on a cut, after naming every
      opening still unanswered (scripts/thieu.py asks them in one round).
    - A stair flight read on the cut becomes a straight stair, or a U when a flight runs beside it,
      with as many risers as tread lines drawn (the library draws a flight of n risers with n lines);
      the section's `stairs` says which way the flight climbs (`up`) and, for a U, whether the flight
      the cut passes is the lower one (`first`: cut) or the upper (beside). Without an answer the
      stair is left out and said so.
    Storeys, build-ups, structure and site stay the table's own. A plan the cut crosses no wall of
    is said so (a cut grazing a wall's end misses it), and so is a cut naming a grid line the drawing
    lacks. The cut's points name the drawing's grid lines, or `_O`, the reading's origin."""
    import doc_ban_ve  # scripts/: the cut through a reading (lib/dung.py reaches scripts/ the same way)
    names = (d.get("doc") or {}).get(section["from"], {}).get("floors", {})  # region in the reading -> level
    plans = {names.get(f["name"], f["name"]): f for f in reading["floors"] if f.get("plan")}
    grid = {"x": {}, "y": {}}
    for f in plans.values():
        for ax in grid:
            for lab, v in f["grid"][ax].items():
                grid[ax].setdefault(lab, v)
    for ax in grid:
        grid[ax][GOC] = 0.0
    try:
        cut = Cut(section, grid)
    except KeyError as e:  # 1: a grid line the drawing does not have
        todo.append(f"mặt cắt {section['name']}: đường cắt gọi trục {e.args[0]}, mà bản vẽ {section['from']} không có trục đó "
                    f"(có: {', '.join(k for ax in grid for k in grid[ax] if k != GOC)}; gốc bản đọc là {GOC})")
        return None
    if not cut.segments:
        todo.append(f"mặt cắt {section['name']}: đường cắt không đi theo trục của bản vẽ")
        return None
    types = {k: dict(v) for k, v in d.get("types", {}).items()}
    for k in ("walls", "openings", "stairs"):
        types.setdefault(k, {})
    names_up = [lv["name"] for lv in d["levels"]]
    raw_floors, unanswered = {}, 0

    def pt(p):
        return [[GOC, round(p[0], 1)], [GOC, round(p[1], 1)]]
    for i, lv in enumerate(d["levels"]):
        name = lv["name"]
        raw = raw_floors[name] = {"walls": [], "openings": [], "stairs": []}
        f = plans.get(name)
        if f is None or lv["kind"] == "roof":
            continue
        crossed = 0
        for c, lo, hi in cut.segments:
            def plan(s_, c=c):
                v = -s_ if cut.flip else s_
                return (v, c) if cut.axis == 0 else (c, v)
            p0, p1 = plan(lo), plan(hi)
            L = math.dist(p0, p1)
            u = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
            n = (-u[1], u[0])
            got = doc_ban_ve.lat_cat(reading, f["name"], p0, p1)
            for w in got["walls"]:
                crossed += 1
                mid = (p0[0] + u[0] * w["s"], p0[1] + u[1] * w["s"])
                t = round(w["t"])
                types["walls"].setdefault(f"ban-ve-{t}", {"thickness": t, "by": "drawing"})
                wid = f"cat-{len(raw['walls']) + 1}"
                raw["walls"].append({"id": wid, "type": f"ban-ve-{t}", "align": "center", "by": "drawing",
                                     "from": pt((mid[0] - n[0] * 1000, mid[1] - n[1] * 1000)),
                                     "to": pt((mid[0] + n[0] * 1000, mid[1] + n[1] * 1000))})
                if not w["opening"]:
                    continue
                at = round(mid[cut.axis])
                ans = next((o for o in section.get("openings", []) if o["level"] == name and abs(o["at"] - at) <= 300),
                           None)
                if ans is None:
                    todo.append(f"mặt cắt {section['name']}: chưa vẽ, {'cửa' if w['door'] else 'ô trống'} tầng {name} ở "
                                f"{doc_ban_ve._o_truc(f, mid)} trên đường cắt chưa có loại, cao và bệ: ghi vào "
                                f"sections[].openings (level {name}, at {at})")
                    unanswered += 1
                    continue
                width = round(min(w.get("width") or 900, 1900))
                label = f"ban-ve-{name}-{at}"
                types["openings"][label] = {"kind": ans["kind"], "width": width, "height": ans["height"],
                                            "sill": ans["sill"], "by": ans["by"]}
                raw["openings"].append({"id": f"{wid}-o", "type": label, "wall": wid, "offset": round(1000 - width / 2),
                                        "by": "drawing"})
            for fl in got.get("stairs", []):
                one = _thang_ban_ve(section, name, f, fl, p0, u, n, cut, todo, doc_ban_ve._o_truc)
                if one:
                    st, kind = one
                    types["stairs"][st["type"]] = kind
                    st["up_to"] = names_up[i + 1] if i + 1 < len(names_up) else "next"
                    raw["stairs"].append(st)
        if not crossed:
            todo.append(f"mặt cắt {section['name']}: đường cắt không qua bức tường nào ở tầng {name} trên bản vẽ "
                        "(xem đường cắt có sượt đầu tường không)")
    if unanswered:
        return None
    cut_down = {**d, "grid": grid, "types": types, "floors": raw_floors, "placements": [], "clusters": {}}
    return cut_down, {lv["name"]: Floor(cut_down, lv["name"]) for lv in d["levels"]}


def _thang_ban_ve(section, name, f, fl, p0, u, n, cut, todo, where):
    """One stair from a flight read on the cut, as (number-table stair, its type), or None."""
    mid = (p0[0] + u[0] * (fl["s0"] + fl["s1"]) / 2, p0[1] + u[1] * (fl["s0"] + fl["s1"]) / 2)
    at = round(mid[cut.axis])
    seen = f"thang tầng {name} ở {where(f, mid)}: đọc được {fl['lines']} bậc" + (
        f" và {fl['beside']['lines']} bậc ở vế bên cạnh" if fl["beside"] else "")
    ans = next((o for o in section.get("stairs", []) if o["level"] == name and abs(o["at"] - at) <= 1500), None)
    if ans is None:
        todo.append(f"chưa vẽ: {seen}; cần chiều lên (sections[].stairs: level {name}, at {at}, up"
                    + (", first" if fl["beside"] else "") + ")")
        return None
    up = DIRS_V[ans["up"]]
    sign = up[0] * u[0] + up[1] * u[1]  # +1: the cut flight climbs along the cut
    if abs(abs(sign) - 1) > 1e-6:
        todo.append(f"chưa vẽ: {seen}; chiều lên {ans['up']} không chạy dọc đường cắt")
        return None
    b2 = fl["beside"]
    first_cut = ans.get("first", "cut") == "cut" or not b2
    flight = fl if first_cut else b2
    lines = list(ans.get("flights") or ([flight["lines"], (b2 if first_cut else fl)["lines"]] if b2 else [fl["lines"]]))
    climb = sign if first_cut else -sign  # along the cut, + or -
    s_start = flight["s0"] if climb > 0 else flight["s1"]
    lo, hi = flight["side"]
    other = (b2 if first_cut else fl) if b2 else None
    toward = 1 if other is None or other["side"][0] >= hi - 5 else -1  # the side the other flight lies on, across +n
    left_is_plus = climb > 0  # facing the climb, left is +n when climbing along +u
    turn = "left" if (toward > 0) == left_is_plus else "right"
    edge = lo if toward > 0 else hi  # the start sits on the outer edge, away from the turn
    d_ = (climb * u[0], climb * u[1])
    start = (p0[0] + u[0] * s_start + n[0] * edge, p0[1] + u[1] * s_start + n[1] * edge)
    kind = {"kind": "u_turn" if b2 else "straight", "flight_width": round(hi - lo), "tread": round(fl["tread"]),
            "by": "drawing"}
    if b2:
        kind["gap"] = round(max(0.0, other["side"][0] - hi if toward > 0 else lo - other["side"][1]))
    st = {"id": f"thang-{name}-{at}", "type": f"ban-ve-thang-{name}-{at}", "dir": DIR_OF[(round(d_[0]), round(d_[1]))],
          "turn": turn, "start": [[GOC, round(start[0], 1)], [GOC, round(start[1], 1)]],
          "risers": sum(lines), "by": ans.get("by", "drawing")}
    if b2:
        st["flights"] = lines
    todo.append(f"mặt cắt {section['name']}: {seen}; vẽ {'chữ U' if b2 else 'một vế'}, {sum(lines)} bậc theo bản vẽ")
    return st, kind


def _doc_theo(one, stair, cut, c, h, z0, S):
    """A stair cut along its run: the flight the cut passes through is cut (solid, with its rail);
    the one behind it, seen (a stepped line)."""
    for flight, (y_lo, y_hi), steps, z_start, forward in _flights(stair, h, z0):
        sl = cut.s(stair.P(0, 0))
        sgn = 1 if cut.s(stair.P(stair.b, 0)) > sl else -1
        across = [stair.P(0, y_lo)[1 - cut.axis], stair.P(0, y_hi)[1 - cut.axis]]
        pts = _profile(cut, stair, steps, z_start, h, forward, flight, sgn)
        if min(across) < c < max(across):
            one["cut"].append(pts + _waist(pts, S["stair_waist"]))
            rail = S["rail_height"]  # one handrail line along the cut flight, measured up from the nosings
            one["rails"].append(((pts[0][0], pts[0][1] + rail), (pts[-1][0], pts[-1][1] + rail)))
        else:
            one["seen"].append(pts)
    if stair.kind == "u_turn":  # the landing plate, one piece
        run = stair.f1 * stair.b
        s1, s2 = cut.s(stair.P(run, 0)), cut.s(stair.P(run + stair.landing, 0))
        zl = z0 + (stair.f1 + 1) * h
        one["landing"] = [rect(min(s1, s2), zl - S["stair_waist"], max(s1, s2), zl)]


def _cat_ngang(one, stair, cut, c, h, z0, S):
    """A stair cut across its run: each flight the cut passes shows as its section at that step,
    from the tread down to the underside of the flight, as wide as the flight; a landing the cut
    passes shows whole; a rail stands on the flight's inner edge."""
    b, fw, waist, rail = stair.b, stair.fw, S["stair_waist"], S["rail_height"]
    axis = 1 - cut.axis  # the plan axis the flights run along
    d0 = stair.P(0, 0)[axis]
    d1 = stair.P(1, 0)[axis] - d0
    x = (c - d0) / d1  # where the cut meets the stair, along its first flight
    slope = math.hypot(b, h) / b
    end1 = stair.f1 * b

    def band(y0, y1, z_top, z_under, y_rail):
        sa, sb = sorted((cut.s(stair.P(x, y0)), cut.s(stair.P(x, y1))))
        one["cut"].append(rect(sa, z_under, sb, z_top))
        sr = cut.s(stair.P(x, y_rail))
        one["rails"].append(((sr, z_top), (sr, z_top + rail)))

    if 0 <= x <= end1 and stair.f1 > 0:
        k = min(int(x // b), stair.f1 - 1)
        band(0, fw, z0 + (k + 1) * h, z0 + h + x * h / b - waist * slope, fw)
    if stair.kind == "u_turn":
        y2 = fw + stair.gap
        zl = z0 + (stair.f1 + 1) * h
        if end1 <= x <= end1 + stair.landing:
            sa, sb = sorted((cut.s(stair.P(x, 0)), cut.s(stair.P(x, y2 + fw))))
            one["landing"] = [rect(sa, zl - waist, sb, zl)]
            one["cut"].append(one["landing"][0])
        start2 = end1 - stair.f2 * b
        if start2 <= x <= end1 and stair.f2 > 0:
            j = min(int((end1 - x) // b), stair.f2 - 1)
            band(y2, y2 + fw, zl + (j + 1) * h, zl + h + (end1 - x) * h / b - waist * slope, y2)


def _flights(stair, h, z0):
    """(index, across range, treads, start elevation, forward) for each flight."""
    if stair.kind == "u_turn":
        y2 = stair.fw + stair.gap
        return [(1, (0, stair.fw), stair.f1, z0, True),
                (2, (y2, y2 + stair.fw), stair.f2, z0 + (stair.f1 + 1) * h, False)]
    return [(1, (0, stair.fw), stair.f1, z0, True)]


def _profile(cut, stair, steps, z_start, h, forward, flight, sgn):
    """Stepped line of one flight, as (s, z) from its foot to its head."""
    b = stair.b
    if forward:
        x0 = 0
        step = b
    else:
        x0 = stair.f1 * b
        step = -b
    s0 = cut.s(stair.P(x0, 0))
    ds = sgn * step
    pts = [(s0, z_start)]
    z = z_start
    s_ = s0
    for k in range(steps + 1):
        z += h
        pts.append((s_, z))
        if k < steps:
            s_ += ds
            pts.append((s_, z))
    return pts


def _waist(pts, t):
    """Underside of a flight: from below its head back to below its foot."""
    (sa, za), (sb, zb) = pts[0], pts[-1]
    slope = math.hypot(sb - sa, zb - za) / (abs(sb - sa) or 1)
    return [(sb, zb - t * slope), (sa, za - t * slope)]


# ---- the second half: drawing a profile ------------------------------------------

def ve_lat_cat(L, d, lat, todo):
    """Draw a profile (from `lat_cat`, or from a drawing read); returns the extent
    (x0, y0, x1, y1) in sheet coordinates. Lines left for the handover go to `todo`."""
    S, cut = lat["S"], lat["cut"]
    s_min, s_max = lat["s_min"], lat["s_max"]
    slab, (bw, bh) = S["slab"], S["beam"]
    star = {k: (" *" if k in S["stars"] else "") for k in KET_CAU + ("foundation",)}
    z_of = {lv["name"]: lv["z"] for lv in lat["levels"]}
    lowest = lat["levels"][0]["name"]
    top = max(z_of.values())
    on_ground, ground = lat["on_ground"], lat["ground"]
    obstacles, solids = [], []  # every cut part drawn: room names keep off them

    def solid(poly, layer="S-CUTS"):
        L.solid(poly, layer)
        solids.append(poly)

    def line(a, b, layer):
        if a != b:  # a line from a point to itself stops CADCraft
            L.line(a, b, layer)

    def cut_band(z0, z1, gaps):
        """A solid band from s_min to s_max at z0..z1, broken by the gaps."""
        edges = [s_min]
        for a, b in sorted(gaps):
            edges += [max(a, s_min), min(b, s_max)]
        edges.append(s_max)
        for a, b in zip(edges[::2], edges[1::2]):
            if b - a > 1:
                solid(rect(a, z0, b, z1))

    for p in lat["plates"]:
        z = p["z"]
        cut_band(z - slab, z, p["gaps"] + p["glass"])
        for a, b in p["glass"]:
            line((a, z), (b, z), "A-GLAZ")
            line((a, z - slab / 3), (b, z - slab / 3), "A-GLAZ")
        for g in p["beams"]:
            solid(rect(max(g - bw / 2, s_min), z - slab - bh, min(g + bw / 2, s_max), z - slab))
    for s0, z0, s1, z1 in lat["parapets"]:
        solid(rect(s0, z0, s1, z1))
    for w in lat["walls"]:
        pieces = [(w["z0"], w["z_top"])]
        mid = (w["s0"] + w["s1"]) / 2
        for op in w["openings"]:
            lo, hi = op["lo"], op["hi"]
            pieces = [(a, b) for a, b in pieces for a, b in ((a, min(b, lo)), (max(a, hi), b)) if b - a > 1]
            layer = "A-GLAZ" if op["kind"] == "window" else "A-DOOR"
            line((mid, lo), (mid, hi), layer)
            if op["kind"] == "window":
                line((w["s0"], lo), (w["s1"], lo), layer)
        for a, b in pieces:
            solid(rect(w["s0"], a, w["s1"], b))

    # Footings under the walls cut on the ground floor (a strip the engineer sized), then the ground.
    z_ground_floor = z_of[lowest]
    fd = S["footing_depth"] if S["footings_drawn"] else slab + EARTH_BAND  # how deep the drawing goes
    for a, b in lat["footings"]:
        m = (a + b) / 2
        foot = min(ground, z_ground_floor) - fd  # under the lowest floor, basement included
        solid(rect(a, foot + 300, b, z_ground_floor - slab))
        solid(rect(m - S["footing_width"] / 2, foot, m + S["footing_width"] / 2, foot + 300))
    g0, g1 = lat["site"]
    if on_ground:
        line((g0, ground), (s_min, ground), "C-TOPO")
        line((s_max, ground), (g1, ground), "C-TOPO")
        necks = lat["footings"] or [(s_min, s_min), (s_max, s_max)]  # no footing: earth under the house too
        xs = [g0] + [v for a, b in necks for v in (a, b)] + [g1]
        for a, b in zip(xs[::2], xs[1::2]):
            if b - a < 50:
                continue
            inside_house = s_min <= a and b <= s_max
            ztop = (z_ground_floor - slab) if inside_house else ground
            L.pline(rect(a, ztop - EARTH_BAND, b, ztop), "C-TOPO")
            L.c("hatch", handles=["{last}"], pattern="ANSI31", scale=L.scale / 4)
        if g0 < s_min or g1 > s_max:
            todo.append("mặt cắt: mẫu tô đất ANSI31 cần người mở AutoCAD xem lại")
        name = MONG[S["foundation"]]
        if name and not S["footings_drawn"]:  # drawn by whoever does the structure, not guessed here
            label = f"{name.upper()}: THEO HỒ SƠ KẾT CẤU"
            zl = min(ground, z_ground_floor - slab) - EARTH_BAND - 1.5 * L.size("text")
            L.mtext(((s_min + s_max) / 2, zl), label, L.size("text"), "A-TEXT")
            obstacles.append(box((s_min + s_max) / 2, zl, text_width(label, L.size("text")), L.size("text")))
            fd += 3 * L.size("text")

    # Stairs: cut flights solid, with their rails; seen flights as lines; landings solid.
    for one in lat["stairs"]:
        for poly in one["cut"]:
            solid(poly)
        for poly in one.get("landing", []):
            if poly not in one["cut"]:
                solid(poly)
        for pts in one["seen"]:
            L.pline(pts, "A-ELEV", closed=False)
            solids.append(pts + [pts[-1], pts[0]])
        for a, b in one["rails"]:
            line(a, b, "A-RAIL")

    # Level marks, each with its storey's name, right of the building.
    xm = max(s_max, g1) + L.size("first_dim")
    roof = next((lv for lv in lat["levels"] if lv["kind"] == "roof"), None)
    zs = sorted(({ground} if on_ground else set()) | set(z_of.values())
                | ({z_of[roof["name"]] + S["parapet"]} if roof else set()))
    names_at = {lv["z"]: ("MÁI" if lv["kind"] == "roof" else level_title(d, lv["name"])) for lv in lat["levels"]}
    hgt = L.size("text")

    def wide(z):  # the mark (ky_hieu.cao_do_size) and the storey name after it
        return cao_do_size(L, z)[0] + (text_width(names_at[z], hgt) + hgt if z in names_at else 0)
    step_aside = max(wide(z) for z in zs) + hgt
    prev, shift = None, 0
    for z in zs:  # marks closer than their own height step aside, alternately, past the widest mark
        shift = (step_aside if shift == 0 else 0) if prev is not None and z - prev < hgt * 2.6 else 0
        obstacles += cao_do(L, (xm + shift, z), z)
        if z in names_at:  # one text height past the mark's number and underline
            label = names_at[z]
            at = (xm + shift + cao_do_size(L, z)[0] + text_width(label, hgt) / 2, z + hgt * 1.7)
            L.mtext(at, label, hgt, "A-ANNO")
            obstacles.append(box(at[0], at[1], text_width(label, hgt), hgt))
        prev = z

    # Vertical dimensions left of the building: the detailed chain nearest it (sills, heads, beam
    # undersides of the first wall the cut meets, landings), then the storeys, then the total.
    first = {}
    for w in sorted(lat["walls"], key=lambda w: w["s0"]):
        first.setdefault(w["level"], w)
    detail = set(zs)
    for w in first.values():
        detail.add(w["z_top"])
        for op in w["openings"]:
            detail |= {op["lo"], op["hi"]}
    for one in lat["stairs"]:
        detail |= set(one["landing_z"])
    detail = {z for z in detail if zs[0] <= z <= zs[-1]}
    xd = min(s_min, g0) - L.size("first_dim")
    obstacles += hang_kich_thuoc(L, "y", sorted(detail), xd, s_min, obstacles)
    xd -= L.size("dim_gap")
    obstacles += hang_kich_thuoc(L, "y", zs, xd, s_min, obstacles)
    xd -= L.size("dim_gap")
    obstacles += hang_kich_thuoc(L, "y", [zs[0], zs[-1]], xd, s_min, obstacles)
    # the footings' underside, below any basement; a flat's lowest slab
    bottom = min(ground, z_ground_floor) - fd if on_ground else z_ground_floor - slab - bh
    zb = bottom - L.size("first_dim")
    inside_grid = [g for g, _ in lat["grid"]]
    if len(inside_grid) >= 2:
        obstacles += hang_kich_thuoc(L, "x", inside_grid, zb, bottom, obstacles)
        zb -= L.size("dim_gap")
    obstacles += hang_kich_thuoc(L, "x", [s_min, s_max], zb, bottom, obstacles)
    r = L.size("grid_circle") / 2
    zr_ = zb - L.size("dim_gap") - r
    for g, label in lat["grid"]:
        L.line((g, zr_ + r), (g, top + S["parapet"] + 500), "A-GRID")
        L.circle((g, zr_), r, "A-GRID", linetype="Continuous")
        L.mtext((g, zr_), label, L.size("grid_text"), "A-GRID")

    # Build-up tags: a ring with the code, on a leader from the plate.
    tag_r = L.size("tag") / 2
    for t in lat["tags"]:
        at = (t["s"], t["z"] + 3 * tag_r)
        b_ = box(at[0], at[1], 2 * tag_r, 2 * tag_r)
        if any(overlaps(grow(b_, hgt / 4), o) for o in obstacles):
            at = (t["s"] + 3 * tag_r, t["z"] + 4 * tag_r)
            b_ = box(at[0], at[1], 2 * tag_r, 2 * tag_r)
        L.line((t["s"], t["z"]), (at[0], at[1] - tag_r), "A-ANNO")
        L.circle(at, tag_r, "A-ANNO")
        L.mtext(at, t["code"], hgt, "A-ANNO")
        obstacles.append(b_)

    # Every space the cut passes through is named, inside it and clear of what is cut.
    for room in lat["rooms"]:
        spots, z0 = room["spots"], room["z0"]
        mid = sum(spots) / len(spots)
        name = room["name"]
        lines_opts = [[name]]
        if ", " in name:
            lines_opts.append([name.split(", ", 1)[0] + ",", name.split(", ", 1)[1]])
        elif " " in name:
            lines_opts.append(name.split(" ", 1))
        placed = False
        for lines in lines_opts:
            w = max(text_width(t, hgt) for t in lines)
            tall = hgt * (1.5 * len(lines) - 0.5)
            for s_ in sorted(spots, key=lambda v: abs(v - mid)):
                if not (min(spots) <= s_ - w / 2 and s_ + w / 2 <= max(spots)):
                    continue
                for zc in (z0 + 1500, z0 + 1100, z0 + 1900, z0 + 2400, z0 + 700):
                    b_ = box(s_, zc, w, tall)
                    if any(overlaps(grow(b_, hgt / 4), o) for o in solids + obstacles):
                        continue
                    for i, t in enumerate(lines):
                        L.mtext((s_, zc + tall / 2 - hgt / 2 - i * 1.5 * hgt), t, hgt, "A-TEXT")
                    obstacles.append(b_)
                    placed = True
                    break
                if placed:
                    break
            if placed:
                break
        if not placed:
            todo.append(f"mặt cắt: tên {room['name']} ({room['level']}) không có chỗ")
    for v in lat["voids"]:
        span, zc = v["span"], v["z"]
        b_ = box((span[0] + span[1]) / 2, zc, text_width("Giếng trời", hgt), hgt)
        if not any(overlaps(grow(b_, hgt / 2), o) for o in solids + obstacles):
            L.mtext(((span[0] + span[1]) / 2, zc), "Giếng trời", hgt, "A-TEXT")
            obstacles.append(b_)

    # Title, the build-up legend under it, the note on the structure, the stairs' risers.
    tz = zr_ - r - 2 * L.size("title")
    mid = (s_min + s_max) / 2
    L.mtext((mid, tz), f"MẶT CẮT {lat['name']} - TL 1:{d['project']['scale']}", L.size("title"), "A-TEXT")
    name = MONG[S["foundation"]]
    mong = ""
    if name:
        mong = f", {name}{star['foundation']}" + (f" sâu {fd}{star['footing_depth']}" if S["footings_drawn"] else "")
    note = (f"Sàn {slab}{star['slab']}, dầm {bw}x{bh}{star['beam']}, bản thang {S['stair_waist']}{star['stair_waist']}, "
            f"lan can thang {S['rail_height']}{star['rail_height']}{mong}: kết cấu ước để vẽ, bên làm kết cấu tính. "
            "Cao độ: m.")
    lines = [note]
    for one in lat["stairs"]:
        mark = "" if du_lieu.nguoi_dua(one["by"]) else " *"
        lines.append(f"Thang {one['id']} ({one['level']}): {one['risers']} bậc{mark}, cổ bậc {one['tread_h']:.0f}"
                     + (f", vế {' + '.join(map(str, one['flights']))} bậc" if len(one["flights"]) > 1 else ""))
        if mark:
            used = {}
            target = du_lieu.lay(d, "riser_target", used)
            todo.append(f"mặt cắt: thang {one['id']} ({one['level']}) chia {one['risers']} bậc * theo cổ bậc mục tiêu "
                        f"{target} ({used['riser_target'][2]}); số bậc do AI chia, KTS xác nhận")
    starred = any(S["stars"]) or any(not du_lieu.nguoi_dua(one["by"]) for one in lat["stairs"])
    if starred:
        lines.append(SAO)
    zt = tz - 1.6 * L.size("title")
    for t in lines:
        L.mtext((mid, zt), t, hgt, "A-TEXT")
        zt -= 1.6 * hgt
    x1 = xm + 2 * step_aside + 2000
    assemblies = d.get("assemblies") or {}
    used = sorted({t["code"] for t in lat["tags"]} | set(assemblies))
    y_low = zt
    if used:  # one row per layer, top down; a layer without a thickness is the structure's
        rows = []
        for code in used:
            a = assemblies[code]
            for j, x in enumerate(a["layers"]):
                rows.append([code if j == 0 else "", a["what"] if j == 0 else "", x["material"],
                             str(x["thickness"]) if x.get("thickness") else "theo kết cấu"])
            given = sum(x["thickness"] for x in a["layers"] if isinstance(x.get("thickness"), int))
            rows.append(["", "", "Tổng các lớp ngoài kết cấu", str(a.get("total", given))])
        tb = bang(L, x1 + L.size("first_dim"), top + S["parapet"], "BẢNG CẤU TẠO",
                  [("MÃ", 12), ("TÊN", 30), ("CÁC LỚP, TỪ TRÊN XUỐNG", 90), ("DÀY", 22)], rows)
        x1 = max(x1, tb[2])
        y_low = min(y_low, tb[1])
    return (min(xd, g0) - 3 * L.size("dim_gap"), y_low - 2 * L.size("title"), x1, top + S["parapet"] + 1500)


def mat_cat(L, d, section, origin, floors=None):
    """Draw one section; returns the list of things left for the user and the
    extent (x0, y0, x1, y1) in sheet coordinates, or None when nothing was drawn.
    `floors`: {level: Floor}, built once by the caller (built here when not given)."""
    L.origin = origin
    todo = []
    if section.get("from"):  # from the architect's drawing: lib/dung.py puts the readings in d["_ban_ve"]
        reading = (d.get("_ban_ve") or {}).get(section["from"])
        got = tu_ban_ve(d, section, reading, todo) if reading else None
        if got is None:
            if not reading:
                todo.append(f"mặt cắt {section['name']}: chưa có bản đọc của {section['from']} (doc_ban_ve.py --gop)")
            return todo, None
        d, floors = got
    floors = floors or {lv["name"]: Floor(d, lv["name"]) for lv in d["levels"]}
    lat = lat_cat(d, section, floors, todo)
    if lat is None:
        return todo, None
    ext = ve_lat_cat(L, d, lat, todo)
    return todo + list(ALWAYS_MISSING), ext
