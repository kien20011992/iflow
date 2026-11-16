"""Door and window sheets (references/khau/cua.md): the location plan of one
floor, the schedule of opening types counted floor by floor, and the type
elevations built from that schedule.

`kiem` checks what these sheets read, `dem` counts the openings standing on
each floor by type code (every cluster placement unrolled), those to make
apart from those kept as they stand (phase existing), and `ve_dinh_vi`,
`ve_bang_cua`, `ve_chi_tiet` draw onto a `Lenh`, each returning (todo, extent).
Codes, sizes and counts come from the table. A number of leaves it leaves
open is read off the plan, which draws one leaf (CANH_MAT_BANG); the hardware
note comes from the data by building type (du_lieu.lay). Both are listed in
the todo with "mặc định:".
"""
import math
from collections import Counter

import build_mau
import du_lieu
from bang_so import Floor
from hinh import bbox
from lenh import text_width
from mat_bang import bang, box, grow, hang_kich_thuoc, overlaps, tieu_de
from tuong_xay import khoi

KIND = {"door": "Cửa đi", "window": "Cửa sổ", "shutter": "Cửa cuốn", "opening": "Ô trống"}
CANH_MAT_BANG = 1  # the plan library draws one leaf per door
# How a cell of a type's `panes` opens, and its word in the schedule.
OPS = {"fixed": "cố định", "swing": "quay", "slide": "trượt", "awning": "hất"}
PARTS = (("glass", "Kính"), ("frame", "Khuôn"), ("leaf", "Cánh"))  # materials, each its own line
KEPT_TITLE = "CỬA HIỆN TRẠNG GIỮ LẠI"  # scripts/plan_check.KEPT_TITLE is the checker's copy


def _so(v):
    return isinstance(v, int) and not isinstance(v, bool) and v > 0


def kiem_o(code, t):
    """Errors in a type's `panes`: tiers from the bottom up, each {height, cells: [{width, op, hinge,
    glass}]}; the cells of a tier add up to the type's width, the tiers to its height."""
    p, panes, errs = f"types.openings.{code}.panes", t["panes"], []
    if t.get("kind") not in ("door", "window"):
        return [f"{p}: chỉ cửa đi và cửa sổ chia ô"]
    if not (isinstance(panes, list) and panes):
        return [f"{p}: là danh sách tầng ô từ dưới lên, mỗi tầng {{height, cells}}"]
    total = 0
    for i, tier in enumerate(panes):
        q = f"{p}[{i}]"
        if not isinstance(tier, dict) or not _so(tier.get("height")):
            errs.append(f"{q}.height: chiều cao tầng ô là số mm dương")
            continue
        total += tier["height"]
        cells = tier.get("cells")
        if not (isinstance(cells, list) and cells and all(isinstance(c, dict) for c in cells)):
            errs.append(f"{q}.cells: danh sách ô {{width, op}}")
            continue
        for j, c in enumerate(cells):
            r = f"{q}.cells[{j}]"
            if not _so(c.get("width")):
                errs.append(f"{r}.width: bề rộng ô là số mm dương")
            if c.get("op") not in OPS:
                errs.append(f"{r}.op: {c.get('op')!r} không thuộc {', '.join(OPS)}")
            elif c["op"] == "swing" and c.get("hinge") not in ("left", "right"):
                errs.append(f"{r}.hinge: ô quay cần bản lề left hay right (nhìn từ ngoài)")
            if "glass" in c and not isinstance(c["glass"], bool):
                errs.append(f"{r}.glass: true hay false")
        widths = sum(c["width"] for c in cells if _so(c.get("width")))
        if widths != t.get("width"):
            errs.append(f"{q}.cells: các ô cộng {widths}, mã rộng {t.get('width')}")
    if "height" not in t:
        errs.append(f"{p}: mã chia ô cần chiều cao (height)")
    elif total and total != t["height"]:
        errs.append(f"{p}: các tầng ô cộng {total}, mã cao {t['height']}")
    first = panes[0].get("cells") if isinstance(panes[0], dict) else None
    if t["kind"] == "door" and isinstance(first, list) and all(isinstance(c, dict) for c in first):
        n, plan = sum(c.get("op") != "fixed" for c in first), t.get("leaves", CANH_MAT_BANG)
        if n != plan:  # the plan draws `leaves`; the elevation and the schedule read the cells
            errs.append(f"{p}[0]: tầng ô dưới mở {n} cánh mà mặt bằng vẽ {plan} (leaves); ghi leaves = {n} "
                        "hay sửa ô cho khớp")
    return errs


def kiem(d):
    """Errors, each "path: what is wrong": an opening written with a size of its
    own that differs from its type's (one code, two sizes), a malformed
    `leaves`, `what`, material part or `panes` on a type."""
    types = d["types"]["openings"]
    errs = []
    for code, t in types.items():
        if "leaves" in t and not (isinstance(t["leaves"], int) and t["leaves"] > 0):
            errs.append(f"types.openings.{code}.leaves: {t['leaves']!r} phải là số cánh nguyên dương")
        if "what" in t and not (isinstance(t["what"], str) and t["what"].strip()):
            errs.append(f"types.openings.{code}.what: cần chữ tả vật liệu, kiểu mở")
        for k, _ in PARTS:
            if k in t and not (isinstance(t[k], str) and t[k].strip()):
                errs.append(f"types.openings.{code}.{k}: cần chữ tả vật liệu")
        if "panes" in t:
            errs += kiem_o(code, t)
    blocks = [(f"floors.{k}", b) for k, b in d["floors"].items()]
    blocks += [(f"clusters.{k}", b) for k, b in d.get("clusters", {}).items()]
    for path, b in blocks:
        for i, o in enumerate(b.get("openings", [])):
            t = types.get(o.get("type"), {})
            for k in ("width", "height", "sill"):
                if k in o and o[k] != t.get(k):
                    errs.append(f"{path}.openings[{i}].{k}: cửa {o.get('id')} mang mã {o.get('type')} nhưng {k} "
                                f"{o[k]}, loại đó ghi {t.get(k)}: đặt mã mới hay sửa cửa")
    return errs


def dem(d, giu=False):
    """{code: {level: count}} of the openings to make (phase new), or with
    giu=True of those kept as they stand (phase existing): codes in the
    table's order, only those used; levels in order, only those with one."""
    phase = "existing" if giu else "new"
    n = Counter((op.label, lv["name"]) for lv in d["levels"] for op in Floor(d, lv["name"]).openings
                if op.phase == phase)
    levels = [lv["name"] for lv in d["levels"] if any(name == lv["name"] for _, name in n)]
    return {c: {lv: n[(c, lv)] for lv in levels} for c in d["types"]["openings"] if any(k == c for k, _ in n)}


def _dung(d):
    errs = kiem(d)
    if errs:
        raise ValueError("; ".join(errs))


def co(t):
    """The size line beside a tag: width × height, and a window's sill as a level in metres to the
    millimetre, "1200×1400 +0.900"."""
    size = f"{t['width']}×{t['height']}" if "height" in t else f"{t['width']}"
    return size + (f" +{t['sill'] / 1000:.3f}" if t["kind"] == "window" and "sill" in t else "")


def ve_dinh_vi(L, d, level, origin, floor=None):
    """Location plan: the floor plan without furniture; each opening carries its
    type code in the plan's own ring, and beside the ring its size (and a
    window's sill), so the builder need not turn to the schedule."""
    _dung(d)
    f = floor or Floor(d, level)
    todo, ext, nen = build_mau.ve_tang(L, d, level, origin, floor=f, noi_that=False,
                                       title="MẶT BẰNG ĐỊNH VỊ CỬA {name} - TL 1:{scale}")
    if ext is None:
        return todo, None
    h, obstacles = L.size("text"), list(nen["obstacles"])
    obstacles += [[(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])] for b in khoi(f)[0]]  # never on a wall
    obstacles += [w.rect() for w in f.walls if w.t > 0 and not w.square]  # a slanted one either
    types = d["types"]["openings"]
    centres = {k: ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for k, b in ((k, bbox(v)) for k, v in nen["rings"].items())}
    for op in f.openings:
        ring = nen["rings"].get(op.id)
        if ring is None:
            continue  # ve_tang has said the tag found no spot
        x0, y0, x1, y1 = bbox(ring)
        cx, cy, r = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2
        txt = co(types[op.label])
        tw = 1.3 * text_width(txt, h)  # the rendered font runs wider than the checks' estimate
        near = [(cx, y0 - 0.9 * h), (cx, y1 + 0.9 * h), (x1 + tw / 2 + h / 2, cy), (x0 - tw / 2 - h / 2, cy)]
        # then a little farther: beside the ring a line up or down, and below or above with a gap
        near += [(x1 + tw / 2 + h / 2, cy - h), (x1 + tw / 2 + h / 2, cy + h), (x0 - tw / 2 - h / 2, cy - h),
                 (x0 - tw / 2 - h / 2, cy + h), (cx, y0 - 2 * h), (cx, y1 + 2 * h)]
        # and below or above, the line starting or ending under the ring
        near += [(cx + s_ * (tw / 2 - r), y + dy) for s_ in (1, -1) for y, dy in ((y0, -0.9 * h), (y1, 0.9 * h),
                                                                             (y0, -2 * h), (y1, 2 * h))]
        for p in near:
            b = box(p[0], p[1], tw, h)
            own = math.dist(p, (cx, cy))
            if any(k != op.id and math.dist(p, q) < own for k, q in centres.items()):
                continue  # nearer another tag: it would read as that one's size
            if not any(overlaps(grow(b, h / 4), o) for o in obstacles):
                was, L.ma = L.ma, ("door", op.id)
                L.mtext(p, txt, h, "A-ANNO")
                L.ma = was
                obstacles.append(b)
                break
        else:
            todo.append(f"{level}: cỡ của {op.id} ({op.label} {txt}) không có chỗ cạnh nhãn")
    y = ext[1] - L.size("title")
    L.mtext((ext[0], y), "Chữ trong vòng tròn: mã loại cửa, xem bảng thống kê cửa. Dòng cạnh vòng: rộng×cao lỗ mở (mm), "
            "cửa sổ thêm cao độ bệ (m).", L.size("text"), "A-TEXT", attach=4)
    return todo, (ext[0], y - L.size("title"), ext[2], ext[3])


def _nhom(d, counts):
    """The schedule's floor columns, each a list of levels: a level alone, or
    typical floors next to one another in the table with the same count of
    every code, which share one column."""
    kind = {lv["name"]: lv["kind"] for lv in d["levels"]}
    at = {lv["name"]: i for i, lv in enumerate(d["levels"])}
    groups = []
    for lv in next(iter(counts.values()), {}):
        last = groups[-1][-1] if groups else None
        if (last and kind[lv] == kind[last] == "typical" and at[lv] == at[last] + 1
                and all(per[lv] == per[last] for per in counts.values())):
            groups[-1].append(lv)
        else:
            groups.append([lv])
    return groups


SAO = "Số có dấu *: AI chọn hay lấy mặc định, chưa có nguồn; KTS xem khi duyệt."
GOP = "Cột gộp nhiều tầng điển hình ghi số mỗi tầng; cột TỔNG đã nhân số tầng."


def _hang(d, counts, giu):
    """One table's columns and rows (a row per code, totals last), what it
    leaves to defaults or open, and the notes its cells call for. A kept
    opening is not made: no leaves or material to choose."""
    types, todo, rows, marked = d["types"]["openings"], [], [], False
    groups = _nhom(d, counts)
    for c, per in counts.items():
        t = types[c]
        leaf = t["kind"] in ("door", "window")  # a shutter rolls, an opening has nothing to make
        if giu:
            leaves, what = t.get("leaves", "—") if leaf else "—", "giữ lại, không làm mới"
        else:
            cells = [x for tier in t.get("panes", []) for x in tier["cells"]]
            leaves = (sum(x["op"] != "fixed" for x in cells) if cells else t.get("leaves", CANH_MAT_BANG)) \
                if leaf else "—"
            parts = [f"{word}: {t[k]}" for k, word in PARTS if t.get(k)]
            kinds = list(dict.fromkeys(OPS[x["op"]] for x in cells))
            what = "; ".join(parts + ([t["what"]] if t.get("what") else [f"kiểu: {', '.join(kinds)}"] if kinds else []))
            what = what or ("chưa chọn" if leaf else "—")
            if leaf and "leaves" not in t and not cells:
                todo.append(f"mặc định: {c} {leaves} cánh, như mặt bằng")
            if leaf and not (t.get("what") or parts) and d["project"].get("depth") == "construction":
                todo.append(f"chưa chọn: vật liệu, kiểu mở của {c}")
        star = "" if du_lieu.nguoi_dua(t.get("by")) else "*"  # no space: the table wraps at spaces
        marked = marked or bool(star)
        rows.append([c, KIND[t["kind"]], f"{t['width']}×{t.get('height', '—')}{star}",
                     f"{t['sill']}{star}" if "sill" in t else "—",
                     str(leaves), *(str(per[g[0]]) for g in groups), str(sum(per.values())), what])
    rows.append(["TỔNG", "—", "—", "—", "—", *(str(sum(p[g[0]] for p in counts.values())) for g in groups),
                 str(sum(sum(p.values()) for p in counts.values())), "—"])  # no empty cell: no empty text
    cols = [("MÃ", 14), ("LOẠI", 20), ("RỘNG×CAO", 26), ("BỆ", 12), ("CÁNH", 14)]
    cols += [(build_mau.level_title(d, g[0]) if len(g) == 1 else
              f"{build_mau.level_title(d, g[0])} – {build_mau.level_title(d, g[-1])}, MỖI TẦNG", 16) for g in groups]
    cols += [("TỔNG", 16), ("GHI CHÚ" if giu else "VẬT LIỆU, KIỂU MỞ", 50)]
    notes = ([GOP] if any(len(g) > 1 for g in groups) else []) + ([SAO] if marked else [])
    return todo, cols, rows, notes


def _bang(L, d, x0, y_top):
    """The schedule table: one row per code, a column per floor (typical
    floors alike share one), totals. The openings kept as they stand (phase
    existing) go in a second table below, so the count to make holds only
    the new ones."""
    counts, kept = dem(d), dem(d, giu=True)
    todo, used, box_, y = [], {}, None, y_top
    if counts or not kept:  # every opening kept: no table of openings to make
        todo, cols, rows, notes = _hang(d, counts, False)
        box_ = bang(L, x0, y, "BẢNG THỐNG KÊ CỬA", cols, rows,
                    ["Kích thước lỗ mở thô (mm). Bệ: cao bệ cửa sổ tính từ mặt sàn. Số lượng đếm theo tầng và mã loại.",
                     f"Phụ kiện: {du_lieu.lay(d, 'hardware_note', used)}."] + notes)
        y = box_[1] - 3 * L.size("title")
    if kept:
        _, cols, rows, notes = _hang(d, kept, True)
        more = bang(L, x0, y, KEPT_TITLE, cols, rows,
                    ["Cửa có sẵn, giữ nguyên chỗ và cỡ: không đặt làm, không có hình đứng."] + notes)
        box_ = more if box_ is None else (min(box_[0], more[0]), more[1], max(box_[2], more[2]), box_[3])
    return todo + du_lieu.dong(used), box_


def ve_bang_cua(L, d, origin):
    """Schedule sheet: the table alone, its top-left corner at `origin`."""
    _dung(d)
    L.origin = origin
    return _bang(L, d, 0, 0)


def _mo(L, pts, layer):
    """A dashed open line: how a leaf swings or tilts (apex on its hinge)."""
    L.pline(pts, layer, closed=False)
    L.c("properties.set", handles=["{last}"], linetype="HIDDEN")


def ve_o(L, x, z, w, panes, window, layer):
    """The cells of a type's `panes` inside its outline at (x, z): the lines between tiers and
    cells; FIX on a fixed cell; a swing's two dashed lines, apex on the hinge side (as seen from
    outside); an awning's, apex at the top hinge; a slide's arrow toward the middle of the opening;
    two short strokes on glass (by default a window's cells are glass, a door's are not)."""
    h_txt = L.size("text")
    y = z
    for k, tier in enumerate(panes):
        th = tier["height"]
        if k:
            L.line((x, y), (x + w, y), layer)
        a = x
        for j, cell in enumerate(tier["cells"]):
            cw, b = cell["width"], a + cell["width"]
            if j:
                L.line((a, y), (a, y + th), layer)
            op, cx, cy = cell["op"], (a + b) / 2, y + th / 2
            if op == "fixed":
                L.mtext((cx, cy), "FIX", h_txt, "A-ANNO")
            elif op == "swing":
                hinge, free = (a, b) if cell["hinge"] == "left" else (b, a)
                _mo(L, [(free, y), (hinge, cy), (free, y + th)], layer)
            elif op == "awning":
                _mo(L, [(a, y), (cx, y + th), (b, y)], layer)
            elif op == "slide":
                s = 1 if cx < x + w / 2 else -1  # toward the middle of the opening
                tip, tail, arm = cx + s * cw * 0.3, cx - s * cw * 0.3, min(cw, th) * 0.08
                L.line((tail, cy), (tip, cy), layer)
                L.line((tip, cy), (tip - s * arm, cy + arm), layer)
                L.line((tip, cy), (tip - s * arm, cy - arm), layer)
            if cell.get("glass", window):
                r = min(cw, th) * 0.12
                ox, oy = a + cw * 0.72, y + th * 0.72
                for off in (0, r * 0.6):
                    L.line((ox - r + off, oy - r), (ox + off, oy), layer)
            a = b
        y += th


def splits(t):
    """The distinct cell splits of a type's tiers of more than one cell, bottom up: one row of
    width dimensions each under its elevation."""
    out = []
    for tier in t.get("panes", []) if "height" in t else []:
        widths = [c["width"] for c in tier["cells"]]
        if len(widths) > 1 and widths not in out:
            out.append(widths)
    return out


def ve_chi_tiet(L, d, origin):
    """Type elevations: each code used, side by side on its floor line, with its
    leaves, the swing of door leaves (dashed, apex on the hinge side), width
    and height dimensions and the code in a ring; the schedule table below."""
    _dung(d)
    L.origin = origin
    types, todo, x, used = d["types"]["openings"], [], 0, {}
    first, r = L.size("first_dim"), L.size("tag") / 2
    made = dem(d)
    # the rings stand on one line under every elevation's width rows: one row, or each cell then the whole
    rows_of = {c: splits(types[c]) for c in made}
    deepest = max((len(v) for v in rows_of.values()), default=0)
    ring_y = -first - L.size("dim_gap") * deepest - 3 * r
    for c in made:
        t = types[c]
        if "height" not in t:
            todo.append(f"{c}: bảng chưa có chiều cao, chưa vẽ hình đứng")
            continue
        w, h, z = t["width"], t["height"], t.get("sill", 0)
        x += 2.5 * first
        layer = "A-GLAZ" if t["kind"] == "window" else "A-DOOR"
        L.line((x - first / 2, 0), (x + w + first / 2, 0), "A-ELEV")
        L.pline([(x, z), (x + w, z), (x + w, z + h), (x, z + h)], layer)
        panes = t.get("panes")
        if panes:
            ve_o(L, x, z, w, panes, t["kind"] == "window", layer)
        else:
            n = t.get("leaves", CANH_MAT_BANG) if t["kind"] in ("door", "window") else 1
            for i in range(n):
                a, b = x + w * i / n, x + w * (i + 1) / n
                if i:
                    L.line((a, z), (a, z + h), layer)
                if t["kind"] == "door":
                    hinge, free = (a, b) if i < n / 2 else (b, a)
                    _mo(L, [(free, z), (hinge, z + h / 2), (free, z + h)], layer)
            if t["kind"] == "window":
                try:
                    hint = f"; đề nghị theo window_opening: {du_lieu.chu(du_lieu.lay(d, 'window_opening', used))}"
                except ValueError:
                    hint = ""
                todo.append(f"chưa chia ô: {c} vẽ {n} cánh đều, chưa có panes (ô cố định, ô mở){hint}")
        if t["kind"] == "shutter":
            for k in range(1, 8):
                L.line((x, z + h * k / 8), (x + w, z + h * k / 8), layer)
        gap = L.size("dim_gap")
        for k, widths in enumerate(rows_of[c]):  # each tier's own split, then the whole
            xs = [x]
            for cw in widths:
                xs.append(xs[-1] + cw)
            hang_kich_thuoc(L, "x", xs, -first - k * gap, 0, [])
        hang_kich_thuoc(L, "x", [x, x + w], -first - len(rows_of[c]) * gap, 0, [])
        ys = [0, z] if z else [0]
        for tier in (panes if panes and len(panes) > 1 else [{"height": h}]):
            ys.append(ys[-1] + tier["height"])
        hang_kich_thuoc(L, "y", ys, x - first, x, [])
        if panes and len(panes) > 1:
            hang_kich_thuoc(L, "y", [z, z + h], x - first - gap, x, [])
        L.circle((x + w / 2, ring_y), r, "A-ANNO")
        L.mtext((x + w / 2, ring_y), c, L.size("text"), "A-ANNO")
        x += w
    y = ring_y - 2 * r - 2 * L.size("title")
    tieu_de(L, (x / 2, y), f"HÌNH ĐỨNG CÁC LOẠI CỬA - TL 1:{L.scale}")
    more, (x0, y0, x1, _) = _bang(L, d, 0, y - 3 * L.size("title"))
    top = max([types[c]["height"] + types[c].get("sill", 0) for c in made if "height" in types[c]] + [0])
    return todo + more + du_lieu.dong(used), (min(x0, 0), y0, max(x1, x + first), top + first)


__all__ = ["kiem", "dem", "ve_dinh_vi", "ve_bang_cua", "ve_chi_tiet", "KIND", "CANH_MAT_BANG"]
