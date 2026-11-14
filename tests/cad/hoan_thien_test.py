#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ezdxf>=1.3"]
# ///
"""Test of the finish step (skills/cad/lib/hoan_thien.py) on a sample table
that was never written for it: the townhouse, tests/cad/bang-so/pho-da-nang.json,
given a `finishes` part whose codes are named its own way (S1, TR1…), one
room set by hand with a stepped ceiling, the rest coded by room use.

1. The table check passes that part and names each planted defect; a room
   no code covers stays uncoded instead of borrowing one; a door taller than
   its room's ceiling comes back as a question.
2. Both sheets of the ground floor build through CADCraft. Read back: one
   hatch per patterned room, in each room the code the table gives it (and on
   the ceiling sheet its height), every code in the legend, no code the table
   does not hold; dxf_check.py and plan_check.py fail nothing; CADCraft's
   audit counts no error.

Exit 77 (skipped) when cadcraft-cli is missing, once part 1 has passed. Run:
uv run tests/cad/hoan_thien_test.py
"""
import copy
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills/cad/lib"))
sys.path.insert(0, str(ROOT / "skills/cad/scripts"))
sys.dont_write_bytecode = True
import ezdxf  # noqa: E402
import dxf_check  # noqa: E402
import hoan_thien  # noqa: E402
import plan_check  # noqa: E402
from bang_so import Floor  # noqa: E402
from chay import find_cli, run  # noqa: E402
from lenh import Lenh  # noqa: E402
from lib_build_test import audit  # noqa: E402

SKIP = 77
LEVEL = "L1"
FINISHES = {
    "floor": {"S1": {"what": "Gạch porcelain", "pattern": "tile", "module": [600, 600],
                     "uses": ["shared", "circulation"]},
              "S2": {"what": "Gạch nhám chống trượt", "pattern": "tile", "module": [300, 300], "uses": ["wet"]},
              "S3": {"what": "Đá granite", "pattern": "sand", "uses": []}},
    "ceiling": {"TR1": {"what": "Thạch cao khung chìm", "pattern": "dots", "uses": ["shared", "circulation"]},
                "TR2": {"what": "Thạch cao chịu ẩm", "pattern": "dots", "uses": ["wet"]},
                "TR3": {"what": "Bê tông sơn", "pattern": "none", "uses": []}},
    "rooms": [{"level": LEVEL, "room": "r1", "ceiling_height": 3000, "step": {"inset": 600, "rise": 200},
               "cove": 150, "by": "user"},
              {"level": LEVEL, "room": "r2", "floor": "S3", "ceiling": "TR3", "by": "user"}],
}
# What each ground-floor room must show, worked by hand from the table, not
# asked of the library: r1 and r2 by their lines, r3 (shared) and r4 (wet) by
# use. Flat ceiling 3600 - slab 100 - beam 300 - gap 100 = 3100; the WC 300
# under the lowest dry ceiling (r1's 3000) = 2700.
EXPECT = {"r1": ("S1", "TR1", 3000), "r2": ("S3", "TR3", 3100), "r3": ("S1", "TR1", 3100),
          "r4": ("S2", "TR2", 2700)}
# Each planted defect and a word its error line must hold.
DEFECTS = [
    ("mã sàn không có trong bảng", lambda f: f["rooms"][1].update(floor="S9"), "S9"),
    ("trần cao chạm đáy sàn trên", lambda f: f["rooms"][0].update(ceiling_height=3600), "ceiling_height"),
    ("giật cấp đội trần lên sàn trên", lambda f: f["rooms"][0]["step"].update(rise=600), "step.rise"),
    ("một công năng thuộc hai mã", lambda f: f["floor"]["S3"]["uses"].append("wet"), "'wet'"),
    ("phòng không có thật", lambda f: f["rooms"][1].update(room="r9"), "r9"),
    ("mẫu tô lạ", lambda f: f["floor"]["S1"].update(pattern="herringbone"), "herringbone"),
]


def table():
    d = json.loads((ROOT / "tests/cad/bang-so/pho-da-nang.json").read_text(encoding="utf-8"))
    d["drawings"] = [x for x in d["drawings"] if x["id"] == f"plan:{LEVEL}"]
    d["finishes"] = copy.deepcopy(FINISHES)
    return d


def say(ok, text):
    print(f"{'ok  ' if ok else 'FAIL'} {text}")
    return ok


def part_one():
    passed = failed = 0

    def tally(ok):
        nonlocal passed, failed
        passed += ok
        failed += not ok
    errs = hoan_thien.kiem(table())
    tally(say(not errs, "bảng mã hoàn thiện của nhà phố qua phép kiểm" + (f": {errs}" if errs else "")))
    for name, plant, word in DEFECTS:
        d = table()
        plant(d["finishes"])
        errs = hoan_thien.kiem(d)
        tally(say(any(word in e for e in errs), f"bắt được lỗi cài sẵn: {name}" + ("" if errs else " (không báo gì)")))
    d = table()
    d["finishes"]["floor"]["S2"]["uses"] = []
    codes, _ = hoan_thien.gan(d, Floor(d, LEVEL))
    wc = next(r["id"] for r in d["floors"][LEVEL]["rooms"] if r["use"] == "wet")
    tally(say(codes[wc]["floor"] is None, "phòng không mã nào phủ thì để trống, không mượn mã khác"))
    L = Lenh(100)
    todo, _ = hoan_thien.ve_lat_san(L, d, LEVEL, (0, 0))
    tally(say(any("chưa có mã sàn" in t for t in todo), "tờ lát sàn báo phòng chưa có mã"))
    d = table()
    d["finishes"]["rooms"][0].update(ceiling_height=2600)
    del d["finishes"]["rooms"][0]["step"]
    todo, _ = hoan_thien.ve_tran(Lenh(100), d, LEVEL, (0, 0))
    tally(say(any("thắc mắc" in t for t in todo), "cửa cao hơn trần thành câu hỏi"))
    return passed, failed


def texts_in(msp, layer):
    return [(e.plain_text().strip(), (e.dxf.insert.x, e.dxf.insert.y))
            for e in msp.query(f'MTEXT[layer=="{layer}"]')]


def part_two(cli):
    passed = failed = 0
    d = table()
    f = Floor(d, LEVEL)
    with tempfile.TemporaryDirectory() as tmp:
        for sheet, draw, fam in (("lát sàn", hoan_thien.ve_lat_san, "floor"),
                                 ("trần", hoan_thien.ve_tran, "ceiling")):
            L = Lenh(d["project"]["scale"])
            L.setup()
            todo, _ = draw(L, d, LEVEL, (0, 0), f)
            out = pathlib.Path(tmp) / f"{fam}.dxf"
            code, _, err = run(L.cmds, out, cli=cli)
            built = code == 0 and out.exists()
            if not say(built, f"tờ {sheet} dựng qua CADCraft" + (f": {err[-300:]}" if code else "")):
                failed += 1
                continue
            msp = ezdxf.readfile(str(out)).modelspace()
            rooms = [[(x, y) for x, y, *_ in e.get_points("xy")] for e in msp.query('LWPOLYLINE[layer=="X-AREA"]')]
            tags = texts_in(msp, "A-ANNO")
            fin = d["finishes"][fam]
            bad = []
            for r in f.rooms:
                poly = next((p for p in rooms if dxf_check.inside(r["at"], p)), None)
                fl, ce, height = EXPECT[r["id"]]
                want = fl if fam == "floor" else ce
                inside = [t for t, at in tags if poly and dxf_check.inside(at, poly)]
                if want not in inside:
                    bad.append(f"{r['name']}: thiếu mã {want}")
                if fam == "ceiling" and f"+{height / 1000:.3f}" not in inside:
                    bad.append(f"{r['name']}: thiếu cao độ trần +{height / 1000:.3f}")
            ok = say(not bad, f"tờ {sheet}: mỗi phòng mang đúng mã của bảng" + (f": {bad}" if bad else ""))
            hatches = len(msp.query('HATCH[layer=="A-PATT"]'))
            want_h = sum(fin[EXPECT[r["id"]][fam == "ceiling"]]["pattern"] != "none" for r in f.rooms)
            ok &= say(hatches == want_h, f"tờ {sheet}: {hatches} mảng tô, cần {want_h}")
            legend = {t for t, _ in texts_in(msp, "A-TEXT")}
            all_text = {t for t, _ in tags} | legend
            ok &= say(set(fin) <= legend, f"tờ {sheet}: bảng chú giải đủ {len(fin)} mã")
            stray = [t for t in all_text if t[:2] in ("FL", "CL") and t not in fin]
            ok &= say(not stray, f"tờ {sheet}: không có mã ngoài bảng số" + (f": {stray}" if stray else ""))
            if fam == "ceiling":  # r1 has a step and a cove: two closed hidden outlines inside it
                r1 = next(p for p in rooms if dxf_check.inside(next(r["at"] for r in f.rooms if r["id"] == "r1"), p))
                steps = sum(all(dxf_check.inside(v, r1) for v in e.get_points("xy"))
                            for e in msp.query('LWPOLYLINE[layer=="A-OVHD"]') if e.closed)
                ok &= say(steps == 2, f"tờ trần: giật cấp và khe hắt của r1 thành {steps} đường khép kín, cần 2")
            results = dxf_check.check(str(out), "X-AREA", "A-WALL", "AC1032") + plan_check.check(str(out), d)
            fails = [f"{r['title']}: {r['details'][:3]}" for r in results if r["status"] == "fail"]
            ok &= say(not fails, f"tờ {sheet}: dxf_check và plan_check không phép nào trượt"
                      + (f": {fails}" if fails else ""))
            n = audit(cli, out)
            ok &= say(n == 0, f"tờ {sheet}: CADCraft audit {n} lỗi")
            passed += ok
            failed += not ok
    return passed, failed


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
    print(f"{p1 + p2} passed, {f1 + f2} failed")
    return 1 if f1 + f2 else 0


if __name__ == "__main__":
    sys.exit(main())
