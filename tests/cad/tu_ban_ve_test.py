#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ezdxf>=1.3", "numpy"]
# ///
"""Test of a whole floor read from the architect's drawing (plugins/cad/scripts/doc_ban_ve.mat_bang) and
of the masonry sheet drawn straight from it (plugins/cad/lib/tu_ban_ve.py, `sheets[].from`), on the
drawings tests/cad/doc_ban_ve_test.build makes with ezdxf, never on a file kept in the repo.

1. Without CADCraft:
   - the ground floor reads as the five walls worked by hand below, each face within 1 mm, the door in
     wall B at x 1650-2550, the three room names;
   - the same drawing turned by 30 degrees reads the same;
   - a copy drafted the way offices do, its inner faces stopping at the inner corners, still closes all
     four corners of the wall mass;
   - a slanted wall in a room is counted as slanted and adds no wall; a column drawn as four loose lines
     on the column layer, and one drawn as a circle, are read as columns;
   - the masonry sheet drawn from the reading, through the build command's own step (dung.draw with the
     sheet's `from`), has the chain across the living room 220 | 3980 | 220;
   - params_check names a `from` that points at no drawing of `doc`, and a `from` on a sheet no step
     draws from a drawing.
2. Through CADCraft: that sheet builds; dxf_check.py fails nothing and its inner-chain check passes.
Exit 77 (skipped) when cadcraft-cli is missing, once part 1 has passed.
Run: uv run tests/cad/tu_ban_ve_test.py
"""
import copy
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins/cad/scripts"))
sys.path.insert(0, str(ROOT / "plugins/cad/lib"))
sys.path.insert(0, str(ROOT / "tests/cad"))
sys.dont_write_bytecode = True
import ezdxf  # noqa: E402
import doc_ban_ve  # noqa: E402
import dxf_check  # noqa: E402
import params_check  # noqa: E402
import tu_ban_ve  # noqa: E402
import tuong_xay  # noqa: E402
from chay import find_cli, run  # noqa: E402
from doc_ban_ve_test import build  # noqa: E402
from lenh import Lenh  # noqa: E402

SKIP = 77
# Worked by hand from doc_ban_ve_test.strips: outer walls 220 centred on grids 1, 2, A, C (faces at
# -110/110 and 4090/4310 across x, -110/110 and 7090/7310 across y), wall B 110 centred on y 3600
# (faces 3545/3655) with a door 900 wide at x 1650-2550. A wall meeting another runs through it.
WANT = [("x", -110, 110, []), ("x", 3545, 3655, [(1650, 2550, True)]), ("x", 7090, 7310, []),
        ("y", -110, 110, []), ("y", 4090, 4310, [])]


def say(ok, what, got=None):
    print(f"{'ok  ' if ok else 'FAIL'} {what}" + ("" if ok else f": {got}"))
    return ok


def khop(walls):
    """Each wall of WANT found, faces and openings within 1 mm, and nothing else."""
    left = list(walls)
    for axis, lo, hi, ops in WANT:
        w = next((w for w in left if w["axis"] == axis and abs(w["lo"] - lo) <= 1 and abs(w["hi"] - hi) <= 1), None)
        if w is None or [(round(o["a"]), round(o["b"]), o["door"]) for o in w["openings"]] != ops:
            return False
        left.remove(w)
    return not left


def gon_goc(src, dst):
    """The drawing drafted as offices do: the inner face of each outer wall stops at the inner corners."""
    doc = ezdxf.readfile(src)
    for e in doc.modelspace().query('LINE[layer=="KT-TUONG"]'):
        (x0, y0), (x1, y1) = (e.dxf.start.x, e.dxf.start.y), (e.dxf.end.x, e.dxf.end.y)
        if max(x0, x1) > 8000:
            continue  # the second floor stays as built
        if abs(y0 - y1) < 0.1 and y0 in (110, 7090) and min(x0, x1) < 0:
            e.dxf.start, e.dxf.end = (110, y0), (4090, y0)
        elif abs(x0 - x1) < 0.1 and x0 in (110, 4090) and min(y0, y1) < 0:
            e.dxf.start, e.dxf.end = (x0, 110), (x0, 7090)
    doc.saveas(dst)
    return dst


def them(src, dst):
    """The drawing with, in the kitchen of the first floor, a slanted wall 200 thick (two lines at 45
    degrees), a column 300 x 300 drawn as four loose lines on a column layer, and one drawn as a circle."""
    doc = ezdxf.readfile(src)
    doc.layers.add("KT-COT")
    msp = doc.modelspace()
    for off in (0, 283):  # 200 across at 45 degrees
        msp.add_line((800 + off, 4000), (1800 + off, 5000), dxfattribs={"layer": "KT-TUONG"})
    x0, y0 = 3000, 5000
    for a, b in (((x0, y0), (x0 + 300, y0)), ((x0 + 300, y0), (x0 + 300, y0 + 300)),
                 ((x0 + 300, y0 + 300), (x0, y0 + 300)), ((x0, y0 + 300), (x0, y0))):
        msp.add_line(a, b, dxfattribs={"layer": "KT-COT"})
    msp.add_circle((3500, 6200), 150, dxfattribs={"layer": "KT-COT"})
    doc.saveas(dst)
    return dst


def in_mass(walls, p):
    for w in walls:
        x0, x1, y0, y1 = (w["a"], w["b"], w["lo"], w["hi"]) if w["axis"] == "x" else (w["lo"], w["hi"], w["a"], w["b"])
        if x0 - 0.5 <= p[0] <= x1 + 0.5 and y0 - 0.5 <= p[1] <= y1 + 0.5:
            return True
    return False


def table():
    d = json.loads((ROOT / "tests/cad/bang-so/pho-da-nang.json").read_text(encoding="utf-8"))
    d["doc"] = {"a.dxf": {"reading": "doc/a.json", "floors": {"L1": "L1", "L2": "L2"}, "confirmed": True}}
    d["sheets"] = [{"id": "A-201", "name": "MẶT BẰNG TƯỜNG XÂY TẦNG 1", "drawing": "masonry:L1", "from": "a.dxf"}]
    return d


def part_one(tmp):
    res = []
    r = doc_ban_ve.doc(build(str(tmp / "a.dxf")))
    m = doc_ban_ve.mat_bang(r, "L1")
    res.append(say(khop(m["walls"]) and [x["name"] for x in m["rooms"]] == ["PHÒNG KHÁCH", "BẾP", "Ô THÔNG TẦNG"],
                   "tầng 1 đọc ra đúng năm tường tính tay, cửa đi ở tường B x 1650–2550, ba tên phòng", m["walls"]))
    m30 = doc_ban_ve.mat_bang(doc_ban_ve.doc(build(str(tmp / "a30.dxf"), turn=30.0)), "L1")
    res.append(say(khop(m30["walls"]), "bản vẽ xoay 30° đọc ra cùng các tường", m30["walls"]))
    cut = doc_ban_ve.mat_bang(doc_ban_ve.doc(gon_goc(str(tmp / "a.dxf"), str(tmp / "goc.dxf"))), "L1")
    corners = [(0, 0), (4200, 0), (0, 7200), (4200, 7200)]
    res.append(say(all(in_mass(cut["walls"], p) for p in corners) and khop(cut["walls"]),
                   "nét mặt trong dừng ở góc trong: khối tường vẫn kín bốn góc, đúng năm tường", cut["walls"]))
    extra = doc_ban_ve.mat_bang(doc_ban_ve.doc(them(str(tmp / "a.dxf"), str(tmp / "them.dxf"))), "L1")
    res.append(say(extra["slanted"] == 2 and khop(extra["walls"])
                   and [3000, 5000, 3300, 5300] in extra["columns"] and [3350, 6050, 3650, 6350] in extra["columns"],
                   "tường xiên đếm là nét xiên, không thêm tường; cột bốn nét rời và cột tròn đều đọc ra",
                   (extra["slanted"], extra["columns"], len(extra["walls"]))))
    d = table()
    todo = []
    got = tu_ban_ve.tang(d, "a.dxf", "L1", r, todo)
    L = Lenh(100)
    L.setup()
    import dung
    sheet_todo, _ = dung.draw(L, {**d, "_ban_ve": {"a.dxf": r}}, d["sheets"][0], {})
    rows, layer = {}, None
    for c in L.cmds:
        k, _, a = c.partition(" ")
        if k == "layer.current":
            layer = json.loads(a)["name"]
        elif k == "dimlinear" and layer == tuong_xay.DIMS and json.loads(a)["rotation"] == 0:
            a = json.loads(a)
            rows.setdefault(round(a["at"][1]), []).append(round(abs(a["p2"][0] - a["p1"][0])))
    res.append(say(any(sorted(v) == [220, 220, 3980] for v in rows.values())
                   and any("đọc 5 tường, 1 ô cửa" in t for t in todo),
                   "tờ tường xây từ bản vẽ: chuỗi ngang qua phòng khách 220 | 3980 | 220; nói đã đọc gì",
                   (rows, todo)))
    bad = copy.deepcopy(d)
    bad["sheets"] = [dict(d["sheets"][0], **{"from": "khong-co.dxf"}),
                     {"id": "A-101", "name": "MẶT BẰNG TẦNG 1", "drawing": "plan:L1", "from": "a.dxf"}]
    errs = [e for e in params_check.check(bad).errors if e["path"].endswith(".from")]
    res.append(say(len(errs) == 2 and "chưa có trong doc" in errs[0]["msg"] and "chưa dựng được" in errs[1]["msg"],
                   "params_check: from trỏ bản vẽ không có trong doc; from trên tờ mặt bằng", errs))
    return got, sum(res), len(res) - sum(res)


def part_two(cli, tmp, got):
    L = Lenh(100)
    L.setup()
    tuong_xay.ve_tuong_xay(L, got[0], "L1", (0, 0), got[1]["L1"])
    out = tmp / "A-201.dxf"
    code, _, err = run(L.cmds, out, cli=cli)
    if not say(code == 0 and out.exists(), "tờ tường xây từ bản vẽ dựng qua CADCraft" + (f": {err[-300:]}" if code else "")):
        return 0, 1
    res = {r["id"]: r for r in dxf_check.check(str(out), "X-AREA", "A-WALL", "AC1032")}
    fails = [f"{r['title']}: {r['details'][:2]}" for r in res.values() if r["status"] == "fail"]
    ok = say(not fails and res["inner_dims"]["status"] == "pass",
             "dxf_check không phép nào trượt; chuỗi trong nhà đo tới mặt tường", (fails, res["inner_dims"]))
    return int(ok), int(not ok)


def main():
    with tempfile.TemporaryDirectory() as t:
        tmp = pathlib.Path(t)
        got, p1, f1 = part_one(tmp)
        cli = find_cli()
        if cli is None:
            print(f"{p1} passed, {f1} failed")
            if f1:
                return 1
            print("skipped: cadcraft-cli không có trên máy, chưa dựng tờ")
            return SKIP
        p2, f2 = part_two(cli, tmp, got)
    print(f"{p1 + p2} passed, {f1 + f2} failed")
    return 1 if f1 + f2 else 0


if __name__ == "__main__":
    sys.exit(main())
