#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ezdxf>=1.3"]
# ///
"""doc_ban_ve.py FILE [--out DIR] [--layers MAP.json] [--floor NAME --cut X0,Y0,X1,Y1] [--image]
— read an architect's drawing as the office drew it, and say how it was read.

A DWG is turned into DXF with `cadcraft-cli convert`; a PDF or a picture is turned away (its
printed numbers are read another way). The reading, written to <out>/<12 hex of the file's
sha256>.json (default <out>: doc/ beside the file), holds:

- the units and how they were found: $INSUNITS, else the numbers written on the dimensions
  against the lengths measured, else a "Xin" line asking for them (nothing is guessed);
- each layer's role, by its name only (ROLE_WORDS), and the layers no role fits;
- the floors: groups of wall lines lying apart, each with the nearest title ("MẶT BẰNG TẦNG 2")
  and the floor name it suggests (L2), its turn (the direction most wall length runs in) and its
  origin, the crossing of the two grid lines with the lowest labels the floors share (1 and A);
- each floor's raw lines, texts and circles sorted by role, in millimetres on the floor's own
  axes (origin at that crossing, turned straight), every one marked `by: drawing`.

With --cut (two points on the floor's own axes, in mm) it prints the cut: where each wall the
line crosses lies along it and how thick it is (two parallel face lines 30–600 mm apart make a
wall; a face broken by an opening is bridged when the gap is short), whether it holds a door,
the loose lines it could not pair, and the dimensions lying along the cut. With --image it draws
what was read over the drawing (layers DOC-*) and writes a PNG.

The skill confirms the reading with the architect the first time an office's drawing is read:
the units, the layers left without a role, the floors and their names. --layers takes a JSON
{layer name: role or null} that wins over ROLE_WORDS.

Exit 0 = read; 1 = read, but something must be asked first (the "Xin" lines); 2 = not readable.
"""
import argparse
import hashlib
import json
import math
import pathlib
import re
import subprocess
import sys
import tempfile
import unicodedata

import ezdxf

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lib"))
sys.dont_write_bytecode = True
from chay import find_cli  # noqa: E402  (where cadcraft-cli is; nothing of the drawing library)

SCHEMA = "cad-doc/1"
ROLES = ("tuong", "cua", "truc", "cot", "thang", "cao_do", "ten_phong", "o_thong_tang", "ranh_dat", "kich_thuoc")
ROLE_NAMES = {"tuong": "tường", "cua": "cửa", "truc": "trục", "cot": "cột", "thang": "thang", "cao_do": "cao độ",
              "ten_phong": "tên phòng", "o_thong_tang": "ô thông tầng", "ranh_dat": "ranh đất",
              "kich_thuoc": "kích thước"}
# (role, words, word pairs) in the order they are tried, on the layer name without accents, in
# capitals, split at anything not a letter or a digit. "COT" is a column: a level layer says CAO DO.
ROLE_WORDS = (
    ("kich_thuoc", {"DIM", "DIMS", "DIMENSION", "DIMENSIONS", "KICHTHUOC"}, {("KICH", "THUOC")}),
    ("truc", {"TRUC", "GRID", "GRIDS", "AXIS", "AXES"}, set()),
    ("o_thong_tang", {"VOID", "VOIDS", "THONGTANG", "GIENG"}, {("THONG", "TANG")}),
    ("ranh_dat", {"RANH", "PROP", "PROPERTY", "LOT", "BOUNDARY"}, set()),
    ("cao_do", {"CAODO", "LEVEL", "LEVELS", "LVL"}, {("CAO", "DO")}),
    ("ten_phong", {"TENPHONG", "ROOM", "ROOMS", "IDEN", "PHONG"}, {("TEN", "PHONG")}),
    ("cua", {"CUA", "DOOR", "DOORS", "WINDOW", "WINDOWS", "WIN", "GLAZ", "GLAZING"}, set()),
    ("thang", {"THANG", "STAIR", "STAIRS", "STRS"}, set()),
    ("cot", {"COT", "COLUMN", "COLUMNS", "COL", "COLS"}, set()),
    ("tuong", {"TUONG", "WALL", "WALLS"}, set()),
)
DOOR_BLOCK_WORDS = {"CUA", "DOOR", "WIN", "WINDOW"}
INSUNITS = {1: ("in", 25.4), 2: ("ft", 304.8), 4: ("mm", 1.0), 5: ("cm", 10.0), 6: ("m", 1000.0)}
UNIT_FROM_SCALE = {1.0: "mm", 10.0: "cm", 1000.0: "m"}
FLOOR_GAP = 3000      # mm between two groups of wall lines that are two floors
REACH = 10000         # mm from a floor's walls within which grid bubbles, titles, notes belong to it
CELL = 500            # mm: the grid on which wall boxes are grouped into floors
WALL_MIN, WALL_MAX = 30, 600  # mm between two face lines that make a wall
PARALLEL = 2.0        # degrees two face lines may differ
BRIDGE = 3000         # mm: the longest opening a face line is bridged over
TITLE_WORDS = ("MAT BANG", "PLAN")  # a title says it is a plan, or names a floor (ten_tang)
NOT_READ = (".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp", ".heic")


# ---- names --------------------------------------------------------------------

def bo_dau(s):
    """Capitals without accents: "Tường xây" -> "TUONG XAY"."""
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn").upper()


def tu(s):
    return [w for w in re.split(r"[^A-Z0-9]+", bo_dau(s)) if w]


def vai_tro(layer, given=None):
    """The role of a layer by its name, or None; a role given in --layers wins."""
    if given and layer in given:
        return given[layer]
    words = tu(layer)
    pairs = set(zip(words, words[1:]))
    for role, singles, doubles in ROLE_WORDS:
        if singles & set(words) or doubles & pairs:
            return role
    return None


def ten_tang(title):
    """The floor name a title suggests: "MẶT BẰNG TẦNG 2" -> L2, "TRỆT" -> L1, else None."""
    t = bo_dau(title)
    for pat, f in ((r"\bTANG\s*(\d+)", lambda n: f"L{n}"), (r"\bLAU\s*(\d+)", lambda n: f"L{n + 1}"),
                   (r"\b(?:FLOOR|LEVEL)\s*(\d+)", lambda n: f"L{n}")):
        m = re.search(pat, t)
        if m:
            return f(int(m.group(1)))
    for word, name in (("TRET", "L1"), ("TUM", "Tum"), ("MAI", "Mai"), ("HAM", "B1")):
        if re.search(rf"\b{word}\b", t):
            return name
    return None


def nhan_key(label):
    """Grid labels in order: numbers by value, letters alphabetically, then the rest."""
    return (0, int(label), "") if label.isdigit() else (1, 0, label) if label.isalpha() else (2, 0, label)


# ---- reading the file -------------------------------------------------------------

def _pts_of(e):
    """The polyline points of a line-like entity, in drawing units; arcs and circles as short chords."""
    t = e.dxftype()
    if t == "LINE":
        return [tuple(e.dxf.start)[:2], tuple(e.dxf.end)[:2]], False
    if t == "LWPOLYLINE":
        return [tuple(p[:2]) for p in e.get_points("xy")], bool(e.closed)
    if t == "POLYLINE" and not (e.is_3d_polyline or e.is_poly_face_mesh or e.is_polygon_mesh):
        return [tuple(v.dxf.location)[:2] for v in e.vertices], bool(e.is_closed)
    if t == "ARC":
        a0, a1 = e.dxf.start_angle, e.dxf.end_angle
        if a1 < a0:
            a1 += 360
        n = max(2, math.ceil((a1 - a0) / 15 - 1e-6))  # one chord per 15 degrees, the same on a turned copy
        c, r = e.dxf.center, e.dxf.radius
        return [(c.x + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
                 c.y + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)], False
    return None, False


def _flat(msp, layers_given):
    """Every entity of model space with the layer it counts on, blocks opened (an entity on layer
    0 inside a block takes the insert's layer), as (entity, layer, handle, door block?)."""
    out = []

    def walk(entities, outer_layer, handle, door, depth):
        for e in entities:
            layer = e.dxf.layer if e.dxf.hasattr("layer") else "0"
            if outer_layer is not None and layer == "0":
                layer = outer_layer
            h = handle or e.dxf.handle
            if e.dxftype() == "INSERT":
                if depth > 4:
                    continue
                is_door = door or bool(DOOR_BLOCK_WORDS & set(tu(e.dxf.name))) or vai_tro(layer, layers_given) == "cua"
                try:
                    inner = list(e.virtual_entities())
                except Exception:  # noqa: BLE001  a block ezdxf cannot open is left out, not a crash
                    continue
                walk(inner, layer, h, is_door, depth + 1)
                for a in e.attribs:  # a label held as an attribute (grid bubble, room tag, level mark)
                    a_layer = a.dxf.layer if a.dxf.layer != "0" else layer
                    out.append((a, a_layer, h, is_door))
            else:
                out.append((e, layer, h, door))
    walk(msp, None, None, False, 0)
    return out


def _don_vi(doc, flat, layers_given):
    """(unit name, mm per drawing unit, how found) or (None, None, None)."""
    code = doc.header.get("$INSUNITS", 0)
    if code in INSUNITS:
        return INSUNITS[code][0], INSUNITS[code][1], "INSUNITS"
    votes = []
    for e, layer, _, _ in flat:
        if e.dxftype() != "DIMENSION":
            continue
        try:
            meas = float(e.get_measurement())
        except Exception:  # noqa: BLE001  an angular or broken dimension says nothing of length
            continue
        if not meas or meas <= 0:
            continue
        text = (e.dxf.get("text", "") or "").strip()
        if text in ("", "<>"):
            try:
                shown = meas * float(e.override().get("dimlfac", 1.0) or 1.0)
            except Exception:  # noqa: BLE001
                shown = meas
        else:
            m = re.search(r"\d+(?:[.,]\d+)?", text)
            if not m:
                continue
            shown = float(m.group().replace(",", "."))
        ratio = shown / meas
        best = min(UNIT_FROM_SCALE, key=lambda k: abs(ratio / k - 1))
        if abs(ratio / best - 1) < 0.01:
            votes.append(best)
    if not votes:
        return None, None, None
    scale = max(set(votes), key=votes.count)
    walls = [p for e, layer, _, _ in flat if vai_tro(layer, layers_given) == "tuong" for p in (_pts_of(e)[0] or [])]
    if walls:  # a building narrower than 2 m or wider than 300 m: the dimensions are not in mm
        span = max(max(p[0] for p in walls) - min(p[0] for p in walls), max(p[1] for p in walls) - min(p[1] for p in walls))
        if not 2000 <= span * scale <= 300000:
            return None, None, None
    return UNIT_FROM_SCALE[scale], scale, "kích thước"


def _goc(segs):
    """The turn of a floor: the direction (mod 90°, in (-45, 45]) most wall length runs in."""
    bins = {}
    for (x0, y0), (x1, y1) in segs:
        L = math.hypot(x1 - x0, y1 - y0)
        if L <= 0:
            continue
        a = math.degrees(math.atan2(y1 - y0, x1 - x0)) % 90
        a = a - 90 if a > 45 else a
        bins[round(a, 1)] = bins.get(round(a, 1), 0) + L
    if not bins:
        return 0.0
    peak = max(bins, key=bins.get)

    def unwrap(a):  # a direction as close to the peak as folding by 90 degrees makes it
        return a + 90 * round((peak - a) / 90)
    near = {unwrap(a): w for a, w in bins.items() if abs(unwrap(a) - peak) <= 1.0}
    turn = sum(a * w for a, w in near.items()) / sum(near.values())
    turn = turn - 90 if turn > 45 else turn + 90 if turn <= -45 else turn
    return round(turn, 3)


def same_turn(a, b, tol=2.0):
    """Two turns that differ by a multiple of 90 degrees plus at most `tol`."""
    d = (a - b) % 90
    return min(d, 90 - d) <= tol


def _rot(p, deg):
    a = math.radians(deg)
    return (p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a))


def _bbox(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return [min(xs), min(ys), max(xs), max(ys)]


def _gap(a, b):
    return max(a[0] - b[2], b[0] - a[2], a[1] - b[3], b[1] - a[3], 0)


def _vung(boxes):
    """Groups of wall boxes lying within FLOOR_GAP of each other, as lists of indexes: each box,
    grown by half the gap, marks the CELL squares it covers; boxes whose squares touch are one
    group. Near-linear in the number of boxes, where comparing every pair is not."""
    half = FLOOR_GAP / 2
    owner, cells_of = {}, []
    for b in boxes:
        x0, y0 = int(math.floor((b[0] - half) / CELL)), int(math.floor((b[1] - half) / CELL))
        x1, y1 = int(math.floor((b[2] + half) / CELL)), int(math.floor((b[3] + half) / CELL))
        cells_of.append((x0, y0, x1, y1))
    parent = list(range(len(boxes)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i, (x0, y0, x1, y1) in enumerate(cells_of):
        for cx in range(x0, x1 + 1):
            for cy in range(y0, y1 + 1):
                j = owner.setdefault((cx, cy), i)
                if j != i:
                    parent[find(i)] = find(j)
    groups = {}
    for i in range(len(boxes)):
        groups.setdefault(find(i), []).append(i)
    return list(groups.values())


def _r1(v):
    return round(v, 1)


def to_dxf(path, tmp):
    """The file as DXF: itself, or a DWG turned into DXF in `tmp` by cadcraft-cli."""
    path = pathlib.Path(path)
    if path.suffix.lower() != ".dwg":
        return path
    cli = find_cli()
    if not cli:
        raise ValueError("cần cadcraft-cli để đổi DWG sang DXF; không có thì xin KTS lưu thành DXF 2018")
    dxf = pathlib.Path(tmp) / "doc.dxf"
    r = subprocess.run([cli, "convert", str(path), str(dxf)], capture_output=True, text=True)
    if r.returncode or not dxf.exists():
        raise ValueError(f"cadcraft-cli không đổi được DWG ({r.stderr.strip()[-300:]}); xin KTS lưu thành "
                         "DXF 2018 từ AutoCAD")
    return dxf


def nguon(path):
    path = pathlib.Path(path)
    return {"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "format": path.suffix.lower().lstrip("."), "by": "drawing"}


def doc(path, layers_given=None, dxf=None):
    """The reading of a DXF or DWG file (see the module text). A DWG goes through cadcraft-cli,
    unless `dxf` gives the DXF it was already turned into."""
    with tempfile.TemporaryDirectory() as tmp:
        d = ezdxf.readfile(str(dxf or to_dxf(path, tmp)))
    return _doc(d, nguon(path), layers_given or {})


def _doc(d, source, layers_given):
    msp = d.modelspace()
    flat = _flat(msp, layers_given)
    layers = sorted({layer for _, layer, _, _ in flat} | {ly.dxf.name for ly in d.layers})
    roles = {ly: vai_tro(ly, layers_given) for ly in layers}
    used = {layer for _, layer, _, _ in flat}
    unknown = sorted(ly for ly, r in roles.items() if r is None and ly in used and ly not in ("0", "Defpoints"))
    unit, scale, how = _don_vi(d, flat, layers_given)
    reading = {"schema": SCHEMA, "source": source, "units": {"value": unit, "scale_to_mm": scale, "how": how},
               "layers": roles, "unknown_layers": unknown, "xin": [], "floors": []}
    if unit is None:
        reading["xin"].append("Xin: đơn vị bản vẽ (milimét, xentimét hay mét): file không khai $INSUNITS và không "
                              "có kích thước ghi số để suy")
        return reading

    # Items in mm, drawing axes: segments, texts, circles, dimensions, each with its role.
    items = []
    for e, layer, handle, door in flat:
        role = "cua" if door else roles.get(layer)
        t = e.dxftype()
        base = {"layer": layer, "handle": handle, "by": "drawing"}
        if t in ("TEXT", "MTEXT", "ATTRIB"):
            text = e.plain_text() if t == "MTEXT" else e.dxf.text
            at = e.dxf.insert if t == "MTEXT" else (e.dxf.align_point if e.dxf.hasattr("align_point")
                                                     and e.dxf.halign + e.dxf.valign else e.dxf.insert)
            items.append(("text", role, {**base, "text": text.strip(), "at": (at[0] * scale, at[1] * scale)}))
        elif t == "CIRCLE":
            c = e.dxf.center
            items.append(("circle", role, {**base, "center": (c.x * scale, c.y * scale), "r": e.dxf.radius * scale}))
        elif t == "DIMENSION" and role == "kich_thuoc":
            try:
                meas = float(e.get_measurement()) * scale
            except Exception:  # noqa: BLE001
                continue
            p1, p2 = e.dxf.get("defpoint2"), e.dxf.get("defpoint3")
            if p1 is None or p2 is None:
                continue
            items.append(("dim", role, {**base, "meas": meas, "text": (e.dxf.get("text", "") or "").strip(),
                                        "pts": [(p1[0] * scale, p1[1] * scale), (p2[0] * scale, p2[1] * scale)]}))
        else:
            pts, closed = _pts_of(e)
            if not pts or role is None:
                continue
            pts = [(x * scale, y * scale) for x, y in pts]
            if closed:
                pts = pts + [pts[0]]
            for a, b in zip(pts, pts[1:]):
                if a != b:
                    items.append(("seg", role, {**base, "seg": (a, b)}))

    walls = [x for kind, role, x in items if kind == "seg" and role == "tuong"]
    if not walls:
        reading["xin"].append("Xin: layer nào là tường (không layer nào có tên khớp vai trò tường)")
        return reading
    # Floors are grouped on the drawing turned straight, so two turned plans side by side stay apart.
    gturn = _goc([w["seg"] for w in walls])
    boxes = [_bbox([_rot(p, -gturn) for p in w["seg"]]) for w in walls]
    groups = sorted(_vung(boxes), key=lambda g: (min(boxes[i][0] for i in g), min(boxes[i][1] for i in g)))
    regions = []
    for g in groups:
        if len(g) < 4:
            continue
        own = _goc([walls[i]["seg"] for i in g])
        regions.append({"box": _bbox([p for i in g for p in walls[i]["seg"]]),
                        "box_r": _bbox([q for i in g for q in (boxes[i][:2], boxes[i][2:])]),
                        "turn": gturn if same_turn(own, gturn) else own})  # one building: one set of axes
    if not regions:
        reading["xin"].append("Xin: tường trên bản vẽ quá ít để nhận ra mặt bằng")
        return reading

    def gap_to(k, p):
        q = _rot(p, -gturn)
        return _gap(regions[k]["box_r"], [q[0], q[1], q[0], q[1]])

    def nearest(p):  # the floor an item belongs to: the nearest, within REACH of its walls
        best = min(range(len(regions)), key=lambda k: gap_to(k, p))
        return best if gap_to(best, p) <= REACH else None

    per = [[] for _ in regions]
    for kind, role, x in items:
        p = (x["at"] if kind == "text" else x["center"] if kind == "circle" else
             ((x["pts"][0][0] + x["pts"][1][0]) / 2, (x["pts"][0][1] + x["pts"][1][1]) / 2) if kind == "dim" else
             ((x["seg"][0][0] + x["seg"][1][0]) / 2, (x["seg"][0][1] + x["seg"][1][1]) / 2))
        k = nearest(p)
        if k is not None:
            per[k].append((kind, role, x))

    # Titles, turns, grids in each floor's turned frame.
    floors = []
    for k, reg in enumerate(regions):
        turn = reg["turn"]
        titles = [x for kind, _, x in per[k] if kind == "text"
                  and (any(w in bo_dau(x["text"]) for w in TITLE_WORDS) or ten_tang(x["text"]))]
        title = min(titles, key=lambda x: (not any(w in bo_dau(x["text"]) for w in TITLE_WORDS),
                                           ten_tang(x["text"]) is None, gap_to(k, x["at"]))) if titles else None
        grid = {"x": {}, "y": {}}
        lines = [x["seg"] for kind, role, x in per[k] if kind == "seg" and role == "truc"]
        circles = [x for kind, role, x in per[k] if kind == "circle" and role == "truc"]
        texts = [x for kind, role, x in per[k] if kind == "text" and role == "truc"]
        for a, b in lines:
            a, b = _rot(a, -turn), _rot(b, -turn)
            vertical = abs(b[0] - a[0]) < 0.01 * math.hypot(b[0] - a[0], b[1] - a[1])
            horizontal = abs(b[1] - a[1]) < 0.01 * math.hypot(b[0] - a[0], b[1] - a[1])
            if not (vertical or horizontal):
                continue
            label = None
            for end in (a, b):
                for c in circles:
                    cc = _rot(c["center"], -turn)
                    if math.dist(cc, end) <= 1.5 * c["r"]:
                        inside = [t for t in texts if math.dist(_rot(t["at"], -turn), cc) <= c["r"]]
                        if inside:
                            label = inside[0]["text"]
                if label is None:
                    near = [t for t in texts if math.dist(_rot(t["at"], -turn), end) <= 600]
                    if near:
                        label = near[0]["text"]
                if label:
                    break
            if label:
                (grid["x"] if vertical else grid["y"])[label] = a[0] if vertical else a[1]
        floors.append({"k": k, "title": title["text"] if title else None, "turn": turn, "grid": grid})

    # The origin: the grid lines with the lowest labels every floor shares.
    common = {ax: set.intersection(*(set(f["grid"][ax]) for f in floors)) for ax in ("x", "y")}
    names_seen = set()
    for f in floors:
        reg = regions[f["k"]]
        o = []
        for ax in ("x", "y"):
            pick = sorted(common[ax] or f["grid"][ax], key=nhan_key)
            o.append(f["grid"][ax][pick[0]] if pick else None)
        if None in o:
            corner = _bbox([_rot(p, -f["turn"]) for p in ((reg["box"][0], reg["box"][1]), (reg["box"][2], reg["box"][3]),
                                                        (reg["box"][0], reg["box"][3]), (reg["box"][2], reg["box"][1]))])
            o = [corner[0] if o[0] is None else o[0], corner[1] if o[1] is None else o[1]]
            reading["xin"].append(f"Xin: điểm gốc chung của vùng {f['k'] + 1} (không đọc được trục có nhãn chung)")
        name = ten_tang(f["title"]) if f["title"] else None
        if name is None or name in names_seen:
            name = f"V{f['k'] + 1}"
            reading["xin"].append(f"Xin: vùng {f['k'] + 1} ({f['title'] or 'không tiêu đề'}) là tầng nào")
        names_seen.add(name)
        turn = f["turn"]

        def local(p, turn=turn, o=o):
            q = _rot(p, -turn)
            return (_r1(q[0] - o[0]), _r1(q[1] - o[1]))
        by_role = {r: [] for r in ROLES}
        for kind, role, x in per[f["k"]]:
            if role is None:
                continue
            if kind == "seg":
                by_role[role].append({**x, "seg": [local(x["seg"][0]), local(x["seg"][1])]})
            elif kind == "text":
                by_role[role].append({**x, "at": local(x["at"])})
            elif kind == "circle":
                by_role[role].append({**x, "center": local(x["center"]), "r": _r1(x["r"])})
            elif kind == "dim":
                by_role[role].append({**x, "pts": [local(p) for p in x["pts"]], "meas": _r1(x["meas"])})
        for r in by_role:
            by_role[r].sort(key=lambda x: json.dumps({k: v for k, v in x.items() if k != "handle"}, sort_keys=True))
        origin = _rot((o[0], o[1]), turn)
        reading["floors"].append({
            "name": name, "title": f["title"], "box": [_r1(v) for v in reg["box"]],
            "rotation_deg": turn, "origin": [_r1(origin[0]), _r1(origin[1])],
            "grid": {ax: {lab: _r1(v - o[0 if ax == "x" else 1]) for lab, v in sorted(f["grid"][ax].items(),
                                                                                     key=lambda kv: nhan_key(kv[0]))}
                     for ax in ("x", "y")},
            "roles": by_role})
    return json.loads(json.dumps(reading))  # tuples to lists: the reading as it reads back from its file


def save(reading, out):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{reading['source']['sha256'][:12]}.json"
    path.write_text(json.dumps(reading, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return path


# ---- the cut ------------------------------------------------------------------

def lat_cat(reading, floor, p0, p1):
    """What a straight cut from p0 to p1 (mm, on the floor's own axes) meets: walls (place `s`
    along the cut from p0, thickness `t`, door or opening in it), loose lines and dimensions."""
    f = next(x for x in reading["floors"] if x["name"] == floor)
    L = math.dist(p0, p1)
    if L < 1:
        raise ValueError("đường cắt cần hai điểm khác nhau")
    u = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)

    def frame(seg):
        """Direction, angle in [-0.5, 179.5) and offset of a face's line. The direction comes from
        the angle, so two faces of a wall drawn in opposite senses, or a hair off vertical, get the
        same normal and offsets of the same sign."""
        (x0, y0), (x1, y1) = seg
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0)) % 180
        if ang >= 179.5:
            ang -= 180
        dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        off = -dy * x0 + dx * y0  # signed distance of the line from the origin, along its normal
        return dx, dy, ang, off

    groups = []  # lines along which wall faces lie: [direction, angle, offset, [(q0, q1, layer)]]
    for w in f["roles"]["tuong"]:
        seg = w["seg"]
        if math.dist(*seg) < 1:
            continue
        dx, dy, ang, off = frame(seg)
        q = sorted((seg[0][0] * dx + seg[0][1] * dy, seg[1][0] * dx + seg[1][1] * dy))
        for g in groups:
            if min(abs(g[1] - ang), 180 - abs(g[1] - ang)) <= 0.2 and abs(g[2] - off) <= 1:
                g[3].append((q[0], q[1], w["layer"]))
                break
        else:
            groups.append([(dx, dy), ang, off, [(q[0], q[1], w["layer"])]])
    doors = [x["seg"] for x in f["roles"]["cua"]]
    hits = []
    for (dx, dy), ang, off, spans in groups:
        cross = u[0] * dy - u[1] * dx
        if abs(cross) < math.sin(math.radians(5)):
            continue  # a face along the cut
        nx, ny = -dy, dx
        s = (off - (nx * p0[0] + ny * p0[1])) / (nx * u[0] + ny * u[1])
        if not 0 <= s <= L:
            continue
        P = (p0[0] + u[0] * s, p0[1] + u[1] * s)
        q = P[0] * dx + P[1] * dy
        covered = any(a - 0.5 <= q <= b + 0.5 for a, b, _ in spans)
        gap = None
        if not covered:
            below = [b for a, b, _ in spans if b < q]
            above = [a for a, b, _ in spans if a > q]
            if not below or not above or min(above) - max(below) > BRIDGE:
                continue
            gap = (max(below), min(above))
        hits.append({"s": s, "ang": ang, "off": off, "dir": (dx, dy), "gap": gap, "layer": spans[0][2]})
    hits.sort(key=lambda h: h["s"])

    def door_in(a, b):
        """A door or window drawn in the opening between two bridged faces."""
        (dx, dy), lo, hi = a["dir"], min(a["off"], b["off"]), max(a["off"], b["off"])
        q0, q1 = max(a["gap"][0], b["gap"][0]), min(a["gap"][1], b["gap"][1])
        for seg in doors:
            qs = [p[0] * dx + p[1] * dy for p in seg]
            os_ = [-dy * p[0] + dx * p[1] for p in seg]
            if min(qs) <= q1 + 10 and max(qs) >= q0 - 10 and min(os_) <= hi + 10 and max(os_) >= lo - 10:
                return True
        return False

    walls, loose, i = [], [], 0
    while i < len(hits):
        a = hits[i]
        b = hits[i + 1] if i + 1 < len(hits) else None
        if b is not None and min(abs(a["ang"] - b["ang"]), 180 - abs(a["ang"] - b["ang"])) <= PARALLEL:
            t = abs(a["off"] - b["off"])
            if WALL_MIN <= t <= WALL_MAX:
                opening = None
                if a["gap"] and b["gap"]:
                    opening = "cua" if door_in(a, b) else "o_trong"
                walls.append({"s": _r1((a["s"] + b["s"]) / 2), "t": _r1(t), "s0": _r1(a["s"]), "s1": _r1(b["s"]),
                              "door": opening == "cua", "opening": opening, "by": "drawing"})
                i += 2
                continue
        loose.append({"s": _r1(a["s"]), "layer": a["layer"], "bridged": bool(a["gap"])})
        i += 1
    dims = []
    for x in f["roles"]["kich_thuoc"]:
        if "pts" not in x:
            continue
        d_ = [abs((p[0] - p0[0]) * u[1] - (p[1] - p0[1]) * u[0]) for p in x["pts"]]
        if max(d_) <= 300:
            dims.append({"meas": x["meas"], "text": x["text"],
                         "s": sorted(_r1((p[0] - p0[0]) * u[0] + (p[1] - p0[1]) * u[1]) for p in x["pts"])})
    return {"walls": walls, "loose": loose, "dims": dims}


# ---- the picture of what was read ----------------------------------------------------

def anh(reading, src_dxf, out, cut=None):
    """Draw what was read over the drawing (layers DOC-*), save it as DXF and as PNG; the PNG's path."""
    d = ezdxf.readfile(str(src_dxf))
    msp = d.modelspace()
    scale = reading["units"]["scale_to_mm"]
    for name, color in (("DOC-TUONG", 1), ("DOC-CUA", 3), ("DOC-TRUC", 5), ("DOC-VUNG", 2), ("DOC-CAT", 6)):
        if name not in d.layers:
            d.layers.add(name, color=color)
    for f in reading["floors"]:
        turn, o = f["rotation_deg"], f["origin"]
        o_turned = _rot(o, -turn)

        def back(p, turn=turn, o_turned=o_turned):
            q = _rot((p[0] + o_turned[0], p[1] + o_turned[1]), turn)
            return (q[0] / scale, q[1] / scale)
        for role, layer in (("tuong", "DOC-TUONG"), ("cua", "DOC-CUA"), ("truc", "DOC-TRUC")):
            for x in f["roles"][role]:
                if "seg" in x:
                    msp.add_line(back(x["seg"][0]), back(x["seg"][1]), dxfattribs={"layer": layer})
        b = [v / scale for v in f["box"]]
        msp.add_lwpolyline([(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])], close=True,
                           dxfattribs={"layer": "DOC-VUNG"})
        msp.add_text(f"{f['name']}: {f['title'] or ''}", height=500 / scale,
                     dxfattribs={"layer": "DOC-VUNG"}).set_placement((b[0], b[3] + 300 / scale))
        if cut and cut[0] == f["name"]:
            p0, p1 = cut[1], cut[2]
            msp.add_line(back(p0), back(p1), dxfattribs={"layer": "DOC-CAT"})
            L = math.dist(p0, p1)
            u = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
            n = (-u[1], u[0])
            for w in lat_cat(reading, f["name"], p0, p1)["walls"]:
                a = (p0[0] + u[0] * w["s0"], p0[1] + u[1] * w["s0"])
                c = (p0[0] + u[0] * w["s1"], p0[1] + u[1] * w["s1"])
                quad = [(a[0] + n[0] * 300, a[1] + n[1] * 300), (c[0] + n[0] * 300, c[1] + n[1] * 300),
                        (c[0] - n[0] * 300, c[1] - n[1] * 300), (a[0] - n[0] * 300, a[1] - n[1] * 300)]
                msp.add_lwpolyline([back(q) for q in quad], close=True, dxfattribs={"layer": "DOC-CAT"})
    out = pathlib.Path(out)
    stem = reading["source"]["sha256"][:12]
    over = out / f"{stem}-doc.dxf"
    d.saveas(str(over))
    png = out / f"{stem}-doc.png"
    cli = find_cli()
    if not cli:
        raise ValueError("cần cadcraft-cli để xuất ảnh")
    r = subprocess.run([cli, "convert", str(over), str(png)], capture_output=True, text=True)
    if r.returncode or not png.exists():
        raise ValueError(f"cadcraft-cli không xuất được ảnh: {r.stderr.strip()[-300:]}")
    return png


# ---- what is printed --------------------------------------------------------------

def tom_tat(reading, path=None, cut=None):
    out = [f"Bản vẽ: {reading['source']['file']} ({reading['source']['format'].upper()}), "
           f"mã băm {reading['source']['sha256'][:12]}" + (f", bản đọc: {path}" if path else "")]
    u = reading["units"]
    out.append(f"Đơn vị: {u['value']}, theo {u['how']}" if u["value"] else "Đơn vị: chưa biết")
    out.append("Layer theo vai trò:")
    for role in ROLES:
        names = [ly for ly, r in reading["layers"].items() if r == role]
        if names:
            out.append(f"  {ROLE_NAMES[role]}: {', '.join(names)}")
    out.append(f"  chưa rõ vai trò: {', '.join(reading['unknown_layers']) or 'không có'}")
    if reading["floors"]:
        out.append("Tầng:")
    for f in reading["floors"]:
        def dem(v):
            def kind(x):
                return "nét" if "seg" in x else "kích thước" if "pts" in x else "vòng tròn" if "center" in x else "chữ"
            words = [kind(x) for x in v]
            return ", ".join(f"{words.count(w)} {w}" for w in ("nét", "vòng tròn", "chữ", "kích thước") if w in words)
        counts = "; ".join(f"{ROLE_NAMES[r]} {dem(v)}" for r, v in f["roles"].items() if v)
        grid = " | ".join(", ".join(f["grid"][ax]) for ax in ("x", "y"))
        out.append(f"  {f['name']} \"{f['title'] or 'không tiêu đề'}\": {counts}; trục {grid or 'không đọc được'}; "
                   f"xoay {f['rotation_deg']:.1f}°; gốc ({f['origin'][0]:.0f}, {f['origin'][1]:.0f})")
    for x in reading["xin"]:
        out.append(x)
    if cut:
        name, p0, p1 = cut
        got = lat_cat(reading, name, p0, p1)
        out.append(f"Lát cắt {name} ({p0[0]:.0f}, {p0[1]:.0f}) → ({p1[0]:.0f}, {p1[1]:.0f}):")
        for k, w in enumerate(got["walls"], 1):
            note = {"cua": ", có cửa", "o_trong": ", ô trống"}.get(w["opening"], "")
            out.append(f"  tường {k}: cách đầu cắt {w['s']:.0f}, dày {w['t']:.0f}{note}")
        out.append("  nét lẻ: " + (", ".join(f"{x['s']:.0f} ({x['layer']})" for x in got["loose"]) or "không có"))
        for x in got["dims"]:
            out.append(f"  kích thước sát đường cắt: đo {x['meas']:.0f}, chữ {x['text'] or '<số đo>'}, "
                       f"từ {x['s'][0]:.0f} tới {x['s'][1]:.0f}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("file")
    ap.add_argument("--out")
    ap.add_argument("--layers", help="JSON {layer: vai trò hay null}, thắng bảng từ quen dùng")
    ap.add_argument("--floor")
    ap.add_argument("--cut", help="x0,y0,x1,y1 trên trục của tầng, milimét")
    ap.add_argument("--image", action="store_true")
    args = ap.parse_args(argv)
    path = pathlib.Path(args.file)
    if path.suffix.lower() in NOT_READ:
        print(f"{path.name}: PDF hay ảnh không đọc được nét. Xin KTS file DWG hay DXF; chỉ có PDF thì đọc số "
              "kích thước in sẵn (cách khác, chưa làm ở đây).")
        return 2
    cut = None
    if args.cut:
        v = []
        try:
            v = [float(x) for x in args.cut.split(",")]
        except ValueError:
            pass
        if len(v) != 4 or not args.floor or math.dist(v[:2], v[2:]) < 1:
            print("--cut cần x0,y0,x1,y1 (hai điểm khác nhau) và --floor tên tầng", file=sys.stderr)
            return 2
        cut = (args.floor, (v[0], v[1]), (v[2], v[3]))
    with tempfile.TemporaryDirectory() as tmp:
        try:
            given = json.loads(pathlib.Path(args.layers).read_text(encoding="utf-8")) if args.layers else {}
            if not isinstance(given, dict):
                raise ValueError("--layers là một bảng JSON {tên layer: vai trò hay null}")
            bad = {k: v for k, v in given.items() if v is not None and v not in ROLES}
            if bad:
                raise ValueError(f"vai trò không biết trong --layers: {bad}; dùng một trong {', '.join(ROLES)} hay null")
            src = to_dxf(path, tmp)
            reading = doc(path, given, dxf=src)
        except (OSError, ValueError, ezdxf.DXFError) as err:
            print(f"không đọc được {path.name}: {err}", file=sys.stderr)
            return 2
        out = pathlib.Path(args.out) if args.out else path.parent / "doc"
        saved = save(reading, out)
        if cut and not any(f["name"] == cut[0] for f in reading["floors"]):
            print(f"không có tầng {cut[0]} trong bản đọc", file=sys.stderr)
            return 2
        for line in tom_tat(reading, saved, cut):
            print(line)
        if args.image and reading["floors"]:
            try:
                print(f"Ảnh em đọc được thế này: {anh(reading, src, out, cut)}")
            except (OSError, ValueError, ezdxf.DXFError) as err:
                print(f"không xuất được ảnh: {err}", file=sys.stderr)
                return 2
    return 1 if reading["xin"] else 0


if __name__ == "__main__":
    sys.exit(main())
