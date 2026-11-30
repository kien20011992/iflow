"""A floor of the architect's drawing as a cut-down number table, for a sheet that draws straight from
the drawing (`sheets[].from`): the walls, openings, columns and room names scripts/doc_ban_ve.mat_bang
reads, on the reading's own grid, every one `by: drawing`. A room's use is guessed from its name and
said so (`by: model`). Storeys, build-ups, structure and the rest of the table stay the table's own,
as lib/mat_cat.tu_ban_ve does for a section.
"""
from collections import deque

from bang_so import Floor
from hinh import FREE, Cells
from mat_cat import GOC  # the axis at a reading's origin
# A room's use from words of its name, first match wins; anything else is shared.
USES = (("wet", ("WC", "VỆ SINH", "VS", "TẮM", "TOILET", "BATH")), ("private", ("NGỦ", "BED")),
        ("circulation", ("THANG", "HÀNH LANG", "SẢNH", "LỐI", "STAIR", "HALL", "CORRIDOR")),
        ("outdoor", ("SÂN", "BAN CÔNG", "LÔ GIA", "LOGIA", "BALCONY", "TERRACE")))
DOOR_MAX = 1200  # mm: the widest single opening the plan library draws as a door leaf; wider is an opening
ROOM_MIN = 1.0e6  # mm²: an enclosed space smaller than this is a gap between lines, not a room


def kin(f, named):
    """Points inside the closed spaces of floor f that hold none of the `named` points: one each, at
    the middle of its largest cell. A space is the free cells walls, columns and openings close in;
    one that runs out to the edge of the plan is not closed. Each cell is visited once."""
    m = Cells(f)
    if m.empty:
        return []
    nx, ny = len(m.xs) - 1, len(m.ys) - 1
    seen, out = set(), []
    for j0 in range(ny):
        for i0 in range(nx):
            if (i0, j0) in seen or m.kind[j0][i0] != FREE:
                continue
            region, queue, leaks = {(i0, j0)}, deque([(i0, j0)]), False
            seen.add((i0, j0))
            while queue:
                i, j = queue.popleft()
                if i in (0, nx - 1) or j in (0, ny - 1):
                    leaks = True
                for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                    if not (0 <= a < nx and 0 <= b < ny) or (a, b) in seen or m.kind[b][a] != FREE:
                        continue
                    if tuple(sorted(((i, j), (a, b)))) in m.blocked:
                        continue
                    seen.add((a, b))
                    region.add((a, b))
                    queue.append((a, b))
            size = {c: (m.xs[c[0] + 1] - m.xs[c[0]]) * (m.ys[c[1] + 1] - m.ys[c[1]]) for c in region}
            if leaks or sum(size.values()) < ROOM_MIN:
                continue
            if any(m.cell_of(p) in region for p in named):
                continue
            i, j = max(size, key=size.get)
            out.append(((m.xs[i] + m.xs[i + 1]) / 2, (m.ys[j] + m.ys[j + 1]) / 2))
    return out


def luoi(d, file, reading):
    """(plans by level, grid): the reading's floor plans, named by the levels the architect gave them
    (`doc.<file>.floors`, region -> level), and the grid they share, with `_O` at the origin."""
    names = (d.get("doc") or {}).get(file, {}).get("floors", {})
    plans = {names.get(f["name"], f["name"]): f for f in reading["floors"] if f.get("plan")}
    grid = {"x": {}, "y": {}}
    for f in plans.values():
        for ax in grid:
            for lab, v in f["grid"][ax].items():
                grid[ax].setdefault(lab, v)
    for ax in grid:
        grid[ax][GOC] = 0.0
    return plans, grid


def cong_nang(name):
    up = name.upper()
    return next((use for use, words in USES if any(w in up for w in words)), "shared")


def tang(d, file, level, reading, todo):
    """(table, {level: Floor}) for one level read from the drawing `file`, or None with the reason in
    `todo`."""
    import doc_ban_ve  # scripts/: the reader (lib/dung.py reaches scripts/ the same way)
    plans, grid = luoi(d, file, reading)
    f = plans.get(level)
    if f is None:
        todo.append(f"bản vẽ {file} không có mặt bằng của tầng {level} (có: {', '.join(plans) or 'không có'}); ghi "
                    f"doc.{file}.floors: vùng -> tầng")
        return None
    got = doc_ban_ve.mat_bang(reading, f["name"])
    if not got["walls"]:
        todo.append(f"bản vẽ {file}, tầng {level}: không đọc ra bức tường nào (xem layer tường đã xác nhận chưa)")
        return None

    def pt(x, y):
        return [[GOC, round(x, 1)], [GOC, round(y, 1)]]
    # the walls, openings and columns are the drawing's: the table's own types of them do not stand here
    types = {"walls": {}, "openings": {}, "columns": {}, "stairs": dict(d.get("types", {}).get("stairs", {}))}
    raw = {"walls": [], "openings": [], "columns": [], "rooms": []}
    for i, w in enumerate(got["walls"], 1):
        t, mid = round(w["hi"] - w["lo"]), (w["lo"] + w["hi"]) / 2
        code = f"BV{t}"
        types["walls"].setdefault(code, {"thickness": t, "by": "drawing"})
        a, b = (pt(w["a"], mid), pt(w["b"], mid)) if w["axis"] == "x" else (pt(mid, w["a"]), pt(mid, w["b"]))
        wid = f"bv-{i}"
        raw["walls"].append({"id": wid, "type": code, "from": a, "to": b, "align": "center", "by": "drawing"})
        for k, o in enumerate(w["openings"], 1):
            width = round(o["b"] - o["a"])
            kind = "door" if o["door"] and width <= DOOR_MAX else "opening"
            label = f"BV-{'cua' if kind == 'door' else 'o'}-{width}"
            types["openings"].setdefault(label, {"kind": kind, "width": width, "by": "drawing"})
            raw["openings"].append({"id": f"{wid}-o{k}", "type": label, "wall": wid,
                                    "offset": round(o["a"] - w["a"], 1), "by": "drawing"})
    for k, (x0, y0, x1, y1) in enumerate(got["columns"], 1):
        code = f"BV-cot-{round(x1 - x0)}x{round(y1 - y0)}"
        types["columns"].setdefault(code, {"size": [round(x1 - x0), round(y1 - y0)], "by": "drawing"})
        raw["columns"].append({"id": f"cot-{k}", "type": code, "at": pt((x0 + x1) / 2, (y0 + y1) / 2), "by": "drawing"})
    guessed = []
    for k, r in enumerate(got["rooms"], 1):
        use = cong_nang(r["name"])
        guessed.append(f"{r['name']} {use}")
        raw["rooms"].append({"id": f"p{k}", "name": r["name"], "at": pt(*r["at"]), "use": use, "by": "model"})
    if guessed:
        todo.append(f"bản vẽ {file}, tầng {level}: công năng phòng AI đoán từ tên: {', '.join(guessed)}")
    # Closed spaces the drawing names no room in still get a chain across: a room of no name of their own.
    probe = {**d, "grid": grid, "types": types, "floors": {level: raw}, "placements": [], "clusters": {}}
    fl = Floor(probe, level)
    extra = kin(fl, [r["at"] for r in fl.rooms])
    for k, at in enumerate(extra, len(raw["rooms"]) + 1):
        raw["rooms"].append({"id": f"p{k}", "name": f"Phòng {k}", "at": pt(*at), "use": "shared", "by": "model"})
    if extra:
        todo.append(f"bản vẽ {file}, tầng {level}: {len(extra)} không gian kín không có tên phòng trên bản vẽ, "
                    "đặt tên tạm Phòng n để có chuỗi kích thước")
    if got["slanted"]:
        todo.append(f"bản vẽ {file}, tầng {level}: {got['slanted']} nét tường xiên chưa đọc, chưa vẽ")
    if got["loose"]:
        todo.append(f"bản vẽ {file}, tầng {level}: {got['loose']} lần đường cắt gặp nét lẻ không thành tường")
    todo.append(f"bản vẽ {file}, tầng {level}: đọc {len(raw['walls'])} tường, {len(raw['openings'])} ô cửa "
                f"(cửa sổ đọc thành ô trống), {len(raw['columns'])} cột; thang của bản vẽ chưa vẽ")
    floors = {lv["name"]: {"walls": [], "openings": []} for lv in d["levels"]}
    floors[level] = raw
    # The table's own site and section lines sit on its own grid, not the drawing's: left out here.
    cut_down = {**{k: v for k, v in d.items() if k != "site"}, "grid": grid, "types": types, "floors": floors,
                "placements": [], "clusters": {}, "sections": []}
    return cut_down, {level: Floor(cut_down, level)}
