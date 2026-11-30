#!/usr/bin/env python3
"""params_check.py FILE [--json] — check a number table (params.json) against
the shared template `cad-params/1`, described in references/bang-so.md.

Standard library only. It checks the table on its own: shape, allowed values,
whole millimetres, every name that points somewhere, each opening inside its
wall, and clusters that never contain themselves. It draws nothing and reads
no DXF: whether the drawing matches the table is another checker's job.

Exit 0 = no error (warnings may remain), 1 = at least one error,
2 = the file could not be read as JSON.
"""
import argparse
import json
import math
import pathlib
import sys

SCHEMA = "cad-params/1"
PROJECT_TYPES = ("house", "apartment", "hotel", "apartment_building")
WORKS = ("new", "renovation", "fit_out")
ON_EXISTING = ("renovation", "fit_out")  # works on a structure already cast (lib/du_lieu.CO_SAN)
DEPTHS = ("scheme", "permit", "construction")  # hồ sơ phương án, xin phép hay thiết kế cơ sở, kỹ thuật thi công
LEVEL_KINDS = ("basement", "ground", "typical", "roof")
PHASES = ("existing", "demolish", "new", "future")
ALIGNS = ("center", "left", "right")
OPENING_KINDS = ("door", "window", "shutter", "opening")
STAIR_KINDS = ("straight", "u_turn", "l_turn")
ROOM_USES = ("private", "shared", "wet", "service", "circulation", "outdoor")
SHAFT_KINDS = ("lift", "duct", "garbage", "other")
DIRS = ("+x", "-x", "+y", "-y")
ROTATIONS = (0, 90, 180, 270)
MIRRORS = ("none", "x", "y")
SOURCES = ("user", "owner", "discipline", "drawing", "office", "model", "default")  # a discipline names its party in its own field
PEOPLE = ("user", "owner", "discipline", "drawing")  # the architect's own drawing is the architect's word
DATA_FILE = pathlib.Path(__file__).resolve().parents[1] / "assets" / "du-lieu-theo-loai.json"
LOOKS = DIRS
DRAWING_KINDS = ("plan", "section", "elevation", "site")
JAMB = 100  # mm of wall left on each side of an opening
# Keys whose numbers may carry decimals; every other number is whole mm.
DECIMAL_KEYS = {"need_area", "value", "north_deg", "units"}  # units: mm per unit of a drawing read (doc)
PLAN_LISTS = ("walls", "columns", "openings", "stairs", "rooms", "shafts",
              "voids", "parking", "furniture", "railings", "placements", "outside")
REQUIRED = ("schema", "project", "grid", "levels", "types", "floors", "drawings")
CLUSTER_KINDS = ("unit", "room", "floor", "core", "other")  # unit: a flat; room: a hotel room
LAW_INPUTS = {  # what the rule checks need that a drawing cannot show
    "fire_resistance": lambda v: v in ("I", "II", "III", "IV", "V"),
    "s_class": lambda v: v in ("S0", "S1", "S2", "S3"),
    "fire_height_mm": lambda v: is_int(v) and v >= 0,
    "people_per_floor": lambda v: is_int(v) and v >= 0,
    "area_kind": lambda v: v in ("new", "existing"),
    "road_area_level_or_above": lambda v: isinstance(v, bool),
    "volume_m3": lambda v: is_num(v) and v > 0,
    "road_width_m": lambda v: is_num(v) and v > 0,
    "sprinkler": lambda v: isinstance(v, bool),
    "submit_date": lambda v: isinstance(v, str) and len(v) == 10 and v[4] == "-" and v[7] == "-",
    "standards": lambda v: isinstance(v, list) and all(isinstance(x, str) and x.strip() for x in v),
    "regime": lambda v: isinstance(v, str) and v in regimes(),  # social housing and its kin: rows with applies.regime
}
STRUCTURE_KEYS = ("slab", "beam", "parapet", "footing_depth", "footing_width", "stair_waist",
                  "rail_height", "foundation")
FOUNDATIONS = ("strip", "pile", "raft", "none")  # móng băng, cọc, bè; none: not drawn (lib/mat_cat.MONG)
NEEDS_SITE = ("house", "hotel", "apartment_building")
# What each kind of sheet needs of the table beyond its drawing's own parts: "site" the plot,
# "opening_sizes" the height (and a window's sill) of every opening type. The section step needs
# the size only of the openings its cut crosses, and says which are missing itself. The steps keep
# their own list (lib/mat_cat.DOC); tests/cad/mat_cat_test.py holds the two to the same answer.
NEEDS = {"plan": ("site", "opening_sizes"), "site": ("site",), "elevation": ("opening_sizes",),
         "doors": ("opening_sizes",), "door_schedule": ("opening_sizes",), "door_details": ("opening_sizes",),
         "ceiling": ("opening_sizes",), "finish": (), "masonry": (), "section": (), "list": ()}


def regimes():
    """The special regimes the data names (`regimes.values` of assets/du-lieu-theo-loai.json)."""
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))["regimes"]["values"]


def needs(d):
    """What the planned sheets need, by NEEDS; a table with no sheets is held to everything, as before
    sheets were planned. A kind of sheet NEEDS does not know needs everything too."""
    sheets = d.get("sheets")
    if not isinstance(sheets, list) or not sheets:
        return {"site", "opening_sizes"}
    out = set()
    for sh in sheets:
        kind = sh.get("drawing", "").partition(":")[0] if isinstance(sh, dict) and isinstance(sh.get("drawing"), str) else ""
        out |= set(NEEDS.get(kind, ("site", "opening_sizes")))
    return out


class Report:
    def __init__(self):
        self.errors, self.warnings = [], []

    def err(self, path, msg):
        self.errors.append({"path": path, "msg": msg})

    def warn(self, path, msg):
        self.warnings.append({"path": path, "msg": msg})


def is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def is_num(v):
    return (isinstance(v, (int, float)) and not isinstance(v, bool)
            and math.isfinite(v))


# ---- stage 1: shape and allowed values -------------------------------------

def check_numbers(node, path, rep, key=None):
    """Every number is whole mm unless its key is one of DECIMAL_KEYS."""
    if isinstance(node, dict):
        for k, v in node.items():
            check_numbers(v, f"{path}.{k}" if path else k, rep, k)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            check_numbers(v, f"{path}[{i}]", rep, key)
    elif isinstance(node, float) and key not in DECIMAL_KEYS:
        rep.err(path, f"số {node} không phải milimét nguyên")


def need(obj, key, path, rep, kind=None):
    if not isinstance(obj, dict) or key not in obj:
        rep.err(f"{path}.{key}", "thiếu trường bắt buộc")
        return None
    v = obj[key]
    if kind == "int" and not is_int(v):
        if not isinstance(v, float):  # a decimal is already named by check_numbers
            rep.err(f"{path}.{key}", f"phải là số nguyên, đang là {v!r}")
        return None
    if kind in ("pos", "nonneg"):
        if not is_int(v):
            if not isinstance(v, float):
                rep.err(f"{path}.{key}", f"phải là số nguyên, đang là {v!r}")
            return None
        if v < (1 if kind == "pos" else 0):
            rep.err(f"{path}.{key}", f"phải {'lớn hơn 0' if kind == 'pos' else 'không âm'}, đang là {v}")
            return None
    if kind == "str" and not (isinstance(v, str) and v):
        rep.err(f"{path}.{key}", f"phải là chữ, đang là {v!r}")
        return None
    if kind == "dict" and not isinstance(v, dict):
        rep.err(f"{path}.{key}", "phải là một bảng")
        return None
    if kind == "list" and not isinstance(v, list):
        rep.err(f"{path}.{key}", "phải là một danh sách")
        return None
    return v


def one_of(obj, key, allowed, path, rep, required=True, default=None):
    if not isinstance(obj, dict) or key not in obj:
        if required:
            rep.err(f"{path}.{key}", "thiếu trường bắt buộc")
        return default
    v = obj[key]
    if isinstance(v, bool) or v not in allowed:
        rep.err(f"{path}.{key}", f"giá trị {v!r} không thuộc {', '.join(map(str, allowed))}")
        return None
    return v


def tables(obj, key, path, rep):
    """The items of an optional list of tables, as (index, item); a wrong
    type becomes an error line instead of a crash."""
    items = obj.get(key, []) if isinstance(obj, dict) else []
    where = f"{path}.{key}" if path else key
    if not isinstance(items, list):
        rep.err(where, "phải là một danh sách")
        return []
    out = []
    for i, o in enumerate(items):
        if isinstance(o, dict):
            out.append((i, o))
        else:
            rep.err(f"{where}[{i}]", "phải là một bảng")
    return out


def check_point_shape(p, path, rep):
    ok = (isinstance(p, list) and len(p) == 2 and all(
        isinstance(a, list) and len(a) >= 1 and isinstance(a[0], str)
        and all(is_num(o) for o in a[1:]) for a in p))
    if not ok:
        rep.err(path, "điểm phải viết [[trục x, lệch…], [trục y, lệch…]]")
    return ok


def by_ok(v):
    """A valid `by`: one of SOURCES."""
    return v in SOURCES


def is_person(v):
    """Given by a person, not chosen by the model or taken from data. The library keeps
    its own copy (lib/du_lieu.nguoi_dua); tests/cad/du_lieu_selftest.py holds the two to
    the same answers."""
    return v in PEOPLE


def check_provenance(obj, path, rep):
    if isinstance(obj, dict):
        if obj.get("by") == "office" and not path.startswith(("defaults.", "assemblies.")):
            rep.err(f"{path}.by", "by: office chỉ dùng cho ô quy ước, ô quyết định (defaults) và bảng cấu tạo, "
                                  "chép từ thư viện văn phòng")
            return
        if "by" not in obj:
            rep.err(f"{path}.by", f"thiếu by: ghi ai chốt số này ({', '.join(SOURCES)})")
        elif not by_ok(obj["by"]):
            rep.err(f"{path}.by", f"giá trị {obj['by']!r} không thuộc {', '.join(SOURCES)}")
        elif obj["by"] == "discipline" and not (isinstance(obj.get("discipline"), str) and obj["discipline"].strip()):
            rep.err(f"{path}.discipline", "by: discipline cần tên bên làm bộ môn ở trường discipline, ví dụ \"kết cấu\"")
        if "pending" in obj and not isinstance(obj["pending"], bool):
            rep.err(f"{path}.pending", "phải là true hoặc false")


def check_plan_shape(block, path, rep, is_cluster=False, stair_types=None):
    """A floor or a cluster: lists of objects, each with an id and a phase. `stair_types`: the
    table's types.stairs, to hold a stair's flights to its kind."""
    if not isinstance(block, dict):
        rep.err(path, "phải là một bảng")
        return
    allowed = set(PLAN_LISTS) | ({"grid", "kind", "unit_type"} if is_cluster else set()) | {"note"}
    if is_cluster:
        one_of(block, "kind", CLUSTER_KINDS, path, rep, required=False)
        if "unit_type" in block and not (isinstance(block["unit_type"], str) and block["unit_type"]):
            rep.err(f"{path}.unit_type", "phải là chữ")
    for k in block:
        if k not in allowed:
            rep.err(f"{path}.{k}", "phần không có trong khuôn")
    for name in PLAN_LISTS:
        items = block.get(name, [])
        if not isinstance(items, list):
            rep.err(f"{path}.{name}", "phải là một danh sách")
            continue
        for i, o in enumerate(items):
            p = f"{path}.{name}[{i}]"
            if not isinstance(o, dict):
                rep.err(p, "phải là một bảng")
                continue
            check_provenance(o, p, rep)
            if name == "placements":
                if "id" in o:
                    need(o, "id", p, rep, "str")
                need(o, "cluster", p, rep, "str")
                if "at" in o:
                    check_point_shape(o["at"], f"{p}.at", rep)
                else:
                    rep.err(f"{p}.at", "thiếu trường bắt buộc")
                one_of(o, "rotate", ROTATIONS, p, rep, required=False)
                one_of(o, "mirror", MIRRORS, p, rep, required=False)
                continue
            need(o, "id", p, rep, "str")
            one_of(o, "phase", PHASES, p, rep, required=False)
            for key in ("from", "to", "at", "start", "near"):
                if key in o:
                    check_point_shape(o[key], f"{p}.{key}", rep)
            if name == "walls":
                for key in ("from", "to"):
                    if key not in o:
                        rep.err(f"{p}.{key}", "thiếu trường bắt buộc")
                need(o, "type", p, rep, "str")
                one_of(o, "align", ALIGNS, p, rep, required=False)
            elif name == "columns":
                need(o, "type", p, rep, "str")
                if "at" not in o:
                    rep.err(f"{p}.at", "thiếu trường bắt buộc")
            elif name == "openings":
                need(o, "wall", p, rep, "str")
                need(o, "type", p, rep, "str")
                need(o, "offset", p, rep, "int")
                one_of(o, "hinge", ("start", "end"), p, rep, required=False)
                one_of(o, "swing", ("left", "right"), p, rep, required=False)
            elif name == "stairs":
                need(o, "type", p, rep, "str")
                if "start" not in o:
                    rep.err(f"{p}.start", "thiếu trường bắt buộc")
                one_of(o, "dir", DIRS, p, rep)
                one_of(o, "turn", ("left", "right"), p, rep, required=False)
                need(o, "up_to", p, rep, "str")
                if "risers" in o:
                    need(o, "risers", p, rep, "pos")
                fl = o.get("flights")
                if fl is not None:
                    t = (stair_types.get(o.get("type")) or {}) if isinstance(stair_types, dict) else {}
                    want = {"u_turn": 2, "l_turn": 2, "straight": 1}.get(t.get("kind"))
                    if not (isinstance(fl, list) and fl and all(is_int(x) and x > 0 for x in fl)):
                        rep.err(f"{p}.flights", "số bậc từng vế: danh sách số nguyên dương")
                    elif want and len(fl) != want:
                        rep.err(f"{p}.flights", f"thang {t['kind']} có {want} vế, ghi {len(fl)} số")
                    elif is_int(o.get("risers")) and sum(fl) != o["risers"]:
                        rep.err(f"{p}.flights", f"các vế cộng ra {sum(fl)} bậc, khác risers {o['risers']}")
                for k in ("escape", "outside"):
                    if k in o and not isinstance(o[k], bool):
                        rep.err(f"{p}.{k}", "phải là true hoặc false")
            elif name == "rooms":
                need(o, "name", p, rep, "str")
                if "at" not in o:
                    rep.err(f"{p}.at", "thiếu trường bắt buộc")
                one_of(o, "use", ROOM_USES, p, rep)
                if "need_area" in o and not (is_num(o["need_area"]) and o["need_area"] > 0):
                    rep.err(f"{p}.need_area", "phải là số m² dương")
            elif name in ("shafts", "voids", "parking"):
                for key in ("from", "to"):
                    if key not in o:
                        rep.err(f"{p}.{key}", "thiếu trường bắt buộc")
                if name == "shafts":
                    one_of(o, "kind", SHAFT_KINDS, p, rep)
                if name == "voids":
                    one_of(o, "floor", ("none", "glass"), p, rep, required=False)
                if name == "parking":
                    one_of(o, "vehicle", ("car", "motorbike"), p, rep)
                    need(o, "count", p, rep, "int")
            elif name == "furniture":
                need(o, "block", p, rep, "str")
                if "at" not in o:
                    rep.err(f"{p}.at", "thiếu trường bắt buộc")
                one_of(o, "rotate", ROTATIONS, p, rep, required=False)
            elif name == "railings":
                pts = need(o, "points", p, rep, "list")
                if pts is not None:
                    if len(pts) < 2:
                        rep.err(f"{p}.points", "cần ít nhất hai điểm")
                    for j, q in enumerate(pts):
                        check_point_shape(q, f"{p}.points[{j}]", rep)
            elif name == "outside":
                need(o, "what", p, rep, "str")
                if "near" not in o:
                    rep.err(f"{p}.near", "thiếu trường bắt buộc")


def check_grid_shape(grid, path, rep):
    if not isinstance(grid, dict):
        rep.err(path, "phải là một bảng")
        return
    for axis in ("x", "y"):
        g = grid.get(axis)
        if not isinstance(g, dict) or not g:
            rep.err(f"{path}.{axis}", "cần ít nhất một trục")
            continue
        for name, v in g.items():
            if not is_num(v):
                rep.err(f"{path}.{axis}.{name}", "tọa độ trục phải là số")


def assembly_ref(d, code, path, rep):
    """A floor, a level or a stair points at a code of the table's `assemblies`."""
    table = d.get("assemblies") if isinstance(d.get("assemblies"), dict) else {}
    if not (isinstance(code, str) and code in table):
        rep.err(path, f"mã cấu tạo {code!r} không có trong assemblies")


def stage_shape(d, rep):
    if not isinstance(d, dict):
        rep.err("", "bảng số phải là một bảng JSON")
        return
    if d.get("schema") != SCHEMA:
        rep.err("schema", f"khuôn {d.get('schema')!r} không phải {SCHEMA!r}")
        return
    missing = [k for k in REQUIRED if k not in d]
    for k in missing:
        rep.err(k, "thiếu phần bắt buộc")
    if missing:
        return
    check_numbers(d, "", rep)

    proj = need(d, "project", "", rep, "dict") or {}
    one_of(proj, "type", PROJECT_TYPES, "project", rep)
    one_of(proj, "work", WORKS, "project", rep)
    one_of(proj, "depth", DEPTHS, "project", rep)
    need(proj, "scale", "project", rep, "pos")
    planned = needs(d)
    if proj.get("type") in NEEDS_SITE and "site" not in d and "site" in planned:
        if proj.get("work") not in ON_EXISTING:
            rep.err("site", f"loại công trình {proj['type']} xây mới cần phần khu đất")
        elif proj.get("work") == "renovation":  # work on what stands leaves the plot out, unless it adds a storey
            for lv in d.get("levels") if isinstance(d.get("levels"), list) else ():
                walls = (d.get("floors", {}).get(lv.get("name")) or {}).get("walls", []) if isinstance(lv, dict) else []
                if lv.get("kind") != "roof" and walls and all(w.get("phase", "new") in ("new", "future") for w in walls):
                    rep.err("site", f"tầng {lv.get('name')} toàn tường mới: cải tạo thêm tầng cần phần khu đất "
                            "để kiểm mật độ, tổng sàn, khoảng lùi")
                    break

    if proj.get("work") in ON_EXISTING:  # an existing slab or beam is measured, never assumed
        st = d.get("structure")
        for k in ("slab", "beam"):
            s = st.get(k) if isinstance(st, dict) else None  # a malformed `structure` is named below
            if isinstance(s, dict) and not is_person(s.get("by")):
                rep.err(f"structure.{k}.by", f"kết cấu có sẵn (work {proj['work']}): sàn và dầm là số đo, ghi by của người đo (user, owner hay discipline); chưa đo thì bỏ ô này")
    own = d.get("defaults")
    if own is not None:  # the project's own number for a key of the data by building type
        keys = json.loads(DATA_FILE.read_text(encoding="utf-8"))["defaults"]
        if not isinstance(own, dict):
            rep.err("defaults", "phải là một bảng {khoá dữ liệu: {value, by}}")
        for k, v in (own.items() if isinstance(own, dict) else ()):
            if k not in keys:
                rep.err(f"defaults.{k}", "không phải khoá của assets/du-lieu-theo-loai.json")
            elif not (isinstance(v, dict) and v.get("value") is not None):
                rep.err(f"defaults.{k}", 'cần {"value": …, "by": …}')
            else:
                check_provenance(v, f"defaults.{k}", rep)
                if k == "foundation" and v["value"] not in FOUNDATIONS:
                    rep.err(f"defaults.{k}.value", f"kiểu móng là một trong {', '.join(FOUNDATIONS)}")
                work = proj.get("work")  # a bad `work` is named by one_of above
                cell = keys[k].get(work) if work in WORKS else None
                kind = cell.get("kind", keys[k]["kind"]) if isinstance(cell, dict) else keys[k]["kind"]
                office = v.get("by") == "office"  # the office's habit, nodded once: a choice, never a measurement
                if kind == "measure" and office:
                    rep.err(f"defaults.{k}.by", "ô này là số đo với dự án này: thư viện văn phòng không thay số đo, ghi số đo được với by: user")
                elif kind in ("measure", "decision") and not (is_person(v.get("by")) or (office and kind == "decision")):
                    rep.err(f"defaults.{k}.by", f"ô này là {kind} với dự án này: số người đưa hay đo được, ghi by: user, owner hay discipline")

    site = d.get("site")
    if site is not None:
        if not isinstance(site, dict):
            rep.err("site", "phải là một bảng")
        else:
            if "outline" in site:
                ol = site["outline"]
                if not (isinstance(ol, list) and len(ol) >= 3 and all(
                        isinstance(q, list) and len(q) == 2 and all(is_num(c) for c in q)
                        for q in ol)):
                    rep.err("site.outline", "ranh đất là danh sách ít nhất ba điểm [x, y]")
            elif "from_dxf" not in site:
                rep.err("site", "cần outline hoặc from_dxf")
            ol = site.get("outline")
            n_edges = len(ol) if isinstance(ol, list) else None
            setbacks = tables(site, "setbacks", "site", rep)
            edge_refs = [(f"site.setbacks[{i}]", s, "edge") for i, s in setbacks]
            if "front_edge" in site:
                edge_refs.append(("site", site, "front_edge"))
            for p, obj, key in edge_refs:
                e = need(obj, key, p, rep, "nonneg")
                if e is not None and n_edges is not None and e >= n_edges:
                    rep.err(f"{p}.{key}", f"ranh đất chỉ có cạnh 0 tới {n_edges - 1}")
            for i, s in setbacks:
                need(s, "mm", f"site.setbacks[{i}]", rep, "nonneg")
                check_provenance(s, f"site.setbacks[{i}]", rep)
            if "north_deg" in site and not is_num(site["north_deg"]):
                rep.err("site.north_deg", "phải là số độ")
            for i, lim in tables(site, "limits", "site", rep):
                need(lim, "name", f"site.limits[{i}]", rep, "str")
                if not is_num(lim.get("value")):
                    rep.err(f"site.limits[{i}].value", "phải là số")
                check_provenance(lim, f"site.limits[{i}]", rep)

    check_grid_shape(d["grid"], "grid", rep)

    levels = need(d, "levels", "", rep, "list") or []
    if not levels:
        rep.err("levels", "cần ít nhất một tầng")
    for i, lv in (tables(d, "levels", "", rep) if isinstance(d["levels"], list) else []):
        p = f"levels[{i}]"
        need(lv, "name", p, rep, "str")
        need(lv, "elevation", p, rep, "int")
        need(lv, "height", p, rep, "nonneg")
        one_of(lv, "kind", LEVEL_KINDS, p, rep)
        check_provenance(lv, p, rep)
        if "assembly" in lv:
            assembly_ref(d, lv["assembly"], f"{p}.assembly", rep)

    types = need(d, "types", "", rep, "dict") or {}
    for group in ("walls", "openings", "stairs", "columns"):
        table = types.get(group, {})
        if not isinstance(table, dict):
            rep.err(f"types.{group}", "phải là một bảng")
            continue
        for name, t in table.items():
            p = f"types.{group}.{name}"
            if not isinstance(t, dict):
                rep.err(p, "phải là một bảng")
                continue
            check_provenance(t, p, rep)
            if group == "walls":
                th = need(t, "thickness", p, rep, "int")
                if th is not None and th < 0:
                    rep.err(f"{p}.thickness", "bề dày không âm")
                if "material" in t and not (isinstance(t["material"], str) and t["material"].strip()):
                    rep.err(f"{p}.material", "vật liệu tường là chữ, ví dụ \"Gạch không nung\"")
            elif group == "openings":
                kind = one_of(t, "kind", OPENING_KINDS, p, rep)
                need(t, "width", p, rep, "pos")
                if "leaves" in t and not (is_int(t["leaves"]) and t["leaves"] > 0):  # the plan draws them
                    rep.err(f"{p}.leaves", "số cánh là số nguyên dương")
                if proj.get("depth") in ("permit", "construction") and "opening_sizes" in planned:
                    need(t, "height", p, rep, "pos")  # elevations need the heights
                    if kind == "window":
                        need(t, "sill", p, rep, "nonneg")
                else:  # optional, but sound when given
                    if "height" in t:
                        need(t, "height", p, rep, "pos")
                    if "sill" in t:
                        need(t, "sill", p, rep, "nonneg")
            elif group == "stairs":
                one_of(t, "kind", STAIR_KINDS, p, rep)
                need(t, "flight_width", p, rep, "pos")
                need(t, "tread", p, rep, "pos")
                for k in ("assembly", "landing_assembly"):
                    if k in t:
                        assembly_ref(d, t[k], f"{p}.{k}", rep)
            elif group == "columns":
                size = need(t, "size", p, rep, "list")
                if size is not None and not (len(size) == 2 and all(is_int(s) and s > 0 for s in size)):
                    rep.err(f"{p}.size", "cỡ cột là [rộng, sâu]")

    floors = need(d, "floors", "", rep, "dict") or {}
    for name, block in floors.items():
        check_plan_shape(block, f"floors.{name}", rep, stair_types=types.get("stairs"))
    clusters = d.get("clusters", {})
    if not isinstance(clusters, dict):
        rep.err("clusters", "phải là một bảng")
        clusters = {}
    for name, block in clusters.items():
        if not isinstance(block, dict) or "grid" not in block:
            rep.err(f"clusters.{name}.grid", "cụm cần lưới riêng")
            continue
        check_grid_shape(block["grid"], f"clusters.{name}.grid", rep)
        check_plan_shape(block, f"clusters.{name}", rep, is_cluster=True, stair_types=types.get("stairs"))
    for where, block in [(f"floors.{k}", v) for k, v in floors.items()] + [(f"clusters.{k}", v) for k, v in clusters.items()]:
        rooms = block.get("rooms", []) if isinstance(block, dict) else []
        for j, r in enumerate(rooms if isinstance(rooms, list) else []):
            if isinstance(r, dict) and "assembly" in r:
                assembly_ref(d, r["assembly"], f"{where}.rooms[{j}].assembly", rep)
    for i, pl in tables(d, "placements", "", rep):
        p = f"placements[{i}]"
        need(pl, "cluster", p, rep, "str")
        if "at" in pl:
            check_point_shape(pl["at"], f"{p}.at", rep)
        else:
            rep.err(f"{p}.at", "thiếu trường bắt buộc")
        need(pl, "levels", p, rep, "list")
        one_of(pl, "rotate", ROTATIONS, p, rep, required=False)
        one_of(pl, "mirror", MIRRORS, p, rep, required=False)

    for i, sec in tables(d, "sections", "", rep):
        p = f"sections[{i}]"
        need(sec, "name", p, rep, "str")
        one_of(sec, "look", LOOKS, p, rep)
        path_pts = need(sec, "path", p, rep, "list") or []
        if len(path_pts) < 2:
            rep.err(f"{p}.path", "đường cắt cần ít nhất hai điểm")
        for j, q in enumerate(path_pts):
            check_point_shape(q, f"{p}.path[{j}]", rep)
        if "from" in sec and need(sec, "from", p, rep, "str") and sec["from"] not in (d.get("doc") or {}):
            rep.err(f"{p}.from", f"không có bản vẽ {sec['from']!r} trong doc (doc_ban_ve.py --gop ghi vào)")
        for j, o in tables(sec, "openings", p, rep):  # the architect's answers for openings the cut meets
            q = f"{p}.openings[{j}]"
            need(o, "level", q, rep, "str")
            need(o, "at", q, rep, "int")
            one_of(o, "kind", OPENING_KINDS, q, rep)
            need(o, "height", q, rep, "pos")
            need(o, "sill", q, rep, "nonneg")
            check_provenance(o, q, rep)
        for j, o in tables(sec, "stairs", p, rep):  # and for stairs read on the cut
            q = f"{p}.stairs[{j}]"
            need(o, "level", q, rep, "str")
            need(o, "at", q, rep, "int")
            one_of(o, "up", DIRS, q, rep)
            one_of(o, "first", ("cut", "beside"), q, rep, required=False)
            if "flights" in o and not (isinstance(o["flights"], list) and all(is_int(v) and v > 0 for v in o["flights"])):
                rep.err(f"{q}.flights", "phải là danh sách số bậc từng vế")
            check_provenance(o, q, rep)
    if "doc" in d and not isinstance(d["doc"], dict):
        rep.err("doc", "phải là một bảng {tên file bản vẽ: bản đọc}")
    for name, e in (d.get("doc") or {}).items() if isinstance(d.get("doc"), dict) else []:
        p = f"doc.{name}"
        if not isinstance(e, dict):
            rep.err(p, "phải là một bảng")
            continue
        need(e, "reading", p, rep, "str")
        if not isinstance(e.get("confirmed", False), bool):
            rep.err(f"{p}.confirmed", "phải là true hoặc false")
        if not isinstance(e.get("floors", {}), dict):
            rep.err(f"{p}.floors", "phải là một bảng {vùng trong bản đọc: tên tầng}")

    seen_ids = set()
    for i, dr in tables(d, "drawings", "", rep):
        p = f"drawings[{i}]"
        did = need(dr, "id", p, rep, "str")
        if did in seen_ids:
            rep.err(f"{p}.id", f"hình {did!r} trùng")
        seen_ids.add(did)
        kind = did.partition(":")[0] if did else None
        if did and kind not in DRAWING_KINDS:
            rep.err(f"{p}.id", f"loại hình {kind!r} không thuộc {', '.join(DRAWING_KINDS)}")
        elif kind == "site" and "site" not in d:
            rep.err(f"{p}.id", "hình khu đất cần phần site")
        elif kind == "elevation" and did.partition(":")[2] not in DIRS:
            rep.err(f"{p}.id", f"mặt đứng ghi theo hướng nhìn: elevation:{'|'.join(DIRS)}")
        org = need(dr, "origin", p, rep, "list")
        if org is not None and not (len(org) == 2 and all(is_num(c) for c in org)):
            rep.err(f"{p}.origin", "gốc hình là [x, y]")

    structure = d.get("structure", {})
    if not isinstance(structure, dict):
        rep.err("structure", "phải là một bảng")
        structure = {}
    for key, entry in structure.items():
        p = f"structure.{key}"
        if key not in STRUCTURE_KEYS:
            rep.err(p, f"không thuộc {', '.join(STRUCTURE_KEYS)}")
            continue
        if not isinstance(entry, dict) or "value" not in entry:
            rep.err(p, "viết {\"value\": số, \"by\": …}")
            continue
        check_provenance(entry, p, rep)
        v = entry["value"]
        if key == "foundation":
            if v not in FOUNDATIONS:
                rep.err(f"{p}.value", f"kiểu móng là một trong {', '.join(FOUNDATIONS)}")
            continue
        pair = key == "beam"
        ok = (isinstance(v, list) and len(v) == 2 and all(is_int(x) and x > 0 for x in v)) if pair \
            else (is_int(v) and v > 0)
        if not ok:
            rep.err(f"{p}.value", "[rộng, cao] milimét dương" if pair else "milimét dương")

    assemblies = d.get("assemblies", {})
    if not isinstance(assemblies, dict):
        rep.err("assemblies", "phải là một bảng {mã: {what, layers, by}}")
        assemblies = {}
    for code, a in assemblies.items():
        p = f"assemblies.{code}"
        if not isinstance(a, dict):
            rep.err(p, "phải là một bảng")
            continue
        need(a, "what", p, rep, "str")
        check_provenance(a, p, rep)
        layers = need(a, "layers", p, rep, "list") or []
        if not layers:
            rep.err(f"{p}.layers", "cần ít nhất một lớp")
        for j, layer in enumerate(layers):
            q = f"{p}.layers[{j}]"
            if not isinstance(layer, dict):
                rep.err(q, "phải là {material, thickness}")
                continue
            need(layer, "material", q, rep, "str")
            th = layer.get("thickness")
            if th is not None and not (is_int(th) and th > 0):
                rep.err(f"{q}.thickness", "milimét dương, hay null cho lớp kết cấu theo hồ sơ kết cấu")
        if "total" in a:
            if not (is_int(a["total"]) and a["total"] > 0):
                rep.err(f"{p}.total", "milimét dương")
            else:
                got = sum(x["thickness"] for x in layers if isinstance(x, dict) and is_int(x.get("thickness")))
                if got != a["total"]:
                    rep.warn(f"{p}.total", f"tổng ghi {a['total']} mà các lớp có bề dày cộng ra {got}")

    law = d.get("law_inputs", {})
    if not isinstance(law, dict):
        rep.err("law_inputs", "phải là một bảng")
        law = {}
    for key, entry in law.items():
        p = f"law_inputs.{key}"
        if key not in LAW_INPUTS:
            rep.err(p, f"không thuộc {', '.join(LAW_INPUTS)}")
        elif not isinstance(entry, dict) or "value" not in entry:
            rep.err(p, "viết {\"value\": …, \"by\": …}")
        else:
            check_provenance(entry, p, rep)
            if not LAW_INPUTS[key](entry["value"]):
                rep.err(f"{p}.value", f"giá trị {entry['value']!r} không hợp lệ")

    rules = d.get("rules", [])
    if not (isinstance(rules, list) and all(isinstance(r, str) for r in rules)):
        rep.err("rules", "là danh sách mã dòng luật")

    check_sheets(d, rep)


SHEET_PAPERS = ("A3", "A2", "A1", "A0")
SHEET_LEVEL_KINDS = ("plan", "finish", "ceiling", "doors", "masonry")  # drawing "<kind>:<level>"
FROM_DRAWING = ("masonry",)  # sheets a step draws straight from the architect's drawing (`from`)
TITLE_TEXTS = ("client", "firm", "lead", "manager", "item", "discipline")


EDIT_OPS = ("move", "note", "hide", "dim")


def check_edits(edits, p, rep):
    """A sheet's own edits: each one operation on one room or one door of the sheet."""
    if edits is None:
        return
    if not isinstance(edits, list):
        rep.err(f"{p}.edits", "phải là một danh sách")
        return
    for k, e in enumerate(edits):
        q = f"{p}.edits[{k}]"
        if not isinstance(e, dict):
            rep.err(q, "phải là một bảng")
            continue
        op = one_of(e, "op", EDIT_OPS, q, rep)
        targets = [t for t in ("room", "door") if t in e]
        if len(targets) != 1 or not isinstance(e[targets[0]], str):
            rep.err(q, "ghi đúng một trong room, door (id của đối tượng)")
        for key in ("dx", "dy", "offset"):
            if key in e and not is_int(e[key]) and not isinstance(e[key], float):  # a decimal: check_numbers names it
                rep.err(f"{q}.{key}", "phải là milimét nguyên")
        if op == "note" and not (isinstance(e.get("text"), str) and e["text"].strip()):
            rep.err(f"{q}.text", "ghi chú cần chữ")
        if op == "dim" and "door" not in e:
            rep.err(q, "kích thước chỉ neo vào một cửa (door)")
        if "face" in e and e["face"] not in ("lo", "hi"):
            rep.err(f"{q}.face", "là lo hay hi, mặt tường đặt kích thước")


def check_sheets(d, rep):
    """The optional sheet list the build command (lib/dung.py) draws, one file per sheet,
    and the title-block texts. A drawing kind no step draws yet is not an error here:
    the build command lists it as not drawn."""
    sheets = d.get("sheets")
    if sheets is not None:
        if not isinstance(sheets, list):
            rep.err("sheets", "phải là một danh sách")
            sheets = []
        levels = {lv.get("name") for lv in d.get("levels", []) if isinstance(lv, dict)}
        sections = {s.get("name") for s in d.get("sections", []) if isinstance(s, dict)}
        first_id, first_name = {}, {}
        for i, sh in enumerate(sheets):
            p = f"sheets[{i}]"
            if not isinstance(sh, dict):
                rep.err(p, "phải là một bảng")
                continue
            sid, name, drawing = need(sh, "id", p, rep, "str"), need(sh, "name", p, rep, "str"), need(sh, "drawing", p, rep, "str")
            if "paper" in sh:
                one_of(sh, "paper", SHEET_PAPERS, p, rep)
            if isinstance(sid, str):
                if sid in first_id:
                    rep.err(f"{p}.id", f"số hiệu {sid!r} trùng sheets[{first_id[sid]}]")
                first_id.setdefault(sid, i)
            if isinstance(name, str):
                if name in first_name:
                    rep.err(f"{p}.name", f"tên tờ {name!r} trùng sheets[{first_name[name]}]")
                first_name.setdefault(name, i)
            check_edits(sh.get("edits"), p, rep)
            if "from" in sh:  # drawn straight from the architect's drawing, as read into doc
                kind = drawing.partition(":")[0] if isinstance(drawing, str) else None
                if kind not in FROM_DRAWING:
                    rep.err(f"{p}.from", f"tờ {kind} chưa dựng được từ bản vẽ (chỉ {', '.join(FROM_DRAWING)})")
                elif not isinstance(sh["from"], str) or sh["from"] not in (d.get("doc") or {}):
                    rep.err(f"{p}.from", f"bản vẽ {sh['from']!r} chưa có trong doc: chạy doc_ban_ve.py --gop")
            if isinstance(drawing, str):
                kind, _, ref = drawing.partition(":")
                if kind in SHEET_LEVEL_KINDS and ref not in levels:
                    rep.err(f"{p}.drawing", f"không có tầng {ref!r}")
                elif kind == "section" and ref not in sections:
                    rep.err(f"{p}.drawing", f"không có mặt cắt {ref!r} trong sections")
    tb = d.get("title_block")
    if tb is not None:
        if not isinstance(tb, dict):
            rep.err("title_block", "phải là một bảng")
            return
        for k, v in tb.items():
            if k in TITLE_TEXTS:
                if not isinstance(v, str):
                    rep.err(f"title_block.{k}", "phải là chữ")
            elif k == "approvals":
                if not (isinstance(v, list) and v and all(isinstance(x, str) and x.strip() for x in v)):
                    rep.err("title_block.approvals", "là danh sách các bước duyệt, ví dụ [\"Kiểm\", \"Duyệt\"]")
            elif k != "note":
                rep.err(f"title_block.{k}", f"không thuộc {', '.join(TITLE_TEXTS)}, approvals")


# ---- stage 2: names that point somewhere, fit, clusters --------------------

def resolve(p, grid):
    """A point [[xname, offs…], [yname, offs…]] -> (x, y), or None."""
    out = []
    for axis, ref in zip(("x", "y"), p):
        base = grid[axis].get(ref[0])
        if base is None:
            return None
        out.append(base + sum(ref[1:]))
    return tuple(out)


def check_point_names(p, grid, path, rep):
    ok = True
    for axis, ref in zip(("x", "y"), p):
        if ref[0] not in grid[axis]:
            rep.err(path, f"không có trục {ref[0]!r} theo phương {axis}")
            ok = False
    return ok


def check_plan_refs(block, grid, path, d, rep, level_names):
    types = d["types"]
    clusters = d.get("clusters", {})
    seen = {}
    for name in PLAN_LISTS:
        for i, o in enumerate(block.get(name, [])):
            p = f"{path}.{name}[{i}]"
            oid = o.get("id")
            if oid is not None:
                if oid in seen:
                    rep.err(f"{p}.id", f"id {oid!r} trùng với {seen[oid]}")
                else:
                    seen[oid] = p
            for key in ("from", "to", "at", "start", "near"):
                if key in o:
                    check_point_names(o[key], grid, f"{p}.{key}", rep)
            for j, q in enumerate(o.get("points", []) if name == "railings" else []):
                check_point_names(q, grid, f"{p}.points[{j}]", rep)
            group = {"walls": "walls", "openings": "openings", "stairs": "stairs",
                     "columns": "columns"}.get(name)
            if group and o.get("type") not in types.get(group, {}):
                rep.err(f"{p}.type", f"không có loại {o.get('type')!r} trong types.{group}")
            if name == "stairs" and o.get("up_to") not in level_names + ["next"]:
                rep.err(f"{p}.up_to", f"không có tầng {o.get('up_to')!r}")
            if name == "placements" and o.get("cluster") not in clusters:
                rep.err(f"{p}.cluster", f"không có cụm {o.get('cluster')!r}")

    for i, w in enumerate(block.get("walls", [])):
        a, b = resolve(w["from"], grid), resolve(w["to"], grid)
        if a is not None and a == b:
            rep.err(f"{path}.walls[{i}]", "tường dài 0: from trùng to")
    walls = {w["id"]: w for w in block.get("walls", [])}
    for i, o in enumerate(block.get("openings", [])):
        p = f"{path}.openings[{i}]"
        w = walls.get(o.get("wall"))
        if w is None:
            rep.err(f"{p}.wall", f"không có tường {o.get('wall')!r} ở {path}")
            continue
        if w.get("phase") == "existing" and "phase" not in o:  # kept, cut new or filled in: never assumed
            rep.err(f"{p}.phase", "ô cửa trên tường có sẵn: ghi phase, existing nếu giữ, new nếu trổ mới, "
                    "demolish nếu bịt lại")
        t = types.get("openings", {}).get(o.get("type"))
        a, b = resolve(w["from"], grid), resolve(w["to"], grid)
        if t is None or a is None or b is None:
            continue  # already reported above
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        lo, hi = o["offset"], o["offset"] + t["width"]
        if lo < JAMB or hi > length - JAMB:
            rep.err(f"{p}.offset", f"ô cửa từ {lo} tới {hi} không lọt tường dài "
                    f"{length:.0f} với má {JAMB} mỗi bên")


def stage_refs(d, rep):
    grid = d["grid"]
    level_names = [lv["name"] for lv in d["levels"]]
    seen = set()
    for i, n in enumerate(level_names):
        if n in seen:
            rep.err(f"levels[{i}].name", f"tầng {n!r} trùng tên")
        seen.add(n)
    for i in range(1, len(d["levels"])):
        lo, hi = d["levels"][i - 1], d["levels"][i]
        if lo["elevation"] + lo["height"] != hi["elevation"]:
            rep.err(f"levels[{i}].elevation",
                    f"tầng {hi['name']} ở {hi['elevation']}, mà tầng dưới tới "
                    f"{lo['elevation'] + lo['height']}")
    for name, block in d["floors"].items():
        if name not in level_names:
            rep.err(f"floors.{name}", f"không có tầng {name!r} trong levels")
            continue
        check_plan_refs(block, grid, f"floors.{name}", d, rep, level_names)
    clusters = d.get("clusters", {})
    for name, block in clusters.items():
        check_plan_refs(block, block["grid"], f"clusters.{name}", d, rep, level_names)
    for i, pl in enumerate(d.get("placements", [])):
        p = f"placements[{i}]"
        if pl.get("cluster") not in clusters:
            rep.err(f"{p}.cluster", f"không có cụm {pl.get('cluster')!r}")
        check_point_names(pl["at"], grid, f"{p}.at", rep)
        for j, lv in enumerate(pl.get("levels", [])):
            if lv not in level_names:
                rep.err(f"{p}.levels[{j}]", f"không có tầng {lv!r}")

    # A cluster never contains itself, directly or through another cluster.
    edges = {n: {pl.get("cluster") for pl in b.get("placements", [])}
             for n, b in clusters.items()}
    reported = set()
    for start in clusters:
        stack, trail = [(start, [start])], set()
        while stack:
            node, chain = stack.pop()
            for nxt in edges.get(node, ()):
                if nxt == start:
                    loop = frozenset(chain)
                    if loop not in reported:
                        reported.add(loop)
                        rep.err(f"clusters.{start}.placements",
                                "cụm tự chứa chính nó: " + " → ".join(chain + [start]))
                elif nxt in edges and nxt not in trail:
                    trail.add(nxt)
                    stack.append((nxt, chain + [nxt]))

    section_names = set()
    for i, sec in enumerate(d.get("sections", [])):
        if sec["name"] in section_names:
            rep.err(f"sections[{i}].name", f"mặt cắt {sec['name']!r} trùng tên")
        section_names.add(sec["name"])
    for i, dr in enumerate(d["drawings"]):
        kind, _, ref = dr["id"].partition(":")
        if kind == "plan" and ref not in level_names:
            rep.err(f"drawings[{i}].id", f"không có tầng {ref!r}")
        if kind == "section" and ref not in section_names:
            rep.err(f"drawings[{i}].id", f"không có mặt cắt {ref!r} trong sections")
    for i, sec in enumerate(d.get("sections", [])):
        for j, q in enumerate(sec.get("path", [])):
            check_point_names(q, grid, f"sections[{i}].path[{j}]", rep)

    # Warning: what the drawing will hand back to the user.
    for where, block in list(d["floors"].items()) + [(f"clusters.{n}", b) for n, b in clusters.items()]:
        prefix = where if where.startswith("clusters.") else f"floors.{where}"
        for i, o in enumerate(block.get("outside", [])):
            rep.warn(f"{prefix}.outside[{i}]", f"ngoài khuôn, sẽ giao lại: {o.get('what')}")


def load(path):
    """Read JSON, keeping a list of keys written twice in one table: plain
    json.load would silently keep only the last one."""
    dups = []

    def pairs(items):
        out = {}
        for k, v in items:
            if k in out:
                dups.append(k)
            out[k] = v
        return out

    with open(path, encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=pairs), dups


def check(d, dup_keys=()):
    rep = Report()
    for k in dup_keys:
        rep.err(k, "khoá viết hai lần trong một bảng; JSON chỉ giữ lần sau")
    stage_shape(d, rep)
    if not rep.errors:
        stage_refs(d, rep)
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("file")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        d, dups = load(args.file)
    except (OSError, ValueError) as e:
        print(f"không đọc được {args.file}: {e}", file=sys.stderr)
        return 2
    rep = check(d, dups)
    if args.json:
        print(json.dumps({"errors": rep.errors, "warnings": rep.warnings},
                         ensure_ascii=False, indent=1))
    else:
        for e in rep.errors:
            print(f"LỖI   {e['path']}: {e['msg']}")
        for w in rep.warnings:
            print(f"XEM   {w['path']}: {w['msg']}")
        print(f"{len(rep.errors)} lỗi, {len(rep.warnings)} cần xem")
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
