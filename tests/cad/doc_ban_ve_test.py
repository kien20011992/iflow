#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ezdxf>=1.3"]
# ///
"""Test of the drawing reader (plugins/cad/scripts/doc_ban_ve.py) on five drawings built here
with ezdxf, dirty on purpose the way an office's files are, never on a file kept in the repo:

  A. a two-storey house, both floor plans side by side in one file, on office layer names
     (KT-TUONG, KT-CUA, KT-TRUC, KT-TENPHONG, and a furniture xref layer no role fits): walls of
     220 and 110 drawn as two loose face lines broken at openings, hatched; a door as a block;
     grid lines with circled labels; titles "MẶT BẰNG TẦNG 1", "MẶT BẰNG TẦNG 2"; $INSUNITS mm.
  B. A without $INSUNITS, with dimensions.
  C. A without $INSUNITS and without dimensions.
  D. A turned by 30 degrees.
  E. A with its walls drawn as closed polylines, one per wall piece, inside a block.

1. Without CADCraft:
   - units: A from $INSUNITS, B from its dimensions, C asks for them;
   - layer roles by name; the furniture layer is listed as not understood;
   - two floors proposed as L1 and L2, each with its origin on grid 1 and grid A;
   - D read as turned by 30 degrees, its raw lines and its cut equal to A's;
   - a cut across three walls, one with a door, gives each wall's place and thickness within
     10 mm, marks the door, makes no wall of the hatch and leaves no loose line: A, B, D, E;
   - the reading is named by the file's hash, every value says `by: drawing`, and reading the
     same file twice gives the same reading.
2. With cadcraft-cli: A saved as DWG reads through the DWG path to the same cut, and --image
   writes the picture of what was read.

Exit 77 (skipped) when cadcraft-cli is missing, once part 1 has passed. Run:
uv run tests/cad/doc_ban_ve_test.py
"""
import contextlib
import hashlib
import io
import json
import math
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins/cad/scripts"))
sys.path.insert(0, str(ROOT / "plugins/cad/lib"))
sys.dont_write_bytecode = True
import ezdxf  # noqa: E402
from chay import find_cli  # noqa: E402

SKIP = 77
GRID_X = {"1": 0, "2": 4200}
GRID_Y = {"A": 0, "B": 3600, "C": 7200}
SHIFT = 16000  # the second floor's plan, beside the first
CUT = ((2100, -1000), (2100, 9000))  # across the three walls along x, through the door in wall B
WANT = [(1000, 220, False), (4600, 110, True), (8200, 220, False)]  # (place along the cut, thickness, door)
CUT2 = ((-1000, 1800), (5200, 1800))  # across the two walls along y: on a turned copy, faces a hair off vertical
WANT2 = [(1000, 220, False), (5200, 220, False)]


def strips(dx):
    """The wall pieces of one floor as (x0, y0, x1, y1) rectangles: the outer walls 220 on the grid,
    the wall on grid B 110, broken by a door 900 wide in its middle."""
    h = 110
    return [(-h + dx, -h, 4200 + h + dx, h), (-h + dx, 7200 - h, 4200 + h + dx, 7200 + h),
            (-h + dx, -h, h + dx, 7200 + h), (4200 - h + dx, -h, 4200 + h + dx, 7200 + h),
            (h + dx, 3600 - 55, 1650 + dx, 3600 + 55), (2550 + dx, 3600 - 55, 4200 - h + dx, 3600 + 55)]


def build(path, units=True, dims=False, turn=0.0, polylines=False):
    doc = ezdxf.new("R2018", setup=True)
    doc.header["$INSUNITS"] = 4 if units else 0
    msp = doc.modelspace()
    a = math.radians(turn)

    def T(p):
        x, y = p
        return (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a))

    for name in ("KT-TUONG", "KT-CUA", "KT-TRUC", "KT-TENPHONG", "XREF-NOI-THAT", "KT-TEXT", "KT-DIM"):
        doc.layers.add(name)
    door = doc.blocks.new("CUA-DI-900")  # a leaf open at 90 degrees and its swing
    door.add_line((0, 0), (0, 900))
    door.add_arc((0, 0), 900, 0, 90)
    walls_block = doc.blocks.new("TUONG-T1") if polylines else None
    bubble = doc.blocks.new("TRUC-NHAN")  # a grid bubble whose label is an attribute, as offices draw it
    bubble.add_circle((0, 0), 400)
    bubble.add_attdef("NHAN", (0, 0), dxfattribs={"height": 350})
    for dx in (0, SHIFT):
        for x0, y0, x1, y1 in strips(dx):
            corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            if polylines:  # one closed outline per wall piece, inside a block, on layer 0 (takes the insert's)
                walls_block.add_lwpolyline([T(p) for p in corners], close=True)
            else:  # the two long faces as loose lines, the way walls are often drafted
                long_x = x1 - x0 > y1 - y0
                faces = [((x0, y0), (x1, y0)), ((x0, y1), (x1, y1))] if long_x else [((x0, y0), (x0, y1)), ((x1, y0), (x1, y1))]
                for p, q in faces:
                    msp.add_line(T(p), T(q), dxfattribs={"layer": "KT-TUONG"})
            hatch = msp.add_hatch(dxfattribs={"layer": "KT-TUONG"})
            hatch.set_pattern_fill("ANSI31", scale=10)
            hatch.paths.add_polyline_path([T(p) for p in corners], is_closed=True)
        msp.add_blockref("CUA-DI-900", T((1650 + dx, 3600 + 55)), dxfattribs={"layer": "KT-CUA", "rotation": turn})
        # Grid lines with a circled label 3.8 m past the walls, beyond the dimension chains.
        ends = [((x + dx, -3500), (x + dx, 10700), (x + dx, 11100), label) for label, x in GRID_X.items()]
        ends += [((-3500 + dx, y), (5700 + dx, y), (-3900 + dx, y), label) for label, y in GRID_Y.items()]
        for a_, b_, c_, label in ends:
            msp.add_line(T(a_), T(b_), dxfattribs={"layer": "KT-TRUC"})
            if polylines:
                ref = msp.add_blockref("TRUC-NHAN", T(c_), dxfattribs={"layer": "KT-TRUC", "rotation": turn})
                ref.add_auto_attribs({"NHAN": label})
            else:
                msp.add_circle(T(c_), 400, dxfattribs={"layer": "KT-TRUC"})
                msp.add_text(label, height=350, dxfattribs={"layer": "KT-TRUC", "rotation": turn}).set_placement(
                    T(c_), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
        for text, at in (("PHÒNG KHÁCH", (2100, 1800)), ("BẾP", (2100, 5400)), ("Ô THÔNG TẦNG", (3200, 6600))):
            msp.add_text(text, height=250, dxfattribs={"layer": "KT-TENPHONG", "rotation": turn}).set_placement(
                T((at[0] + dx, at[1])), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
        msp.add_lwpolyline([T(p) for p in ((500 + dx, 500), (1500 + dx, 500), (1500 + dx, 1300), (500 + dx, 1300))],
                           close=True, dxfattribs={"layer": "XREF-NOI-THAT"})
        floor = 1 if dx == 0 else 2
        msp.add_text(f"MẶT BẰNG TẦNG {floor}", height=500, dxfattribs={"layer": "KT-TEXT", "rotation": turn}
                     ).set_placement(T((2100 + dx, -4800)), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
        if dims:
            for base, p1, p2, ang in (((0, -1000), (0, 0), (4200, 0), turn), ((5200, 0), (4200, 0), (4200, 7200), 90 + turn)):
                msp.add_linear_dim(base=T((base[0] + dx, base[1])), p1=T((p1[0] + dx, p1[1])), p2=T((p2[0] + dx, p2[1])),
                                   angle=ang, dimstyle="Standard", dxfattribs={"layer": "KT-DIM"}).render()
    if polylines:
        msp.add_blockref("TUONG-T1", (0, 0), dxfattribs={"layer": "KT-TUONG"})
    doc.saveas(path)
    return path


def cut_ok(reading, floor="L1"):
    import doc_ban_ve
    oks, gots = [], []
    for cut, want in ((CUT, WANT), (CUT2, WANT2)):
        got = doc_ban_ve.lat_cat(reading, floor, *cut)
        walls = [(round(w["s"]), round(w["t"]), w["door"]) for w in got["walls"]]
        oks.append(len(walls) == len(want) and not got["loose"] and all(
            abs(s - ws) <= 10 and abs(t - wt) <= 10 and d == wd for (s, t, d), (ws, wt, wd) in zip(walls, want)))
        gots.append((walls, got["loose"]))
    return all(oks), gots


def part_one(tmp):
    import doc_ban_ve
    oks = []

    def say(ok, what, got=None):
        print(f"{'ok  ' if ok else 'FAIL'} {what}" + ("" if ok else f": {got}"))
        oks.append(ok)

    t = pathlib.Path(tmp)
    A = build(t / "a.dxf")
    B = build(t / "b.dxf", units=False, dims=True)
    C = build(t / "c.dxf", units=False)
    D = build(t / "d.dxf", turn=30)
    E = build(t / "e.dxf", polylines=True)
    ra, rb, rc, rd, re = (doc_ban_ve.doc(p) for p in (A, B, C, D, E))

    say(ra["units"]["value"] == "mm" and ra["units"]["how"] == "INSUNITS"
        and rb["units"]["value"] == "mm" and rb["units"]["how"] == "kích thước"
        and rc["units"]["value"] is None and any("đơn vị" in x for x in rc["xin"]) and not rc["floors"],
        "đơn vị: theo $INSUNITS, suy từ kích thước, không suy được thì xin", [r["units"] for r in (ra, rb, rc)])
    roles = ra["layers"]
    say(roles.get("KT-TUONG") == "tuong" and roles.get("KT-CUA") == "cua" and roles.get("KT-TRUC") == "truc"
        and roles.get("KT-TENPHONG") == "ten_phong" and "XREF-NOI-THAT" in ra["unknown_layers"],
        "vai trò layer theo tên; layer nội thất vào danh sách chưa rõ", (roles, ra["unknown_layers"]))
    names = [f["name"] for f in ra["floors"]]
    origins = [tuple(round(v) for v in f["origin"]) for f in ra["floors"]]
    say(names == ["L1", "L2"] and origins == [(0, 0), (SHIFT, 0)] and not ra["xin"]
        and all(f["grid"]["x"] == GRID_X and f["grid"]["y"] == GRID_Y for f in ra["floors"]),
        "hai tầng L1, L2, gốc ở giao trục 1 và trục A, đọc được nhãn trục", (names, origins,
                                                                           [f["grid"] for f in ra["floors"]]))
    say(abs(rd["floors"][0]["rotation_deg"] - 30) <= 0.5 and abs(ra["floors"][0]["rotation_deg"]) <= 0.5,
        "bản vẽ xoay 30 độ đọc ra góc 30", [f["rotation_deg"] for f in rd["floors"]])

    def segs(r):
        return sorted(tuple(round(v / 5) * 5 for p in x["seg"] for v in p) for x in r["floors"][0]["roles"]["tuong"])
    say(segs(rd) == segs(ra), "nét tường của bản xoay quy về trùng bản thẳng", (segs(rd)[:3], segs(ra)[:3]))
    for name, r in (("A", ra), ("B", rb), ("D", rd), ("E", re)):
        ok, got = cut_ok(r)
        say(ok, f"{name}: hai đường cắt (ba tường và một cửa; hai tường dọc) ra đúng vị trí, bề dày, cửa; "
                "không nét lẻ", got)
    re_names = [f["name"] for f in re["floors"]]
    re_grid = [f["grid"] for f in re["floors"]]
    say(re_names == ["L1", "L2"] and all(g["x"] == GRID_X and g["y"] == GRID_Y for g in re_grid),
        "nhãn trục là thuộc tính của block: vẫn đọc được trục và gốc", (re_names, re_grid))

    out = t / "doc"
    path = doc_ban_ve.save(ra, out)
    h = hashlib.sha256(A.read_bytes()).hexdigest()
    items = [x for f in ra["floors"] for xs in f["roles"].values() for x in xs]
    say(path.name == f"{h[:12]}.json" and ra["source"]["by"] == "drawing" and items
        and all(x.get("by") == "drawing" for x in items),
        "bản đọc mang tên theo mã băm, mọi giá trị ghi by: drawing", (path.name, len(items)))
    again = doc_ban_ve.doc(A)
    say(json.dumps(again, sort_keys=True) == json.dumps(ra, sort_keys=True), "đọc lại cùng file ra cùng bản đọc")

    # What the command line turns away, with exit 2 and a reason, never a traceback.
    pdf = t / "ban-ve.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    bad_layers = t / "layers.json"
    bad_layers.write_text('["KT-TUONG"]', encoding="utf-8")
    codes = []
    for argv in ([str(pdf)], [str(A), "--layers", str(bad_layers)], [str(A), "--floor", "L1", "--cut", "1,2,1,2"],
                 [str(A), "--floor", "L1", "--cut", "1,2,3"]):
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            codes.append(doc_ban_ve.main(argv + ["--out", str(t / "doc-loi")]))
    say(codes == [2, 2, 2, 2], "PDF, --layers không phải bảng, đường cắt một điểm hay thiếu số: mã thoát 2", codes)
    # Directions near +-45 degrees fold together; many wall pieces group fast.
    a45 = [((0, 0), (math.cos(math.radians(g)) * 1000, math.sin(math.radians(g)) * 1000)) for g in (44.95, -44.95, 45.05)]
    say(abs(abs(doc_ban_ve._goc(a45)) - 45) <= 0.2, "hướng tường quanh ±45 độ gộp được một góc", doc_ban_ve._goc(a45))
    import time
    many = [[x * 37.0 % 20000, (x * 53.0) % 15000, x * 37.0 % 20000 + 300, (x * 53.0) % 15000 + 10] for x in range(30000)]
    t0 = time.time()
    groups = doc_ban_ve._vung(many)
    say(len(groups) == 1 and time.time() - t0 < 10, "30.000 nét tường gom tầng trong vài giây",
        (len(groups), round(time.time() - t0, 1)))
    return oks


def part_two(tmp):
    import doc_ban_ve
    oks = []

    def say(ok, what, got=None):
        print(f"{'ok  ' if ok else 'FAIL'} {what}" + ("" if ok else f": {got}"))
        oks.append(ok)

    t = pathlib.Path(tmp)
    A = build(t / "a2.dxf")
    dwg = t / "a2.dwg"
    r = subprocess.run([find_cli(), "convert", str(A), str(dwg)], capture_output=True, text=True)
    ok, got = (False, r.stderr[-300:]) if r.returncode or not dwg.exists() else cut_ok(doc_ban_ve.doc(dwg))
    say(ok, "lưu thành DWG rồi đọc qua đường DWG: cùng lát cắt", got)
    for src, what in ((A, "DXF"), (dwg, "DWG")):
        out = t / f"anh-{what}"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = doc_ban_ve.main([str(src), "--out", str(out), "--floor", "L1",
                                    "--cut", ",".join(str(v) for p in CUT for v in p), "--image"])
        pngs = list(out.glob("*.png"))
        say(code == 0 and len(pngs) == 1 and pngs[0].stat().st_size > 1000 and "tường" in buf.getvalue(),
            f"--image trên {what} ghi ảnh em đọc được thế này", (code, pngs, buf.getvalue()[-600:]))
    return oks


def main():
    with tempfile.TemporaryDirectory() as tmp:
        oks = part_one(tmp)
        if not find_cli():
            print(f"skipped: cadcraft-cli không có trên máy ({sum(oks)} passed, {len(oks) - sum(oks)} failed)")
            return 1 if not all(oks) else SKIP
        oks += part_two(tmp)
    print(f"{sum(oks)} passed, {len(oks) - sum(oks)} failed")
    return 0 if all(oks) else 1


if __name__ == "__main__":
    sys.exit(main())
