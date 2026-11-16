#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ezdxf>=1.3"]
# ///
"""Test of the door step (plugins/cad/lib/cua.py) on two sample tables never
written for it: the townhouse (tests/cad/bang-so/pho-da-nang.json, one set of
openings per floor) and the apartment block (chung-cu-ktdd5.json, a typical
floor placed on seven levels, itself placing twelve flats).

1. The check passes the three sample tables and names each planted defect:
   an opening sized apart from its code, on a floor and inside a cluster; a
   type with no leaves. The counts by code and floor equal the ones worked by
   hand below, cluster placements included.
2. The sheets build through CADCraft. Read back: on each location plan every
   opening is either tagged with its code or listed as having no spot; each
   row of the schedule holds the hand counts and the totals; the elevations
   draw one outline per code with a height. dxf_check.py fails nothing and
   CADCraft's audit counts no error. The schedule of the B&B hotel builds
   too, and every schedule carries the hardware note from the data by
   building type. The flat under renovation (hoan_thien_test.cai_tao) counts
   its kept openings in a table of their own, apart from those to make, and
   draws elevations of the codes to make only.

Exit 77 (skipped) when cadcraft-cli is missing, once part 1 has passed. Run:
uv run tests/cad/cua_test.py
"""
import collections
import json
import pathlib
import re
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins/cad/lib"))
sys.path.insert(0, str(ROOT / "plugins/cad/scripts"))
sys.dont_write_bytecode = True
import ezdxf  # noqa: E402
import cua  # noqa: E402
import du_lieu  # noqa: E402
import dxf_check  # noqa: E402
import plan_check  # noqa: E402
from chay import find_cli, run  # noqa: E402
from lenh import Lenh  # noqa: E402
from hoan_thien_test import cai_tao  # noqa: E402
from lib_build_test import audit  # noqa: E402

SKIP = 77
TABLES = ("pho-da-nang", "chung-cu-ktdd5", "bnb-ktdd5")
# Worked by hand from the tables, not asked of the library. The townhouse:
# each floor's openings by type. The apartment block: L1 by its own list; each
# typical floor = the typical floor's own (D10 15, V12 1, V18 12) + 8 flats
# can-2N (D8 2, D7 1) + 4 flats can-1N (D8 1, D7 1).
TYP = {"D7": 8 * 1 + 4 * 1, "D8": 8 * 2 + 4 * 1, "D10": 15, "V12": 1, "V18": 12}
COUNTS = {
    "pho-da-nang": {"P1": {"L1": 1, "L2": 2, "L3": 2}, "P2": {"L1": 1, "L2": 1, "L3": 1},
                    "P3": {"L1": 1, "L2": 0, "L3": 0}, "P4": {"L1": 1, "L2": 0, "L3": 0},
                    "V1": {"L1": 0, "L2": 1, "L3": 0}, "V2": {"L1": 0, "L2": 1, "L3": 1},
                    "V3": {"L1": 0, "L2": 0, "L3": 1}},
    "chung-cu-ktdd5": {c: {"L1": {"D10": 8, "DS": 2}.get(c, 0), **{f"L{k}": TYP.get(c, 0) for k in range(2, 9)}}
                       for c in ("D7", "D8", "D10", "DS", "V12", "V18")},
}
# The schedule's floor columns, worked by hand: the apartment block's typical
# floors L2–L8 hold the same openings, so they share one column; the
# townhouse's L2 and L3 differ (V1 against V3), so each keeps its own.
COLUMNS = {"chung-cu-ktdd5": [["L1"], [f"L{k}" for k in range(2, 9)]],
           "bnb-ktdd5": [["L1"], [f"L{k}" for k in range(2, 8)]]}  # the B&B: one typical floor on L2–L7
SINGLE = {"pho-da-nang": [["L1"], ["L2"], ["L3"]]}
# The flat under renovation (hoan_thien_test.cai_tao) keeps every ground-floor
# opening but o4 (a P2) as it stands: those leave the count to make for a
# table of their own, and the codes only kept (P3, P4) get no elevation.
CAI_TAO = {"new": {**COUNTS["pho-da-nang"], "P1": {"L1": 0, "L2": 2, "L3": 2}},
           "kept": {"P1": {"L1": 1}, "P3": {"L1": 1}, "P4": {"L1": 1}}}
del CAI_TAO["new"]["P3"], CAI_TAO["new"]["P4"]
KEPT_TITLE = "CỬA HIỆN TRẠNG GIỮ LẠI"
# Each planted defect: table, change, a word its error line must hold.
DEFECTS = [
    ("một cửa mang mã P1 mà rộng khác", "pho-da-nang",
     lambda d: d["floors"]["L2"]["openings"][0].update(width=900), "floors.L2.openings[0].width"),
    ("cửa trong cụm căn cao khác mã của nó", "chung-cu-ktdd5",
     lambda d: d["clusters"]["can-2N"]["openings"][0].update(height=2400), "clusters.can-2N"),
    ("số cánh không phải số nguyên dương", "pho-da-nang",
     lambda d: d["types"]["openings"]["P1"].update(leaves=0), "P1.leaves"),
    ("các ô một tầng cộng không ra bề rộng mã", "pho-da-nang",
     lambda d: chia(d)["V1"]["panes"][1]["cells"][0].update(width=1400), "cộng 2900"),
    ("các tầng ô cộng không ra chiều cao mã", "pho-da-nang",
     lambda d: chia(d)["V1"]["panes"][0].update(height=800), "cộng 1300"),
    ("kiểu mở lạ", "pho-da-nang", lambda d: chia(d)["V1"]["panes"][1]["cells"][0].update(op="pivot"), "'pivot'"),
    ("ô quay thiếu bản lề", "pho-da-nang", lambda d: chia(d)["P1"]["panes"][0]["cells"][0].pop("hinge"), "hinge"),
    ("vật liệu kính ghi bằng số", "pho-da-nang", lambda d: chia(d)["V1"].update(glass=8), "V1.glass"),
    ("cửa cuốn chia ô", "pho-da-nang",
     lambda d: chia(d)["P4"].update(panes=[{"height": 2800, "cells": [{"width": 4000, "op": "fixed"}]}]),
     "chỉ cửa đi và cửa sổ"),
    ("kính của ô ghi bằng chữ", "pho-da-nang",
     lambda d: chia(d)["V1"]["panes"][0]["cells"][0].update(glass="có"), "glass: true hay false"),
    ("mã chia ô mà không có chiều cao", "pho-da-nang", lambda d: chia(d)["V1"].pop("height"), "cần chiều cao"),
    ("cửa đi hai ô quay mà mặt bằng vẽ một cánh", "pho-da-nang",
     lambda d: chia(d)["P1"].update(panes=[{"height": 2200, "cells": [
         {"width": 400, "op": "swing", "hinge": "left"}, {"width": 400, "op": "swing", "hinge": "right"}]}]),
     "mở 2 cánh mà mặt bằng vẽ 1"),
]
# Panes worked by hand for the townhouse: V1 (3000 x 1400, sill 900) is a fixed light 900 high under two
# awning lights 1500 wide and 500 high; P1 (800 x 2200) one leaf hinged on the left.
V1_PANES = [{"height": 900, "cells": [{"width": 3000, "op": "fixed"}]},
            {"height": 500, "cells": [{"width": 1500, "op": "awning"}, {"width": 1500, "op": "awning"}]}]
P1_PANES = [{"height": 2200, "cells": [{"width": 800, "op": "swing", "hinge": "left"}]}]


def chia(d):
    """The townhouse's V1 and P1 with their panes and V1's materials; the openings types, for a planted fault."""
    o = d["types"]["openings"]
    o["V1"].update(panes=json.loads(json.dumps(V1_PANES)), glass="Kính dán an toàn 8.38", frame="Nhôm hệ, màu ghi")
    o["P1"].update(panes=json.loads(json.dumps(P1_PANES)))
    return o


def table(name):
    return json.loads((ROOT / f"tests/cad/bang-so/{name}.json").read_text(encoding="utf-8"))


def say(ok, text):
    print(f"{'ok  ' if ok else 'FAIL'} {text}")
    return ok


def part_one():
    oks = []
    for name in TABLES:
        errs = cua.kiem(table(name))
        oks.append(say(not errs, f"{name}: bảng qua phép kiểm của khâu cửa" + (f": {errs}" if errs else "")))
    for what, name, plant, word in DEFECTS:
        d = table(name)
        plant(d)
        errs = cua.kiem(d)
        oks.append(say(any(word in e for e in errs),
                       f"bắt được lỗi cài sẵn: {what}" + ("" if errs else " (không báo gì)")))
    d = table("pho-da-nang")
    chia(d)
    oks.append(say(not cua.kiem(d), "bảng nhà phố có V1, P1 chia ô qua phép kiểm" + str(cua.kiem(d) or "")))
    L = Lenh(50)
    todo, _ = cua.ve_chi_tiet(L, d, (0, 0))
    cmds = [(c.partition(" ")[0], json.loads(c.partition(" ")[2] or "{}")) for c in L.cmds]
    fix = sum(1 for k, a in cmds if k == "mtext" and a.get("text") == "FIX")
    dashed = sum(1 for (k, a), (k2, a2) in zip(cmds, cmds[1:]) if k == "pline" and not a.get("closed")
                 and k2 == "properties.set" and a2.get("linetype") == "HIDDEN")
    dims = {(round(a["p1"][1]), round(a["p2"][1])) for k, a in cmds if k == "dimlinear" and a["rotation"] == 90}
    widths = sorted(round(abs(a["p2"][0] - a["p1"][0])) for k, a in cmds if k == "dimlinear" and a["rotation"] == 0)
    oks.append(say(fix == 1 and (0, 900) in dims and (900, 1800) in dims and (1800, 2300) in dims
                   and widths.count(1500) == 2 and widths.count(3000) == 1,
                   f"hình đứng V1: một ô FIX, chia cao 900 bệ, 900, 500, chia rộng 1500 + 1500 = 3000 (tính tay): "
                   f"{fix}, {sorted(dims)}, {widths}"))
    oks.append(say(dashed == 3 + sum(t["kind"] == "door" and "panes" not in t and "height" in t
                                     for c, t in d["types"]["openings"].items() if c in cua.dem(d)),
                   f"nét đứt mở: hai ô hất của V1, một cánh quay của P1, một cho mỗi cửa đi còn lại ({dashed})"))
    oks.append(say(any(t.startswith("chưa chia ô: V2") for t in todo) and not any(t.startswith("chưa chia ô: V1") for t in todo)
                   and any(t.startswith("mặc định: Chia ô cố định") for t in todo),
                   "cửa sổ chưa có panes thì danh sách việc ghi chưa chia ô, kèm nguồn của lời đề nghị; V1 đã chia thì không"))
    # Two tiers split differently: each split has its own row of widths under the elevation.
    d2 = table("pho-da-nang")
    o2 = chia(d2)
    o2["V1"]["panes"][0]["cells"] = [{"width": 1000, "op": "fixed"}, {"width": 2000, "op": "fixed"}]
    L = Lenh(50)
    cua.ve_chi_tiet(L, d2, (0, 0))
    rows = {}
    for c in L.cmds:
        k, _, a = c.partition(" ")
        if k == "dimlinear" and json.loads(a)["rotation"] == 0:
            a = json.loads(a)
            rows.setdefault(round(a["at"][1]), []).append(round(abs(a["p2"][0] - a["p1"][0])))
    got = sorted(sorted(v) for v in rows.values())
    # the first row runs under every elevation (the others' widths share it); V1 alone has the rows below
    oks.append(say(any({1000, 2000} <= set(r) for r in got) and [1500, 1500] in got and [3000] in got,
                   f"V1 hai tầng ô chia khác nhau: mỗi cách chia một hàng kích thước ({got})"))
    import plan_check
    oks.append(say(cua.co({"kind": "window", "width": 1200, "height": 1400, "sill": 875}) == "1200×1400 +0.875"
                   and cua.KEPT_TITLE == plan_check.KEPT_TITLE,
                   "bệ cửa sổ ghi tới milimét (875 là +0.875); tiêu đề bảng cửa giữ lại trùng bản của trình kiểm"))
    L = Lenh(100)
    cua.ve_bang_cua(L, d, (0, 0))
    words = " ".join(json.loads(c.partition(" ")[2]).get("text", "") for c in L.cmds if c.startswith("mtext "))
    oks.append(say("Kính: Kính dán an toàn 8.38" in words and "Khuôn: Nhôm hệ, màu ghi" in words and "kiểu: cố định, hất" in words,
                   "bảng thống kê tách vật liệu kính, khuôn và ghi kiểu mở từ các ô"))
    for name, want in COUNTS.items():
        got = cua.dem(table(name))
        total = sum(sum(p.values()) for p in want.values())
        oks.append(say(got == want, f"{name}: đếm theo mã và tầng khớp số tính tay, tổng {total}"
                       + ("" if got == want else f": {got}")))
    d = cai_tao()
    got = (cua.dem(d), cua.dem(d, giu=True))
    todo, _ = cua.ve_bang_cua(Lenh(100), d, (0, 0))
    oks.append(say(got == (CAI_TAO["new"], CAI_TAO["kept"]) and not any(re.search(r"\bP[34]\b", t) for t in todo),
                   "căn cải tạo: cửa giữ lại tách khỏi số cửa phải làm, mã chỉ giữ lại không bị hỏi cánh, vật liệu"
                   + ("" if got == (CAI_TAO["new"], CAI_TAO["kept"]) else f": {got}")))
    for name in TABLES:  # typical floors alike share a column, and the table says so under it
        L = Lenh(100)
        cua.ve_bang_cua(L, table(name), (0, 0))
        words = [json.loads(c.partition(" ")[2]).get("text", "") for c in L.cmds if c.startswith("mtext ")]
        shared, d_ = name in COLUMNS, table(name)
        got = cua._nhom(d_, cua.dem(d_))
        oks.append(say(got == {**COLUMNS, **SINGLE}[name] and (cua.GOP in words) == shared
                       and any("MỖI" in w for w in words) == shared,
                       f"{name}: cột tầng đúng như tính tay ({len(got)} cột), dòng giải thích khi có gộp"
                       + ("" if got == {**COLUMNS, **SINGLE}[name] else f": {got}")))
    for lv in d["floors"].values():  # every opening kept: only the kept table, no hardware for nothing
        for o in lv["openings"]:
            o["phase"] = "existing"
    L = Lenh(100)
    todo, ext = cua.ve_bang_cua(L, d, (0, 0))
    words = [json.loads(c.partition(" ")[2]).get("text", "") for c in L.cmds if c.startswith("mtext ")]
    oks.append(say(KEPT_TITLE in words and "BẢNG THỐNG KÊ CỬA" not in words and ext is not None
                   and not any(w.startswith("Phụ kiện") for w in words) and not todo,
                   "mọi cửa đều giữ lại: chỉ bảng cửa giữ lại, không bảng cửa phải làm, không ghi chú phụ kiện"))
    # Who chose a size (by): a code the model sized carries a star in the schedule, with its footnote.
    d = table("pho-da-nang")
    d["types"]["openings"]["P1"]["by"] = "model"
    L = Lenh(100)
    cua.ve_bang_cua(L, d, (0, 0))
    words = [json.loads(c.partition(" ")[2]).get("text", "") for c in L.cmds if c.startswith("mtext ")]
    want = {c: f"{t['width']}×{t.get('height', '—')}" + ("" if du_lieu.nguoi_dua(t["by"]) else "*")
            for c, t in d["types"]["openings"].items()}  # the sample's own model-chosen windows carry it too
    oks.append(say(want["P1"].endswith("*") and all(w in words for w in want.values())
                   and any(w.startswith("Số có dấu *") for w in words),
                   f"bảng cửa: cỡ không do người đưa mang dấu *, cỡ người đưa không dấu, có dòng giải thích: {sorted(want.values())}"))
    return sum(oks), len(oks) - sum(oks)


def texts(msp, layer):
    return [(e.plain_text().strip(), e.dxf.insert.x, round(e.dxf.insert.y, 1))
            for e in msp.query(f'MTEXT[layer=="{layer}"]')]


def schedule_rows(msp, kept=False):
    """{first cell: cells of that row, left to right}: the first line of every
    cell of a row stands at the same height. The table of openings to make,
    or with kept=True the table of those kept, drawn below its own title."""
    by_y, cut = collections.defaultdict(list), None
    for t, x, y in texts(msp, "A-TEXT"):
        cut = y if t == KEPT_TITLE else cut
    for t, x, y in texts(msp, "A-TEXT"):
        if cut is None and not kept or cut is not None and (y < cut if kept else y > cut):
            by_y[y].append((x, t))
    return {cells[0][1]: [t for _, t in cells] for cells in (sorted(v) for v in by_y.values())}


def build(cli, tmp, name, draw, scale, d):
    L = Lenh(scale or d["project"]["scale"])
    L.setup()
    todo, _ = draw(L, d)
    out = pathlib.Path(tmp) / f"{name}.dxf"
    code, _, err = run(L.cmds, out, cli=cli)
    ok = say(code == 0 and out.exists(), f"{name}: dựng qua CADCraft" + (f": {err[-300:]}" if code else ""))
    return (ezdxf.readfile(str(out)).modelspace(), out, todo) if ok else (None, out, todo)


def part_two(cli):
    oks = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, levels, d, want, kept in (
                ("pho-da-nang", ("L1", "L2", "L3"), table("pho-da-nang"), COUNTS["pho-da-nang"], None),
                ("chung-cu-ktdd5", ("L2",), table("chung-cu-ktdd5"), COUNTS["chung-cu-ktdd5"], None),
                ("bnb-ktdd5", (), table("bnb-ktdd5"), None, None),
                ("cai-tao", (), cai_tao(), CAI_TAO["new"], CAI_TAO["kept"])):
            sheets = [(f"{name}-dinh-vi-{lv}", lambda L, d, lv=lv: cua.ve_dinh_vi(L, d, lv, (0, 0)), None, lv)
                      for lv in levels]
            sheets += [(f"{name}-bang-cua", lambda L, d: cua.ve_bang_cua(L, d, (0, 0)), None, None)]
            if want:
                sheets += [(f"{name}-chi-tiet", lambda L, d: cua.ve_chi_tiet(L, d, (0, 0)), 50, None)]
            for sheet, draw, scale, lv in sheets:
                msp, out, todo = build(cli, tmp, sheet, draw, scale, d)
                if msp is None:
                    oks.append(False)
                    continue
                if lv:  # every opening tagged with its code, or listed as having no spot
                    tagged = collections.Counter(t for t, *_ in texts(msp, "A-ANNO") if t in want)
                    missed = collections.Counter(m.group(1) for t in todo
                                                 for m in [re.search(r"nhãn (\S+) của", t)] if m)
                    seen = {c: tagged[c] + missed[c] for c in want}
                    oks.append(say(seen == {c: per[lv] for c, per in want.items()},
                                   f"{sheet}: mỗi cửa mang mã loại của nó ({sum(tagged.values())} nhãn, "
                                   f"{sum(missed.values())} báo không có chỗ)"))
                    got = plan_check.cua_dinh_vi(str(out), d, lv)[0]
                    sized = [t for t, *_ in texts(msp, "A-ANNO") if plan_check.SIZE_RE.match(t)]
                    no_size = [t for t in todo if "không có chỗ cạnh nhãn" in t]
                    whole = not missed and not no_size
                    oks.append(say(got["status"] == ("fail" if missed else "warn" if no_size else "pass")
                                   and len(sized) == sum(tagged.values()) - len(no_size),
                                   f"{sheet}: {len(sized)} dòng cỡ cạnh {sum(tagged.values())} nhãn; phép kiểm nhãn "
                                   f"cửa {got['status']}" + ("" if whole else f" vì nhãn hay cỡ thiếu chỗ: {got['details'][:2]}")))
                    if name == "pho-da-nang" and lv == "L1":  # planted faults on a copy of the sheet
                        planted = []
                        for what, change in (("xoá một vòng nhãn", "ring"), ("sửa một dòng cỡ", "size")):
                            doc = ezdxf.readfile(str(out))
                            m = doc.modelspace()
                            if change == "ring":
                                m.delete_entity(next(iter(m.query('CIRCLE[layer=="A-ANNO"]'))))
                            else:
                                e = next(e for e in m.query('MTEXT[layer=="A-ANNO"]')
                                         if plan_check.SIZE_RE.match(e.plain_text().strip()))
                                e.text = "999×2200"
                            bad = pathlib.Path(tmp) / f"{sheet}-{change}.dxf"
                            doc.saveas(bad)
                            r = plan_check.cua_dinh_vi(str(bad), d, lv)[0]
                            planted.append((what, r["status"], r["details"][:1]))
                        oks.append(say(all(st == "fail" for _, st, _ in planted),
                                       f"{sheet}: lỗi cài sẵn bị bắt: {planted}"))
                if "bang-cua" in sheet:
                    oks.append(say(any(x.startswith("mặc định: Ghi chú phụ kiện") for x in todo),
                                   f"{sheet}: ghi chú phụ kiện lấy từ dữ liệu theo loại công trình"))
                if not lv and want:  # the schedule, alone or under the elevations
                    rows, bad = schedule_rows(msp), []
                    groups = COLUMNS.get(name, [[lv] for lv in next(iter(want.values()))])
                    n = len(groups)
                    for code, per in want.items():
                        cells = rows.get(code, [])
                        if cells[5:5 + n + 1] != [*(str(per[g[0]]) for g in groups), str(sum(per.values()))]:
                            bad.append(f"{code}: {cells}")
                    sums = [str(sum(p[g[0]] for p in want.values())) for g in groups]
                    total = sum(sum(p.values()) for p in want.values())
                    if rows.get("TỔNG", [])[5:5 + n + 1] != sums + [str(total)]:
                        bad.append(f"TỔNG: {rows.get('TỔNG')}")
                    oks.append(say(not bad, f"{sheet}: mỗi dòng mã đúng số từng cột tầng ({n} cột) và tổng"
                                   + (f": {bad}" if bad else "")))
                    got = plan_check.bang_cua(str(out), d)[0]
                    doc = ezdxf.readfile(str(out))
                    m = doc.modelspace()
                    col = next(e.dxf.insert.x for e in m.query('MTEXT[layer=="A-TEXT"]') if e.plain_text().strip() == "TỔNG"
                               and any(t.plain_text().strip() == "MÃ" and abs(t.dxf.insert.y - e.dxf.insert.y) < 0.1
                                       for t in m.query('MTEXT[layer=="A-TEXT"]')))
                    cell = next(e for e in m.query('MTEXT[layer=="A-TEXT"]') if abs(e.dxf.insert.x - col) < 0.1
                                and e.plain_text().strip().isdigit())
                    cell.text = str(int(cell.plain_text()) + 1)
                    bad_path = pathlib.Path(tmp) / f"{sheet}-tong.dxf"
                    doc.saveas(bad_path)
                    planted = plan_check.bang_cua(str(bad_path), d)[0]
                    doc = ezdxf.readfile(str(out))
                    m = doc.modelspace()
                    first = next(e for e in m.query('MTEXT[layer=="A-TEXT"]') if e.plain_text().strip() in want)
                    code = first.plain_text().strip()
                    m.delete_entity(first)
                    gone = pathlib.Path(tmp) / f"{sheet}-mat-dong.dxf"
                    doc.saveas(gone)
                    lost = plan_check.bang_cua(str(gone), d)[0]
                    oks.append(say(got["status"] == "pass" and planted["status"] == "fail" and lost["status"] == "fail"
                                   and any(code in x and "không có dòng" in x for x in lost["details"]),
                                   f"{sheet}: phép kiểm cột tổng đạt; sửa một ô TỔNG hay mất dòng {code} thì không đạt: "
                                   f"{planted['details'][:1]}"))
                if kept and "bang-cua" in sheet:  # the kept table below, its own counts, nothing to make
                    rows, n = schedule_rows(msp, kept=True), len(next(iter(kept.values())))
                    bad = [f"{code}: {rows.get(code)}" for code, per in kept.items()
                           if rows.get(code, [])[5:5 + n + 1] != [*map(str, per.values()), str(sum(per.values()))]
                           or not rows[code][-1].startswith("giữ lại")]  # the last cell's first line
                    bad += [f"{code}: mã chỉ làm mới mà nằm trong bảng giữ lại" for code in want
                            if code not in kept and code in rows]
                    oks.append(say(not bad, f"{sheet}: bảng cửa giữ lại riêng, đúng số, ghi không làm mới"
                                   + (f": {bad}" if bad else "")))
                if "chi-tiet" in sheet:
                    tall = [c for c in want if "height" in d["types"]["openings"][c]]
                    frames = [e for e in msp.query('LWPOLYLINE[layer=="A-DOOR" | layer=="A-GLAZ"]') if e.closed]
                    oks.append(say(len(frames) == len(tall), f"{sheet}: {len(frames)} hình đứng, cần {len(tall)}"))
                fails = [r["title"] for r in dxf_check.check(str(out), "X-AREA", "A-WALL", "AC1032")
                         if r["status"] == "fail"]
                n_err = audit(cli, out)
                oks.append(say(not fails and n_err == 0, f"{sheet}: dxf_check không phép nào trượt, CADCraft audit "
                               f"{n_err} lỗi" + (f": {fails}" if fails else "")))
    return sum(oks), len(oks) - sum(oks)


def main():
    p1, f1 = part_one()
    cli = find_cli()
    if cli is None:
        print(f"{p1} passed, {f1} failed")
        if f1:
            return 1
        print("skipped: cadcraft-cli không có trên máy, chưa dựng tờ")
        return SKIP
    p2, f2 = part_two(cli)
    with tempfile.TemporaryDirectory() as tmp:  # every opening kept: no table to make, the check skips
        d = cai_tao()
        for lv in d["floors"].values():
            for o in lv["openings"]:
                o["phase"] = "existing"
        msp, out, _ = build(cli, tmp, "giu-het", lambda L, d: cua.ve_bang_cua(L, d, (0, 0)), None, d)
        import plan_check
        r = plan_check.bang_cua(str(out), d)[0] if msp is not None else {"status": "?"}
        ok = say(r["status"] == "skip", f"mọi cửa giữ lại: phép kiểm cột tổng bỏ qua, không báo hỏng ({r['status']})")
        p2, f2 = p2 + ok, f2 + (not ok)
    print(f"{p1 + p2} passed, {f1 + f2} failed")
    return 1 if f1 + f2 else 0


if __name__ == "__main__":
    sys.exit(main())
