#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ezdxf>=1.3"]
# ///
"""dung.py — the build command: one DXF per sheet of the number table's `sheets`.

Each sheet is drawn by the step its `drawing` names, framed to its paper, and given the
KHUNG-TEN title block (assets/blocks/, built by assets/dung_mau.py) and a revision table.
The list sheet is built last, from the title blocks read back from the other sheets. Every
sheet is checked with dxf_check.py; plan_check.py and luat_check.py run once on a combined
build of the plans. A fingerprint of each sheet's content (its drawing, not its frame) is
kept in trang-thai.json beside params.json: a rebuild whose content did not change keeps the
sheet's revision and status; a changed one gets the next revision, and an approved sheet
goes back to `recheck`. Sheets of a kind no step draws are listed, not drawn.

  uv run <cad>/lib/dung.py dung <project folder> [--sheets A-101,A-102] [--reason "…"] [--date YYYY-MM-DD]
  uv run <cad>/lib/dung.py duyet <project folder> <sheet id> [--step "Kiểm"] [--date YYYY-MM-DD]
  uv run <cad>/lib/dung.py van <file.dxf>

<project folder> holds params.json; sheets go to <project folder>/to/<id>.dxf.
Exit: 0 done; 1 the number table fails its check; 3 refused; 4 CADCraft failed;
5 written, but a sheet failed its checks or could not be drawn.
"""
import argparse
import contextlib
import datetime
import hashlib
import io
import json
import os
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
import params_check  # noqa: E402
from bang_so import Floor  # noqa: E402
from chay import run  # noqa: E402
from lenh import Lenh  # noqa: E402
from mat_bang import bang  # noqa: E402
from mat_cat import mat_cat  # noqa: E402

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


def van(path):
    """Fingerprint of a whole file: a hash per layer of its model space (handles and save
    times left out), and one of everything. Slice 06 compares it to find hand edits."""
    doc = ezdxf.readfile(str(path))
    groups = {}
    for e in doc.modelspace():
        groups.setdefault(e.dxf.layer, []).append(_sig(e))
    h = lambda xs: hashlib.sha256("\n".join(sorted(xs)).encode()).hexdigest()[:16]  # noqa: E731
    layers = {k: f"{h(v)}/{len(v)}" for k, v in sorted(groups.items())}
    return {"all": h([f"{k}={v}" for k, v in layers.items()]), "layers": layers}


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
    "door_schedule": lambda L, d, ref, floors: cua.ve_bang_cua(L, d, (0, 0)),
    "door_details": lambda L, d, ref, floors: cua.ve_chi_tiet(L, d, (0, 0)),
    "section": lambda L, d, ref, floors: mat_cat(L, d, next(x for x in d["sections"] if x["name"] == ref),
                                                (0, 0), floors),
}


def draw(L, d, sheet, floors):
    """Draw the sheet's content at the origin: (todo, extent), or None when no step draws
    its kind. A step that stops on missing input raises ValueError."""
    kind, _, ref = sheet["drawing"].partition(":")
    step = STEPS.get(kind)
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


def dung(args, combined=True):
    """Build every sheet into a scratch folder first; write nothing unless every sheet built."""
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
    st = load_state(folder)
    date = ngay(args.date)
    steps = d.get("title_block", {}).get("approvals") or ["Duyệt"]
    floors = {lv["name"]: Floor(d, lv["name"]) for lv in d["levels"]}  # built once for every sheet
    out_dir = folder / "to"
    report, bad, built, new_state, lines = [], False, {}, {}, []
    order = [x for x in sheets if x["drawing"] != "list"] + [x for x in sheets if x["drawing"] == "list"]
    with tempfile.TemporaryDirectory() as tmp:
        for sheet in order:
            sid, is_list = sheet["id"], sheet["drawing"] == "list"
            if want and sid not in want and not is_list:
                continue
            scale = DETAIL_SCALE if sheet["drawing"] == "door_details" else d["project"]["scale"]
            L = Lenh(scale)
            L.setup()
            if is_list:
                rows, list_bad = _list_rows(sheets, built, out_dir, st, report)
                bad = bad or list_bad
                rows.append({"SO_HIEU": sid, "TEN_TO": sheet["name"], "TI_LE": "-", "KHO": sheet.get("paper", "-"),
                             "LAN_SUA": "xem khung tên", "GHI_CHU": "-"})  # the list names itself too
                got = draw_list(L, rows)
            else:
                try:
                    got = draw(L, d, sheet, floors)
                except ValueError as e:
                    bad = True
                    report.append(f"{sid}: không dựng được: {e}")
                    new_state[sid] = {**st["sheets"].get(sid, {}), "status": "failed"}
                    continue
                if got is None:
                    report.append(f"{sid}: chưa có khâu vẽ loại hình {sheet['drawing']!r}; tờ mang nhãn "
                                  "\"anh tự làm\", lý do \"thư viện vẽ chưa có loại hình đó\"")
                    new_state[sid] = {"status": "not_drawn"}
                    continue
            todo, ext = got
            if ext is None:
                bad = True
                report.append(f"{sid}: hình trống: {'; '.join(todo)}")
                continue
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
                print(f"{sid}: CADCraft lỗi {code}: {err.strip()[-600:]}")
                print("Không ghi tờ nào, trang-thai.json giữ nguyên.")
                return 4
            res = dxf_check.check(str(path), "X-AREA", "A-WALL", "AC1032")
            fails = [f"{r['title']}: {'; '.join(r['details'][:3])}" for r in res if r["status"] == "fail"]
            status = status_after(prev, content, bool(fails))
            entry = {**(prev or {}), "status": status, "revision": n, "revisions": revs, "content": content,
                     "paper": paper, "steps": done, "checks": fails}
            if changed:
                entry.pop("approved", None)
            built[sid], new_state[sid] = path, entry
            bad = bad or bool(fails)
            lines.append(f"{sid}: {'GHI' if changed else 'không đổi'}  lần {n}  {status}  {paper}")
            lines += [f"  {sid} KHÔNG ĐẠT  {f}" for f in fails]
            lines += [f"  {sid} — {t}" for t in todo]  # left for the handover: not drawn, defaults used, choices open
        if combined and any(sheet["drawing"].partition(":")[0] == "plan" and sheet["id"] in built for sheet in sheets):
            found = combined_checks(d, params, tmp)
            bad = bad or bool(found)
            report += found
        out_dir.mkdir(exist_ok=True)
        for sid, path in built.items():  # every sheet built: now write them all
            os.replace(path, out_dir / f"{sid}.dxf")
            fp = van(out_dir / f"{sid}.dxf")
            new_state[sid].update(file=fp["all"], layers=fp["layers"])
    st["sheets"].update(new_state)
    save_state(folder, st)
    for line in lines:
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
        code = dung(argparse.Namespace(folder=args.folder, sheets=args.id, reason=None, date=args.date), combined=False)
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
