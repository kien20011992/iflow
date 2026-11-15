#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ezdxf>=1.3", "numpy"]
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
   - the dirtier drawings real offices make, one way each (`ve`), every one met in a public drawing:
     titles in VNI and TCVN3 with grid bubbles as attributed blocks on another layer, $INSUNITS inch
     while the dimensions (DIMLFAC 100) say 1 unit = 100 mm, paper frames and a column circle on the
     wall layer (F); metres declared as mm with no dimension, asked and then confirmed (G); inches
     with feet-inch dimensions (H); MLINE walls; walls with a finish line inside each face; stub
     walls whose end caps line up across a cut; notes with PLAN inside a word, DEFPOINTS, an
     A-ELEV-IDEN layer; old-encoding strings found in real files.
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


CUT3 = ((-1000, 3000), (5200, 3000))  # across walls 1 and 2, past the line of two stub walls' end caps
WANT3 = [(1000, 220, False), (5200, 220, False)]
TITLES_OLD = {1: ("MAËT BAÈNG TAÀNG 1", "VNI-Times.ttf"), 2: ("mÆt b»ng tÇng 2", ".VnTime.ttf")}  # VNI, TCVN3


def ve(path, mm=1.0, insunits=4, dims=False, dimlfac=1.0, dimlunit=2, mode="lines", wall_layer="KT-TUONG",
       bubbles="text", old_titles=False, frame=False, trap=False, notes=False, column=False, shift=SHIFT,
       spare_sheet=False, frame_lines=False, short_titles=False, section=False):
    """The dirtier drawings real offices make, one way at a time (see part_one): `mm` millimetres per
    drawing unit; walls as loose face lines, MLINEs, or faces with a finish line inside each; grid
    bubbles as text or as attributed blocks on a layer of their own; titles in the VNI and TCVN3
    encodings with their fonts; a paper frame and its border on the wall layer; stub walls whose end
    caps line up across a cut; a column circle on the wall layer; notes no role should take; a
    third sheet frame on the wall layer, its drawing on other layers; frames as four loose lines;
    titles that only name the floor ("TẦNG 2") over a smaller callout "CHI TIẾT 3"; a section with
    a door, its title "MẶT CẮT A-A" over a smaller level label "SÀN TẦNG 2"; one dimension whose
    text "H=2700" is not its length (dims="odd")."""
    doc = ezdxf.new("R2018", setup=True)
    doc.header["$INSUNITS"] = insunits
    msp = doc.modelspace()
    k = 1 / mm

    def T(p):
        return (p[0] * k, p[1] * k)
    for name in (wall_layer, "KT-CUA", "KT-TRUC", "KT-TENPHONG", "KT-TEXT", "KT-DIM", "2", "DEFPOINTS", "A-ELEV-IDEN"):
        if name not in doc.layers:
            doc.layers.add(name)
    doc.styles.new("VNI", dxfattribs={"font": "VNI-Times.ttf"})
    doc.styles.new("TCVN3", dxfattribs={"font": ".VnTime.ttf"})
    door = doc.blocks.new("CUA-DI-900")
    door.add_line((0, 0), (0, 900 * k))
    door.add_arc((0, 0), 900 * k, 0, 90)
    bubble = doc.blocks.new("AX")
    bubble.add_circle((0, 0), 400 * k)
    bubble.add_attdef("SO", (0, 0), dxfattribs={"height": 350 * k})
    for dx in (0, shift):
        for x0, y0, x1, y1 in strips(dx):
            long_x = x1 - x0 > y1 - y0
            if mode == "mline":  # the wall's centre line, as wide as the wall
                c = ((x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)) if long_x else (((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1))
                ml = msp.add_mline([T(c[0]), T(c[1])], dxfattribs={"layer": wall_layer, "style_name": "Standard",
                                                                    "scale_factor": (y1 - y0 if long_x else x1 - x0) * k,
                                                                    "justification": 1})
                ml.update_geometry()
                continue
            faces = [((x0, y0), (x1, y0)), ((x0, y1), (x1, y1))] if long_x else [((x0, y0), (x0, y1)), ((x1, y0), (x1, y1))]
            if mode == "four":  # a finish line 10 inside each face
                faces += ([((x0, y0 + 10), (x1, y0 + 10)), ((x0, y1 - 10), (x1, y1 - 10))] if long_x
                          else [((x0 + 10, y0), (x0 + 10, y1)), ((x1 - 10, y0), (x1 - 10, y1))])
            for p, q in faces:
                msp.add_line(T(p), T(q), dxfattribs={"layer": wall_layer})
        if trap:  # two stub walls ending on x = 3000, their end caps 2390 apart
            for y0 in (2000, 4500):
                for p, q in (((2000 + dx, y0), (3000 + dx, y0)), ((2000 + dx, y0 + 110), (3000 + dx, y0 + 110)),
                             ((3000 + dx, y0), (3000 + dx, y0 + 110))):
                    msp.add_line(T(p), T(q), dxfattribs={"layer": wall_layer})
        if column:
            msp.add_circle(T((600 + dx, 600)), 150 * k, dxfattribs={"layer": wall_layer})
        msp.add_blockref("CUA-DI-900", T((1650 + dx, 3600 + 55)), dxfattribs={"layer": "KT-CUA"})
        ends = [((x + dx, -3500), (x + dx, 10700), (x + dx, 11100), label) for label, x in GRID_X.items()]
        ends += [((-3500 + dx, y), (5700 + dx, y), (-3900 + dx, y), label) for label, y in GRID_Y.items()]
        for a_, b_, c_, label in ends:
            msp.add_line(T(a_), T(b_), dxfattribs={"layer": "KT-TRUC"})
            if bubbles == "attrib":
                ref = msp.add_blockref("AX", T(c_), dxfattribs={"layer": "2"})
                ref.add_auto_attribs({"SO": label})
            else:
                msp.add_circle(T(c_), 400 * k, dxfattribs={"layer": "KT-TRUC"})
                msp.add_text(label, height=350 * k, dxfattribs={"layer": "KT-TRUC"}).set_placement(
                    T(c_), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
        for text, at in (("PHÒNG KHÁCH", (2100, 1800)), ("BẾP", (2100, 5400))):
            msp.add_text(text, height=250 * k, dxfattribs={"layer": "KT-TENPHONG"}).set_placement(
                T((at[0] + dx, at[1])), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
        floor = 1 if dx == 0 else 2
        title, style = (TITLES_OLD[floor] if old_titles else (f"TẦNG {floor}", "Standard") if short_titles
                        else (f"MẶT BẰNG TẦNG {floor}", "Standard"))
        msp.add_text(title, height=500 * k, dxfattribs={"layer": "KT-TEXT", "style": "VNI" if style.startswith("VNI")
                     else "TCVN3" if style.startswith(".Vn") else "Standard"}
                     ).set_placement(T((2100 + dx, -4800)), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
        if notes:  # a note with PLAN inside a word, a layer DEFPOINTS, an elevation-tag layer
            msp.add_text("EMPLANTILLADO S/CALCULO", height=150 * k,
                         dxfattribs={"layer": "KT-TEXT"}).set_placement(T((900 + dx, 900)))
            msp.add_line(T((dx, -600)), T((dx + 10, -600)), dxfattribs={"layer": "DEFPOINTS"})
            msp.add_text("E1", height=150 * k, dxfattribs={"layer": "A-ELEV-IDEN"}).set_placement(T((3000 + dx, 300)))
            msp.add_text("CHI TIẾT 3", height=150 * k, dxfattribs={"layer": "KT-TEXT"}).set_placement(T((3000 + dx, 6000)))
            msp.add_mtext("{\\fArial|b0;PHÒNG KHÁCH}", dxfattribs={"layer": "KT-TENPHONG", "style": "VNI",
                                                               "char_height": 250 * k}).set_location(T((2100 + dx, 2500)))
    for dx in (0, shift) + ((2 * shift,) if spare_sheet else ()):
        if frame:  # an A-size frame (sides in the ratio of root 2) and its border, on the wall layer
            fx0, fy0, fw, fh = -6900 + dx, -5300, 23760, 16800
            m = 500
            for x0_, y0_, x1_, y1_ in ((fx0, fy0, fx0 + fw, fy0 + fh), (fx0 + m, fy0 + m, fx0 + fw - m, fy0 + fh - m)):
                ring = [(x0_, y0_), (x1_, y0_), (x1_, y1_), (x0_, y1_)]
                if frame_lines:  # four loose lines, as many offices draw a sheet's border
                    for p, q in zip(ring, ring[1:] + ring[:1]):
                        msp.add_line(T(p), T(q), dxfattribs={"layer": wall_layer})
                else:
                    msp.add_lwpolyline([T(p) for p in ring], close=True, dxfattribs={"layer": wall_layer})
        if dx == 2 * shift:  # the spare sheet: a detail drawn on a layer of its own
            msp.add_text("CHI TIẾT 1", height=500 * k, dxfattribs={"layer": "KT-TEXT"}).set_placement(T((2100 + dx, -4800)))
            msp.add_circle(T((2100 + dx, 2000)), 1500 * k, dxfattribs={"layer": "KT-TEXT"})
    if section:  # a section beside the plans: walls cut, a door seen, its title over a level label
        dx = 2 * shift
        for x0_ in (0, 2500):
            for x_ in (x0_, x0_ + 220):
                msp.add_line(T((x_ + dx, 0)), T((x_ + dx, 3000)), dxfattribs={"layer": wall_layer})
        msp.add_blockref("CUA-DI-900", T((1200 + dx, 0)), dxfattribs={"layer": "KT-CUA"})
        msp.add_text("MẶT CẮT A-A", height=500 * k, dxfattribs={"layer": "KT-TEXT"}).set_placement(T((2100 + dx, -1500)))
        msp.add_text("SÀN TẦNG 2", height=150 * k, dxfattribs={"layer": "KT-TEXT"}).set_placement(T((2100 + dx, 3100)))
        msp.add_text("PHÒNG KHÁCH", height=250 * k, dxfattribs={"layer": "KT-TENPHONG"}).set_placement(T((2100 + dx, 1500)))
    if dims == "odd":  # one dimension, its text not its length
        msp.add_linear_dim(base=T((0, -1000)), p1=T((0, 0)), p2=T((3000, 0)), angle=0, text="H=2700",
                           dimstyle="Standard", dxfattribs={"layer": "KT-DIM"}).render()
        dims = False
    for dx in (0, shift):
        if dims:
            for base, p1, p2, ang in (((0, -1000), (0, 0), (4200, 0), 0), ((5200, 0), (4200, 0), (4200, 7200), 90)):
                msp.add_linear_dim(base=T((base[0] + dx, base[1])), p1=T((p1[0] + dx, p1[1])), p2=T((p2[0] + dx, p2[1])),
                                   angle=ang, dimstyle="Standard", override={"dimlfac": dimlfac, "dimlunit": dimlunit},
                                   dxfattribs={"layer": "KT-DIM"}).render()
    doc.saveas(path)
    return path


def nha_vuong(path):
    """A house 5000 x 7071 (the sides of an A sheet), its outer and inner wall faces each one closed
    outline, eight interior wall lines inside, grid lines running through it to bubbles outside."""
    doc = ezdxf.new("R2018", setup=True)
    doc.header["$INSUNITS"] = 4
    msp = doc.modelspace()
    for name in ("KT-TUONG", "KT-TRUC", "KT-TEXT", "KT-TENPHONG"):
        doc.layers.add(name)
    for x0, y0, x1, y1 in ((0, 0, 5000, 7071), (220, 220, 4780, 6851)):
        msp.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True, dxfattribs={"layer": "KT-TUONG"})
    for p, q in (((220, 3445), (4780, 3445)), ((220, 3555), (4780, 3555)), ((3445, 220), (3445, 3445)),
                 ((3555, 220), (3555, 3445)), ((3445, 3555), (3445, 6851)), ((3555, 3555), (3555, 6851)),
                 ((220, 1700), (3445, 1700)), ((220, 1810), (3445, 1810))):
        msp.add_line(p, q, dxfattribs={"layer": "KT-TUONG"})
    for label, x in (("1", 110), ("2", 4890)):
        msp.add_line((x, -1500), (x, 8500), dxfattribs={"layer": "KT-TRUC"})
        msp.add_circle((x, 8900), 400, dxfattribs={"layer": "KT-TRUC"})
        msp.add_text(label, height=350).set_placement((x, 8900), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
    for label, y in (("A", 110), ("B", 6961)):
        msp.add_line((-1500, y), (6500, y), dxfattribs={"layer": "KT-TRUC"})
        msp.add_circle((-1900, y), 400, dxfattribs={"layer": "KT-TRUC"})
        msp.add_text(label, height=350).set_placement((-1900, y), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
    msp.add_text("PHÒNG NGỦ", height=250, dxfattribs={"layer": "KT-TENPHONG"}).set_placement((1500, 5000))
    msp.add_text("MẶT BẰNG TẦNG 1", height=500, dxfattribs={"layer": "KT-TEXT"}).set_placement((1000, -3000))
    doc.saveas(path)
    return path


def cut_ok(reading, floor="L1"):
    import doc_ban_ve
    if not any(f["name"] == floor for f in reading["floors"]):
        return False, f"không có tầng {floor}: {[f['name'] for f in reading['floors']]}"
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

    # The dirtier drawings of real offices, each met in a real, public drawing: VNI/TCVN3 titles,
    # attributed bubbles on another layer, units only the dimensions tell, paper frames and a column
    # circle on the wall layer, MLINE walls, finish lines, stub caps, notes no role should take,
    # metres declared as mm, inches with feet-inch dimensions. Each check runs on its own: one that
    # crashes is a failure, and the others still run.
    def thu(what, fn):
        try:
            ok, got = fn()
        except Exception as e:  # noqa: BLE001  the old reader crashing is the failure being shown
            ok, got = False, f"{type(e).__name__}: {e}"
        say(ok, what, got)

    F = ve(t / "f.dxf", mm=100, insunits=1, dims=True, dimlfac=100, wall_layer="TUONG", bubbles="attrib",
           old_titles=True, frame=True, column=True, shift=30000, spare_sheet=True)
    rf = doc_ban_ve.doc(F)
    thu("khai inch mà kích thước nói 1 đơn vị = 100 mm: theo kích thước, đưa vào đợt xác nhận",
        lambda: (rf["units"]["scale_to_mm"] == 100 and str(rf["units"]["how"]).startswith("kích thước")
                 and any("in" in x and "INSUNITS" in x for x in rf.get("xac_nhan", [])), (rf["units"], rf.get("xac_nhan"))))
    thu("tiêu đề VNI và TCVN3 giải ra tiếng Việt, ra tên tầng",
        lambda: ([x["name"] for x in rf["floors"]] == ["L1", "L2"]
                 and [x["title"] for x in rf["floors"]] == ["MẶT BẰNG TẦNG 1", "mặt bằng tầng 2"],
                 [(x["name"], x["title"]) for x in rf["floors"]]))
    thu("vòng trục là block có thuộc tính ở layer khác: vẫn đọc nhãn và gốc",
        lambda: (bool(rf["floors"]) and all(x["grid"]["x"] == GRID_X and x["grid"]["y"] == GRID_Y for x in rf["floors"])
                 and [tuple(round(v) for v in x["origin"]) for x in rf["floors"]] == [(0, 0), (30000, 0)],
                 [(x["grid"], x["origin"]) for x in rf["floors"]]))

    def frame_cut():
        ok, got = cut_ok(rf)
        return ok and len(rf["floors"]) == 2, (len(rf["floors"]), got)
    thu("khung giấy trên layer tường bị loại, kể cả tờ thứ ba cùng khổ mà hình vẽ ở layer khác; vòng tròn cột trên "
        "layer tường không làm ngã", frame_cut)

    def dim_shown():
        dims = doc_ban_ve.lat_cat(rf, "L1", (-1000, -50), (5200, -50))["dims"]
        return len(dims) == 1 and float(str(dims[0].get("shown")).replace(",", ".")) == 4200, dims
    thu("kích thước sát đường cắt in số hiện trên bản vẽ (đo × DIMLFAC), chỉ kích thước chạy dọc đường cắt", dim_shown)
    G = ve(t / "g.dxf", mm=1000, insunits=4)
    rg = doc_ban_ve.doc(G)
    thu("khai mm mà vẽ bằng mét, không kích thước: xin, đề nghị ×1000, không tự đổi",
        lambda: (rg["units"]["value"] is None and any("1000" in x for x in rg["xin"]) and not rg["floors"],
                 (rg["units"], rg["xin"])))

    def confirmed():
        rg2 = doc_ban_ve.doc(G, units=1000)
        ok, got = cut_ok(rg2)
        return ok and rg2["units"]["how"] == "xác nhận", (rg2["units"], got)
    thu("đơn vị đã xác nhận (1000 mm/đơn vị): đọc và cắt đúng", confirmed)
    rh = doc_ban_ve.doc(ve(t / "h.dxf", mm=25.4, insunits=1, dims=True, dimlunit=4))
    thu("khai inch, kích thước ghi feet-inch: không bỏ phiếu đơn vị, theo $INSUNITS; cắt đúng",
        lambda: (rh["units"] == {"value": "in", "scale_to_mm": 25.4, "how": "INSUNITS"} and cut_ok(rh)[0],
                 (rh["units"], cut_ok(rh)[1])))
    for name, kw in (("MLINE", {"mode": "mline"}), ("bốn nét", {"mode": "four"})):
        thu(f"tường {name}: bề dày giữa hai nét ngoài cùng, đúng vị trí",
            lambda kw=kw, name=name: cut_ok(doc_ban_ve.doc(ve(t / f"{name}.dxf", **kw))))

    def trap():
        got = doc_ban_ve.lat_cat(doc_ban_ve.doc(ve(t / "j.dxf", trap=True)), "L1", *CUT3)
        walls = [(round(w["s"]), round(w["t"]), w["door"]) for w in got["walls"]]
        return walls == WANT3 and not got["loose"], (walls, got["loose"])
    thu("đầu hai tường cụt thẳng hàng không bị nối thành mặt tường", trap)
    rk = doc_ban_ve.doc(ve(t / "k.dxf", notes=True, short_titles=True, section=True))
    thu("tiêu đề chỉ gọi tên tầng thắng chú thích nhỏ \"CHI TIẾT 3\"; mặt cắt có cửa mà tiêu đề \"MẶT CẮT A-A\" lớn "
        "hơn nhãn \"SÀN TẦNG 2\" thành hình khác, gộp một dòng Xin",
        lambda: ([x["name"] for x in rk["floors"]] == ["L1", "L2", "H1"]
                 and sum("hình không giống mặt bằng" in x for x in rk["xin"]) == 1,
                 ([x["name"] for x in rk["floors"]], rk["xin"])))

    def mtext_font():
        names = [x["text"] for x in next(f for f in rk["floors"] if f["name"] == "L1")["roles"]["ten_phong"] if "text" in x]
        return names.count("PHÒNG KHÁCH") == 2 and not any("Ị" in x for x in names), names
    thu("MTEXT ghi font Unicode ngay trong chữ (\\fArial) trên kiểu chữ VNI: không giải mã", mtext_font)
    thu("ghi chú có PLAN trong từ không thành tiêu đề; DEFPOINTS bỏ qua; A-ELEV-IDEN không là tên phòng",
        lambda: ([x["name"] for x in rk["floors"]][:2] == ["L1", "L2"] and "DEFPOINTS" not in rk["unknown_layers"]
                 and rk["layers"].get("A-ELEV-IDEN") != "ten_phong" and not doc_ban_ve.la_tieu_de("EMPLANTILLADO S/CALCULO")
                 and not doc_ban_ve.la_tieu_de("PLANOS") and doc_ban_ve.la_tieu_de("FLOOR PLAN")
                 and doc_ban_ve.hinh_khac("MẶT CẮT A-A") and doc_ban_ve.hinh_khac("CORTE B-B")
                 and not doc_ban_ve.hinh_khac("XEM CHI TIẾT 3"),
                 ([x["name"] for x in rk["floors"]], rk["unknown_layers"], rk["layers"].get("A-ELEV-IDEN"))))
    old = {"MAËT BAÈNG TREÄT": "MẶT BẰNG TRỆT", "mÆt b»ng tÇng 1": "mặt bằng tầng 1", "PHOØNG KHAÙCH": "PHÒNG KHÁCH",
           "SAÂN PHÔI": "SÂN PHƠI", "BEÁP": "BẾP", "KYÙ HIEÄU": "KÝ HIỆU", "t\xadêng phun n\xadíc": "tường phun nước",
           "bÕp nÊu": "bếp nấu"}
    kept = ("PHÒNG KHÁCH", "AMPLIACIÓN", "BAÑO", "VISTA AÉREA", "SAÚDE", "5µm", "NOËL", "«PLANTA»")
    thu("bảng mã cũ: chuỗi gặp trong bản vẽ thật giải đúng; chữ Unicode, Tây Ban Nha, Bồ Đào Nha, Pháp, ký hiệu µ "
        "giữ nguyên",
        lambda: ({x: doc_ban_ve.giai_ma(x) for x in old} == old and all(doc_ban_ve.giai_ma(x) == x for x in kept),
                 ({x: doc_ban_ve.giai_ma(x) for x in old if doc_ban_ve.giai_ma(x) != old[x]},
                  [doc_ban_ve.giai_ma(x) for x in kept if doc_ban_ve.giai_ma(x) != x])))
    rm = doc_ban_ve.doc(ve(t / "m.dxf", insunits=0, dims="odd"))
    thu("không khai $INSUNITS, một kích thước ghi \"H=2700\" trên chiều dài 3000: không tự đặt đơn vị, xin kèm đề nghị",
        lambda: (rm["units"]["value"] is None and any("đơn vị" in x and "--don-vi" in x for x in rm["xin"]) and not rm["floors"],
                 (rm["units"], rm["xin"])))
    rn = doc_ban_ve.doc(ve(t / "n.dxf", frame=True, frame_lines=True, shift=30000))
    thu("khung giấy vẽ bằng bốn nét rời trên layer tường cũng bị loại",
        lambda: ([x["name"] for x in rn["floors"]] == ["L1", "L2"] and cut_ok(rn)[0], ([x["name"] for x in rn["floors"]],
                                                                                    cut_ok(rn)[1])))
    ro = doc_ban_ve.doc(nha_vuong(t / "o.dxf"))

    def outline():
        got = doc_ban_ve.lat_cat(ro, "L1", (-1000, 1000), (6000, 1000))
        walls = [(round(w["s"]), round(w["t"])) for w in got["walls"]]
        return (walls == [(1000, 220), (4390, 110), (5780, 220)] and not got["loose"]  # origin: grid 1/A at (110, 110)
                and not any("Khung giấy" in x for x in ro["xac_nhan"]), (walls, got["loose"], ro["xac_nhan"]))
    thu("nhà có mặt ngoài là một hình chữ nhật khổ A, trục chạy xuyên qua: không bị coi là khung giấy", outline)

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
