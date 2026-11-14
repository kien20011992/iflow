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
from collections import Counter

import build_mau
import du_lieu
from bang_so import Floor
from mat_bang import bang, hang_kich_thuoc, tieu_de

KIND = {"door": "Cửa đi", "window": "Cửa sổ", "shutter": "Cửa cuốn", "opening": "Ô trống"}
CANH_MAT_BANG = 1  # the plan library draws one leaf per door


def kiem(d):
    """Errors, each "path: what is wrong": an opening written with a size of its
    own that differs from its type's (one code, two sizes), a malformed
    `leaves` or `what` on a type."""
    types = d["types"]["openings"]
    errs = []
    for code, t in types.items():
        if "leaves" in t and not (isinstance(t["leaves"], int) and t["leaves"] > 0):
            errs.append(f"types.openings.{code}.leaves: {t['leaves']!r} phải là số cánh nguyên dương")
        if "what" in t and not (isinstance(t["what"], str) and t["what"].strip()):
            errs.append(f"types.openings.{code}.what: cần chữ tả vật liệu, kiểu mở")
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


def ve_dinh_vi(L, d, level, origin, floor=None):
    """Location plan: the floor plan without furniture; each opening carries its
    type code in the plan's own ring."""
    _dung(d)
    todo, ext, _ = build_mau.ve_tang(L, d, level, origin, floor=floor, noi_that=False,
                                     title="MẶT BẰNG ĐỊNH VỊ CỬA {name} - TL 1:{scale}")
    if ext is None:
        return todo, None
    y = ext[1] - L.size("title")
    L.mtext((ext[0], y), "Chữ trong vòng tròn: mã loại cửa, xem bảng thống kê cửa.", L.size("text"), "A-TEXT", attach=4)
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
            leaves = t.get("leaves", CANH_MAT_BANG) if leaf else "—"
            what = t.get("what", "chưa chọn" if leaf else "—")
            if leaf and "leaves" not in t:
                todo.append(f"mặc định: {c} {leaves} cánh, như mặt bằng")
            if leaf and "what" not in t and d["project"].get("depth") == "construction":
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
        more = bang(L, x0, y, "CỬA HIỆN TRẠNG GIỮ LẠI", cols, rows,
                    ["Cửa có sẵn, giữ nguyên chỗ và cỡ: không đặt làm, không có hình đứng."] + notes)
        box_ = more if box_ is None else (min(box_[0], more[0]), more[1], max(box_[2], more[2]), box_[3])
    return todo + du_lieu.dong(used), box_


def ve_bang_cua(L, d, origin):
    """Schedule sheet: the table alone, its top-left corner at `origin`."""
    _dung(d)
    L.origin = origin
    return _bang(L, d, 0, 0)


def ve_chi_tiet(L, d, origin):
    """Type elevations: each code used, side by side on its floor line, with its
    leaves, the swing of door leaves (dashed, apex on the hinge side), width
    and height dimensions and the code in a ring; the schedule table below."""
    _dung(d)
    L.origin = origin
    types, todo, x = d["types"]["openings"], [], 0
    first, r = L.size("first_dim"), L.size("tag") / 2
    made = dem(d)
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
        n = t.get("leaves", CANH_MAT_BANG) if t["kind"] in ("door", "window") else 1
        for i in range(n):
            a, b = x + w * i / n, x + w * (i + 1) / n
            if i:
                L.line((a, z), (a, z + h), layer)
            if t["kind"] == "door":
                hinge, free = (a, b) if i < n / 2 else (b, a)
                L.pline([(free, z), (hinge, z + h / 2), (free, z + h)], layer, closed=False)
                L.c("properties.set", handles=["{last}"], linetype="HIDDEN")
        if t["kind"] == "shutter":
            for k in range(1, 8):
                L.line((x, z + h * k / 8), (x + w, z + h * k / 8), layer)
        hang_kich_thuoc(L, "x", [x, x + w], -first, 0, [])
        hang_kich_thuoc(L, "y", [0, z, z + h] if z else [0, h], x - first, x, [])
        L.circle((x + w / 2, -first - 3 * r), r, "A-ANNO")
        L.mtext((x + w / 2, -first - 3 * r), c, L.size("text"), "A-ANNO")
        x += w
    y = -first - 5 * r - 2 * L.size("title")
    tieu_de(L, (x / 2, y), f"HÌNH ĐỨNG CÁC LOẠI CỬA - TL 1:{L.scale}")
    more, (x0, y0, x1, _) = _bang(L, d, 0, y - 3 * L.size("title"))
    top = max([types[c]["height"] + types[c].get("sill", 0) for c in made if "height" in types[c]] + [0])
    return todo + more, (min(x0, 0), y0, max(x1, x + first), top + first)


__all__ = ["kiem", "dem", "ve_dinh_vi", "ve_bang_cua", "ve_chi_tiet", "KIND", "CANH_MAT_BANG"]
