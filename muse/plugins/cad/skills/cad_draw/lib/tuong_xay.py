"""Masonry wall plan of one floor (references/khau/tuong-xay.md): the plan the mason sets out
from. Walls hatched by wall type, a chain of dimensions across each room from outer face to
outer face (every clear span and every wall thickness on the way), a chain along each inner
wall that holds an opening (jambs, the faces of the walls meeting it), a cloud on each wall
panel longer than the data's threshold for its thickness, and the legend of wall types.

The chains inside the building go on A-DIMS-TX, so scripts/dxf_check.py can hold every point
they measure to a wall face. Their points come from the rectangles of the walls, columns and
openings of the table (bang_so.Floor), the same rectangles the plan's wall outline is made of.
Material, wet-room wall base and the panel threshold come from the table, else from the data
by building type (du_lieu.lay); a material neither gives stops the sheet, to be asked.
"""
import math

import build_mau
import du_lieu
from bang_so import Floor
from hinh import bbox, inside
from lenh import Lenh, text_width
from mat_bang import bang, box, chong, grow, hang_kich_thuoc, overlaps

DOC = {"data": ("wall_material", "wet_wall_base", "masonry_stiffener"),
       "table": ("levels", "grid", "floors", "types.walls", "types.openings")}
DIMS = "A-DIMS-TX"
PATT = "A-WALL-PATT"
# One hatch per wall type, in the table's order: (angles of its lines, paper mm between lines, words).
PATTERNS = (((45,), 1.0, "nét chéo 45°"), ((135,), 1.0, "nét chéo 135°"),
            ((45, 135), 1.5, "lưới chéo"), ((45,), 0.5, "nét chéo 45° dày"))
TOL = 0.5  # mm
ALWAYS_MISSING = ("chưa vẽ: tường lửng, tường chắn mái",
                  "chưa vẽ: chân tường khu ướt, lanh tô, giằng trên hình (chỉ ghi chú)")


def nghin(v):
    """4600 -> "4.600"."""
    return f"{round(v):,}".replace(",", ".")


# ---- the wall mass along a line -----------------------------------------------------

def khoi(f):
    """(mass, cuts): the boxes of the solid square walls and the columns, and of the openings cut
    into those walls, as (x0, y0, x1, y1); the boxes the plan's wall outline is made of."""
    walls = [w for w in f.walls if w.square and w.t > 0]
    mass = [bbox(w.rect()) for w in walls] + [bbox(c["rect"]) for c in f.columns]
    cuts = [bbox(o.wall.rect(*o.span)) for o in f.openings if o.wall in walls]
    return mass, cuts


def _along(b, axis):
    """A box as (along0, along1, across0, across1) for a line along `axis`."""
    return (b[0], b[2], b[1], b[3]) if axis == "x" else (b[1], b[3], b[0], b[2])


def runs(mass, cuts, axis, c):
    """The stretches of wall mass a line along `axis` at the other coordinate `c` passes through,
    sorted, openings taken out: [(a, b)]."""
    spans = sorted((a0, a1) for a0, a1, o0, o1 in (_along(b, axis) for b in mass) if o0 < c < o1)
    merged = []
    for a, b in spans:
        if merged and a <= merged[-1][1] + TOL:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    for a0, a1, o0, o1 in (_along(b, axis) for b in cuts):
        if not o0 < c < o1:
            continue
        out = []
        for a, b in merged:
            if a1 <= a or a0 >= b:
                out.append((a, b))
                continue
            if a0 > a + TOL:
                out.append((a, a0))
            if a1 < b - TOL:
                out.append((a1, b))
        merged = out
    return merged


def qua_cua(cuts, axis, c):
    """How many openings the line passes through along its length."""
    return sum(o0 < c < o1 for _, _, o0, o1 in (_along(b, axis) for b in cuts))


def sat_mep(mass, cuts, axis, c):
    """The line runs on (or within TOL of) a face: which side it measures would be a guess."""
    return any(abs(c - o) <= TOL for b in mass + cuts for o in _along(b, axis)[2:])


def chuoi_xuyen(mass, cuts, axis, c):
    """The points of a chain across the building at `c`: where mass meets space, from the first
    outer face to the last."""
    return [p for a, b in runs(mass, cuts, axis, c) for p in (a, b)]


# ---- placing a chain ---------------------------------------------------------------

def ke(L, axis, pts, at, face, obstacles, Lx=None):
    """Draw a chain with hang_kich_thuoc onto Lx (a scratch Lenh when None, to try a spot): (its
    line's box, its numbers' boxes, every box it took)."""
    got = hang_kich_thuoc(Lx or Lenh(L.scale), axis, pts, at, face, obstacles, layer=DIMS, pad=L.size("text"))
    n = len({round(v, 3) for v in pts})
    return got[n], got[n + 1:], got


def vuong(line, nums, obstacles, numbers):
    """How much a chain placed by `ke` (its line's box and its numbers' boxes, a number too wide for
    its gap moved out) would cover: its numbers on anything drawn or on each other, and its line
    across the numbers of chains already drawn (`numbers`); as shared area, so a corner of a small
    number weighs little and a whole number on a stair a lot."""
    return (sum(chong(n, o) for n in nums for o in obstacles)
            + sum(chong(n, m) for i, n in enumerate(nums) for m in nums[i + 1:])
            + sum(chong(line, m) for m in numbers))


def ung_vien(L, mass, cuts, axis, outline, start, obstacles, numbers, seen):
    """The spots a chain across one room along `axis` may take: the line at the room's label point,
    then a step and a half of text height either way, inside the room, never on a face. Each spot:
    {c, pts, cuts (openings it passes, each one skipping its wall), cost (vuong), k (how far from
    the label point), line and numbers (None when the same chain is drawn already)}."""
    x0, y0, x1, y1 = bbox(outline)
    lo, hi = (y0, y1) if axis == "x" else (x0, x1)
    h = L.size("text")
    step, out = 1.5 * h, []
    for k in range(0, 2 * math.ceil((hi - lo) / step) + 1):
        off = step * ((k + 1) // 2)
        c = start + (off if k % 2 else -off)
        if not lo + h <= c <= hi - h or sat_mep(mass, cuts, axis, c):
            continue
        pts = chuoi_xuyen(mass, cuts, axis, c)
        if len(pts) < 4:  # a chain needs a wall on each side of the room
            continue
        if (axis, tuple(round(p) for p in pts)) in seen:
            out.append({"c": c, "pts": pts, "cuts": qua_cua(cuts, axis, c), "cost": 0.0, "k": k,
                        "line": None, "nums": []})
            continue
        line, nums, _ = ke(L, axis, pts, c, c, obstacles)
        out.append({"c": c, "pts": pts, "cuts": qua_cua(cuts, axis, c), "k": k, "line": line, "nums": nums,
                    "cost": vuong(line, nums, obstacles, numbers)})
    return out


def cap_chuoi(hx, hy):
    """The pair of spots (across, up) for one room: fewest openings passed, then least covered,
    counting each chain's line across the other's numbers, then nearest the label point. Either
    may be None when its axis has no spot."""
    def cross(a, b):
        if a is None or b is None or a["line"] is None or b["line"] is None:
            return 0.0
        return sum(chong(a["line"], n) for n in b["nums"]) + sum(chong(b["line"], n) for n in a["nums"])
    best = None
    for a in hx or [None]:
        for b in hy or [None]:
            parts = [x for x in (a, b) if x]
            key = (sum(x["cuts"] for x in parts), sum(x["cost"] for x in parts) + cross(a, b),
                   sum(x["k"] for x in parts))
            if best is None or key < best[0]:
                best = (key, a, b)
    return best[1], best[2]


def cham(mass, own, axis, face, side, ea, eb):
    """The stretches along a wall where another wall or a column meets its face `face` on `side`
    (+1: beyond the face, -1: before it), clipped to the wall's extent [ea, eb]."""
    out = []
    for b in mass:
        if b == own:
            continue
        a0, a1, o0, o1 = _along(b, axis)
        if a1 <= ea + TOL or a0 >= eb - TOL:
            continue
        reaches = (o0 <= face + TOL and o1 > face + TOL) if side > 0 else (o1 >= face - TOL and o0 < face - TOL)
        if reaches:
            out.append((max(a0, ea), min(a1, eb)))
    return sorted(out)


def chuoi_tuong(w, ops, mass, side):
    """(points, face) of the chain along wall w on one side: each jamb of its openings, the faces of
    the walls and columns meeting that side, and its ends where nothing meets them; from the last
    of those before the first opening to the first after the last opening."""
    b = bbox(w.rect())
    axis = "x" if abs(w.u[1]) < 1e-9 else "y"
    ea, eb, blo, bhi = _along(b, axis)
    face = bhi if side > 0 else blo
    sup = cham(mass, b, axis, face, side, ea, eb)
    pts = {p for s in sup for p in s if ea + TOL < p < eb - TOL}
    if not any(s[0] <= ea + TOL for s in sup):
        pts.add(ea)
    if not any(s[1] >= eb - TOL for s in sup):
        pts.add(eb)
    jambs = sorted({w.at(s, 0)[0 if axis == "x" else 1] for o in ops for s in o.span})
    pts = sorted(pts)
    before = [p for p in pts if p <= jambs[0] + TOL]
    after = [p for p in pts if p >= jambs[-1] - TOL]
    if not before or not after:
        return None, face
    inner = [p for p in pts if before[-1] < p < after[0]]
    return sorted(set([before[-1], *inner, after[0], *jambs])), face


def mat_ngoai(w, ext):
    """The wall stands on a facade, where the plan's outer row already places its openings
    (build_mau.ve_tang's rule)."""
    b, (X0, Y0, X1, Y1), near = bbox(w.rect()), ext, build_mau.FACADE_REACH
    if abs(w.u[1]) < 1e-9:
        return b[1] - Y0 <= near or Y1 - b[3] <= near
    return b[0] - X0 <= near or X1 - b[2] <= near


# ---- wall panels, hatching ---------------------------------------------------------------

def nguong(rows, t):
    """The threshold for a wall t thick in rows [[thickest wall, limit], …], or None above them all."""
    return next((lim for tmax, lim in sorted(rows) if t <= tmax), None)


def doan_dai(w, ops, mass, rows):
    """The panels of wall w longer than its thickness's limit in `rows` (masonry_stiffener's
    panel_max): [(a, b, limit)]. A panel runs between supports: a wall or column meeting the wall,
    crossing it or standing in it, and a door or other opening of full height, which stops the
    masonry (a window does not: the wall goes on under it)."""
    limit = nguong(rows, w.t)
    if limit is None:
        return []
    b = bbox(w.rect())
    axis = "x" if abs(w.u[1]) < 1e-9 else "y"
    ea, eb, blo, bhi = _along(b, axis)
    sup = []
    for r in mass:
        a0, a1, o0, o1 = _along(r, axis)
        if r != b and a1 > ea + TOL and a0 < eb - TOL and o0 <= bhi + TOL and o1 >= blo - TOL:
            sup.append((max(a0, ea), min(a1, eb)))
    k = 0 if axis == "x" else 1
    sup += [tuple(sorted(w.at(s, 0)[k] for s in o.span)) for o in ops if o.kind != "window"]
    sup.sort()
    edges, cur = [], ea
    for a, c in sup:
        if a > cur + TOL:
            edges.append((cur, a))
        cur = max(cur, c)
    if eb > cur + TOL:
        edges.append((cur, eb))
    return [(a, c, limit) for a, c in edges if c - a > limit + TOL]


def manh(w, ops):
    """The pieces of wall w between its openings, as boxes."""
    spans = sorted(o.span for o in ops)
    out, cur = [], 0.0
    for a, b in spans:
        if a > cur + TOL:
            out.append(bbox(w.rect(cur, a)))
        cur = max(cur, b)
    if w.length > cur + TOL:
        out.append(bbox(w.rect(cur, w.length)))
    return out


def to_net(L, b, angles, gap):
    """Hatch lines at 45° or 135° inside box b, `gap` mm apart on a lattice shared by every box,
    so the pieces of one wall join up."""
    x0, y0, x1, y1 = b
    step = gap * math.sqrt(2)
    for ang in angles:
        if ang == 45:  # y = x - k
            lo, hi = x0 - y1, x1 - y0
            ends = lambda k: (max(x0, y0 + k), min(x1, y1 + k))  # noqa: E731
            pt = lambda x, k: (x, x - k)  # noqa: E731
        else:  # 135: y = k - x
            lo, hi = x0 + y0, x1 + y1
            ends = lambda k: (max(x0, k - y1), min(x1, k - y0))  # noqa: E731
            pt = lambda x, k: (x, k - x)  # noqa: E731
        k = math.ceil(lo / step) * step
        while k < hi:
            a, c = ends(k)
            if c - a > TOL:
                L.line(pt(a, k), pt(c, k), PATT)
            k += step


def du_lieu_can(d):
    """The data keys this step will read for table d (thieu.py asks the empty ones): wall_material
    only when a wall type with a thickness has no `material` of its own."""
    walls = d.get("types", {}).get("walls", {}) if isinstance(d.get("types"), dict) else {}
    own = all(isinstance(t, dict) and t.get("material") for t in walls.values()
              if isinstance(t, dict) and t.get("thickness", 0) > 0)
    # a sheet drawn from the architect's drawing has wall types of its own, none with a material
    read = any(isinstance(s, dict) and s.get("from") and str(s.get("drawing", "")).startswith("masonry:")
               for s in d.get("sheets") or [])
    return tuple(k for k in DOC["data"] if not (k == "wall_material" and own and not read))


def sao(src):
    """A value read through du_lieu.lay carries the star: chosen by the model, or taken from data
    with no source."""
    return "chưa có nguồn" in src or "by: model" in src or "by: default" in src


def vat_lieu(d, code, mac):
    """(material, starred) of a wall type: its own `material`, else the project's wall_material from
    the data by building type (du_lieu.lay, which stops when the data has none)."""
    own = d["types"]["walls"][code].get("material")
    if own:
        return own, d["types"]["walls"][code].get("by") in ("model", "default")
    value = du_lieu.lay(d, "wall_material", mac)
    return du_lieu.chu(value), sao(mac["wall_material"][2])


def ve_tuong_xay(L, d, level, origin, floor=None, arrivals=None):
    """The masonry wall plan of one level onto L. Returns (todo, extent). A new wall whose material
    neither its type nor the data gives stops the sheet (ValueError), to be asked. `arrivals`: the
    stairs of other floors coming up to this one, when the caller has them (build_mau.ve_tang)."""
    f = floor or Floor(d, level)
    mac = {}
    codes = [c for c, t in d["types"]["walls"].items() if t["thickness"] > 0]
    new_codes = {w.type for w in f.walls if w.t > 0 and w.phase == "new"}
    materials = {c: vat_lieu(d, c, mac) for c in codes if c in new_codes}  # stops before anything is drawn
    stiff = du_lieu.lay(d, "masonry_stiffener", mac)
    base = du_lieu.lay(d, "wet_wall_base", mac)
    todo, ext, nen = build_mau.ve_tang(L, d, level, origin, arrivals=arrivals, floor=f, phong=False, nhan=False,
                                       noi_that=False, title="MẶT BẰNG TƯỜNG XÂY {name} - TL 1:{scale}")
    L.c("layer.new", name=DIMS, color=1)  # beside A-DIMS (red) and A-PATT (magenta) of assets/mau.dxf
    L.c("layer.new", name=PATT, color=6)
    if nen is None:
        return todo, None
    obstacles = list(nen["obstacles"])
    mass, cuts = khoi(f)
    X0, Y0, X1, Y1 = (min(b[0] for b in mass), min(b[1] for b in mass), max(b[2] for b in mass),
                      max(b[3] for b in mass))
    obstacles += [[(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])] for b in mass]  # no number on a wall
    ops = {}
    for o in f.openings:
        ops.setdefault(o.wall.id, []).append(o)

    # Hatch each new wall by its type; a wall that stands already stays open.
    index = {c: k for k, c in enumerate(codes)}
    for w in f.walls:
        if w.t > 0 and w.square and w.phase == "new":
            angles, gap, _ = PATTERNS[index[w.type] % len(PATTERNS)]
            for b in manh(w, ops.get(w.id, [])):
                to_net(L, b, angles, gap * L.scale)
    if len(codes) > len(PATTERNS):
        todo.append(f"{level}: {len(codes)} loại tường mà chỉ có {len(PATTERNS)} mẫu tô; loại thứ "
                    f"{len(PATTERNS) + 1} trở đi dùng lại mẫu")

    # Chains along each inner wall holding an opening first (they must stay by their wall), then
    # across each room, each placed clear of the numbers drawn before it.
    h = L.size("text")
    numbers = []
    for w in f.walls:
        if not (w.t > 0 and w.square and ops.get(w.id)) or mat_ngoai(w, (X0, Y0, X1, Y1)):
            continue
        axis = "x" if abs(w.u[1]) < 1e-9 else "y"
        best = None
        for side in (1, -1):
            pts, face = chuoi_tuong(w, ops[w.id], mass, side)
            if not pts or len(pts) < 2:
                continue
            at = face + side * 2 * h
            line, nums, _ = ke(L, axis, pts, at, face, obstacles)
            score = vuong(line, nums, obstacles, numbers)
            if best is None or score < best[0]:
                best = (score, pts, face, at)
        if best is None:
            todo.append(f"{level}: tường {w.id}: chuỗi định vị ô cửa không có chỗ")
            continue
        _, pts, face, at = best
        _, nums, took = ke(L, axis, pts, at, face, obstacles, L)
        numbers += nums
        obstacles += took
    seen = set()
    for r in f.rooms:
        info = nen["rooms"].get(r["id"])
        if info is None:
            continue
        pair = cap_chuoi(*(ung_vien(L, mass, cuts, axis, info["outline"], r["at"][1 if axis == "x" else 0],
                                    obstacles, numbers, seen) for axis in ("x", "y")))
        for axis, spot in zip(("x", "y"), pair):
            if spot is None:
                todo.append(f"{level}: {r['name']}: chuỗi kích thước {'ngang' if axis == 'x' else 'dọc'} không có chỗ")
                continue
            pts, c = spot["pts"], spot["c"]
            key = (axis, tuple(round(p) for p in pts))
            if key in seen:
                continue
            seen.add(key)
            if qua_cua(cuts, axis, c):
                todo.append(f"{level}: {r['name']}: chuỗi {'ngang' if axis == 'x' else 'dọc'} đi qua ô cửa, "
                            "bỏ qua bức tường có cửa ở đó")
            _, nums, took = ke(L, axis, pts, c, c, obstacles, L)
            numbers += nums
            obstacles += took
    if not nen["rooms"]:
        todo.append(f"{level}: không phòng kín nào trên mặt bằng: chưa có chuỗi kích thước xuyên phòng")

    # Panels longer than the threshold: a cloud, for the structure's party to look at.
    long_ = []
    for w in f.walls:
        if w.t > 0 and w.square and w.phase == "new":
            for a, c, limit in doan_dai(w, ops.get(w.id, []), mass, stiff["panel_max"]):
                long_.append((w, a, c))
                axis = "x" if abs(w.u[1]) < 1e-9 else "y"
                b = bbox(w.rect())
                poly = box((a + c) / 2, (b[1] + b[3]) / 2, c - a, b[3] - b[1]) if axis == "x" else \
                    box((b[0] + b[2]) / 2, (a + c) / 2, b[2] - b[0], c - a)
                note = khoanh(L, poly, f"BT {nghin(c - a)}",
                              obstacles, [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)])
                if note:
                    obstacles.append(note)
                todo.append(f"{level}: tường {w.id} dày {w.t}: đoạn dài {nghin(c - a)} quá {nghin(limit)}, bên kết "
                            "cấu xem bổ trụ, giằng" + ("" if note else " (lời ghi không có chỗ)"))

    # The legend of wall types and the notes.
    rows = []
    starred = False
    here = {w.type for w in f.walls if w.t > 0}
    for c in (c for c in codes if c in here):  # the types standing on this floor
        t = d["types"]["walls"][c]
        mat, dflt = materials.get(c, (t.get("material") or "tường có sẵn", False))
        starred = starred or dflt
        rows.append([c, str(t["thickness"]), f"{mat} *" if dflt else mat,
                     PATTERNS[index[c] % len(PATTERNS)][2] if c in new_codes else "không tô (có sẵn)"])
    wet = [r["name"] for r in f.rooms if r["use"] == "wet"]
    base_star = sao(mac["wet_wall_base"][2])
    notes = ["Kích thước trong nhà đo tới mặt tường thô (chưa trát). Mỗi chuỗi chạy giữa hai mặt ngoài cùng, "
             "ghi khoảng trống và bề dày từng tường nó đi qua.",
             "Lanh tô trên mọi ô cửa xây mới; giằng tường, trụ bổ tường theo kết cấu."]
    if wet:
        notes.append(f"Chân tường khu ướt ({', '.join(wet)}): {du_lieu.chu(base)}" + (" *" if base_star else "")
                     + "; chống thấm theo tờ lát sàn.")
    if long_:
        notes.append("Đám mây ghi BT và chiều dài: đoạn tường giữa hai chỗ tựa dài quá ngưỡng thông lệ của bề dày đó "
                     f"({', '.join(f'{t} tới {nghin(m)}' for t, m in sorted(stiff['panel_max']))}); bên kết cấu xem "
                     "bổ trụ, giằng.")
    storey = next(lv.get("height") for lv in d["levels"] if lv["name"] == level)
    for t in sorted({w.t for w in f.walls if w.t > 0 and w.phase == "new"}):
        hmax = nguong(stiff["height_max"], t)
        if storey and hmax and storey > hmax:
            notes.append(f"Tường dày {t}, tầng cao {nghin(storey)} > {nghin(hmax)}: giằng ngang theo kết cấu.")
            todo.append(f"{level}: tường dày {t} cao quá {nghin(hmax)} (tầng cao {nghin(storey)}), bên kết cấu xem giằng ngang")
    if any(w.phase == "existing" for w in f.walls if w.t > 0):
        notes.append("Tường có sẵn không tô; tường xây mới tô theo loại.")
    if starred:
        notes.append("Số có dấu *: AI chọn hay lấy mặc định, chưa có nguồn; KTS xem khi duyệt.")
    leg = bang(L, ext[0], ext[1] - 2 * L.size("title"), "BẢNG LOẠI TƯỜNG",
               [("MÃ", 20), ("DÀY", 20), ("VẬT LIỆU", 80), ("KÝ HIỆU TÔ", 40)], rows, notes)
    todo += list(ALWAYS_MISSING)
    what, _, src = mac["masonry_stiffener"]
    mac["masonry_stiffener"] = (what, "đoạn " + ", ".join(f"{t} tới {nghin(m)}" for t, m in sorted(stiff["panel_max"]))
                                + "; cao " + ", ".join(f"{t} tới {nghin(m)}" for t, m in sorted(stiff["height_max"])), src)
    return todo + du_lieu.dong(mac), (ext[0], leg[1], max(ext[2], leg[2]), ext[3])


def khoanh(L, poly, what, obstacles, within):
    """A revision cloud around a wall panel and a short note on A-REVS, inside `within`; the note's
    box, or None when it found no free spot (mat_bang.danh_dau's placement, with this sheet's words)."""
    x0, y0, x1, y1 = bbox(poly)
    pad = L.size("text")
    L.revcloud((x0 - pad, y0 - pad), (x1 + pad, y1 + pad))
    h = L.size("text")
    w = text_width(what, h)
    for p in (((x0 + x1) / 2, (y0 + y1) / 2 + pad + h), ((x0 + x1) / 2, y1 + pad + h),
              ((x0 + x1) / 2, y0 - pad - h)):
        b = box(p[0], p[1], w, h)
        if within and not all(inside(v, within) for v in b):
            continue
        if not any(overlaps(grow(b, h / 2), o) for o in obstacles):
            L.mtext(p, what, h, "A-REVS")
            return b
    return None
