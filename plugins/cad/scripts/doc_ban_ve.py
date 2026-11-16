#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ezdxf>=1.3", "numpy"]
# ///
"""doc_ban_ve.py FILE [--out DIR | --gop PROJECT] [--layers MAP.json] [--don-vi MM] [--floor NAME --cut=X0,Y0,X1,Y1]
[--image]
— read an architect's drawing as the office drew it, and say how it was read.

A DWG is turned into DXF with `cadcraft-cli convert`; a PDF or a picture is turned away (its
printed numbers are read another way). The reading, written to <out>/<12 hex of the file's
sha256>.json (default <out>: doc/ beside the file), holds:

- the units and how they were found: the millimetres per drawing unit given with --don-vi; else
  the numbers the dimensions show (their own text, or the length measured times DIMLFAC) against
  the lengths measured, read as millimetres or as metres, whichever puts the usual gap between a
  wall's two faces at 50-600 mm; else $INSUNITS, unless that gap says the drawing is in other
  units; else a "Xin" line asking for them, with the factor the walls suggest (nothing is
  guessed). When $INSUNITS and the dimensions disagree, the dimensions win if at least 3 and at
  least half of them agree, and a line in `xac_nhan` says so, for the confirmation round; feet
  and inches on a dimension say nothing of millimetres and do not count;
- each layer's role, by the words of its name only (ROLE_WORDS), and the layers no role fits;
- the regions: groups of wall lines lying apart. A paper frame drawn on a wall layer (a rectangle
  with the sides of an A sheet holding many wall lines, or the size of one that does) and its
  inner border are left out, and each frame holds regions of its own. A region whose title says
  plan is a floor plan; so is one with a door or a room name, unless a text titles it a section,
  an elevation or a detail. A plan is named by its title ("MẶT BẰNG TẦNG 2" -> L2) or V<k>; any
  other region is H<n>. Each region has its turn (the direction most wall length runs in) and its
  origin, the crossing of the two grid lines with the lowest labels the plans share (1 and A).
  A grid label is a short text inside a circle at a grid line's end, on whatever layer;
- each region's raw lines (blocks and MLINEs opened), texts (VNI and TCVN3 turned into Unicode,
  the raw text kept as `text_goc`), circles and dimensions sorted by role, in millimetres on the
  region's own axes (origin at that crossing, turned straight), every one marked `by: drawing`;
  and the level marks written on it ("+3.600"), on whatever layer.

With --cut (two points on a region's own axes, in mm) it prints the cut: each wall the line
crosses, where it lies along the cut and how thick it is, whether it holds a door, the loose lines
it could not pair, and the dimensions running along the cut with the number they show. A wall is a
run of neighbouring parallel face lines that overlap around the cut, its outer two 30-600 mm apart
(the lines between are finishes or studs); a face broken by an opening is bridged when the gap is
short and the pieces either side are faces, not the end cap of a stub wall. It also gives the
flights of a stair the cut runs along (tread lines across it, evenly spaced) and a flight beside.
With --image it draws what was read over the drawing (layers DOC-*) and writes a PNG. `mat_bang` reads a
whole floor the same way, cut after cut, into walls, the openings in them, columns and room names, for a
sheet drawn straight from the drawing (lib/tu_ban_ve.py).

With --gop PROJECT the reading is saved in PROJECT/doc/ and recorded in PROJECT/params.json (made
if missing), key `doc`: the file's name, its reading, units, layer map, and whether the architect
confirmed the reading. A plan's level mark becomes its level's elevation with `by: drawing`, unless
a person gave that level another: then the person's number stays and the difference is printed. The
grid the plans share goes in when the table has none, with an axis `_O` at the reading's origin.
When the same file name comes back with another hash, the two readings are compared and what
changed is printed (grid lines moved, wall lines moved, added or gone, doors added or gone).

The skill confirms the reading with the architect the first time an office's drawing is read:
the units, the layers left without a role, the regions and their names, and the `xac_nhan`
lines. --layers takes a JSON {layer name: role or null} that wins over ROLE_WORDS.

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
from collections import Counter

import ezdxf
import numpy as np
from ezdxf.tools.text import plain_mtext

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
# IDEN alone names any tag (A-ELEV-IDEN tags elevations); only AREA IDEN is a room name.
ROLE_WORDS = (
    ("kich_thuoc", {"DIM", "DIMS", "DIMENSION", "DIMENSIONS", "KICHTHUOC"}, {("KICH", "THUOC")}),
    ("truc", {"TRUC", "GRID", "GRIDS", "AXIS", "AXES"}, set()),
    ("o_thong_tang", {"VOID", "VOIDS", "THONGTANG", "GIENG"}, {("THONG", "TANG")}),
    ("ranh_dat", {"RANH", "PROP", "PROPERTY", "LOT", "BOUNDARY"}, set()),
    ("cao_do", {"CAODO", "LEVEL", "LEVELS", "LVL"}, {("CAO", "DO")}),
    ("ten_phong", {"TENPHONG", "ROOM", "ROOMS", "PHONG"}, {("TEN", "PHONG"), ("AREA", "IDEN")}),
    ("cua", {"CUA", "DOOR", "DOORS", "WINDOW", "WINDOWS", "WIN", "GLAZ", "GLAZING"}, set()),
    ("thang", {"THANG", "STAIR", "STAIRS", "STRS"}, set()),
    ("cot", {"COT", "COLUMN", "COLUMNS", "COL", "COLS"}, set()),
    ("tuong", {"TUONG", "WALL", "WALLS"}, set()),
)
DOOR_BLOCK_WORDS = {"CUA", "DOOR", "WIN", "WINDOW"}
INSUNITS = {1: ("in", 25.4), 2: ("ft", 304.8), 4: ("mm", 1.0), 5: ("cm", 10.0), 6: ("m", 1000.0)}
UNIT_NAMES = {1.0: "mm", 10.0: "cm", 1000.0: "m", 25.4: "in", 304.8: "ft"}
UNIT_TRIES = (1000, 0.001, 10, 0.1, 25.4, 1 / 25.4)  # factors a wrong $INSUNITS is off by
THICK = (50, 600)     # mm: the usual gap between a wall's two faces, by which units are judged
FLOOR_GAP = 3000      # mm between two groups of wall lines that are two floors
REACH = 10000         # mm from a floor's walls within which grid bubbles, titles, notes belong to it
CELL = 500            # mm: the grid on which wall boxes are grouped into floors
WALL_MIN, WALL_MAX = 30, 600  # mm between the outer face lines of a wall
PARALLEL = 2.0        # degrees two face lines may differ
BRIDGE = 3000         # mm: the longest opening a face line is bridged over
PAPER = (math.sqrt(2), 0.02, 2000, 8)  # a sheet's side ratio, its tolerance, least side (mm), wall lines inside
TITLE_WORDS, TITLE_PAIRS = {"PLAN", "PLANTA"}, {("MAT", "BANG")}  # a plan's title says so in words of its own
OTHER_TITLES = ({"SECTION", "ELEVATION", "DETAIL", "CORTE", "ELEVACION", "ALZADO", "DETALLE"},
                {("MAT", "CAT"), ("MAT", "DUNG"), ("CHI", "TIET")})  # how the title of a section, elevation, detail begins
GRID_LABEL = re.compile(r"^[A-Z0-9]{1,3}'?$", re.I)
LEVEL_MARK = re.compile(r"^\W*([±+\-−])\s*(\d{1,3})[.,](\d{3})\W*$")  # "+3.600", "±0.000": metres, signed
TREAD = (150, 400)    # mm between two tread lines of one flight
LEVEL_KIND = (("L1", "ground"), ("Mai", "roof"), ("B", "basement"))  # floor name -> levels[].kind, else typical
CENTER_LINETYPE = re.compile(r"CENTER|DASHDOT|AXIS|TRUC|CHAIN", re.I)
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


def noi_mat_bang(text):
    """Whether a text says "plan" in words of its own: "MẶT BẰNG", "PLAN", "PLANTA" — never the
    letters inside "EMPLANTILLADO" or "PLANOS"."""
    w = tu(text)
    return bool(TITLE_WORDS & set(w) or TITLE_PAIRS & set(zip(w, w[1:])))


def hinh_khac(text):
    """Whether a text begins as the title of a section, an elevation or a detail does: "MẶT CẮT A-A",
    "CHI TIẾT 3", "SECTION", "CORTE" — not "XEM CHI TIẾT" inside a note."""
    w = tu(text)
    return bool(w) and (w[0] in OTHER_TITLES[0] or tuple(w[:2]) in OTHER_TITLES[1])


def la_tieu_de(text):
    """Whether a text reads as a plan's title: it says plan, or names a floor (ten_tang)."""
    return noi_mat_bang(text) or ten_tang(text) is not None


def nhan_key(label):
    """Grid labels in order: numbers by value, letters alphabetically, then the rest."""
    return (0, int(label), "") if label.isdigit() else (1, 0, label) if label.isalpha() else (2, 0, label)


# ---- the old Vietnamese encodings ------------------------------------------------------
# Texts typed in VNI or TCVN3 (ABC) before Unicode, still common in offices' drawings: "MAËT BAÈNG
# TREÄT" (VNI), "mÆt b»ng tÇng 1" (TCVN3). The three rows below, in the order of the first, are
# the tables of anhskohbo/u-convert (src/UConvert.php, MIT licence, (c) 2014 Nguyễn Văn Ánh).

_UNI = ('À Á Â Ã È É Ê Ì Í Ò Ó Ô Õ Ù Ú Ý à á â ã è é ê ì í ò ó ô õ ù ú ý Ă ă Đ đ Ĩ ĩ Ũ ũ Ơ ơ Ư ư Ạ ạ Ả ả '
        'Ấ ấ Ầ ầ Ẩ ẩ Ẫ ẫ Ậ ậ Ắ ắ Ằ ằ Ẳ ẳ Ẵ ẵ Ặ ặ Ẹ ẹ Ẻ ẻ Ẽ ẽ Ế ế Ề ề Ể ể Ễ ễ Ệ ệ Ỉ ỉ Ị ị Ọ ọ Ỏ ỏ Ố ố Ồ ồ '
        'Ổ ổ Ỗ ỗ Ộ ộ Ớ ớ Ờ ờ Ở ở Ỡ ỡ Ợ ợ Ụ ụ Ủ ủ Ứ ứ Ừ ừ Ử ử Ữ ữ Ự ự Ỳ ỳ Ỵ ỵ Ỷ ỷ Ỹ ỹ').split()
_VNI = ('AØ AÙ AÂ AÕ EØ EÙ EÂ Ì Í OØ OÙ OÂ OÕ UØ UÙ YÙ aø aù aâ aõ eø eù eâ ì í oø où oâ oõ uø uù yù AÊ '
        'aê Ñ ñ Ó ó UÕ uõ Ô ô Ö ö AÏ aï AÛ aû AÁ aá AÀ aà AÅ aå AÃ aã AÄ aä AÉ aé AÈ aè AÚ aú AÜ aü AË '
        'aë EÏ eï EÛ eû EÕ eõ EÁ eá EÀ eà EÅ eå EÃ eã EÄ eä Æ æ Ò ò OÏ oï OÛ oû OÁ oá OÀ oà OÅ oå OÃ oã '
        'OÄ oä ÔÙ ôù ÔØ ôø ÔÛ ôû ÔÕ ôõ ÔÏ ôï UÏ uï UÛ uû ÖÙ öù ÖØ öø ÖÛ öû ÖÕ öõ ÖÏ öï YØ yø Î î YÛ yû '
        'YÕ yõ').split()
_TCVN3 = ('Aµ A¸ ¢ A· EÌ EÐ £ I× IÝ Oß Oã ¤ Oâ Uï Uó Yý µ ¸ © · Ì Ð ª × Ý ß ã « â ï ó ý ¡ ¨ § ® IÜ Ü Uò ò '
          '¥ ¬ ¦ \xad A¹ ¹ A¶ ¶ ¢Ê Ê ¢Ç Ç ¢È È ¢É É ¢Ë Ë ¡¾ ¾ ¡» » ¡¼ ¼ ¡½ ½ ¡Æ Æ EÑ Ñ EÎ Î EÏ Ï £Õ Õ £Ò Ò £Ó '
          'Ó £Ô Ô £Ö Ö IØ Ø IÞ Þ Oä ä Oá á ¤è è ¤å å ¤æ æ ¤ç ç ¤é é ¥í í ¥ê ê ¥ë ë ¥ì ì ¥î î Uô ô Uñ ñ ¦ø '
          'ø ¦õ õ ¦ö ö ¦÷ ÷ ¦ù ù Yú ú Yþ þ Yû û Yü ü').split()
_MAPS = {"VNI": dict(zip(_VNI, _UNI)), "TCVN3": dict(zip(_TCVN3, _UNI))}
# What gives each away when the font does not. TCVN3 puts a capital Latin-1 letter right after a
# small one ("mÆt", "tÇng"), or a sign of the ¡-¾ block against a letter ("b»ng", "c«ng"); VNI puts
# its tone and hat marks right after a vowel ("PHOØNG", "MAËT", "SAÂN"), in pairs Vietnamese
# Unicode never has. Some marks other languages write too are weak, and a weak sign counts only
# inside a word, letters on both sides ("c«ng", not «PLANTA», 5µm or Mª): µ ª « » © ® · and the
# soft hyphen; so are É and Ú after a vowel ("AÉREA", "SAÚDE") and Ù Ï Ë after a vowel (French
# "OÙ", "NAÏF", "NOËL"). A text needs one strong mark or two weak ones.
# Spanish "BAÑO", "AMPLIACIÓN" and Vietnamese "HOÀ", "QUÁ", "XUÂN" have none.
_T3_WEAK = "µª«»©®·\xad"
_T3_STRONG = "¡¢£¤¥¦§¨¬¶¸¹¼½¾"
_TCVN3_MARKS = (re.compile(f"[A-Za-z][{_T3_STRONG}]|[{_T3_STRONG}][A-Za-z]|[a-z][À-ÖØ-Þ]"),
                re.compile(f"(?<=[A-Za-zÀ-ÖØ-öø-ÿ])[{_T3_WEAK}](?=[A-Za-zÀ-ÖØ-öø-ÿ])"))
_VNI_MARKS = (re.compile("[AEOUYaeouyÂÊÔÖâêôö][ØÛÕÄÅøûõäå]|[AEae][ÁÀÂÃÈÊáàâãèê]|[Oo][Ââ]"),
              re.compile("[AEOUYaeouyÂÊÔÖâêôö][ÙÏËùïë]|[AEae][ÉÚÜéúü]"))


def _thay(marks, text):
    """One strong mark, or two weak ones."""
    return bool(marks[0].search(text)) or len(marks[1].findall(text)) >= 2


def bang_ma(text, font=""):
    """The old encoding a text is in, "VNI" or "TCVN3", else None: by its font (VNI-…, .Vn…), or
    by the marks above. A text holding any letter past Latin-1 is Unicode already."""
    if not text or any(ord(c) > 255 for c in text):
        return None
    f = (font or "").strip().upper()
    if f.startswith("VNI"):
        return "VNI"
    if f.startswith(".VN"):
        return "TCVN3"
    if _thay(_TCVN3_MARKS, text):
        return "TCVN3"
    if _thay(_VNI_MARKS, text):
        return "VNI"
    return None


def giai_ma(text, font=""):
    """A text in VNI or TCVN3 as Unicode ("MAËT BAÈNG TREÄT" -> "MẶT BẰNG TRỆT"); any other text as
    it is. Two-character codes are tried before one-character ones."""
    enc = bang_ma(text, font)
    if not enc:
        return text
    m, out, i = _MAPS[enc], [], 0
    while i < len(text):
        if text[i:i + 2] in m and i + 1 < len(text):
            out.append(m[text[i:i + 2]])
            i += 2
        else:
            out.append(m.get(text[i], text[i]))
            i += 1
    return "".join(out)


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


def _ring(pts, closed):
    """The straight pieces between successive points, back to the first when closed."""
    ring = pts + [pts[0]] if closed else pts
    return [(a, b) for a, b in zip(ring, ring[1:]) if a != b]


def _segs(e):
    """The straight pieces of a line-like entity, in drawing units."""
    pts, closed = _pts_of(e)
    return _ring(pts, closed) if pts else []


def _flat(msp, layers_given):
    """Every entity of model space with the layer it counts on, blocks and MLINEs opened (an
    entity on layer 0 inside a block takes the insert's layer), as (entity, layer, handle, door block?)."""
    out = []

    def walk(entities, outer_layer, handle, door, depth):
        for e in entities:
            layer = e.dxf.layer if e.dxf.hasattr("layer") else "0"
            if outer_layer is not None and layer == "0":
                layer = outer_layer
            h = handle or e.dxf.handle
            kind = e.dxftype()
            if kind in ("INSERT", "MLINE"):
                if depth > 4:
                    continue
                is_door = kind == "INSERT" and (door or bool(DOOR_BLOCK_WORDS & set(tu(e.dxf.name)))
                                                or vai_tro(layer, layers_given) == "cua")
                try:
                    inner = list(e.virtual_entities())
                except Exception:  # noqa: BLE001  a block ezdxf cannot open is left out, not a crash
                    continue
                walk(inner, layer, h, is_door or door, depth + 1)
                for a in (e.attribs if kind == "INSERT" else ()):  # a label held as an attribute
                    a_layer = a.dxf.layer if a.dxf.layer != "0" else layer
                    out.append((a, a_layer, h, is_door))
            else:
                out.append((e, layer, h, door))
    walk(msp, None, None, False, 0)
    return out


def _be_day(segs):
    """For each line, the gap to the nearest parallel line beside it that overlaps it along its
    length, weighted by that overlap: [(gap, overlap)], in drawing units. Most of the weight is
    the gap between a wall's two faces, whatever units the drawing is in."""
    by_dir = {}
    for (x0, y0), (x1, y1) in segs:
        a = round(math.degrees(math.atan2(y1 - y0, x1 - x0)) % 180, 1) % 180
        by_dir.setdefault(a, []).append((x0, y0, x1, y1))
    out = []
    for a, ss in by_dir.items():
        dx, dy = math.cos(math.radians(a)), math.sin(math.radians(a))
        rows = sorted((-dy * x0 + dx * y0, min(x0 * dx + y0 * dy, x1 * dx + y1 * dy),
                       max(x0 * dx + y0 * dy, x1 * dx + y1 * dy)) for x0, y0, x1, y1 in ss)
        for i, (o, lo, hi) in enumerate(rows):
            for o2, lo2, hi2 in rows[i + 1:i + 16]:
                over = min(hi, hi2) - max(lo, lo2)
                if o2 - o > 1e-6 * (hi - lo) and over > 0:
                    out.append((o2 - o, over))
                    break
    return out


def _hop_ly(gaps, scale):
    """The share of the `_be_day` weight lying 50-600 mm apart at `scale` mm per unit; 0 with no lines."""
    total = sum(w for _, w in gaps)
    return sum(w for g, w in gaps if THICK[0] <= g * scale <= THICK[1]) / total if total else 0.0


def _ten_don_vi(scale):
    return UNIT_NAMES.get(scale) or f"{scale:g} mm"


def _so_hien(e, meas):
    """What a linear dimension shows, as (text, number or None): its own text, or the length
    measured times DIMLFAC written with DIMDEC places, zeros dropped as DIMZIN says. Feet and
    inches (DIMLUNIT 3-5, or ' and " in the text) give no number: they say nothing of millimetres."""
    raw = e.dxf.get("text", "") or ""
    try:
        o = e.override()
        lfac = float(o.get("dimlfac", 1.0) or 1.0)
        dec, zin, sep = int(o.get("dimdec", 2) or 0), int(o.get("dimzin", 0) or 0), o.get("dimdsep", 46)
        lunit = int(o.get("dimlunit", 2) or 2)
    except Exception:  # noqa: BLE001  a broken style: the plain length
        lfac, dec, zin, sep, lunit = 1.0, 2, 0, 46, 2
    if raw.strip() and "<>" not in raw:
        text = plain_mtext(raw).strip()
        m = re.search(r"\d+(?:[.,]\d+)?|[.,]\d+", text)
        return text, (float(m.group().replace(",", ".")) if m and not re.search("['\"]", text) else None)
    v = meas * lfac
    if lunit in (3, 4, 5):  # feet and inches, as the drawing writes them
        feet, inch = divmod(round(v, 2), 12)
        s = f"{int(feet)}'-{inch:g}\"" if lunit != 5 else f"{v:g}\""
        return plain_mtext(raw.replace("<>", s) if "<>" in raw else s).strip(), None
    s = f"{v:.{max(0, dec)}f}"
    if zin & 8 and "." in s:
        s = s.rstrip("0").rstrip(".")
    if zin & 4 and s.startswith("0."):
        s = s[1:]
    if (chr(sep) if isinstance(sep, int) else str(sep)) == ",":
        s = s.replace(".", ",")
    return plain_mtext(raw.replace("<>", s) if "<>" in raw else s).strip(), v


def _ty_le(flat):
    """[(where, shown / measured)] of every linear dimension: its middle in drawing units, and the
    millimetres or metres one drawing unit makes by the number it shows."""
    out = []
    for e, _, _, _ in flat:
        if e.dxftype() != "DIMENSION" or e.dimtype not in (0, 1):
            continue
        try:
            meas = float(e.get_measurement())
        except Exception:  # noqa: BLE001  a broken dimension says nothing of length
            continue
        p1, p2 = e.dxf.get("defpoint2"), e.dxf.get("defpoint3")
        _, shown = _so_hien(e, meas)
        if meas > 0 and shown and shown > 0 and p1 is not None and p2 is not None:
            out.append((((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2), float(f"{shown / meas:.3g}")))
    return out


NO_UNITS = {"value": None, "scale_to_mm": None, "how": None}


def _don_vi(flat, roles, said, votes, units=None):
    """The units: ({value, scale_to_mm, how}, Xin lines, lines for the confirmation round). `said`:
    what $INSUNITS declares; `votes`: `_ty_le` of the file."""
    if units:
        return {"value": _ten_don_vi(units), "scale_to_mm": units, "how": "xác nhận"}, [], []
    gaps = _be_day([s for e, layer, _, door in flat if not door and roles.get(layer) == "tuong" for s in _segs(e)])
    ratios = [r for _, r in votes]
    weak = []
    if ratios:
        ratio = max(sorted(set(ratios)), key=ratios.count)
        n = ratios.count(ratio)
        # The numbers shown are millimetres, or metres, or the unit $INSUNITS names (decimal inches):
        # whichever puts the gap between wall faces at 50-600 mm.
        tries = (ratio, ratio * 1000) + ((ratio * said[1],) if said else ())
        scale = max(tries, key=lambda s: _hop_ly(gaps, s))
        # The dimensions set the units only when at least 3 and at least half of them agree, and the
        # wall faces then lie as walls do: one overridden "H=2700" over 3000 sets nothing.
        many, walls_fit = n >= 3 and n >= 0.5 * len(ratios), not gaps or _hop_ly(gaps, scale) >= 0.2
        why = (f"{n}/{len(ratios)} kích thước ghi số cho 1 đơn vị = {scale:g} mm"
               + ("" if walls_fit else ", mà theo đó nét tường không cách nhau như tường thường"))
        if not (many and walls_fit) and not said:
            return dict(NO_UNITS), [f"Xin: đơn vị bản vẽ. File không khai $INSUNITS; {why}, chưa đủ để tự đọc. "
                                    f"Đúng thì xác nhận --don-vi {scale:g}"], []
        if not (many and walls_fit):
            weak = [f"Đơn vị: {why}, chưa đủ để thắng $INSUNITS; đọc theo $INSUNITS"]
        else:
            conf = []
            if n < 0.8 * len(ratios):
                conf.append(f"Đơn vị: {n}/{len(ratios)} kích thước cho 1 đơn vị = {scale:g} mm; số còn lại cho tỉ lệ "
                            "khác (hình vẽ phóng hay thu, hoặc chữ ghi đè)")
            if said and abs(said[1] / scale - 1) < 0.01:
                return {"value": said[0], "scale_to_mm": said[1], "how": "INSUNITS"}, [], conf
            if said:
                conf.insert(0, f"Đơn vị: $INSUNITS khai {said[0]} ({said[1]:g} mm), mà kích thước ghi số cho 1 đơn vị "
                               f"= {scale:g} mm; đọc theo kích thước")
            return {"value": _ten_don_vi(scale), "scale_to_mm": scale, "how": "kích thước"}, [], conf
    if said:
        here = _hop_ly(gaps, said[1])
        if gaps and here < 0.2:
            best, k = max((_hop_ly(gaps, said[1] * k), k) for k in UNIT_TRIES)
            if best >= 0.4:
                return dict(NO_UNITS), [
                    f"Xin: đơn vị bản vẽ. $INSUNITS khai {said[0]}, mà theo đó chỉ {here:.0%} cặp nét tường cách nhau "
                    f"50–600 mm; nhân ×{k:g} thì {best:.0%}. Không đủ kích thước ghi số để đối chiếu nên chưa đổi; "
                    f"đúng thì xác nhận --don-vi {said[1] * k:g}"], weak
        return {"value": said[0], "scale_to_mm": said[1], "how": "INSUNITS"}, [], weak
    hint = ""
    best, s = max((_hop_ly(gaps, s), s) for s in (1.0, 10.0, 1000.0))
    if best >= 0.4:
        hint = (f" Nét tường cách nhau như bản vẽ bằng {UNIT_NAMES[s]} ({best:.0%} cặp nét cách 50–600 mm); "
                f"đúng thì xác nhận --don-vi {s:g}.")
    return dict(NO_UNITS), ["Xin: đơn vị bản vẽ (milimét, xentimét hay mét): file không khai $INSUNITS và không có "
                            "kích thước ghi số để suy." + hint], []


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


def _vung(boxes, tags=None):
    """Groups of wall boxes lying within FLOOR_GAP of each other, as lists of indexes: each box,
    grown by half the gap, marks the CELL squares it covers; boxes whose squares touch are one
    group, unless their tags differ (two paper frames). Near-linear in the number of boxes, where
    comparing every pair is not."""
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
        tag = tags[i] if tags else 0
        for cx in range(x0, x1 + 1):
            for cy in range(y0, y1 + 1):
                j = owner.setdefault((tag, cx, cy), i)
                if j != i:
                    parent[find(i)] = find(j)
    groups = {}
    for i in range(len(boxes)):
        groups.setdefault(find(i), []).append(i)
    return list(groups.values())


def _hcn(pts):
    """A rectangle as (corner, unit side, unit side, width, height), else None."""
    if len(pts) != 4:
        return None
    p0, p1, p2, p3 = pts
    W, H = math.dist(p0, p1), math.dist(p0, p3)
    if W < 1 or H < 1:
        return None
    u, v = ((p1[0] - p0[0]) / W, (p1[1] - p0[1]) / W), ((p3[0] - p0[0]) / H, (p3[1] - p0[1]) / H)
    if abs(u[0] * v[0] + u[1] * v[1]) > 0.01 or math.dist(p2, (p1[0] + v[0] * H, p1[1] + v[1] * H)) > 0.01 * max(W, H):
        return None
    return p0, u, v, W, H


def _trong(r, pts, pad=1.0):
    """Which of the points (an array of shape (n, 2), mm) lie in the rectangle r."""
    p0, u, v, W, H = r
    rel = pts - np.array(p0)
    a, b = rel @ np.array(u), rel @ np.array(v)
    return (a >= -pad) & (a <= W + pad) & (b >= -pad) & (b <= H + pad)


def _vuong(s, t):
    """Two pieces at right angles."""
    (a, b), (c, d) = s, t
    u, v = (b[0] - a[0], b[1] - a[1]), (d[0] - c[0], d[1] - c[1])
    return abs(u[0] * v[0] + u[1] * v[1]) <= 0.01 * math.hypot(*u) * math.hypot(*v)


def _hcn_net(items):
    """Rectangles drawn as four separate wall lines, each at least PAPER's least side, meeting end
    to end: [(rectangle, indexes of the four lines in `items`)]."""
    def key(p):
        return (round(p[0]), round(p[1]))
    long = [i for i, (kind, role, x) in enumerate(items)
            if kind == "seg" and role == "tuong" and math.dist(*x["seg"]) >= PAPER[2]]
    at = {}
    for i in long:
        for p in items[i][2]["seg"]:
            at.setdefault(key(p), []).append(i)
    out, seen = [], set()
    for i in long:
        start, end = items[i][2]["seg"]
        path, corners = [i], [start]
        for _ in range(3):
            nxt = [j for j in at.get(key(end), []) if j not in path and _vuong(items[path[-1]][2]["seg"], items[j][2]["seg"])]
            if not nxt:
                break
            p, q = items[nxt[0]][2]["seg"]
            corners.append(end)
            end = q if key(p) == key(end) else p
            path.append(nxt[0])
        if len(path) == 4 and key(end) == key(start) and frozenset(path) not in seen:
            seen.add(frozenset(path))
            r = _hcn(corners)
            if r:
                out.append((r, path))
    return out


def _khung(items, rects):
    """Paper frames drawn on a wall layer: rectangles (closed outlines, or four lines) with the sides
    of an A sheet (root 2, within 2%), at least 2 m a side, holding at least 8 wall lines, or the
    size of such a frame (a sheet of details, its drawings on other layers); and the borders inside
    them, rectangles nearly as large. A rectangle a grid line runs through is a building's outline,
    not a sheet: a sheet holds its drawings' grid lines whole. (frames, smallest first; indexes of
    their lines in `items`)."""
    walls = [i for i, (kind, role, _) in enumerate(items) if kind == "seg" and role == "tuong"]
    if not walls or not rects:
        return [], set()
    ends = np.array([items[i][2]["seg"] for i in walls], dtype=float)  # (n, 2, 2)
    grid = np.array([x["seg"] for kind, role, x in items if kind == "seg" and role == "truc"], dtype=float).reshape(-1, 2, 2)
    ratio, tol, least, many = PAPER
    steps = np.linspace(0, 1, 21)[:, None, None]
    points = (grid[None, :, 0] + steps * (grid[None, :, 1] - grid[None, :, 0])).reshape(-1, 2)  # 21 along each

    def crossed(r):  # a grid line partly in, partly out
        inside = _trong(r, points).reshape(21, -1) if len(grid) else np.zeros((21, 0), bool)
        return bool((inside.any(axis=0) & ~inside.all(axis=0)).any())
    frames, drop, rest = [], set(), []
    for r, idx in rects:
        W, H = r[3], r[4]
        if min(W, H) < least or abs(max(W, H) / min(W, H) / ratio - 1) > tol:
            continue
        if crossed(r):
            continue
        own = np.isin(np.array(walls), list(idx))
        inside = _trong(r, ends[:, 0]) & _trong(r, ends[:, 1]) & ~own
        if int(inside.sum()) >= many:
            frames.append(r)
            drop |= set(idx)
        else:
            rest.append((r, idx))
    for r, idx in rest:
        if not crossed(r) and any(abs(min(r[3], r[4]) / min(f[3], f[4]) - 1) < 0.005
                                  and abs(max(r[3], r[4]) / max(f[3], f[4]) - 1) < 0.005 for f in frames):
            frames.append(r)
            drop |= set(idx)
    for r, idx in rects:
        corners = np.array([r[0], (r[0][0] + r[1][0] * r[3], r[0][1] + r[1][1] * r[3]),
                            (r[0][0] + r[2][0] * r[4], r[0][1] + r[2][1] * r[4])])
        for f in frames:
            if (_trong(f, corners).all() and min(r[3], r[4]) >= 0.85 * min(f[3], f[4])
                    and max(r[3], r[4]) >= 0.85 * max(f[3], f[4])):
                drop |= set(idx)
    return sorted(frames, key=lambda f: f[3] * f[4]), drop


def _goi_y_tuong(flat, roles, scale):
    """Layers holding many pairs of parallel lines 80-400 mm apart, as a hint for the Xin line."""
    per = {}
    for e, layer, _, door in flat:
        if not door and roles.get(layer) is None:
            per.setdefault(layer, []).extend(_segs(e))
    counts = {ly: sum(1 for g, _ in _be_day(ss) if 80 <= g * scale <= 400) for ly, ss in per.items()}
    top = sorted((n, ly) for ly, n in counts.items() if n >= 10)[::-1][:3]
    return (" Gợi ý, chưa gán: layer có nhiều cặp nét song song cách 80–400 mm: "
            + ", ".join(f"{ly} ({n} cặp)" for n, ly in top) + ".") if top else ""


def _goi_y_truc(d, flat, roles):
    """Layers holding lines in a centre linetype, as a hint for the Xin line on the grid."""
    count = Counter()
    for e, layer, _, _ in flat:
        if e.dxftype() != "LINE" or roles.get(layer):
            continue
        lt = e.dxf.get("linetype", "BYLAYER") or "BYLAYER"
        if lt.upper() == "BYLAYER":
            try:
                lt = d.layers.get(layer).dxf.get("linetype", "") or ""
            except Exception:  # noqa: BLE001  a layer missing from the table has no linetype
                lt = ""
        if CENTER_LINETYPE.search(lt):
            count[layer] += 1
    top = [(ly, n) for ly, n in sorted(count.items(), key=lambda kv: (-kv[1], kv[0])) if n >= 2][:3]
    return (" Gợi ý, chưa gán: layer có nét kiểu đường tâm: " + ", ".join(f"{ly} ({n} nét)" for ly, n in top)
            + ".") if top else ""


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


def doc(path, layers_given=None, dxf=None, units=None):
    """The reading of a DXF or DWG file (see the module text). A DWG goes through cadcraft-cli,
    unless `dxf` gives the DXF it was already turned into. `units`: millimetres per drawing unit,
    once confirmed; it wins over everything the file says."""
    with tempfile.TemporaryDirectory() as tmp:
        d = ezdxf.readfile(str(dxf or to_dxf(path, tmp)))
    return _doc(d, nguon(path), layers_given or {}, units)


def _doc(d, source, layers_given, units=None):
    msp = d.modelspace()
    flat = _flat(msp, layers_given)
    layers = sorted({layer for _, layer, _, _ in flat} | {ly.dxf.name for ly in d.layers})
    roles = {ly: vai_tro(ly, layers_given) for ly in layers}
    used = {layer for _, layer, _, _ in flat}
    unknown = sorted(ly for ly, r in roles.items() if r is None and ly in used and ly.upper() not in ("0", "DEFPOINTS"))
    said = INSUNITS.get(d.header.get("$INSUNITS", 0))
    votes = _ty_le(flat)
    u, xin, xac_nhan = _don_vi(flat, roles, said, votes, units)
    reading = {"schema": SCHEMA, "source": source, "units": u, "layers": roles, "unknown_layers": unknown,
               "xin": xin, "xac_nhan": xac_nhan, "floors": []}
    scale = u["scale_to_mm"]
    if scale is None:
        return reading
    fonts = {s.dxf.name.upper(): s.dxf.get("font", "") or "" for s in d.styles}

    # Items in mm, drawing axes: segments, texts, circles, dimensions, each with its role.
    items, rects = [], []
    for e, layer, handle, door in flat:
        role = "cua" if door else roles.get(layer)
        t = e.dxftype()
        base = {"layer": layer, "handle": handle, "by": "drawing"}
        if t in ("TEXT", "MTEXT", "ATTRIB"):
            raw = e.plain_text().strip()
            font = fonts.get((e.dxf.get("style", "") or "STANDARD").upper(), "")
            if t == "MTEXT":  # a font named inside the text, Unicode or not, wins over its style's
                inline = re.findall(r"\\[fF]([^|;]+)", e.text)
                font = inline[0] if inline else font
            text = giai_ma(raw, font)
            at = e.dxf.insert if t == "MTEXT" else (e.dxf.align_point if e.dxf.hasattr("align_point")
                                                     and e.dxf.halign + e.dxf.valign else e.dxf.insert)
            h = e.dxf.get("char_height" if t == "MTEXT" else "height", 0.0) or 0.0
            x = {**base, "text": text, "at": (at[0] * scale, at[1] * scale), "h": _r1(h * scale)}
            if text != raw:
                x["text_goc"] = raw
            items.append(("text", role, x))
        elif t == "CIRCLE":
            c = e.dxf.center
            items.append(("circle", role, {**base, "center": (c.x * scale, c.y * scale), "r": e.dxf.radius * scale}))
        elif t == "DIMENSION":  # a dimension on whatever layer
            if e.dimtype not in (0, 1):
                continue
            try:
                meas = float(e.get_measurement())
            except Exception:  # noqa: BLE001
                continue
            p1, p2 = e.dxf.get("defpoint2"), e.dxf.get("defpoint3")
            if p1 is None or p2 is None:
                continue
            ang = e.dxf.get("angle", 0.0) if e.dimtype == 0 else math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0]))
            items.append(("dim", "kich_thuoc", {**base, "meas": meas * scale, "text": (e.dxf.get("text", "") or "").strip(),
                                                "shown": _so_hien(e, meas)[0], "ang": ang,
                                                "pts": [(p1[0] * scale, p1[1] * scale), (p2[0] * scale, p2[1] * scale)]}))
        else:
            pts, closed = _pts_of(e)
            if not pts or role is None:
                continue
            pts = [(x * scale, y * scale) for x, y in pts]
            first = len(items)
            for a, b in _ring(pts, closed):
                items.append(("seg", role, {**base, "seg": (a, b)}))
            corners = pts[:-1] if len(pts) > 1 and pts[0] == pts[-1] else pts
            if role == "tuong" and (closed or pts[0] == pts[-1]) and len(corners) == 4:
                r = _hcn(corners)
                if r:
                    rects.append((r, range(first, len(items))))

    frames, drop = _khung(items, rects + _hcn_net(items))
    walls = [x for i, (kind, role, x) in enumerate(items) if kind == "seg" and role == "tuong" and i not in drop]
    if drop:
        items = [it for i, it in enumerate(items) if i not in drop]
        xac_nhan.append(f"Khung giấy trên layer tường: {len(frames)} khung bỏ ra khỏi tường")
    if not walls:
        xin.append("Xin: layer nào là tường (không layer nào có tên khớp vai trò tường)." + _goi_y_tuong(flat, roles, scale))
        return reading
    # Floors are grouped on the drawing turned straight, so two turned plans side by side stay apart.
    gturn = _goc([w["seg"] for w in walls])
    boxes = [_bbox([_rot(p, -gturn) for p in w["seg"]]) for w in walls]
    tags = None
    if frames:
        mids = np.array([((w["seg"][0][0] + w["seg"][1][0]) / 2, (w["seg"][0][1] + w["seg"][1][1]) / 2) for w in walls])
        tags = [-1] * len(walls)
        for k, f in reversed(list(enumerate(frames))):  # the smallest frame holding a line wins
            for i in np.nonzero(_trong(f, mids))[0]:
                tags[i] = k
    groups = sorted(_vung(boxes, tags), key=lambda g: (min(boxes[i][0] for i in g), min(boxes[i][1] for i in g)))
    regions = []
    for g in groups:
        if len(g) < 4:
            continue
        own = _goc([walls[i]["seg"] for i in g])
        regions.append({"box": _bbox([p for i in g for p in walls[i]["seg"]]),
                        "box_r": _bbox([q for i in g for q in (boxes[i][:2], boxes[i][2:])]),
                        "turn": gturn if same_turn(own, gturn) else own})  # one building: one set of axes
    if not regions:
        xin.append("Xin: tường trên bản vẽ quá ít để nhận ra mặt bằng")
        return reading

    def gap_to(k, p):
        q = _rot(p, -gturn)
        return _gap(regions[k]["box_r"], [q[0], q[1], q[0], q[1]])

    def nearest(p):  # the region an item belongs to: the nearest, within REACH of its walls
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

    # Titles, kinds, grids in each region's turned frame.
    floors = []
    for k, reg in enumerate(regions):
        turn = reg["turn"]
        texts = [x for kind, _, x in per[k] if kind == "text"]
        titles = [x for x in texts if la_tieu_de(x["text"])]
        title = min(titles, key=lambda x: (not noi_mat_bang(x["text"]), ten_tang(x["text"]) is None,
                                           gap_to(k, x["at"]))) if titles else None
        # What a region is, by its largest heading: one that says plan or names a floor ("TẦNG 2")
        # makes a plan; one that begins as a section's, an elevation's or a detail's title makes
        # another drawing ("MẶT CẮT A-A" over the level labels "SÀN TẦNG 2" in it; a callout
        # "CHI TIẾT 3" on a plan is smaller than the plan's title). No heading: a door or a room
        # name makes a plan.
        heads = [x for x in texts if la_tieu_de(x["text"]) or hinh_khac(x["text"])]
        head = max(heads, key=lambda x: (x.get("h", 0), noi_mat_bang(x["text"]), -gap_to(k, x["at"]))) if heads else None
        if head is not None:
            plan = noi_mat_bang(head["text"]) or not hinh_khac(head["text"])
        else:
            plan = (any(role == "cua" for _, role, _ in per[k])
                    or any(kind == "text" and role == "ten_phong" for kind, role, _ in per[k]))
        grid = {"x": {}, "y": {}}
        lines = [x["seg"] for kind, role, x in per[k] if kind == "seg" and role == "truc"]
        circles = [x for kind, _, x in per[k] if kind == "circle"]  # a bubble may sit on any layer
        labels = [x for x in texts if GRID_LABEL.match(x["text"])]
        on_grid = [x for kind, role, x in per[k] if kind == "text" and role == "truc"]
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
                        inside = [t for t in labels if math.dist(_rot(t["at"], -turn), cc) <= c["r"]]
                        if inside:
                            label = inside[0]["text"]
                            break
                if label is None:
                    near = [t for t in on_grid if math.dist(_rot(t["at"], -turn), end) <= 600]
                    if near:
                        label = near[0]["text"]
                if label:
                    break
            if label:
                (grid["x"] if vertical else grid["y"])[label] = a[0] if vertical else a[1]
        floors.append({"k": k, "title": title["text"] if title else None, "turn": turn, "grid": grid, "plan": plan})

    # The origin: the grid lines with the lowest labels every plan shares.
    plans = [f for f in floors if f["plan"]]
    common = {ax: set.intersection(*(set(f["grid"][ax]) for f in plans)) if plans else set() for ax in ("x", "y")}
    grid_layer = any(r == "truc" for ly, r in roles.items() if ly in used)
    names_seen, others = set(), []
    for f in floors:
        reg = regions[f["k"]]
        o = []
        for ax in ("x", "y"):
            pick = sorted((common[ax] if f["plan"] else set()) or f["grid"][ax], key=nhan_key)
            o.append(f["grid"][ax][pick[0]] if pick else None)
        if None in o:
            corner = _bbox([_rot(p, -f["turn"]) for p in ((reg["box"][0], reg["box"][1]), (reg["box"][2], reg["box"][3]),
                                                        (reg["box"][0], reg["box"][3]), (reg["box"][2], reg["box"][1]))])
            o = [corner[0] if o[0] is None else o[0], corner[1] if o[1] is None else o[1]]
            if f["plan"] and grid_layer:
                xin.append(f"Xin: điểm gốc chung của vùng {f['k'] + 1} (không đọc được trục có nhãn chung)")
        if f["plan"]:
            name = ten_tang(f["title"]) if f["title"] else None
            if name is None or name in names_seen:
                name = f"V{f['k'] + 1}"
                xin.append(f"Xin: vùng {f['k'] + 1} ({f['title'] or 'không tiêu đề'}) là tầng nào")
        else:
            name = f"H{len(others) + 1}"
            others.append(name)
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
                by_role[role].append({**x, "pts": [local(p) for p in x["pts"]], "meas": _r1(x["meas"]),
                                      "ang": _r1((x["ang"] - turn) % 180)})
        for r in by_role:
            by_role[r].sort(key=lambda x: json.dumps({k: v for k, v in x.items() if k != "handle"}, sort_keys=True))
        marks = []  # level marks written on the plan, on whatever layer: "+3.600" -> 3600
        for kind, _, x in per[f["k"]]:
            m = LEVEL_MARK.match(x["text"]) if kind == "text" else None
            if m:
                v = int(m.group(2)) * 1000 + int(m.group(3))
                marks.append({"mm": -v if m.group(1) in "-−" else v, "text": x["text"], "at": local(x["at"])})
        marks.sort(key=lambda m_: (m_["mm"], m_["at"]))
        origin = _rot((o[0], o[1]), turn)
        reading["floors"].append({
            "name": name, "title": f["title"], "plan": f["plan"], "box": [_r1(v) for v in reg["box"]],
            "rotation_deg": turn, "origin": [_r1(origin[0]), _r1(origin[1])],
            "grid": {ax: {lab: _r1(v - o[0 if ax == "x" else 1]) for lab, v in sorted(f["grid"][ax].items(),
                                                                                     key=lambda kv: nhan_key(kv[0]))}
                     for ax in ("x", "y")},
            "marks": marks, "roles": by_role})
    if plans and not grid_layer:
        xin.append("Xin: layer nào là trục (không layer nào có tên khớp vai trò trục; gốc tạm đặt ở góc vùng)."
                   + _goi_y_truc(d, flat, roles))
    if others:
        xin.append(f"Xin: {len(others)} hình không giống mặt bằng (tiêu đề mặt cắt, mặt đứng, chi tiết; hay không cửa, "
                   "không tên phòng, không tiêu đề mặt bằng): "
                   f"{', '.join(others)}. Bỏ qua, hay hình nào là tầng nào")
    # A plan whose own dimensions say another scale (a plan drawn larger on a sheet of smaller ones).
    by_region = {}
    for p, ratio in votes:
        k = nearest((p[0] * scale, p[1] * scale))
        if k is not None and floors[k]["plan"]:
            by_region.setdefault(k, []).append(ratio)
    for k, rs in sorted(by_region.items()):
        r = max(sorted(set(rs)), key=rs.count)
        if rs.count(r) >= 3 and all(abs(x / scale - 1) > 0.01 for x in (r, r * 1000) + ((r * said[1],) if said else ())):
            name = reading["floors"][k]["name"]
            xac_nhan.append(f"Vùng {name}: {rs.count(r)} kích thước trong vùng cho 1 đơn vị = {r:g} mm (hay {r * 1000:g} mm "
                            f"nếu ghi mét), khác đơn vị đang đọc ({scale:g} mm): hình này vẽ phóng hay thu; đo trên "
                            f"vùng này thì xác nhận --don-vi cho nó")
    return json.loads(json.dumps(reading))  # tuples to lists: the reading as it reads back from its file


def _o_truc(f, p):
    """Where a point lies among a floor's grid lines, in words: "trục 3" when within 300 mm of one,
    else between two ("2–3"), for each axis."""
    out = []
    for ax, v in (("x", p[0]), ("y", p[1])):
        lines = sorted((pos, lab) for lab, pos in f["grid"][ax].items())
        if not lines:
            continue
        near = min(lines, key=lambda x: abs(x[0] - v))
        if abs(near[0] - v) <= 300:
            out.append(f"trục {near[1]}")
        else:
            lo = [lab for pos, lab in lines if pos < v]
            hi = [lab for pos, lab in lines if pos > v]
            out.append(f"{lo[-1]}–{hi[0]}" if lo and hi else f"ngoài trục {(lo or hi)[-1 if lo else 0]}")
    return ", ".join(out) or f"({p[0]:.0f}, {p[1]:.0f})"


def _cua(f):
    """The doors and windows of a floor, one point each (the middle of each block's lines)."""
    by = {}
    for x in f["roles"]["cua"]:
        if "seg" in x:
            by.setdefault(x["handle"], []).extend(x["seg"])
    return [((min(p[0] for p in v) + max(p[0] for p in v)) / 2, (min(p[1] for p in v) + max(p[1] for p in v)) / 2)
            for v in by.values()]


def so_sanh(cu, moi):
    """What changed from one reading of a drawing to the next, plan by plan, in words."""
    out = []
    old = {f["name"]: f for f in cu["floors"] if f.get("plan")}
    new = {f["name"]: f for f in moi["floors"] if f.get("plan")}
    for name in sorted(set(old) | set(new)):
        if name not in new or name not in old:
            out.append(f"{name}: {'không còn trong bản mới' if name not in new else 'mặt bằng mới'}")
            continue
        a, b = old[name], new[name]
        for ax in ("x", "y"):
            for lab in sorted(set(a["grid"][ax]) | set(b["grid"][ax]), key=nhan_key):
                va, vb = a["grid"][ax].get(lab), b["grid"][ax].get(lab)
                if va is None or vb is None:
                    out.append(f"{name}: {'thêm' if va is None else 'bỏ'} trục {lab}")
                elif abs(va - vb) > 1:
                    out.append(f"{name}: trục {lab} dời {vb - va:+.0f} mm")

        def key(seg):
            return tuple(sorted(tuple(round(v / 5) * 5 for v in q) for q in seg))
        sa = {key(x["seg"]) for x in a["roles"]["tuong"] if "seg" in x}
        sb = {key(x["seg"]) for x in b["roles"]["tuong"] if "seg" in x}
        gone, added = sorted(sa - sb), sorted(sb - sa)
        moved = Counter()
        for g in list(gone):  # a line gone and one of its length come, parallel, beside it: moved
            for n_ in added:
                d0, d1 = (g[1][0] - g[0][0], g[1][1] - g[0][1]), (n_[1][0] - n_[0][0], n_[1][1] - n_[0][1])
                if d0 != d1:
                    continue
                t = (n_[0][0] - g[0][0], n_[0][1] - g[0][1])
                if abs(t[0] * d0[0] + t[1] * d0[1]) < 1 and 0 < math.hypot(*t) <= 2000:
                    mid = ((g[0][0] + g[1][0]) / 2, (g[0][1] + g[1][1]) / 2)
                    moved[(_o_truc(a, mid), round(t[0] if abs(t[0]) >= abs(t[1]) else t[1]))] += 1
                    gone.remove(g)
                    added.remove(n_)
                    break
        for (where, dist), k in sorted(moved.items()):
            out.append(f"{name}: {k} nét tường ở {where} dời {dist:+d} mm")
        for label, segs, f in (("thêm", added, b), ("bỏ", gone, a)):
            for where, k in sorted(Counter(_o_truc(f, ((s_[0][0] + s_[1][0]) / 2, (s_[0][1] + s_[1][1]) / 2))
                                           for s_ in segs).items()):
                out.append(f"{name}: {label} {k} nét tường ở {where}")
        ca, cb = _cua(a), _cua(b)
        for label, pts, other, f in (("thêm", cb, ca, b), ("bỏ", ca, cb, a)):
            for p in pts:
                if not any(math.dist(p, q) <= 50 for q in other):
                    out.append(f"{name}: {label} cửa ở {_o_truc(f, p)}")
    return out or ["không thấy chỗ đổi ở trục, tường, cửa"]


def _loai_tang(name):
    return next((k for pre, k in LEVEL_KIND if name == pre or (pre == "B" and re.fullmatch(r"B\d+", name))), "typical")


def gop(reading, folder, layers=None):
    """Record a reading in the project's number table, as the module text says; the lines to print."""
    folder = pathlib.Path(folder)
    path = folder / "params.json"
    d = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"schema": "cad-params/1"}
    out = []
    name, sha = reading["source"]["file"], reading["source"]["sha256"]
    docs = d.setdefault("doc", {})
    old = docs.get(name)
    units = reading["units"]["scale_to_mm"]
    if old and old.get("sha256") != sha:
        prev = folder / old["reading"]
        out.append(f"Bản vẽ {name} khác lần đọc trước:")
        out += ["  " + x for x in (so_sanh(json.loads(prev.read_text(encoding="utf-8")), reading) if prev.exists()
                                   else [f"không còn bản đọc cũ {old['reading']} để so"])]
    same = bool(old) and old.get("layers", {}) == (layers or {}) and old.get("units") == units
    if same and old.get("sha256") != sha:  # a new version stays confirmed only when it asks nothing new
        prev = folder / old["reading"]
        before = json.loads(prev.read_text(encoding="utf-8")) if prev.exists() else None
        same = bool(before) and set(reading["unknown_layers"]) <= set(before["unknown_layers"]) and (
            sorted(f["name"] for f in reading["floors"]) == sorted(f["name"] for f in before["floors"]))
    docs[name] = {"reading": f"doc/{sha[:12]}.json", "sha256": sha, "units": units, "layers": layers or {},
                  "floors": (old or {}).get("floors", {}), "confirmed": bool(old and old.get("confirmed") and same)}
    plans = [f for f in reading["floors"] if f.get("plan")]
    grid = {"x": {}, "y": {}}
    for f in plans:
        for ax in grid:
            for lab, v in f["grid"][ax].items():
                grid[ax].setdefault(lab, round(v))  # the table holds whole mm
    for ax in grid:
        grid[ax]["_O"] = 0  # the reading's origin, under a name no grid line carries (GRID_LABEL)
    if "grid" not in d:
        d["grid"] = grid
        out.append(f"Lưới trục theo bản vẽ: {', '.join(grid['x'])} | {', '.join(grid['y'])}")
    else:
        off = [f"{lab} ({d['grid'][ax].get(lab)} / {v})" for ax in grid for lab, v in grid[ax].items()
               if lab != "_O" and lab in d["grid"].get(ax, {}) and abs(d["grid"][ax][lab] - v) > 1]
        if off:
            out.append(f"Lưới trục của bảng số khác bản vẽ ở {', '.join(off)} (bảng số / bản vẽ): giữ bảng số")
    levels = d.setdefault("levels", [])
    by_name = {lv.get("name"): lv for lv in levels}
    person = ("user", "owner", "discipline")
    for f in plans:
        lv_name = docs[name]["floors"].get(f["name"], f["name"])  # V3 -> L3 once the architect said so
        marks = Counter(m["mm"] for m in f.get("marks", []))
        if not marks or not re.fullmatch(r"L\d+|Mai|Tum|B\d+", lv_name):
            continue
        z = min(marks, key=lambda v: (-marks[v], abs(v)))  # the mark written most, the nearest ±0 on a tie
        lv = by_name.get(lv_name)
        if lv is None:
            lv = by_name[lv_name] = {"name": lv_name, "elevation": z, "kind": _loai_tang(lv_name), "by": "drawing"}
            levels.append(lv)
            out.append(f"Tầng {lv_name}: cốt {z:+d} theo bản vẽ")
        elif lv.get("elevation") != z:
            if lv.get("by") in person:
                out.append(f"Tầng {lv_name}: KTS đã cho cốt {lv['elevation']:+d}, bản vẽ ghi {z:+d}: giữ số KTS")
            else:
                out.append(f"Tầng {lv_name}: cốt {lv.get('elevation')} đổi thành {z:+d} theo bản vẽ")
                lv.update(elevation=z, by="drawing")
    levels.sort(key=lambda lv: lv.get("elevation", 0))
    for lo, hi in zip(levels, levels[1:]):
        # A storey height a person gave fixes the level above: a drawn elevation that disagrees yields
        # and is said; else the height follows the two elevations.
        if lo.get("by") in person and "height" in lo:
            if hi.get("elevation") != lo["elevation"] + lo["height"]:
                if hi.get("by") == "drawing":
                    out.append(f"Tầng {hi['name']}: bản vẽ ghi cốt {hi['elevation']:+d}, mà KTS đã cho tầng {lo['name']} "
                               f"cao {lo['height']}: giữ số KTS, cốt {lo['elevation'] + lo['height']:+d}")
                    hi["elevation"] = lo["elevation"] + lo["height"]
                else:
                    out.append(f"Tầng {lo['name']} cao {lo['height']} theo KTS, mà tầng {hi['name']} ở cốt "
                               f"{hi.get('elevation')} cũng theo KTS: hai số lệch nhau, hỏi KTS")
        elif "elevation" in hi and "elevation" in lo:
            lo["height"] = hi["elevation"] - lo["elevation"]
    if levels and levels[-1].get("kind") == "roof":
        levels[-1].setdefault("height", 0)  # the roof is the top: nothing stands on it
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return out


def save(reading, out):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{reading['source']['sha256'][:12]}.json"
    path.write_text(json.dumps(reading, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return path


# ---- the cut ------------------------------------------------------------------

def _parallel(a, b):
    return min(abs(a - b), 180 - abs(a - b)) <= PARALLEL


def _frame(seg):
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


def _mat_tuong(f):
    """(groups, doors) of a floor: the lines along which its wall faces lie, [direction, angle,
    offset, runs (q0, q1, layer) joined where they touch], and its door and window lines. A whole
    floor read cut after cut (mat_bang) works them out once and hands them to every cut."""
    groups = []
    for w in f["roles"]["tuong"]:
        if "seg" not in w:  # a circle or a text on the wall layer
            continue
        seg = w["seg"]
        if math.dist(*seg) < 1:
            continue
        dx, dy, ang, off = _frame(seg)
        q = sorted((seg[0][0] * dx + seg[0][1] * dy, seg[1][0] * dx + seg[1][1] * dy))
        for g in groups:
            if min(abs(g[1] - ang), 180 - abs(g[1] - ang)) <= 0.2 and abs(g[2] - off) <= 1:
                g[3].append((q[0], q[1], w["layer"]))
                break
        else:
            groups.append([(dx, dy), ang, off, [(q[0], q[1], w["layer"])]])
    for g in groups:  # the pieces along each line, joined where they touch
        runs = []
        for a, b, ly in sorted(g[3]):
            if runs and a <= runs[-1][1] + 0.5:
                runs[-1] = (runs[-1][0], max(runs[-1][1], b), runs[-1][2])
            else:
                runs.append((a, b, ly))
        g[3] = runs
    doors = [x["seg"] for x in f["roles"]["cua"] if "seg" in x]
    return groups, doors


def lat_cat(reading, floor, p0, p1, mat=None):
    """What a straight cut from p0 to p1 (mm, on the floor's own axes) meets: walls (place `s`
    along the cut from p0, thickness `t` between the outer faces at `s0` and `s1`, the angle `ang`
    of their faces, the number of face lines, door or opening in it), loose lines and the
    dimensions running along the cut. `mat`: the floor's faces as _mat_tuong groups them, when the
    caller cuts the same floor many times."""
    f = next((x for x in reading["floors"] if x["name"] == floor), None)
    if f is None:
        raise ValueError(f"không có tầng {floor} trong bản đọc")
    L = math.dist(p0, p1)
    if L < 1:
        raise ValueError("đường cắt cần hai điểm khác nhau")
    u = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)

    groups, doors = mat or _mat_tuong(f)

    def is_face(g, lo, hi):
        """A piece of line is a wall face, not the end cap of a stub wall, when it is longer than a
        wall is thick or a parallel line 30-600 mm away runs beside it."""
        if hi - lo >= WALL_MAX:
            return True
        return any(h is not g and _parallel(g[1], h[1]) and WALL_MIN <= abs(h[2] - g[2]) <= WALL_MAX
                   and any(min(hi, b) - max(lo, a) >= 0.5 * (hi - lo) for a, b, _ in h[3]) for h in groups)

    hits = []
    for g in groups:
        (dx, dy), ang, off, runs = g
        cross = u[0] * dy - u[1] * dx
        if abs(cross) < math.sin(math.radians(5)):
            continue  # a face along the cut
        nx, ny = -dy, dx
        s = (off - (nx * p0[0] + ny * p0[1])) / (nx * u[0] + ny * u[1])
        if not 0 <= s <= L:
            continue
        P = (p0[0] + u[0] * s, p0[1] + u[1] * s)
        q = P[0] * dx + P[1] * dy
        run = next((r for r in runs if r[0] - 0.5 <= q <= r[1] + 0.5), None)
        gap, jamb = None, False
        if run is None:
            below = max((r for r in runs if r[1] < q), key=lambda r: r[1], default=None)
            above = min((r for r in runs if r[0] > q), key=lambda r: r[0], default=None)
            if (below is None or above is None or above[0] - below[1] > BRIDGE
                    or not (is_face(g, below[0], below[1]) and is_face(g, above[0], above[1]))):
                continue
            gap, run = (below[1], above[0]), (below[0], above[1], below[2])
            jamb = below[1] - below[0] <= WALL_MAX and above[1] - above[0] <= WALL_MAX  # returns of a rebate
        ends = [(t * dx - off * dy, t * dy + off * dx) for t in run[:2]]  # the run's two ends, as points
        hits.append({"s": s, "ang": ang, "off": off, "dir": (dx, dy), "gap": gap, "ends": ends, "layer": run[2],
                     "jamb": bool(gap) and jamb})
    hits.sort(key=lambda h: h["s"])

    def overlap(a, b):
        """Two faces belong to one wall only where they run beside each other around the cut: their
        runs overlap by at least half the shorter one."""
        dx, dy = a["dir"]
        qa = sorted(p[0] * dx + p[1] * dy for p in a["ends"])
        qb = sorted(p[0] * dx + p[1] * dy for p in b["ends"])
        return min(qa[1], qb[1]) - max(qa[0], qb[0]) >= 0.5 * min(qa[1] - qa[0], qb[1] - qb[0])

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
        # A cluster: neighbouring faces, parallel, each running beside the one before, gaps up to
        # WALL_MAX. Then the cluster splits into walls and loose lines. A wall is a run of faces
        # whose outer two are 30-600 mm apart; a run of three or more is one wall only when a
        # finish (under 30 mm) lies at one end, or when every line inside it is the short return
        # of a rebated opening. The split keeps the fewest loose lines, then the fewest walls under
        # 50 mm, then the most walls, then the fewest bridged faces: lines 0-10-50-60 are one wall
        # of 60 with its finishes; 0-220-420-640 are two walls of 220, not one of 420 and a loose
        # line; 0-360-500 is a wall of 140 and a loose line.
        cl = [hits[i]]
        while (i + len(cl) < len(hits) and _parallel(cl[0]["ang"], hits[i + len(cl)]["ang"])
               and abs(hits[i + len(cl)]["off"] - cl[-1]["off"]) <= WALL_MAX and overlap(cl[-1], hits[i + len(cl)])):
            cl.append(hits[i + len(cl)])
        n = len(cl)
        best = [None] * n + [((0, 0, 0, 0), [])]
        for a in range(n - 1, -1, -1):
            sc, plan = best[a + 1]
            options = [((sc[0] + 1, sc[1], sc[2], sc[3]), [("loose", a, a)] + plan)]
            for b in range(a + 1, n):
                t = abs(cl[b]["off"] - cl[a]["off"])
                if t > WALL_MAX:
                    break
                one = (b - a < 2 or all(h["jamb"] for h in cl[a + 1:b])
                       or min(abs(cl[a + 1]["off"] - cl[a]["off"]), abs(cl[b]["off"] - cl[b - 1]["off"])) < WALL_MIN)
                if t >= WALL_MIN and one:
                    sc, plan = best[b + 1]
                    bridged = bool(cl[a]["gap"]) + bool(cl[b]["gap"])
                    options.append(((sc[0], sc[1] + (t < THICK[0]), sc[2] - 1, sc[3] + bridged), [("wall", a, b)] + plan))
            best[a] = min(options, key=lambda o: o[0])
        for kind, a, b in best[0][1]:
            first, last = cl[a], cl[b]
            if kind == "loose":
                loose.append({"s": _r1(first["s"]), "layer": first["layer"], "bridged": bool(first["gap"])})
                continue
            opening, width = None, None
            if first["gap"] and last["gap"]:
                opening = "cua" if door_in(first, last) else "o_trong"
                width = _r1(min(first["gap"][1] - first["gap"][0], last["gap"][1] - last["gap"][0]))
            walls.append({"s": _r1((first["s"] + last["s"]) / 2), "t": _r1(abs(last["off"] - first["off"])),
                          "ang": _r1(first["ang"]),
                          "s0": _r1(first["s"]), "s1": _r1(last["s"]), "lines": b - a + 1,
                          "door": opening == "cua", "opening": opening, "width": width, "by": "drawing"})
        i += n
    dims = []
    for x in f["roles"]["kich_thuoc"]:
        if "pts" not in x:
            continue
        d_ = [abs((p[0] - p0[0]) * u[1] - (p[1] - p0[1]) * u[0]) for p in x["pts"]]
        a = math.radians(x.get("ang", 0.0))
        if max(d_) > 300 or abs(math.cos(a) * u[1] - math.sin(a) * u[0]) > math.sin(math.radians(5)):
            continue  # away from the cut, or running across it
        dims.append({"meas": x["meas"], "text": x["text"], "shown": x.get("shown", ""),
                     "s": sorted(_r1((p[0] - p0[0]) * u[0] + (p[1] - p0[1]) * u[1]) for p in x["pts"])})
    return {"walls": walls, "loose": loose, "dims": dims, "stairs": _ve_thang(f["roles"]["thang"], p0, u, L)}


SAME_FACE = 2.0   # mm: two pieces of one wall have their faces this close
SQUARE = 0.5      # degrees off the axes a face may lie and still be read as straight


def mat_bang(reading, floor):
    """A whole floor read as walls, the openings in them, columns and room names, by cutting it
    across with `lat_cat` (no second way of pairing faces): between every two neighbouring ends of
    the wall faces running along x a cut along y meets the walls running along x, each with its two
    faces; and the same along y. Neighbouring pieces with the same two faces join into one wall; a
    piece the cut reads as a door or an opening is an opening of that wall. A wall's end that meets
    the near face of a wall across it runs on to that wall's far face, so an L corner whose lines
    stop short is closed. On the floor's own axes, in mm:
    {"walls": [{"axis": "x"|"y", "a", "b" (its extent along the axis), "lo", "hi" (its faces across),
    "openings": [{"a", "b", "door"}]}], "columns": [[x0, y0, x1, y1]], "rooms": [{"name", "at"}],
    "slanted": faces neither along x nor along y, "loose": lines a cut met that made no wall}."""
    f = next((x for x in reading["floors"] if x["name"] == floor), None)
    if f is None:
        raise ValueError(f"không có tầng {floor} trong bản đọc")
    segs = [w["seg"] for w in f["roles"]["tuong"] if "seg" in w and math.dist(*w["seg"]) >= 1]
    along = {"x": [], "y": []}
    slanted = 0
    for (x0, y0), (x1, y1) in segs:
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0)) % 180
        if min(ang, 180 - ang) <= SQUARE:
            along["x"] += [x0, x1]
        elif abs(ang - 90) <= SQUARE:
            along["y"] += [y0, y1]
        else:
            slanted += 1
    if not segs:
        return {"walls": [], "columns": [], "rooms": [], "slanted": 0, "loose": 0}
    lo_x, hi_x = min(min(p[0] for p in s_) for s_ in segs) - 1000, max(max(p[0] for p in s_) for s_ in segs) + 1000
    lo_y, hi_y = min(min(p[1] for p in s_) for s_ in segs) - 1000, max(max(p[1] for p in s_) for s_ in segs) + 1000
    loose, mat = 0, _mat_tuong(f)

    def quet(axis):
        """The walls running along `axis`: one cut across them between every two neighbouring ends."""
        nonlocal loose
        ends = sorted(along[axis])
        stops = [e for i, e in enumerate(ends) if i == 0 or e - ends[i - 1] > 0.5]
        pieces = []
        for a, b in zip(stops, stops[1:]):
            m = (a + b) / 2
            p0, p1 = ((m, lo_y), (m, hi_y)) if axis == "x" else ((lo_x, m), (hi_x, m))
            got = lat_cat(reading, floor, p0, p1, mat)
            loose += len(got["loose"])
            start = p0[1] if axis == "x" else p0[0]
            for w in got["walls"]:
                ang = w["ang"] % 180
                if min(ang, 180 - ang) > SQUARE if axis == "x" else abs(ang - 90) > SQUARE:
                    continue  # a slanted wall the cut crosses: counted in `slanted`, not read as pieces
                pieces.append((start + w["s0"], start + w["s1"], a, b, w["opening"]))
        walls = []
        for f0, f1, a, b, opening in sorted(pieces, key=lambda q: (q[2], q[0])):  # along the axis
            # the wall this piece carries on: same two faces, ending where the piece begins
            w = next((w for w in walls if abs(w["lo"] - f0) <= SAME_FACE and abs(w["hi"] - f1) <= SAME_FACE
                      and abs(a - w["b"]) <= 0.5), None)
            if w is None:
                w = {"axis": axis, "a": a, "b": b, "lo": _r1(f0), "hi": _r1(f1), "openings": []}
                walls.append(w)
            w["b"] = max(w["b"], b)
            if opening:
                ops = w["openings"]
                if ops and ops[-1]["b"] >= a - 0.5 and ops[-1]["door"] == (opening == "cua"):
                    ops[-1]["b"] = b
                else:
                    ops.append({"a": a, "b": b, "door": opening == "cua"})
        return walls

    found = {"x": quet("x"), "y": quet("y")}
    for axis, other in (("x", "y"), ("y", "x")):
        across = [dict(w) for w in found[other]]  # as read, before this round of corners
        for w in found[axis]:
            for v in across:
                if not (v["a"] <= w["hi"] + SAME_FACE and v["b"] >= w["lo"] - SAME_FACE):
                    continue  # that wall does not reach this one's band
                if abs(v["hi"] - w["a"]) <= SAME_FACE and v["lo"] < w["a"]:
                    w["a"] = v["lo"]
                elif abs(v["lo"] - w["b"]) <= SAME_FACE and v["hi"] > w["b"]:
                    w["b"] = v["hi"]
    kept = {}
    for axis in ("x", "y"):
        kept[axis] = []
        for w in found[axis]:
            # An opening at a wall's end has no wall on that side: the wall ends where the opening does.
            while w["openings"] and w["openings"][0]["a"] <= w["a"] + 0.5:
                w["a"] = w["openings"].pop(0)["b"]
            while w["openings"] and w["openings"][-1]["b"] >= w["b"] - 0.5:
                w["b"] = w["openings"].pop()["a"]
            if w["b"] - w["a"] >= 1:
                kept[axis].append(w)
    found = kept
    for w in found["x"] + found["y"]:
        w["a"], w["b"] = _r1(w["a"]), _r1(w["b"])
        for o in w["openings"]:
            o["a"], o["b"] = _r1(o["a"]), _r1(o["b"])
    # A column: lines on the column layer joined end to end (one polyline, or four loose lines), three
    # sides or more; or a circle there. Its box on the floor's axes.
    lines = [c["seg"] for c in f["roles"]["cot"] if "seg" in c]
    parent = list(range(len(lines)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i, a_ in enumerate(lines):
        for j in range(i):
            if any(math.dist(p, q) <= 1 for p in a_ for q in lines[j]):
                parent[root(i)] = root(j)
    parts = {}
    for i, sg in enumerate(lines):
        parts.setdefault(root(i), []).append(sg)
    columns = [[_r1(min(p[0] for s_ in v for p in s_)), _r1(min(p[1] for s_ in v for p in s_)),
                _r1(max(p[0] for s_ in v for p in s_)), _r1(max(p[1] for s_ in v for p in s_))]
               for v in parts.values() if len(v) >= 3]
    columns += [[_r1(c["center"][0] - c["r"]), _r1(c["center"][1] - c["r"]), _r1(c["center"][0] + c["r"]),
                 _r1(c["center"][1] + c["r"])] for c in f["roles"]["cot"] if "center" in c]
    rooms = [{"name": t["text"], "at": t["at"]} for t in f["roles"]["ten_phong"] if t.get("text", "").strip()]
    return {"walls": found["x"] + found["y"], "columns": columns, "rooms": rooms, "slanted": slanted, "loose": loose}


def _ve_thang(items, p0, u, L):
    """The flights of a stair the cut runs along, from the stair layer's lines: tread lines across
    the cut, evenly spaced (TREAD), three or more, make a flight; its lines and the side band they
    fill. A flight running beside it, the same way spaced, makes the stair a U (two flights).
    [{s0, s1, lines, tread, side: [lo, hi], beside: {s0, s1, lines, side} or None}], s along the
    cut from p0, side across it (left of the cut +)."""
    n = (-u[1], u[0])
    cross, beside = [], []
    for x in items:
        if "seg" not in x or math.dist(*x["seg"]) < 1:
            continue
        a, b = x["seg"]
        sa, sb = [(q[0] - p0[0]) * u[0] + (q[1] - p0[1]) * u[1] for q in (a, b)]
        lo, hi = sorted((q[0] - p0[0]) * n[0] + (q[1] - p0[1]) * n[1] for q in (a, b))
        if abs(sb - sa) > 0.1 * math.dist(a, b) or not -1 <= (sa + sb) / 2 <= L + 1:
            continue  # not a line across the cut, or past its ends
        (cross if lo <= 0 <= hi else beside).append(((sa + sb) / 2, lo, hi))

    def runs(lines):
        """Evenly spaced runs of three or more lines, as lists of (s, lo, hi)."""
        lines = sorted(lines)
        out, cur = [], []
        for ln in lines:
            if cur and ln[0] - cur[-1][0] < 5:
                continue  # the same line drawn twice
            step = ln[0] - cur[-1][0] if cur else None
            first = cur[1][0] - cur[0][0] if len(cur) > 1 else None
            if cur and not (TREAD[0] <= step <= TREAD[1] and (first is None or abs(step - first) <= 0.15 * first)):
                out.append(cur)
                cur = []
            cur.append(ln)
        out.append(cur)
        return [r for r in out if len(r) >= 3]
    flights = []
    for r in runs(cross):
        s0, s1 = r[0][0], r[-1][0]
        side = [sorted(x[1] for x in r)[len(r) // 2], sorted(x[2] for x in r)[len(r) // 2]]
        near = [x for x in beside if s0 - 500 <= x[0] <= s1 + 500 and (x[2] <= side[0] + 5 or x[1] >= side[1] - 5)
                and min(abs(x[2] - side[0]), abs(x[1] - side[1])) <= 600]
        two = max(runs(near), key=len, default=None)
        flights.append({"s0": _r1(s0), "s1": _r1(s1), "lines": len(r), "tread": _r1((s1 - s0) / (len(r) - 1)),
                        "side": [_r1(v) for v in side],
                        "beside": None if two is None else {
                            "s0": _r1(two[0][0]), "s1": _r1(two[-1][0]), "lines": len(two),
                            "side": [_r1(sorted(x[1] for x in two)[len(two) // 2]),
                                     _r1(sorted(x[2] for x in two)[len(two) // 2])]}})
    return flights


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
    out.append(f"Đơn vị: {u['value']} ({u['scale_to_mm']:g} mm mỗi đơn vị), theo {u['how']}" if u["value"]
               else "Đơn vị: chưa biết")
    out.append("Layer theo vai trò:")
    for role in ROLES:
        names = [ly for ly, r in reading["layers"].items() if r == role]
        if names:
            out.append(f"  {ROLE_NAMES[role]}: {', '.join(names)}")
    out.append(f"  chưa rõ vai trò: {', '.join(reading['unknown_layers']) or 'không có'}")
    if reading["floors"]:
        out.append("Vùng (L, V: mặt bằng; H: hình khác):")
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
    for x in reading.get("xac_nhan", []):
        out.append(f"Cần xác nhận: {x}")
    for x in reading["xin"]:
        out.append(x)
    if cut:
        name, p0, p1 = cut
        got = lat_cat(reading, name, p0, p1)
        out.append(f"Lát cắt {name} ({p0[0]:.0f}, {p0[1]:.0f}) → ({p1[0]:.0f}, {p1[1]:.0f}):")
        for k, w in enumerate(got["walls"], 1):
            note = {"cua": ", có cửa", "o_trong": ", ô trống"}.get(w["opening"], "")
            lines = f", {w['lines']} nét" if w["lines"] > 2 else ""
            out.append(f"  tường {k}: cách đầu cắt {w['s']:.0f}, dày {w['t']:.0f} (từ {w['s0']:.0f} tới {w['s1']:.0f}"
                       f"{lines}){note}")
        out.append("  nét lẻ: " + (", ".join(f"{x['s']:.0f} ({x['layer']})" for x in got["loose"]) or "không có"))
        for x in got["dims"]:
            out.append(f"  kích thước dọc đường cắt: ghi {x['shown'] or x['text']}, đo {x['meas']:.0f} mm, "
                       f"từ {x['s'][0]:.0f} tới {x['s'][1]:.0f}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("file")
    ap.add_argument("--out")
    ap.add_argument("--layers", help="JSON {layer: vai trò hay null}, thắng bảng từ quen dùng")
    ap.add_argument("--don-vi", help="milimét mỗi đơn vị bản vẽ, đã xác nhận (1 mm, 10 cm, 1000 m, 100 khi vẽ 1/100 "
                                     "mà 1 đơn vị là 100 mm)")
    ap.add_argument("--floor")
    ap.add_argument("--cut", help="x0,y0,x1,y1 trên trục của tầng, milimét")
    ap.add_argument("--image", action="store_true")
    ap.add_argument("--gop", help="thư mục dự án: lưu bản đọc vào doc/ và ghi vào params.json")
    args = ap.parse_args(argv)
    path = pathlib.Path(args.file)
    if path.suffix.lower() in NOT_READ:
        print(f"{path.name}: PDF hay ảnh không đọc được nét. Xin KTS file DWG hay DXF; chỉ có PDF thì đọc số "
              "kích thước in sẵn (cách khác, chưa làm ở đây).")
        return 2
    units = None
    if args.don_vi is not None:
        try:
            units = float(args.don_vi)
        except ValueError:
            units = 0
        if not units > 0 or not math.isfinite(units):
            print("--don-vi cần một số dương: milimét mỗi đơn vị bản vẽ", file=sys.stderr)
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
            reading = doc(path, given, dxf=src, units=units)
        except (OSError, ValueError, ezdxf.DXFError) as err:
            print(f"không đọc được {path.name}: {err}", file=sys.stderr)
            return 2
        out = pathlib.Path(args.gop) / "doc" if args.gop else pathlib.Path(args.out) if args.out else path.parent / "doc"
        saved = save(reading, out)
        if cut and not any(f["name"] == cut[0] for f in reading["floors"]):
            print(f"không có tầng {cut[0]} trong bản đọc", file=sys.stderr)
            return 2
        for line in tom_tat(reading, saved, cut):
            print(line)
        if args.gop:
            try:
                lines = gop(reading, args.gop, given)
            except (OSError, ValueError) as err:
                print(f"không ghi được vào {args.gop}/params.json: {err}", file=sys.stderr)
                return 2
            for line in lines:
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
