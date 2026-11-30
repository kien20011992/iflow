#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ezdxf>=1.3"]
# ///
"""dung.py — the build command: one DXF per sheet of the number table's `sheets`.

Each sheet is drawn by the step its `drawing` names, framed to its paper, and given the
KHUNG-TEN title block (assets/blocks/, built by assets/dung_mau.py) and a revision table.
The list sheet is built last, from the title blocks read back from the other sheets. Every
sheet is checked with dxf_check.py, a door sheet also against the table (plan_check.cua_dinh_vi,
bang_cua); plan_check.py and luat_check.py run once on a combined build of the plans. A
fingerprint of each sheet's content (its drawing, not its frame) is
kept in trang-thai.json beside params.json: a rebuild whose content did not change keeps the
sheet's revision and status; a changed one gets the next revision, and an approved sheet
goes back to `recheck`. Sheets of a kind no step draws are listed, not drawn. A sheet's own
`edits` (move, note, hide, dim on a room or a door the library tagged) apply to that sheet
only. Before writing, a file on disk that differs from what the build last wrote stops the
build, nothing written: --absorb turns the hand edits it recognises into the sheet's edits
and rebuilds; --keep leaves the sheet to the architect from then on, until --release gives
it back. The file as given is copied to .giao/ to compare.

  uv run <cad>/lib/dung.py dung <project folder> [--sheets A-101,A-102] [--reason "…"] [--date YYYY-MM-DD]
                                 [--keep A-101,…] [--absorb A-101,…] [--release A-101,…]
  uv run <cad>/lib/dung.py duyet <project folder> <sheet id> [--step "Kiểm"] [--date YYYY-MM-DD]
  uv run <cad>/lib/dung.py van <file.dxf>

<project folder> holds params.json; sheets go to <project folder>/to/<id>.dxf.
Exit: 0 done; 1 the number table fails its check; 3 refused (a hand-edited sheet); 4 CADCraft failed;
5 written, but a sheet failed its checks or could not be drawn.
"""
import argparse
import contextlib
import datetime
import hashlib
import io
import json
import math
import os
import shutil
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path[:0] = [str(HERE), str(SCRIPTS)]
sys.dont_write_bytecode = True

import ezdxf  # noqa: E402
import build_mau  # noqa: E402
import cua  # noqa: E402
import dxf_check  # noqa: E402
import hoan_thien  # noqa: E402
from tu_ban_ve import tang as tang_ban_ve  # noqa: E402  (mat_cat.tu_ban_ve is the section's)
import tuong_xay  # noqa: E402
import luat_check  # noqa: E402
import params_check  # noqa: E402
import plan_check  # noqa: E402
from bang_so import Floor  # noqa: E402
from chay import run  # noqa: E402
from lenh import Lenh  # noqa: E402
from mat_bang import bang  # noqa: E402
from mat_cat import mat_cat, tu_ban_ve  # noqa: E402

KHUNG = "KHUNG-TEN"
FRAME = "A-KHUNG"            # frame, title block and revision table: not part of a sheet's content
TAGS = ("DU_AN", "CHU_DAU_TU", "DON_VI", "HANG_MUC", "BO_MON", "CHU_NHIEM", "CHU_TRI", "PHE_DUYET",
        "TEN_TO", "GIAI_DOAN", "NGAY", "SO_HIEU", "TI_LE", "KHO", "LAN_SUA")  # = the attdefs of KHUNG-TEN
BLOCK_W, BLOCK_H, ROW = 180, 64, 6  # paper mm
PAPERS = {"A3": (420, 297), "A2": (594, 420), "A1": (841, 594), "A0": (1189, 841)}  # landscape
STAGES = {"scheme": "Phương án", "permit": "Xin phép, thiết kế cơ sở", "construction": "Kỹ thuật thi công"}
TITLE_KEYS = {"CHU_DAU_TU": "client", "DON_VI": "firm", "CHU_TRI": "lead", "CHU_NHIEM": "manager",
              "HANG_MUC": "item", "BO_MON": "discipline"}
DETAIL_SCALE = 50  # door elevations, as references/khau/cua.md
STATE = "trang-thai.json"
STATUS_WORDS = {"done": "đã giao", "approved": "đã duyệt", "recheck": "phải xem lại", "failed": "lỗi kiểm",
                "not_drawn": "chưa có khâu"}


# ---- small pure parts (tests/cad/dung_test.py part one) ------------------------

def ngay(iso):
    return datetime.date.fromisoformat(iso).strftime("%d/%m/%Y")


def band(n_revisions):
    """Paper mm under the drawing: title block, revision table (header + rows), margins."""
    return 5 + BLOCK_H + ROW * (n_revisions + 1) + 10


def paper_for(ext, scale, n_revisions, asked=None):
    """The sheet's paper: the one asked for, else the smallest the drawing fits; with
    whether it fits."""
    w, h = (ext[2] - ext[0]) / scale, (ext[3] - ext[1]) / scale
    fits = lambda p: w <= PAPERS[p][0] - 35 and h <= PAPERS[p][1] - 10 - band(n_revisions)  # noqa: E731
    if asked:
        return asked, fits(asked)
    for p in PAPERS:
        if fits(p):
            return p, True
    return "A0", False


def revision(prev, content, reason, date):
    """(number, rows, changed) for a sheet built with this content fingerprint."""
    if prev is None:
        return 0, [[0, "Phát hành lần đầu", date]], True
    if content == prev["content"]:
        return prev["revision"], prev["revisions"], False
    n = prev["revision"] + 1
    return n, prev["revisions"] + [[n, reason or "Sửa nội dung tờ", date]], True


def status_after(prev, content, failed):
    if failed:
        return "failed"
    if prev and prev.get("approved"):
        return "approved" if prev["approved"]["content"] == content else "recheck"
    if prev and prev.get("status") == "recheck" and prev.get("content") == content:
        return "recheck"  # still waiting for the review the change asked for
    return "done"


def approvals_text(steps, done):
    return "; ".join(f"{s}: {done[s]}" if s in done else f"{s}: -" for s in steps)


def title_values(d, sheet, scale, paper, n, date, steps, done):
    tb = d.get("title_block", {})
    vals = {tag: tb.get(key) or "-" for tag, key in TITLE_KEYS.items()}
    vals.update(DU_AN=d["project"]["name"], TEN_TO=sheet["name"], SO_HIEU=sheet["id"],
                GIAI_DOAN=STAGES.get(d["project"].get("depth"), "-"), NGAY=date,
                TI_LE="-" if sheet["drawing"] == "list" else f"1:{scale}", KHO=paper, LAN_SUA=str(n),
                PHE_DUYET=approvals_text(steps, done))
    return vals


def content_fingerprint(cmds):
    """The sheet's drawing as its command list, without block file paths (they name where
    the plugin is installed, not what is drawn)."""
    norm = []
    for c in cmds:
        cid, _, body = c.partition(" ")
        kw = json.loads(body) if body else {}
        kw.pop("file", None)
        norm.append([cid, kw])
    return hashlib.sha256(json.dumps(norm, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


# ---- file fingerprint, read back ------------------------------------------------

def _n(v):
    if isinstance(v, bool) or v is None or isinstance(v, str):
        return v
    if isinstance(v, (int, float)):
        x = round(float(v), 2)
        return 0.0 if x == 0 else x
    return [_n(x) for x in v]


def _sig(e):
    attrs = {}
    for k in e.dxfattribs():
        if k in ("handle", "owner") or k.endswith("handle"):
            continue
        attrs[k] = _n(e.dxf.get(k))
    extra = None
    t = e.dxftype()
    if t == "LWPOLYLINE":
        extra = _n([list(p) for p in e.get_points("xyseb")])
    elif t == "MTEXT":
        extra = e.text
    elif t == "INSERT":
        extra = sorted([a.dxf.tag, a.dxf.text] for a in e.attribs)
    return json.dumps([t, attrs, extra], sort_keys=True, ensure_ascii=False, default=str)


def _hash(xs):
    return hashlib.sha256("\n".join(sorted(xs)).encode()).hexdigest()[:16]


def _layers(doc, keep=lambda e: True):
    """A hash per layer of the model space entities `keep` admits, with their count."""
    groups = {}
    for e in doc.modelspace():
        if keep(e):
            groups.setdefault(e.dxf.layer, []).append(_sig(e))
    return {k: f"{_hash(v)}/{len(v)}" for k, v in sorted(groups.items())}


def van(path, doc=None):
    """Fingerprint of a whole file: a hash per layer of its model space (handles and save
    times left out), and one of everything. The build compares it to find hand edits."""
    layers = _layers(doc or ezdxf.readfile(str(path)))
    return {"all": _hash([f"{k}={v}" for k, v in layers.items()]), "layers": layers}


def title_read(path):
    """The title block's attributes as the file holds them."""
    doc = ezdxf.readfile(str(path))
    blocks = list(doc.modelspace().query(f'INSERT[name=="{KHUNG}"]'))
    if len(blocks) != 1:
        raise ValueError(f"{path.name}: {len(blocks)} khung tên, cần một")
    return {a.dxf.tag: a.dxf.text for a in blocks[0].attribs}


# ---- drawing --------------------------------------------------------------------

def _plan(L, d, ref, floors):
    arrivals = [st for n, fl in floors.items() if n != ref for st in fl.stairs if st["up_to"] == ref]
    todo, ext, _ = build_mau.ve_tang(L, d, ref, (0, 0), arrivals, floors[ref])
    return todo, ext


# kind of drawing -> its step, drawing at the origin and returning (todo, extent)
STEPS = {
    "plan": _plan,
    "finish": lambda L, d, ref, floors: hoan_thien.ve_lat_san(L, d, ref, (0, 0), floors[ref]),
    "ceiling": lambda L, d, ref, floors: hoan_thien.ve_tran(L, d, ref, (0, 0), floors[ref]),
    "doors": lambda L, d, ref, floors: cua.ve_dinh_vi(L, d, ref, (0, 0), floors[ref]),
    "masonry": lambda L, d, ref, floors: tuong_xay.ve_tuong_xay(L, d, ref, (0, 0), floors[ref], [
        st for n, fl in floors.items() if n != ref for st in fl.stairs if st["up_to"] == ref]),
    "door_schedule": lambda L, d, ref, floors: cua.ve_bang_cua(L, d, (0, 0)),
    "door_details": lambda L, d, ref, floors: cua.ve_chi_tiet(L, d, (0, 0)),
    "section": lambda L, d, ref, floors: mat_cat(L, d, next(x for x in d["sections"] if x["name"] == ref),
                                                (0, 0), floors),
}


def draw(L, d, sheet, floors):
    """Draw the sheet's content at the origin: (todo, extent), or None when no step draws
    its kind. A step that stops on missing input raises ValueError. A sheet `from` the architect's
    drawing draws on the floor read from it (lib/tu_ban_ve.py), its reading lines first in the todo."""
    kind, _, ref = sheet["drawing"].partition(":")
    step = STEPS.get(kind)
    if step and sheet.get("from"):
        read = []
        reading = (d.get("_ban_ve") or {}).get(sheet["from"])
        got = tang_ban_ve(d, sheet["from"], ref, reading, read) if reading else None
        if got is None:
            raise ValueError("; ".join(read) or f"chưa có bản đọc của {sheet['from']}: chạy doc_ban_ve.py --gop")
        todo, ext = step(L, got[0], ref, got[1])
        return read + todo, ext
    return step(L, d, ref, floors) if step else None


def draw_list(L, rows):
    """The list sheet: one row per sheet, from the title blocks read back."""
    cols = [("STT", 12), ("SỐ HIỆU", 25), ("TÊN TỜ", 110), ("TỈ LỆ", 20), ("KHỔ", 15), ("LẦN SỬA", 20),
            ("GHI CHÚ", 40)]
    data = [[str(i + 1), r["SO_HIEU"], r["TEN_TO"], r["TI_LE"], r["KHO"], r["LAN_SUA"], r["GHI_CHU"]]
            for i, r in enumerate(rows)]
    box = bang(L, 0, 0, "DANH MỤC BẢN VẼ", cols, data or [["-"] * len(cols)], [])
    return [], box


def frame(L, sheet, ext, paper, scale, vals, revs):
    """Paper border, title block and revision table on FRAME, around the drawn extent."""
    s = scale
    W, H = PAPERS[paper]
    b = band(len(revs))
    cx, cy = (ext[0] + ext[2]) / 2, (ext[1] + ext[3]) / 2
    fx = cx - (25 + (W - 30) / 2) * s
    fy = cy - (b + (H - 5 - b) / 2) * s
    L.c("layer.new", name=FRAME, color=7)
    L.pline([(fx, fy), (fx + W * s, fy), (fx + W * s, fy + H * s), (fx, fy + H * s)], FRAME)
    L.pline([(fx + 25 * s, fy + 5 * s), (fx + (W - 5) * s, fy + 5 * s), (fx + (W - 5) * s, fy + (H - 5) * s),
             (fx + 25 * s, fy + (H - 5) * s)], FRAME)
    bx, by = fx + (W - 5 - BLOCK_W) * s, fy + 5 * s
    L.insert(KHUNG, (bx, by), FRAME, scale=s, attribs=vals)
    y0, widths = by + BLOCK_H * s, (15, 125, 40)
    table = [["LẦN", "NỘI DUNG SỬA ĐỔI", "NGÀY"]] + [[str(a), r, dt] for a, r, dt in revs]
    xs = [bx, bx + 15 * s, bx + 140 * s, bx + BLOCK_W * s]
    for k in range(len(table) + 1):
        L.line((bx, y0 + k * ROW * s), (bx + BLOCK_W * s, y0 + k * ROW * s), FRAME)
    for x in xs:
        L.line((x, y0), (x, y0 + len(table) * ROW * s), FRAME)
    for k, row in enumerate(table[1:] + table[:1]):  # from the bottom: revision 0 … latest, header on top
        for x, txt in zip(xs, row):
            L.mtext((x + 1.5 * s, y0 + (k + 0.5) * ROW * s), txt, 2.5 * s, FRAME, attach=4)


# ---- edits a sheet carries (sheets[].edits), and hand edits recognised as such ------

MOVE_KEYS = ("at", "center", "points", "vertices", "p1", "p2")


def _shift(v, dx, dy):
    if isinstance(v, dict):
        return {**v, "p": _shift(v["p"], dx, dy)} if "p" in v else v
    if v and isinstance(v[0], (int, float)):
        return [round(v[0] + dx, 3), round(v[1] + dy, 3)]
    return [_shift(x, dx, dy) for x in v]


def _target(e):
    return ("room", e["room"]) if "room" in e else ("door", e["door"])


def apply_edits(L, sheet, floors):
    """The sheet's own edits on its command list, before its fingerprint: move or hide the
    label of a room or a door (the commands the library tagged with it), add a note beside
    one, or dimension a door's opening. Returns report lines; an edit whose object the sheet
    does not show is an orphan, reported and skipped."""
    edits = sheet.get("edits") or []
    if not edits:
        return [], set()
    f = floors.get(sheet["drawing"].partition(":")[2])
    rooms = {r["id"]: r for r in f.rooms} if f else {}
    doors = {o.id: o for o in f.openings} if f else {}
    shown = {t for t in L.tags if t}
    out, touched = [], set()
    for e in edits:
        t = _target(e)
        name, op = f"{t[0]} {t[1]}", e["op"]
        if op in ("move", "hide") and t not in shown:
            out.append(f"MỒ CÔI {op} {name}: tờ không có nhãn mang mã này")
            continue
        if op == "move":
            for i, tag in enumerate(L.tags):
                cid, _, body = L.cmds[i].partition(" ")
                if tag == t and cid != "layer.current":
                    kw = json.loads(body)
                    for k in MOVE_KEYS:
                        if k in kw:
                            kw[k] = _shift(kw[k], e.get("dx", 0), e.get("dy", 0))
                    L.cmds[i] = f"{cid} {json.dumps(kw, ensure_ascii=False)}"
            touched.add(t)
        elif op == "hide":  # layer switches stay: the commands after them rely on them
            pairs = [(c, tag) for c, tag in zip(L.cmds, L.tags) if tag != t or c.startswith("layer.current ")]
            L.cmds, L.tags = [c for c, _ in pairs], [tag for _, tag in pairs]
        elif op == "note":
            at = rooms[t[1]]["at"] if t[0] == "room" and t[1] in rooms else \
                doors[t[1]].centre if t[0] == "door" and t[1] in doors else None
            if at is None:
                out.append(f"MỒ CÔI {op} {name}: bảng số không có đối tượng này trên tầng của tờ")
                continue
            L.ma = ("note", t[1])
            touched.add(L.ma)
            L.mtext((at[0] + e.get("dx", 0), at[1] + e.get("dy", -900)), e["text"], L.size("text"), "A-ANNO")
            L.ma = None
        elif op == "dim":
            o = doors.get(t[1]) if t[0] == "door" else None
            if o is None:
                out.append(f"MỒ CÔI {op} {name}: kích thước chỉ neo được vào một cửa của tầng")
                continue
            w, (s0, s1) = o.wall, o.span
            face = w.lo if e.get("face", "lo") == "lo" else w.hi
            off = e.get("offset", -600 if face == w.lo else 600)
            L.ma = ("dim", o.id)
            touched.add(L.ma)
            L.dim(w.at(s0, face), w.at(s1, face), w.at((s0 + s1) / 2, face + off), round(w.angle) % 180)
            L.ma = None
        out.append(f"ÁP {op} {name}")
    return out, touched


def _pts(v):
    if isinstance(v, dict):
        return _pts(v.get("p"))
    if isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v):
        return [tuple(v)]
    return [q for x in v for q in _pts(x)] if isinstance(v, list) else []


def grow(ext, L, touched):
    """The extent with every point of the edited commands in it, and a margin of two text
    heights: a moved label, a note or a dimension must not sit over the frame."""
    pts = [q for c, t in zip(L.cmds, L.tags) if t in touched
           for k, v in json.loads(c.partition(" ")[2] or "{}").items() if k in MOVE_KEYS for q in _pts(v)]
    if not pts:
        return ext
    m = 2 * L.size("text")
    return (min([ext[0]] + [x - m for x, _ in pts]), min([ext[1]] + [y - m for _, y in pts]),
            max([ext[2]] + [x + m for x, _ in pts]), max([ext[3]] + [y + m for _, y in pts]))


def _texts(doc):
    return [(e.plain_text().strip(), (round(e.dxf.insert.x), round(e.dxf.insert.y)))
            for e in doc.modelspace().query("MTEXT") if e.dxf.layer != FRAME]


def recognize(given, edited, sheet, floors):
    """Hand edits between the file the build gave and the one on disk, as sheet edits: a room
    name moved (`move`) or deleted (`hide`), a new text (`note` by the nearest room). Rooms
    that share a name are told apart by where their label was. What does not map — another
    text moved or deleted, lines, dimensions — comes back as plain lines to report, so the
    rebuild never drops a hand edit without saying so. `given` and `edited` are ezdxf docs."""
    a, b = _texts(given), _texts(edited)
    f = floors.get(sheet["drawing"].partition(":")[2])
    rooms = f.rooms if f else []
    gone = [(t, p) for t, p in a if (t, p) not in b]
    new = [(t, p) for t, p in b if (t, p) not in a]
    edits, left, deltas = [], [], []
    for text in sorted({t for t, _ in gone}):
        old = [p for t, p in gone if t == text]
        came = [p for t, p in new if t == text]
        named = [r for r in rooms if r["name"] == text]
        for pa in old:
            pb = min(came, key=lambda q: math.dist(q, pa)) if came else None
            if pb is not None:
                came.remove(pb)
                new.remove((text, pb))
            if named:  # the room whose label stood nearest where this one was
                r = min(named, key=lambda x: math.dist(x["at"], pa))
                if pb is None:
                    edits.append({"op": "hide", "room": r["id"]})
                else:
                    edits.append({"op": "move", "room": r["id"], "dx": pb[0] - pa[0], "dy": pb[1] - pa[1]})
                    deltas.append((pb[0] - pa[0], pb[1] - pa[1]))
            elif pb is None:
                left.append(f"chữ {text!r} bị xoá")
            else:
                left.append(f"chữ {text!r} dời ({pb[0] - pa[0]}, {pb[1] - pa[1]})")
    # A line that moved with its room's name (the area, the second line of a long name) is
    # carried by that room's move: drop it from what is left.
    left = [x for x in left if not any(x.endswith(f"dời ({dx}, {dy})") for dx, dy in deltas)]
    for text, pb in new:
        if rooms:
            r = min(rooms, key=lambda x: math.dist(x["at"], pb))
            edits.append({"op": "note", "room": r["id"], "text": text, "dx": pb[0] - r["at"][0],
                          "dy": pb[1] - r["at"][1]})
        else:
            left.append(f"chữ mới {text!r}")
    other = lambda e: e.dxftype() != "MTEXT" and e.dxf.layer != FRAME  # noqa: E731
    oa, ob = _layers(given, other), _layers(edited, other)
    left += [f"lớp {k}: nét hay kích thước đổi" for k in sorted(set(oa) | set(ob)) if oa.get(k) != ob.get(k)]
    return edits, left


# ---- commands -------------------------------------------------------------------

def load_state(folder):
    p = folder / STATE
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"sheets": {}}


def save_state(folder, st):
    p = folder / STATE
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, p)


def combined_checks(d, params, tmp):
    """plan_check.py and luat_check.py on one build of every plan, as the sample build makes it."""
    out = pathlib.Path(tmp) / "gop.dxf"
    with contextlib.redirect_stdout(io.StringIO()):
        code = build_mau.main([str(params), str(out)])
    if code != 0 or not out.exists():
        return [f"bản dựng gộp cho trình kiểm không dựng được (mã {code})"]
    lines = []
    for script in ("plan_check.py", "luat_check.py"):
        r = subprocess.run([sys.executable, str(SCRIPTS / script), str(out), str(params)],
                           capture_output=True, text=True)
        if r.returncode != 0:
            lines.append(f"{script} báo:\n" + "\n".join("    " + x for x in r.stdout.strip().splitlines()[-15:]))
    return lines


def ai_chon(d):
    """How many numbers of the table the model chose or took from data (`by`: model, default):
    a project from before the table was shown to anyone still draws, and says so."""
    if isinstance(d, dict):
        return (d.get("by") in ("model", "default")) + sum(ai_chon(v) for k, v in d.items() if k != "doc")
    if isinstance(d, list):
        return sum(ai_chon(v) for v in d)
    return 0


def data_checks(d):
    """The stair and room-height checks from the table, without a drawing: lines to print and
    whether one failed. The combined plan check runs the same stair check when a plan is built."""
    rules = json.loads(luat_check.RULES.read_text(encoding="utf-8"))
    mark = {"pass": "đạt", "fail": "KHÔNG ĐẠT", "warn": "cần xem", "skip": "bỏ qua"}
    lines, bad = [], False
    for r in luat_check.check_data(d, rules):
        lines.append(f"KIỂM  {mark[r['status']]}  {r['title']}")
        lines += [f"        - {x}" for x in r["details"]]
        bad = bad or r["status"] == "fail"
    return lines, bad


def _list_rows(sheets, built, out_dir, st, report):
    """Rows of the list sheet from the title blocks read back: the file just built in this
    run, else the one in to/. A sheet with no step is "chưa có khâu"; one never built is
    "chưa dựng". The list carries no statuses: they change without the sheets changing."""
    rows, bad = [], False
    for x in sheets:
        if x["drawing"] == "list":
            continue
        f = built.get(x["id"]) or out_dir / f"{x['id']}.dxf"
        if x["drawing"].partition(":")[0] not in STEPS:
            note = "chưa có khâu"
        elif not f.exists():
            note = "chưa dựng"
        else:
            try:
                r = title_read(f)
            except (ValueError, OSError, ezdxf.DXFError) as e:
                report.append(f"{x['id']}: không đọc được khung tên: {e}")
                bad = True
                rows.append({"SO_HIEU": x["id"], "TEN_TO": x["name"], "TI_LE": "-", "KHO": "-",
                             "LAN_SUA": "-", "GHI_CHU": "khung tên lỗi"})
                continue
            mismatch = [k for k, v in (("SO_HIEU", x["id"]), ("TEN_TO", x["name"])) if r.get(k) != v]
            if mismatch:
                bad = True
                report.append(f"{x['id']}: khung tên lệch bảng số ở {', '.join(mismatch)}: {r}")
            rows.append({**r, "GHI_CHU": "-"})
            continue
        rows.append({"SO_HIEU": x["id"], "TEN_TO": x["name"], "TI_LE": "-", "KHO": "-", "LAN_SUA": "-",
                     "GHI_CHU": note})
    return rows, bad


def _build(L, sheet, got, d, st, args, steps, date, tmp, report, floors):
    """Edit, frame, run CADCraft and check one sheet drawn on L into tmp.
    Returns (path, state entry, lines, bad) or None when it could not be built; raises
    RuntimeError when CADCraft fails."""
    sid, is_list = sheet["id"], sheet["drawing"] == "list"
    todo, ext = got
    lines = []
    if not is_list:
        edit_lines, touched = apply_edits(L, sheet, floors)
        lines += [f"  {sid} {x}" for x in edit_lines]
        if ext is not None:
            ext = grow(ext, L, touched)
    if ext is None:
        report.append(f"{sid}: hình trống: {'; '.join(todo)}")
        return None
    scale = L.scale
    content = content_fingerprint(L.cmds)
    prev = st["sheets"].get(sid)
    prev = prev if prev and "content" in prev else None
    reason = "Cập nhật danh mục theo các tờ" if is_list else args.reason
    n, revs, changed = revision(prev, content, reason, date)
    paper, fits = paper_for(ext, scale, len(revs), sheet.get("paper"))
    if not fits:
        report.append(f"{sid}: hình không lọt khổ {paper} ở tỉ lệ 1:{scale}")
    # Approvals hold for the drawing they were given to: any change drops them, finished or not.
    done = {} if changed else dict((prev or {}).get("steps", {}))
    frame(L, sheet, ext, paper, scale, title_values(d, sheet, scale, paper, n, revs[-1][2], steps, done), revs)
    path = pathlib.Path(tmp) / f"{sid}.dxf"
    code, _, err = run(L.cmds, path)
    if code != 0 or not path.exists():
        raise RuntimeError(f"{sid}: CADCraft lỗi {code}: {err.strip()[-600:]}")
    res = dxf_check.check(str(path), "X-AREA", "A-WALL", "AC1032")
    kind, _, ref = sheet["drawing"].partition(":")
    if kind == "doors":  # the door sheets against the table: tags and their sizes, the schedule's totals
        res += plan_check.cua_dinh_vi(str(path), d, ref)
    elif kind in ("door_schedule", "door_details"):
        res += plan_check.bang_cua(str(path), d)
    fails = [f"{r['title']}: {'; '.join(r['details'][:3])}" for r in res if r["status"] == "fail"]
    status = status_after(prev, content, bool(fails))
    entry = {**(prev or {}), "status": status, "revision": n, "revisions": revs, "content": content,
             "paper": paper, "steps": done, "checks": fails}
    if changed:
        entry.pop("approved", None)
    lines.insert(0, f"{sid}: {'GHI' if changed else 'không đổi'}  lần {n}  {status}  {paper}")
    lines += [f"  {sid} KHÔNG ĐẠT  {f}" for f in fails]
    lines += [f"  {sid} — {t}" for t in todo]  # left for the handover: not drawn, defaults used, choices open
    return path, entry, lines, bool(fails)


def dung(args, combined=True):
    """Build every sheet into a scratch folder first; write nothing unless every sheet built
    and no sheet on disk was edited by hand (or the architect said what to do with it)."""
    folder = pathlib.Path(args.folder)
    params = folder / "params.json"
    d, dups = params_check.load(params)
    rep = params_check.check(d, dups)
    if rep.errors:
        for e in rep.errors:
            print(f"LỖI   {e['path']}: {e['msg']}")
        return 1
    sheets = d.get("sheets") or []
    if not sheets:
        print("LỖI   sheets: bảng số chưa có danh sách tờ")
        return 1
    want = set(args.sheets.split(",")) if args.sheets else None
    keep = set((args.keep or "").split(",")) - {""}
    absorb = set((args.absorb or "").split(",")) - {""}
    st = load_state(folder)
    date = ngay(args.date)
    out_dir = folder / "to"
    for sid in set((getattr(args, "release", None) or "").split(",")) - {""}:
        t = st["sheets"].get(sid, {})
        if t.get("status") == "kts_keeps":  # the architect gives the sheet back: the build may overwrite it
            disk = out_dir / f"{sid}.dxf"
            t.update(status="done", **({"file": van(disk)["all"]} if disk.exists() else {}))
            print(f"TRẢ LẠI  {sid}: lệnh dựng dựng lại và ghi đè tờ này")
    steps = d.get("title_block", {}).get("approvals") or ["Duyệt"]
    floors = {lv["name"]: Floor(d, lv["name"]) for lv in d["levels"]}  # built once for every sheet
    chosen = ai_chon(d)
    if chosen:
        print(f"Bảng số có {chosen} số AI chọn hay lấy mặc định (by: model, default) chưa ai xem: KTS xem khi trình tờ.")
    readings = {}  # the architect's drawings the table names (doc), as read by scripts/doc_ban_ve.py
    for name, e in (d.get("doc") or {}).items():
        f = folder / e["reading"]
        if f.exists():
            readings[name] = json.loads(f.read_text(encoding="utf-8"))
    d = {**d, "_ban_ve": readings}  # a section `from` a drawing reads it here (lib/mat_cat.py); never written back
    report, bad, built, new_state, msgs = [], False, {}, {}, {}
    absorbed, kept, blocked = {}, [], []

    def hand_pass(sids):
        """A sheet whose file on disk differs from what the build last wrote: keep, absorb, or stop."""
        for sid in sids:
            disk, known = out_dir / f"{sid}.dxf", st["sheets"].get(sid, {}).get("file")
            if not disk.exists():
                continue
            now = van(disk) if known else None
            if known and now["all"] == known:
                continue
            now = now or van(disk)
            if sid in keep:
                new_state[sid] = {**st["sheets"].get(sid, {}), "status": "kts_keeps", "file": now["all"],
                                  "layers": now["layers"]}
                built.pop(sid, None)
                kept.append(sid)
                msgs[sid] = [f"{sid}: KTS GIỮ  từ nay lệnh dựng không ghi đè tờ này"]
            elif not known:
                blocked.append(f"{sid}: có file trên đĩa mà lệnh dựng chưa từng ghi; chỉ --keep {sid} được, hay bỏ file")
            elif sid in absorb:
                given = folder / ".giao" / f"{sid}.dxf"
                if not given.exists():
                    blocked.append(f"{sid}: không có bản giao (.giao/{sid}.dxf) để so nên không mang theo được; "
                                   f"--keep {sid}, hay bỏ file sửa tay")
                    continue
                sheet = next(x for x in sheets if x["id"] == sid)
                absorbed[sid] = (recognize(ezdxf.readfile(str(given)), ezdxf.readfile(str(disk)), sheet, floors), now)
            else:
                changed = ", ".join(k for k in sorted(set(now["layers"]) | set(st["sheets"][sid].get("layers", {})))
                                    if now["layers"].get(k) != st["sheets"][sid].get("layers", {}).get(k))
                blocked.append(f"{sid}: file trên đĩa khác lúc lệnh dựng ghi, ở lớp {changed}")

    def kept_differs(sheet):
        """Whether the table now draws a sheet the architect keeps differently from its last build."""
        L = Lenh(DETAIL_SCALE if sheet["drawing"] == "door_details" else d["project"]["scale"])
        L.setup()
        try:
            got = draw(L, d, sheet, floors)
        except ValueError:  # cannot be drawn now: nothing to compare, nothing claimed
            return False
        if got is None or got[1] is None:
            return False
        apply_edits(L, sheet, floors)
        return content_fingerprint(L.cmds) != st["sheets"][sheet["id"]].get("content")

    def make(sheet, tmp, list_rows=None):
        nonlocal bad
        sid = sheet["id"]
        scale = DETAIL_SCALE if sheet["drawing"] == "door_details" else d["project"]["scale"]
        L = Lenh(scale)
        L.setup()
        if list_rows is not None:
            got = draw_list(L, list_rows)
        else:
            try:
                got = draw(L, d, sheet, floors)
            except ValueError as e:
                bad = True
                report.append(f"{sid}: không dựng được: {e}")
                new_state[sid] = {**st["sheets"].get(sid, {}), "status": "failed"}
                return
            if got is None:
                report.append(f"{sid}: chưa có khâu vẽ loại hình {sheet['drawing']!r}; tờ mang nhãn "
                              "\"anh tự làm\", lý do \"thư viện vẽ chưa có loại hình đó\"")
                new_state[sid] = {"status": "not_drawn"}
                return
        one = _build(L, sheet, got, d, st, args, steps, date, tmp, report, floors)
        if one is None:
            bad = True
            return
        built[sid], new_state[sid], msgs[sid], failed = one
        bad = bad or failed

    # The scratch folder sits in the project folder, so writing a sheet is a rename on one disk:
    # /tmp is often another file system, where os.replace cannot move a file.
    with tempfile.TemporaryDirectory(dir=folder, prefix=".dung-") as tmp:
        try:
            for sheet in sheets:
                sid = sheet["id"]
                if sheet["drawing"] == "list" or (want and sid not in want):
                    continue
                if st["sheets"].get(sid, {}).get("status") == "kts_keeps":
                    report.append(f"{sid}: KTS giữ tờ này, lệnh dựng không dựng lại, không ghi đè"
                                  + ("; bảng số đã đổi chỗ tờ này vẽ: bản dựng mới sẽ khác tờ KTS đang giữ"
                                     if kept_differs(sheet) else ""))
                    continue
                make(sheet, tmp)
            hand_pass([x["id"] for x in sheets if x["id"] in built])
            for sheet in (x for x in sheets if x["drawing"] == "list"):  # after the pass: kept sheets read from disk
                rows, list_bad = _list_rows(sheets, built, out_dir, st, report)
                bad = bad or list_bad
                rows.append({"SO_HIEU": sheet["id"], "TEN_TO": sheet["name"], "TI_LE": "-",
                             "KHO": sheet.get("paper", "-"), "LAN_SUA": "xem khung tên", "GHI_CHU": "-"})
                make(sheet, tmp, rows)
                hand_pass([sheet["id"]])
        except RuntimeError as e:
            print(e)
            print("Không ghi tờ nào, trang-thai.json giữ nguyên.")
            return 4
        if blocked:
            for x in blocked:
                print(f"DỪNG  {x}")
            print("Không ghi tờ nào. Chạy lại với --absorb <số hiệu> để mang chỗ sửa tay vào bảng số, "
                  "hay --keep <số hiệu> để KTS giữ tờ đó; hoặc bỏ file sửa tay.")
            return 3
        if absorbed:
            raw = json.loads(params.read_text(encoding="utf-8"))
            for sid, ((edits, left), now) in absorbed.items():
                sh = next(x for x in raw["sheets"] if x["id"] == sid)
                sh["edits"] = sh.get("edits", []) + edits
                keep_dir = folder / "sua-tay"
                keep_dir.mkdir(exist_ok=True)
                shutil.copy(out_dir / f"{sid}.dxf", keep_dir / f"{sid}-lan-{st['sheets'][sid]['revision']}.dxf")
                st["sheets"][sid].update(file=now["all"], layers=now["layers"])  # the KTS's file is known now
                print(f"MANG THEO  {sid}: {len(edits)} chỗ thành lời sửa của tờ" +
                      "".join(f"\n  {sid} không quy được: {x}" for x in left))
            check = params_check.check(raw, [])
            if check.errors:
                for e in check.errors:
                    print(f"LỖI   {e['path']}: {e['msg']}")
                return 1
            tmp_params = params.with_suffix(".tmp")
            tmp_params.write_text(json.dumps(raw, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            os.replace(tmp_params, params)
            st["sheets"].update({sid: new_state[sid] for sid in kept})  # a keep asked in the same run holds
            save_state(folder, st)
            print("Dựng lại với các lời sửa mang theo:")
            return dung(argparse.Namespace(**{**vars(args), "absorb": None, "keep": None, "release": None}), combined)
        checks = []
        if combined and any(x["drawing"].partition(":")[0] == "plan" and x["id"] in built for x in sheets):
            found = combined_checks(d, params, tmp)
            bad = bad or bool(found)
            report += found
        elif built and any(f.stairs or f.rooms for f in floors.values()):
            checks, failed = data_checks(d)
            bad = bad or failed
        for sheet in sheets:  # a section from a drawing: its stairs, as read, through the same checks
            kind, _, ref = sheet["drawing"].partition(":")
            sec = next((x for x in d.get("sections", []) if x["name"] == ref), None) if kind == "section" else None
            if sheet["id"] in built and sec and sec.get("from") in readings:
                got = tu_ban_ve(d, sec, readings[sec["from"]], [])
                if got and any(fl.stairs for fl in got[1].values()):
                    found, failed = data_checks(got[0])
                    checks += [f"{sheet['id']} (thang đọc từ bản vẽ):"] + found
                    bad = bad or failed
        out_dir.mkdir(exist_ok=True)
        (folder / ".giao").mkdir(exist_ok=True)
        for sid, path in built.items():  # every sheet built and none edited by hand: write them all
            os.replace(path, out_dir / f"{sid}.dxf")
            shutil.copy(out_dir / f"{sid}.dxf", folder / ".giao" / f"{sid}.dxf")  # as given, to compare later
            fp = van(out_dir / f"{sid}.dxf")
            new_state[sid].update(file=fp["all"], layers=fp["layers"])
    st["sheets"].update(new_state)
    save_state(folder, st)
    for sheet in sheets:
        for line in msgs.get(sheet["id"], []):
            print(line)
    for line in checks:
        print(line)
    for line in report:
        print(f"BÁO   {line}")
    return 5 if bad else 0


def duyet(args):
    """Record one approval step; the sheet is then rebuilt so its title block shows it."""
    folder = pathlib.Path(args.folder)
    d, _ = params_check.load(folder / "params.json")
    steps = d.get("title_block", {}).get("approvals") or ["Duyệt"]
    st = load_state(folder)
    t = st["sheets"].get(args.id)
    if not t or "content" not in t or t.get("status") in ("failed", "not_drawn"):
        print(f"DỪNG  {args.id}: tờ chưa dựng được, không duyệt được")
        return 3
    path = folder / "to" / f"{args.id}.dxf"
    if not path.exists() or van(path)["all"] != t.get("file"):
        print(f"DỪNG  {args.id}: file khác lúc lệnh dựng ghi, không duyệt được")
        return 3
    done = t.setdefault("steps", {})
    step = args.step or next((x for x in steps if x not in done), None)
    if step not in steps:
        print(f"DỪNG  {args.id}: bước {step!r} không thuộc {steps}")
        return 3
    done[step] = ngay(args.date)
    if all(x in done for x in steps):
        t["status"] = "approved"
        t["approved"] = {"content": t["content"], "revision": t["revision"], "steps": dict(done)}
    save_state(folder, st)
    print(f"{args.id}: {step} {done[step]}; {t['status']}")
    with contextlib.redirect_stdout(io.StringIO()):  # the content is unchanged: same revision, new title text
        code = dung(argparse.Namespace(folder=args.folder, sheets=args.id, reason=None, date=args.date,
                                       keep=None, absorb=None, release=None), combined=False)
    if code not in (0, 5):
        print(f"BÁO   {args.id}: dựng lại khung tên lỗi (mã {code}); duyệt đã ghi trong trang-thai.json")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    today = datetime.date.today().isoformat()
    a = sub.add_parser("dung")
    a.add_argument("folder")
    a.add_argument("--sheets")
    a.add_argument("--reason")
    a.add_argument("--date", default=today)
    a.add_argument("--keep", help="sheets the architect keeps: never rebuilt over again")
    a.add_argument("--absorb", help="sheets whose hand edits become their edits, then are rebuilt")
    a.add_argument("--release", help="sheets the architect kept and now gives back to the build")
    b = sub.add_parser("duyet")
    b.add_argument("folder")
    b.add_argument("id")
    b.add_argument("--step")
    b.add_argument("--date", default=today)
    c = sub.add_parser("van")
    c.add_argument("file")
    args = ap.parse_args(argv)
    if args.cmd == "van":
        print(json.dumps(van(args.file), ensure_ascii=False, indent=1))
        return 0
    return dung(args) if args.cmd == "dung" else duyet(args)


if __name__ == "__main__":
    sys.exit(main())
