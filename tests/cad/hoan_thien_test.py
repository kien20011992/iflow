#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ezdxf>=1.3"]
# ///
"""Test of the finish step (plugins/cad/lib/hoan_thien.py) on a sample table
that was never written for it: the townhouse, tests/cad/bang-so/pho-da-nang.json,
given a `finishes` part whose codes are named its own way (S1, TR1…), one
room set by hand with a stepped ceiling, the rest coded by room use.

1. The table check passes that part and names each planted defect; a room
   no code covers stays uncoded instead of borrowing one; a door taller than
   its room's ceiling comes back as a question. Inputs that once crashed a
   sheet are named or reported instead: a cove that is not a positive number,
   has no step, or is wider than its step; a plank code with no module when
   the project's own default sizes hold no plank; an empty level; a
   renovation's section before its slab is measured.
2. Both sheets of the ground floor build through CADCraft. Read back: one
   hatch per patterned room, in each room the code the table gives it (and on
   the ceiling sheet its height), every code in the legend, no code the table
   does not hold; dxf_check.py and plan_check.py fail nothing; CADCraft's
   audit counts no error.
3. The same step on two other kinds of project, with one code covering every
   room use: the B&B hotel (bnb-ktdd5.json) and a flat under renovation made
   from the townhouse (walls and openings kept as `existing`, one wall
   `demolish`, slab and beam measured). Numbers the table leaves open come from
   the data by building type and kind of work: the renovated flat lowers no
   wet floor, yet its WC still drains, and the sheet asks for the measured
   spot of a drain that was there before; a drain given where it was measured
   is drawn there. Without its measured slab and beam, or
   without the measured ceiling of its WC, the ceiling stops and asks for the
   measurement instead of guessing. The hotel, whose data is still empty, uses
   the model's picks and says so. Both sheets
   of each build through CADCraft with dxf_check.py failing nothing and no
   audit error (plan_check.py runs on the renovation; the B&B's own floor
   plans fail it, as a sample layout).

Exit 77 (skipped) when cadcraft-cli is missing, once part 1 has passed. Run:
uv run tests/cad/hoan_thien_test.py
"""
import copy
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins/cad/lib"))
sys.path.insert(0, str(ROOT / "plugins/cad/scripts"))
sys.dont_write_bytecode = True
import ezdxf  # noqa: E402
import dxf_check  # noqa: E402
import hoan_thien  # noqa: E402
import mat_cat  # noqa: E402
import plan_check  # noqa: E402
from bang_so import Floor  # noqa: E402
from chay import find_cli, run  # noqa: E402
from lenh import Lenh  # noqa: E402
from lib_build_test import audit  # noqa: E402
from params_check import ROOM_USES  # noqa: E402

SKIP = 77
LEVEL = "L1"
FINISHES = {
    "floor": {"S1": {"what": "Gạch porcelain", "pattern": "tile", "module": [600, 600],
                     "uses": ["shared", "circulation"], "by": "user"},
              "S2": {"what": "Gạch nhám chống trượt", "pattern": "tile", "module": [300, 300], "uses": ["wet"], "by": "user"},
              "S3": {"what": "Đá granite", "pattern": "sand", "uses": [], "by": "user"}},
    "ceiling": {"TR1": {"what": "Thạch cao khung chìm", "pattern": "dots", "uses": ["shared", "circulation"], "by": "user"},
                "TR2": {"what": "Thạch cao chịu ẩm", "pattern": "dots", "uses": ["wet"], "by": "user"},
                "TR3": {"what": "Bê tông sơn", "pattern": "none", "uses": [], "by": "user"}},
    "rooms": [{"level": LEVEL, "room": "r1", "ceiling_height": 3000, "step": {"inset": 600, "rise": 200},
               "cove": 150, "by": "user"},
              {"level": LEVEL, "room": "r2", "floor": "S3", "ceiling": "TR3", "by": "user"}],
}
# What each ground-floor room must show, worked by hand from the table, not
# asked of the library: r1 and r2 by their lines, r3 (shared) and r4 (wet) by
# use. Flat ceiling 3600 - slab 100 - beam 300 - gap 100 = 3100; the WC 300
# under the kitchen its door opens onto (r3's 3100) = 2800. The shop's lower
# 3000 (r1) is not next to the WC, so it does not pull the WC down.
EXPECT = {"r1": ("S1", "TR1", 3000), "r2": ("S3", "TR3", 3100), "r3": ("S1", "TR1", 3100),
          "r4": ("S2", "TR2", 2800)}
# r1's ceiling is the user's own number; the others come from the defaults, so
# their labels carry the star for "chosen by the model or taken from a default".
STAR = {"r1": "", "r2": " *", "r3": " *", "r4": " *"}
# Each planted defect and a word its error line must hold.
DEFECTS = [
    ("mã sàn không có trong bảng", lambda f: f["rooms"][1].update(floor="S9"), "S9"),
    ("trần cao chạm đáy sàn trên", lambda f: f["rooms"][0].update(ceiling_height=3600), "ceiling_height"),
    ("giật cấp đội trần lên sàn trên", lambda f: f["rooms"][0]["step"].update(rise=600), "step.rise"),
    ("một công năng thuộc hai mã", lambda f: f["floor"]["S3"]["uses"].append("wet"), "'wet'"),
    ("phòng không có thật", lambda f: f["rooms"][1].update(room="r9"), "r9"),
    ("mẫu tô lạ", lambda f: f["floor"]["S1"].update(pattern="herringbone"), "herringbone"),
    ("khe hắt sáng ghi bằng chữ", lambda f: f["rooms"][0].update(cove="150"), "cove"),
    ("khe hắt sáng không có giật cấp", lambda f: f["rooms"][1].update(cove=100), "cove"),
    ("khe hắt sáng rộng hơn giật cấp", lambda f: f["rooms"][0].update(cove=600), "cove"),
    ("cao dầm âm", lambda f: f["rooms"][1].update(beam=-50), "beam"),
    ("dầm sâu chạm sàn trên", lambda f: f["rooms"][1].update(beam=3500), "beam"),
]


def table():
    d = json.loads((ROOT / "tests/cad/bang-so/pho-da-nang.json").read_text(encoding="utf-8"))
    d["drawings"] = [x for x in d["drawings"] if x["id"] == f"plan:{LEVEL}"]
    d["finishes"] = copy.deepcopy(FINISHES)
    return d


ALL_USES = {"floor": {"S1": {"what": "Gạch", "pattern": "tile", "uses": list(ROOM_USES), "by": "user"}},
            "ceiling": {"T1": {"what": "Thạch cao", "pattern": "dots", "uses": list(ROOM_USES), "by": "user"}}}


def cai_tao():
    """A flat under renovation made from the townhouse's ground floor: the shell and
    its openings kept, the WC walls and door new, one partition knocked down."""
    d = table()
    d["project"].update(type="apartment", work="renovation")
    fl = d["floors"][LEVEL]
    for o in fl["walls"] + fl["openings"]:
        if not o["id"].startswith(("wWC", "o4")):
            o["phase"] = "existing"
    d["structure"].update(slab={"value": 120, "by": "user"}, beam={"value": [220, 350], "by": "user"})
    fl["walls"].append({"id": "wX", "from": [["1", 2000], ["A", 1000]], "to": [["1", 2000], ["A", 3000]],
                        "type": "int", "align": "center", "phase": "demolish", "by": "user"})
    return d


def chu(L):
    """Every text the command list writes."""
    return [json.loads(c.partition(" ")[2]).get("text", "") for c in L.cmds if c.startswith("mtext ")]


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
    del d["finishes"]["rooms"][0]["step"], d["finishes"]["rooms"][0]["cove"]  # a cove needs its step
    todo, _ = hoan_thien.ve_tran(Lenh(100), d, LEVEL, (0, 0))
    tally(say(any("thắc mắc" in t for t in todo), "cửa cao hơn trần thành câu hỏi"))
    # Who chose each number (by): only two people's numbers make a question; a model's number moves first.
    for t in d["types"]["openings"].values():
        t["by"] = "model"
    todo, _ = hoan_thien.ve_tran(Lenh(100), d, LEVEL, (0, 0))
    tally(say(any("kiểm chéo" in t for t in todo) and not any("thắc mắc" in t for t in todo),
              "cửa do AI chọn cao hơn trần: kiểm chéo, sửa số AI, không hỏi KTS"))
    for t in d["types"]["openings"].values():
        del t["by"]  # a number nobody claimed is not a person's number
    todo, _ = hoan_thien.ve_tran(Lenh(100), d, LEVEL, (0, 0))
    tally(say(any("kiểm chéo" in t for t in todo) and not any("thắc mắc" in t for t in todo),
              "cửa không ghi ai chốt cao hơn trần: kiểm chéo, không coi là số KTS đưa"))
    L = Lenh(100)
    hoan_thien.ve_tran(L, table(), LEVEL, (0, 0))
    words = chu(L)
    tally(say("+3.000" in words and "+3.000 *" not in words and "+3.100 *" in words,
              "nhãn trần: số KTS đưa không dấu, số lấy mặc định mang dấu *"))
    tally(say(any(w.startswith("Số có dấu *") for w in words), "bảng chú thích trần giải thích dấu *"))
    L = Lenh(100)
    hoan_thien.ve_lat_san(L, table(), LEVEL, (0, 0))
    words = chu(L)
    tally(say(any(w.endswith(" *") and w.startswith("-") for w in words) and any(w.startswith("Số có dấu *") for w in words),
              "cốt hạ khu ướt lấy mặc định mang dấu * trên tờ lát sàn, kèm dòng giải thích"))
    # Two rows naming one room: each number keeps the by of the row that gave it.
    d = table()
    d["finishes"]["rooms"] = [{"level": LEVEL, "rooms": ["r1", "r3"], "ceiling_height": 2900, "by": "model"},
                              {"level": LEVEL, "room": "r1", "floor": "S3", "by": "user"}]
    words = []
    L = Lenh(100)
    hoan_thien.ve_tran(L, d, LEVEL, (0, 0))
    words = chu(L)
    tally(say(words.count("+2.900 *") == 2 and "+2.900" not in words,
              "hai dòng cùng phòng: cao trần do AI chọn giữ dấu *, dù dòng sau của phòng do KTS ghi"))
    d = table()
    d["finishes"]["floor"]["S2"]["uses"] = []  # the WC has no floor code: no starred label, so no note
    L = Lenh(100)
    hoan_thien.ve_lat_san(L, d, LEVEL, (0, 0))
    tally(say(not any(w.startswith("Số có dấu *") for w in chu(L)),
              "tờ lát sàn không có nhãn mang dấu * thì không có dòng giải thích dấu *"))
    d = cai_tao()
    d["defaults"] = {"slab": d["structure"].pop("slab"), "beam": d["structure"].pop("beam")}
    d["finishes"]["rooms"].append({"level": LEVEL, "room": "r4", "ceiling_height": 2500, "by": "user"})  # the WC measured
    _, notes = hoan_thien.gan(d, Floor(d, LEVEL))
    tally(say(not any("chưa đo" in n for n in notes),
              "sàn, dầm đo được ghi ở defaults: không còn ghi chú \"chưa đo\""))
    # A wet ceiling follows the dry rooms its doors open onto, and each room its own beam.
    d = table()
    d["finishes"]["rooms"].append({"level": LEVEL, "room": "r3", "ceiling_height": 2900, "by": "user"})
    codes, _ = hoan_thien.gan(d, Floor(d, LEVEL))
    tally(say(codes["r4"]["ceiling_height"] == 2600, f"WC 300 dưới trần bếp kề nó (2900): {codes['r4']['ceiling_height']}"))
    d = table()
    d["finishes"]["rooms"].append({"level": LEVEL, "room": "r2", "ceiling_height": 2400, "by": "user"})  # ducts
    codes, _ = hoan_thien.gan(d, Floor(d, LEVEL))
    tally(say(codes["r4"]["ceiling_height"] == 2800,
              f"lối đi trần thấp 2400 không kề WC: WC không bị kéo xuống ({codes['r4']['ceiling_height']}, cần 2800)"))
    d = table()
    d["finishes"]["rooms"].append({"level": LEVEL, "room": "r3", "beam": 0, "by": "user"})  # a flat slab, no beam
    codes, _ = hoan_thien.gan(d, Floor(d, LEVEL))
    tally(say(codes["r3"]["ceiling_height"] == 3400 and codes["r4"]["ceiling_height"] == 2800,
              "bếp không dầm: trần phẳng 3600 - 100 - 0 - 100 = 3400; WC vẫn dưới dầm của chính nó (3100 - 300): "
              f"{codes['r3']['ceiling_height']}, {codes['r4']['ceiling_height']}"))
    d = table()
    d["finishes"]["rooms"].append({"level": LEVEL, "room": "r3", "beam": 3450, "by": "user"})  # deeper than the gap leaves
    try:
        hoan_thien.gan(d, Floor(d, LEVEL))
        tally(say(False, "dầm quá sâu: trần phẳng âm phải bị chặn"))
    except ValueError as e:
        tally(say("quá sâu" in str(e), "dầm quá sâu: trần phẳng tính ra không dương thì dừng và nói vì sao"))
    d = table()
    d["finishes"]["rooms"] = [{"level": LEVEL, "rooms": [r["id"] for r in Floor(d, LEVEL).rooms], "beam": 0,
                               "by": "user"}]
    mac = {}
    _, notes = hoan_thien.gan(d, Floor(d, LEVEL), mac)
    tally(say("beam" not in mac and not any("dầm cao" in n for n in notes),
              "mọi phòng ghi dầm của chính nó: không ghi dầm mặc định của mặt cắt vào danh sách giao"))
    # A bare flat fitted out (fit_out): its slab is cast, so a wet room is not lowered and its drain is waiting.
    d = cai_tao()
    d["project"]["work"] = "fit_out"
    wet = [r["id"] for r in d["floors"][LEVEL]["rooms"] if r["use"] == "wet"]
    codes, _ = hoan_thien.gan(d, Floor(d, LEVEL), tran=False)
    todo, _ = hoan_thien.ve_lat_san(Lenh(100), d, LEVEL, (0, 0))
    d["project"]["work"] = "new"  # the same flat with a slab still to cast: its wet room is lowered
    lowered, _ = hoan_thien.gan(d, Floor(d, LEVEL), tran=False)
    tally(say(wet and all(codes[w]["drop"] == 0 and lowered[w]["drop"] > 0 for w in wet)
              and any("nhận thô" in t and "= 0" in t for t in todo) and any("phễu có sẵn thì đo" in t for t in todo),
              "căn nhận thô: khu ướt không hạ cốt (xây mới thì hạ), phễu chờ có sẵn thì xin số đo"))
    d = cai_tao()
    d["project"]["work"] = "fit_out"
    del d["structure"]["slab"]
    try:
        hoan_thien.gan(d, Floor(d, LEVEL))
        tally(say(False, "căn nhận thô chưa đo sàn: tờ trần phải dừng và xin số đo"))
    except ValueError as e:
        tally(say("kết cấu có sẵn" in str(e), "căn nhận thô chưa đo sàn: tờ trần dừng và xin số đo"))
    d = cai_tao()
    d["project"]["work"] = "fit_out"  # slab and beam measured; the pipes from upstairs hang in the WC ceiling
    try:
        hoan_thien.gan(d, Floor(d, LEVEL))
        tally(say(False, "căn nhận thô: trần khu ướt là số đo, phải dừng và xin"))
    except ValueError as e:
        tally(say("wet_ceiling_drop" in str(e) and "measure" in str(e), "căn nhận thô: trần khu ướt là số đo, dừng và xin"))
    # Edges the review of the patches found.
    d = table()
    d["defaults"] = {"tile_sizes": {"value": {"tile": [800, 800]}, "by": "user"}}
    d["finishes"]["floor"]["S3"].update(pattern="plank")
    errs = hoan_thien.kiem(d)
    tally(say(any("S3.module" in e and "plank" in e for e in errs),
              "mã ván không ghi khổ, khổ mặc định của dự án không có ván: báo, không dừng giữa chừng"))
    for name, ve in (("lát sàn", hoan_thien.ve_lat_san), ("trần", hoan_thien.ve_tran)):
        todo, ext = ve(Lenh(100), table(), "Mai", (0, 0))
        tally(say(ext is None and any("không có tường" in t for t in todo), f"tờ {name} của tầng trống: báo, không dừng"))
    d = table()
    d["finishes"]["floor"]["S3"].update(pattern="lines")
    todo, _ = hoan_thien.ve_lat_san(Lenh(100), d, LEVEL, (0, 0))
    tally(say(not any("khổ -" in t for t in todo), "mã sàn dạng thanh dùng khổ mặc định: không ghi dòng 'khổ -'"))
    d = cai_tao()
    del d["structure"]["slab"]
    todo, ext = mat_cat.mat_cat(Lenh(100), d, d["sections"][0], (0, 0))
    tally(say(ext is None and any("slab" in t for t in todo),
              "mặt cắt nhà cải tạo chưa đo sàn: báo xin số đo, không dừng cả lần dựng"))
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
                label = f"+{height / 1000:.3f}{STAR[r['id']]}"
                if fam == "ceiling" and label not in inside:
                    bad.append(f"{r['name']}: thiếu cao độ trần {label!r} (có: {inside})")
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


def part_three(cli):
    passed = failed = 0
    bnb = json.loads((ROOT / "tests/cad/bang-so/bnb-ktdd5.json").read_text(encoding="utf-8"))
    for name, change, word in (("trần khu ướt chưa đo", lambda d: None, "measure"),
                               ("dầm chưa đo", lambda d: d["structure"]["beam"].update(by="default"), "kết cấu có sẵn"),
                               ("chưa có số kết cấu nào, một phòng có trần đo được",
                                lambda d: (d.pop("structure"), d["finishes"].update(
                                    rooms=[{"level": LEVEL, "room": "r1", "ceiling_height": 2700, "by": "user"}])),
                                "kết cấu có sẵn")):
        d = cai_tao()
        d["finishes"] = copy.deepcopy(ALL_USES)
        change(d)
        try:
            hoan_thien.gan(d, Floor(d, LEVEL))
            ok = say(False, f"căn hộ cải tạo, {name}: phải dừng và xin số đo")
        except ValueError as e:
            ok = say(word in str(e), f"căn hộ cải tạo, {name}: tờ trần dừng và xin số đo")
        try:  # the floor sheet does not wait on a ceiling measurement
            hoan_thien.ve_lat_san(Lenh(100), d, LEVEL, (0, 0))
            ok &= say(True, f"căn hộ cải tạo, {name}: tờ lát sàn vẫn vẽ")
        except ValueError as e:
            ok &= say(False, f"căn hộ cải tạo, {name}: tờ lát sàn không được dừng ({e})")
        passed += ok
        failed += not ok
    flat = cai_tao()
    with tempfile.TemporaryDirectory() as tmp:
        for name, d, lv in (("khách sạn", bnb, "L2"), ("căn hộ cải tạo", flat, LEVEL)):
            d["finishes"] = copy.deepcopy(ALL_USES)
            if d is flat:  # the WC's ceiling, measured on site
                d["finishes"]["rooms"] = [{"level": LEVEL, "room": "r4", "ceiling_height": 2500, "by": "user"}]
            d["drawings"] = [x for x in d["drawings"] if x["id"] == f"plan:{lv}"]
            f = Floor(d, lv)
            wet = [r["id"] for r in f.rooms if r["use"] == "wet"]
            for sheet, draw, fam in (("lát sàn", hoan_thien.ve_lat_san, "floor"), ("trần", hoan_thien.ve_tran, "ceiling")):
                L = Lenh(d["project"]["scale"])
                L.setup()
                todo, _ = draw(L, d, lv, (0, 0), f)
                out = pathlib.Path(tmp) / f"{name}-{fam}.dxf"
                code, _, err = run(L.cmds, out, cli=cli)
                ok = say(code == 0 and out.exists(), f"{name}, tờ {sheet} dựng qua CADCraft" + (f": {err[-300:]}" if code else ""))
                if ok:
                    msp = ezdxf.readfile(str(out)).modelspace()
                    drains = len(msp.query('CIRCLE[layer=="A-FLOR"]'))
                    if d is flat and fam == "floor":
                        ok &= say(drains == len(wet) and any("cải tạo" in t and "= 0" in t for t in todo)
                                  and any("phễu có sẵn thì đo" in t for t in todo),
                                  f"{name}: khu ướt không hạ cốt mà vẫn có phễu ({drains}), xin số đo phễu có sẵn")
                        ok &= say(len(msp.query('*[layer=="A-DEMO"]')) > 0, f"{name}: tường phá hiện trên nền")
                    if d is bnb and fam == "ceiling":
                        picks = [t for t in todo if "AI chọn" in t]
                        ok &= say(bool(wet) and any("khe rèm" in t for t in picks) and any("cửa thăm" in t for t in picks),
                                  f"{name}: dữ liệu trống thì dùng số AI chọn và nói ra ({len(picks)} dòng)")
                    checks = dxf_check.check(str(out), "X-AREA", "A-WALL", "AC1032")
                    if d is flat:
                        checks += plan_check.check(str(out), d)
                    fails = [r["title"] for r in checks if r["status"] == "fail"]
                    n = audit(cli, out)
                    ok &= say(not fails and n == 0, f"{name}, tờ {sheet}: không phép kiểm nào trượt, audit {n} lỗi"
                              + (f": {fails}" if fails else ""))
                passed += ok
                failed += not ok
        d = cai_tao()  # the WC's drain measured on site: drawn where it was measured, nothing asked
        d["finishes"] = copy.deepcopy(ALL_USES)
        wc = next(r for r in Floor(d, LEVEL).rooms if r["use"] == "wet")
        d["finishes"]["rooms"] = [{"level": LEVEL, "room": wc["id"], "ceiling_height": 2500,
                                   "drain": list(wc["at"]), "by": "user"}]
        L = Lenh(100)
        todo, _ = hoan_thien.ve_lat_san(L, d, LEVEL, (0, 0))
        ok = say(not any("phễu" in t and ("có sẵn thì đo" in t or "không có chỗ" in t) for t in todo),
                 "căn hộ cải tạo: phễu đã đo vẽ đúng chỗ đo, không xin lại")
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
    p3, f3 = part_three(cli)
    print(f"{p1 + p2 + p3} passed, {f1 + f2 + f3} failed")
    return 1 if f1 + f2 + f3 else 0


if __name__ == "__main__":
    sys.exit(main())
