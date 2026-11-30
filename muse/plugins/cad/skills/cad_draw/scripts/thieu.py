#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ezdxf>=1.3", "numpy"]
# ///
"""thieu.py PROJECT [SHEET …] — every input the planned sheets still lack, in one list, by the
kind of question, with a proposal and its source where there is one. /cad:draw asks the whole list
in one round (references/luat-hoi.md), never sheet by sheet.

The list comes from what already exists, nothing new is decided here:
- the number-table checker (params_check.py): its errors, for the table as it stands;
- the data keys each sheet step declares it reads (`DOC` of lib/mat_cat.py, lib/tuong_xay.py), looked up the way the
  step will (lib/du_lieu.lay): a measurement or a decision the data leaves empty;
- the architect's drawings the table names (`doc`): while the architect has not confirmed how one
  reads, its "Xin" and confirmation lines; and on a section taken from a drawing, each opening and
  stair on the cut still waiting for the architect's answer (lib/mat_cat.tu_ban_ve).

"Xin": what the architect has and has not given (a measurement, a file, how a drawing reads).
"Quyết": a real choice, with a proposal when the data holds one. "Bảng số": what the table still
lacks, for the skill to write, or to ask when it is the architect's number.
Exit 0 = nothing missing; 1 = something to ask; 2 = no table to read.
"""
import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "lib")]
sys.dont_write_bytecode = True
import du_lieu  # noqa: E402
import mat_cat  # noqa: E402
import params_check  # noqa: E402
import tuong_xay  # noqa: E402

# the steps that declare the data keys they read; a function of the table when that depends on it
STEP_DATA = {"section": mat_cat.DOC["data"], "masonry": tuong_xay.du_lieu_can}
PROPOSE = {"door": "door_head_interior", "window": "window_sill"}


def de_nghi(d, key):
    """A proposal from the data for `key`, as words, or "" when the data has none."""
    try:
        used = {}
        du_lieu.lay(d, key, used)
        what, value, src = used[key]
        return f"đề nghị {du_lieu.chu(value)} ({src})"
    except (ValueError, KeyError):
        return ""


def thieu(folder, sheet_ids=()):
    """(xin, quyet, bang): the three lists, each a list of lines."""
    folder = pathlib.Path(folder)
    d, dups = params_check.load(folder / "params.json")
    xin, quyet, bang = [], [], []
    rep = params_check.check(d, dups)
    bang += [f"{e['path']}: {e['msg']}" for e in rep.errors]
    sheets = [s for s in d.get("sheets") or [] if isinstance(s, dict) and (not sheet_ids or s.get("id") in sheet_ids)]
    kinds = {str(s.get("drawing", "")).partition(":")[0] for s in sheets}
    if isinstance(d.get("project"), dict):
        work = d["project"].get("work")
        keys = [STEP_DATA.get(kind, ()) for kind in kinds]
        for key in sorted({k for ks in keys for k in (ks(d) if callable(ks) else ks)}):
            row = du_lieu.DATA["defaults"][key]
            try:
                du_lieu.lay(d, key)
            except ValueError as e:
                kind = row.get(work, {}).get("kind", row["kind"])
                (xin if kind in ("measure", "request") else quyet).append(f"{row['what']} ({key}): {e}")
    readings = {}
    for name, e in (d.get("doc") or {}).items():
        f = folder / e.get("reading", "")
        if not f.is_file():
            xin.append(f"bản vẽ {name}: chưa có bản đọc {e.get('reading')}; chạy doc_ban_ve.py {name} --gop {folder}")
            continue
        r = readings[name] = json.loads(f.read_text(encoding="utf-8"))
        if not e.get("confirmed"):
            u = r["units"]
            plans = [f"{x['name']} ({x['title'] or 'không tiêu đề'})" for x in r["floors"] if x.get("plan")]
            xin.append(f"bản vẽ {name}, xác nhận cách đọc một lần: đơn vị {u['value']} theo {u['how']}; "
                       f"mặt bằng {', '.join(plans) or 'không có'}; layer chưa rõ vai trò: "
                       f"{', '.join(r['unknown_layers'][:12]) or 'không có'}")
            xin += [f"bản vẽ {name}: {x}" for x in r.get("xac_nhan", []) + r.get("xin", [])]
    for s in sheets:  # asked in the same round even while the table still lacks something
        kind, _, ref = str(s.get("drawing", "")).partition(":")
        sec = next((x for x in d.get("sections") or [] if isinstance(x, dict) and x.get("name") == ref), None)
        if kind != "section" or not sec or sec.get("from") not in readings:
            continue
        todo = []
        try:
            mat_cat.tu_ban_ve({**d, "_ban_ve": readings}, sec, readings[sec["from"]], todo)
        except (KeyError, TypeError, ValueError) as e:  # the table too incomplete to cut: said, not hidden
            bang.append(f"{s['id']}: chưa xét được đường cắt trên bản vẽ khi bảng số còn thiếu ({type(e).__name__}: {e})")
            continue
        for t in todo:
            if "sections[].openings" in t:
                hints = [f"{what} {h}" for what, key in (("cửa đi", PROPOSE["door"]), ("bệ cửa sổ", PROPOSE["window"]))
                         if (h := de_nghi(d, key))]
                quyet.append(f"{s['id']}: {t}" + (f"; {', '.join(hints)}" if hints else ""))
            elif "chưa vẽ" in t or "không" in t:  # a stair to answer, a cut that misses or cannot run
                quyet.append(f"{s['id']}: {t}")
    return xin, quyet, bang


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("project")
    ap.add_argument("sheets", nargs="*")
    args = ap.parse_args(argv)
    try:
        xin, quyet, bang = thieu(args.project, set(args.sheets))
    except (OSError, ValueError) as e:
        print(f"không đọc được bảng số của {args.project}: {e}", file=sys.stderr)
        return 2
    for title, lines in (("Xin (KTS có mà chưa đưa)", xin), ("Quyết (lựa chọn của KTS)", quyet),
                         ("Bảng số còn thiếu (skill ghi; số KTS có thì hỏi)", bang)):
        if lines:
            print(f"{title}:")
            print("\n".join(f"  - {x}" for x in lines))
    if not (xin or quyet or bang):
        print("Không thiếu gì cho các tờ trong kế hoạch.")
    return 1 if xin or quyet or bang else 0


if __name__ == "__main__":
    sys.exit(main())
