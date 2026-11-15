#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ezdxf>=1.3"]
# ///
"""Test of the section step (plugins/cad/lib/mat_cat.py) on a number table that
holds only what a section needs: the townhouse of tests/cad/bang-so/pho-da-nang.json
without its plot, two door types without heights (no cut passes their doors), and
two sections, the long one of the sample and a cross one through the stair.

1. Without CADCraft:
   - the cross section draws both flights it cuts across, at the flight's width,
     instead of leaving the stair out;
   - risers given per flight put the landing where the table says (9 of 23);
     a stair without risers is split from the storey height by the target riser
     of the data (170 for a new house: 3600 makes 22), marked as chosen by the model, never 18;
   - an `assemblies` table comes out as a legend with every code and layer and a
     tag for each coded floor; without one the sheet says it has none;
   - a strip footing from the data is not drawn, a label names who draws it; one
     given by the structural engineer is drawn to its depth;
   - a door on the cut without its height stops the section, naming the door type;
   - every level mark has its storey's name; the detailed vertical chain closes to
     the full height; no line has two equal ends (the lot as wide as the house);
   - the two always-missing items are listed under "chưa vẽ"; the note marks the
     structure the model chose with "*";
   - the checker's own list of what a section needs agrees with mat_cat.DOC.
2. Through CADCraft, with the build command (plugins/cad/lib/dung.py): both section
   sheets build from the section-only table, with no plot, and the build prints the
   stair and room-height checks from the data.

Exit 77 (skipped) when cadcraft-cli is missing, once part 1 has passed. Run:
uv run tests/cad/mat_cat_test.py
"""
import contextlib
import copy
import io
import json
import math
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins/cad/lib"))
sys.path.insert(0, str(ROOT / "plugins/cad/scripts"))
sys.dont_write_bytecode = True
import bang_so  # noqa: E402
import mat_cat  # noqa: E402
import params_check  # noqa: E402
from chay import find_cli  # noqa: E402
from lenh import Lenh  # noqa: E402

SKIP = 77
TABLE = ROOT / "tests/cad/bang-so/pho-da-nang.json"
Y_CROSS = 4050 + 3 * 260 + 130  # mid-tread of the first flight's fourth step
CROSS = {"name": "2-2", "look": "+y", "path": [[["1", -500], ["B", Y_CROSS - 4000]], [["2", 500], ["B", Y_CROSS - 4000]]],
         "by": "user"}
ASSEMBLIES = {
    "S1": {"what": "Sàn tầng", "layers": [{"material": "Gạch granite 800x800", "thickness": 20},
                                          {"material": "Vữa lát mác 75", "thickness": 20},
                                          {"material": "Sàn BTCT theo kết cấu", "thickness": None},
                                          {"material": "Trần thạch cao khung chìm", "thickness": 9}],
           "by": "user"},
    "SW": {"what": "Sàn vệ sinh", "layers": [{"material": "Gạch chống trơn 300x600", "thickness": 10},
                                             {"material": "Vữa tạo dốc", "thickness": 30},
                                             {"material": "Chống thấm vén tường 300", "thickness": 2},
                                             {"material": "Sàn BTCT theo kết cấu", "thickness": None}],
           "by": "user"},
    "M1": {"what": "Mái bằng", "layers": [{"material": "Gạch lá nem 400x400", "thickness": 20},
                                          {"material": "Vữa tạo dốc 1%, mỏng nhất 30", "thickness": 30},
                                          {"material": "Sàn BTCT theo kết cấu", "thickness": None}],
           "by": "user"},
}


def section_only():
    """The townhouse with only what its two sections need."""
    d = bang_so.load(TABLE)
    del d["site"]
    d["sections"].append(copy.deepcopy(CROSS))
    d["drawings"] = [{"id": "section:1-1", "origin": [0, 0]}, {"id": "section:2-2", "origin": [30000, 0]}]
    d["sheets"] = [{"id": "A-201", "name": "MẶT CẮT 1-1", "drawing": "section:1-1"},
                   {"id": "A-202", "name": "MẶT CẮT 2-2", "drawing": "section:2-2"}]
    for k in ("P1", "P2"):  # their doors are off both cuts
        del d["types"]["openings"][k]["height"]
    return d


def sec(d, name):
    return next(s for s in d["sections"] if s["name"] == name)


def commands(cmds):
    for c in cmds:
        cid, _, body = c.partition(" ")
        yield cid, json.loads(body)


def draw(d, name):
    L = Lenh(d["project"]["scale"])
    todo, ext = mat_cat.mat_cat(L, d, sec(d, name), (0, 0))
    return L, todo, ext


def texts(L):
    return [c["text"] for cid, c in commands(L.cmds) if cid == "mtext"]


def hatched(L, layer="S-CUTS"):
    """The polygons filled solid on a layer."""
    out, cur, last = [], None, None
    for cid, c in commands(L.cmds):
        if cid == "layer.current":
            cur = c["name"]
        elif cid == "pline":
            last = (cur, c["vertices"])
        elif cid == "hatch" and c.get("pattern") == "SOLID" and last and last[0] == layer:
            out.append(last[1])
    return out


def low(L):
    return min(p[1] for cid, c in commands(L.cmds) if cid == "pline" for p in c["vertices"])


def part_one():
    oks = []

    def say(ok, what, got=None):
        print(f"{'ok  ' if ok else 'FAIL'} {what}" + ("" if ok else f": {got}"))
        oks.append(ok)

    d = section_only()
    rep = params_check.check(d)
    say(not rep.errors, "bảng số chỉ đủ cho mặt cắt qua trình kiểm", rep.errors)

    # The cross section cuts both flights across: each shows as a solid as wide as the flight.
    L, todo, ext = draw(d, "2-2")
    fw = d["types"]["stairs"]["T1"]["flight_width"]
    wide = [p for p in hatched(L) if abs((max(q[0] for q in p) - min(q[0] for q in p)) - fw) < 1
            and 0 < min(q[1] for q in p) < 3600]
    say(ext is not None and len(wide) >= 2 and not any("cắt ngang vế" in t for t in todo),
        "mặt cắt ngang vế: vẽ hai vế bị cắt, rộng bằng vế", (len(wide), todo))

    # Risers per flight: 23 risers split 9 + 14 put the landing at 9 risers up.
    d2 = section_only()
    for f in d2["floors"].values():
        for st in f.get("stairs", []):
            st.update(risers=23, flights=[9, 14])
    lat = mat_cat.lat_cat(d2, sec(d2, "1-1"), {lv["name"]: bang_so.Floor(d2, lv["name"]) for lv in d2["levels"]}, [])
    s1 = next(s for s in lat["stairs"] if s["level"] == "L1")
    say(s1["landing_z"] and abs(s1["landing_z"][0] - 9 * 3600 / 23) < 0.5,
        "số bậc từng vế 9 + 14: chiếu nghỉ ở cao 9 cổ bậc", s1)

    # A stair without risers: the storey over the target riser, rounded up, marked as the model's.
    d3 = section_only()
    for f in d3["floors"].values():
        for st in f.get("stairs", []):
            st.pop("risers", None)
    fl = bang_so.Floor(d3, "L1")
    st = fl.stairs[0]
    want = math.ceil(3600 / mat_cat.du_lieu.lay(d3, "riser_target"))  # the data's target riser for a new house
    _, todo3, _ = draw(d3, "1-1")
    say(st["risers"] == want and st["risers_by"] == "model" and any(f"{want} bậc" in t and "*" in t for t in todo3),
        f"thang thiếu số bậc: chia {want} bậc theo cổ bậc mục tiêu, ghi AI chọn, không lấy 18",
        (st.get("risers"), st.get("risers_by"), todo3))

    # Flights without their total: the total is their sum. A stair with no storey above (up_to "next"
    # on the top level) is left out with a line saying why, and stops nothing.
    d10 = section_only()
    for f in d10["floors"].values():
        for st in f.get("stairs", []):
            st.pop("risers")
            st["flights"] = [9, 11]
    d10["floors"]["Mai"] = {"stairs": [{"id": "tm", "type": "T1", "start": [["2", -200], ["B", 50]], "dir": "+y",
                                        "up_to": "next", "by": "user"}]}
    fl = bang_so.Floor(d10, "L1").stairs[0]
    L10, todo10, ext10 = draw(d10, "1-1")
    say(fl["risers"] == 20 and fl["risers_by"] == "user" and ext10 is not None
        and any("tm" in t and "tầng trên" in t for t in todo10),
        "chỉ có số bậc từng vế: tổng là tổng các vế; thang không có tầng trên được bỏ và nói ra",
        (fl.get("risers"), fl.get("risers_by"), todo10))

    # Assemblies: a legend with every code and layer, a tag for each coded floor; none: said so.
    d4 = section_only()
    d4["assemblies"] = copy.deepcopy(ASSEMBLIES)
    for lv in d4["levels"]:
        lv["assembly"] = "M1" if lv["kind"] == "roof" else "S1"
    next(r for r in d4["floors"]["L1"]["rooms"] if r["id"] == "r4")["assembly"] = "SW"
    L4, todo4, _ = draw(d4, "1-1")
    t4 = texts(L4)
    layers = [x["material"] for a in ASSEMBLIES.values() for x in a["layers"]]
    say(any("BẢNG CẤU TẠO" in t for t in t4) and all(any(m in t for t in t4) for m in layers)
        and sum(t == "S1" for t in t4) >= 2 and "M1" in t4,
        "bảng cấu tạo đủ mã và lớp, vòng mã chỉ vào từng sàn", [t for t in t4 if len(t) < 4])
    _, todo0, _ = draw(section_only(), "1-1")
    say(any("chưa có bảng cấu tạo" in t for t in todo0), "không có assemblies: tờ nói chưa có bảng cấu tạo", todo0)

    # Foundations: from the data, not drawn but labelled; from the structural engineer, drawn to depth.
    L5, todo5, _ = draw(section_only(), "1-1")
    ground = -300
    say(low(L5) >= ground - 100 - 400 - 1 and "MÓNG BĂNG: THEO HỒ SƠ KẾT CẤU" in texts(L5),
        "móng băng lấy từ dữ liệu: không vẽ móng, có nhãn bên kết cấu", low(L5))
    d6 = section_only()
    for k, v in (("foundation", "strip"), ("footing_depth", 1500), ("footing_width", 800)):
        d6["structure"][k] = {"value": v, "by": "discipline", "discipline": "kết cấu"}
    L6, todo6, _ = draw(d6, "1-1")
    say(low(L6) <= 0 - 1500 and any("cao độ sân" in t for t in todo6),  # no plot: the ground at ±0.000, said so
        "móng băng bên kết cấu đưa: vẽ xuống đúng bề sâu", (low(L6), todo6))

    # A door on the cut without its height: no section, and the door type named.
    d7 = section_only()
    del d7["types"]["openings"]["P3"]["height"]
    _, todo7, ext7 = draw(d7, "1-1")
    say(ext7 is None and any("P3" in t for t in todo7), "cửa trên đường cắt thiếu cao: không dựng, nêu P3", todo7)

    # Level marks carry the storey's name.
    L8, todo8, _ = draw(section_only(), "1-1")
    t8 = texts(L8)
    say(any("TẦNG 2" in t for t in t8) and any("TẦNG 1" in t for t in t8), "cao độ kèm tên tầng",
        [t for t in t8 if "TẦNG" in t])

    # Three vertical chains: detailed, storeys, total; the detailed one has more parts and the same total.
    cols = {}
    for cid, c in commands(L8.cmds):
        if cid == "dimlinear" and c["rotation"] == 90:
            cols.setdefault(round(c["at"][0]), []).append(abs(c["p2"][1] - c["p1"][1]))
    chains = sorted(cols.items(), reverse=True)  # nearest the building first (the building is to the right)
    sums = [round(sum(v)) for _, v in chains]
    say(len(chains) == 3 and len(chains[0][1]) > len(chains[1][1]) and len(set(sums)) == 1,
        "chuỗi đứng chi tiết khép về cùng tổng với chuỗi tầng", [(k, len(v), round(sum(v))) for k, v in chains])

    # The lot as wide as the house: no line drawn from a point to itself.
    full = bang_so.load(TABLE)
    full["sections"].append(copy.deepcopy(CROSS))
    L9, _, _ = draw(full, "2-2")
    zero = [c for cid, c in commands(L9.cmds) if cid == "line" and c["points"][0] == c["points"][1]]
    say(not zero, "mặt cắt ngang qua nhà phủ kín lô: không có nét dài 0", zero[:2])

    # The always-missing items, and the note's mark for what the model chose.
    say(any(t.startswith("chưa vẽ: phần nhìn thấy phía sau nhát cắt") for t in todo8)
        and any(t.startswith("chưa vẽ: kích thước ngang chi tiết") for t in todo8),
        "danh sách chưa vẽ có hai mục luôn có", todo8)
    note = [t for t in t8 if t.startswith("Sàn ")]
    say(note and "*" in note[0] and any("Số có dấu *" in t for t in t8), "ghi chú kết cấu đánh dấu số AI chọn", note)

    # The checker keeps its own list of what a section needs; it agrees with the step's own.
    needs = set(params_check.NEEDS["section"])
    say(needs == {k for k in ("site", "opening_sizes") if k in mat_cat.DOC["table"]},
        "trình kiểm và mat_cat.DOC cùng nói mặt cắt cần gì", (needs, mat_cat.DOC["table"]))
    return oks


def part_two(tmp):
    import dung
    oks = []
    folder = pathlib.Path(tmp) / "mat-cat"
    folder.mkdir()
    (folder / "params.json").write_text(json.dumps(section_only(), ensure_ascii=False, indent=1), encoding="utf-8")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = dung.main(["dung", str(folder), "--date", "2026-11-15"])
    text = out.getvalue()
    files = sorted(p.name for p in (folder / "to").glob("*.dxf")) if (folder / "to").exists() else []
    ok = code == 0 and files == ["A-201.dxf", "A-202.dxf"]
    print(f"{'ok  ' if ok else 'FAIL'} hai tờ mặt cắt dựng qua CADCraft từ bảng số không có khu đất" +
          ("" if ok else f": mã {code}, {files}\n{text[-1500:]}"))
    oks.append(ok)
    ok = "KIỂM" in text and "Thang" in text and "Chiều cao phòng" in text
    print(f"{'ok  ' if ok else 'FAIL'} lệnh dựng in phép kiểm thang và chiều cao phòng theo dữ liệu" +
          ("" if ok else f":\n{text[-1500:]}"))
    oks.append(ok)
    return oks


def main():
    oks = part_one()
    if not find_cli():
        print(f"skipped: cadcraft-cli không có trên máy ({sum(oks)} passed, {len(oks) - sum(oks)} failed)")
        return 1 if not all(oks) else SKIP
    with tempfile.TemporaryDirectory() as tmp:
        oks += part_two(tmp)
    print(f"{sum(oks)} passed, {len(oks) - sum(oks)} failed")
    return 0 if all(oks) else 1


if __name__ == "__main__":
    sys.exit(main())
