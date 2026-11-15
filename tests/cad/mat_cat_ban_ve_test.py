#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ezdxf>=1.3", "numpy"]
# ///
"""Test of a section built from the architect's own drawing (plugins/cad/lib/mat_cat.py,
`tu_ban_ve`; plugins/cad/scripts/doc_ban_ve.py, the stair flights on a cut, `--gop`, `so_sanh`),
on the dirty two-storey house of tests/cad/doc_ban_ve_test.py with a U stair added on the stair
layer and the level marks written on each plan; never on a file kept in the repo.

1. Without CADCraft:
   - the reader finds the stair's two flights on the cut: 8 tread lines each, 260 apart, 900 wide;
   - the same house as a number table: the section from the table and the section from the
     drawing meet the same walls (where and how thick, within 10 mm), the same door (the height
     the architect gave) and the same stair (two flights of 8 risers);
   - an opening on the cut without the architect's answer stops the sheet, naming where it is;
     a stair without its direction is left out and said so;
   - a cut past the walls' ends says, floor by floor, that it meets no wall;
   - `--gop` records the drawing in the table (key `doc`), takes each plan's level mark as its
     elevation with `by: drawing`, keeps the architect's own number where it differs and says so;
   - the same file read again after a change (wall C moved 200, a door added) prints both
     changes, and the section through wall C comes out different.
2. Through CADCraft, with the build command (plugins/cad/lib/dung.py): the section sheet builds
   from the drawing, and the build prints the stair checks for the stair read from it.

Exit 77 (skipped) when cadcraft-cli is missing, once part 1 has passed. Run:
uv run tests/cad/mat_cat_ban_ve_test.py
"""
import contextlib
import copy
import io
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests/cad"))
sys.path.insert(0, str(ROOT / "plugins/cad/lib"))
sys.path.insert(0, str(ROOT / "plugins/cad/scripts"))
sys.dont_write_bytecode = True
import ezdxf  # noqa: E402
import bang_so  # noqa: E402
import doc_ban_ve  # noqa: E402
import mat_cat  # noqa: E402
import params_check  # noqa: E402
from chay import find_cli  # noqa: E402
from doc_ban_ve_test import SHIFT, build  # noqa: E402
from lenh import Lenh  # noqa: E402

SKIP = 77
NAME = "ban-ve-a.dxf"
X_CUT = 2450  # through the first flight and through the door in wall B
FLIGHT = [(2000, 2900), (3000, 3900)]  # x of the two flights, 900 wide, 100 apart
TREADS = [700 + 260 * k for k in range(8)]  # y of the 8 tread lines of each flight
SECTION = {"name": "1-1", "look": "-x", "path": [[["1", X_CUT], ["A", -1000]], [["1", X_CUT], ["C", 1800]]], "by": "user"}
ANSWERS = {"openings": [{"level": lv, "at": 3600, "kind": "door", "height": 2200, "sill": 0, "by": "user"}
                        for lv in ("L1", "L2")],
           "stairs": [{"level": "L1", "at": 1610, "up": "+y", "first": "cut", "by": "user"}]}


def ve_nha(path, moved=False):
    """The house of doc_ban_ve_test.build, with a U stair on the ground floor (layer KT-THANG), a
    level mark on each plan (±0.000, +3.600), and, when `moved`, wall C of the ground floor 200
    further out and a second door in it."""
    build(path)
    doc = ezdxf.readfile(str(path))
    msp = doc.modelspace()
    doc.layers.add("KT-THANG")
    for x0, x1 in FLIGHT:
        for y in TREADS:
            msp.add_line((x0, y), (x1, y), dxfattribs={"layer": "KT-THANG"})
    for dx, mark in ((0, "±0.000"), (SHIFT, "+3.600")):
        msp.add_text(mark, height=250, dxfattribs={"layer": "KT-TEXT"}).set_placement((dx + 600, 1200))
    if moved:
        for e in msp.query("LINE[layer=='KT-TUONG']"):
            s, t = e.dxf.start, e.dxf.end
            if abs(s.y - t.y) < 1e-6 and round(s.y) in (7090, 7310) and max(s.x, t.x) < SHIFT / 2:
                e.dxf.start, e.dxf.end = (s.x, s.y + 200), (t.x, t.y + 200)
        msp.add_blockref("CUA-DI-900", (3000, 7400 + 55), dxfattribs={"layer": "KT-CUA"})
    doc.saveas(str(path))
    return path


def bang():
    """The same house as a number table, on the sample's project, structure and build-ups."""
    d = bang_so.load(ROOT / "tests/cad/bang-so/pho-da-nang.json")
    for k in ("site", "rules", "law_inputs"):
        d.pop(k, None)
    d["grid"] = {"x": {"1": 0, "2": 4200}, "y": {"A": 0, "B": 3600, "C": 7200}}
    d["levels"] = [{"name": "L1", "elevation": 0, "height": 3600, "kind": "ground", "by": "user"},
                   {"name": "L2", "elevation": 3600, "height": 3300, "kind": "typical", "by": "user"},
                   {"name": "Mai", "elevation": 6900, "height": 0, "kind": "roof", "by": "user"}]
    d["types"] = {"walls": {"T220": {"thickness": 220, "by": "user"}, "T110": {"thickness": 110, "by": "user"}},
                  "openings": {"D1": {"kind": "door", "width": 900, "height": 2200, "by": "user"}},
                  "stairs": {"TH": {"kind": "u_turn", "flight_width": 900, "tread": 260, "gap": 100, "by": "user"}}}
    walls = [{"id": "A", "type": "T220", "from": [["1", -110], ["A", 0]], "to": [["2", 110], ["A", 0]], "by": "user"},
             {"id": "C", "type": "T220", "from": [["1", -110], ["C", 0]], "to": [["2", 110], ["C", 0]], "by": "user"},
             {"id": "W1", "type": "T220", "from": [["1", 0], ["A", 0]], "to": [["1", 0], ["C", 0]], "by": "user"},
             {"id": "W2", "type": "T220", "from": [["2", 0], ["A", 0]], "to": [["2", 0], ["C", 0]], "by": "user"},
             {"id": "B", "type": "T110", "from": [["1", 110], ["B", 0]], "to": [["2", -110], ["B", 0]], "by": "user"}]
    door = [{"id": "D", "type": "D1", "wall": "B", "offset": 1540, "by": "user"}]
    stair = [{"id": "S1", "type": "TH", "start": [["1", 2000], ["A", 700]], "dir": "+y", "turn": "right",
              "up_to": "L2", "risers": 16, "flights": [8, 8], "by": "user"}]
    d["floors"] = {"L1": {"walls": walls, "openings": door, "stairs": stair},
                   "L2": {"walls": copy.deepcopy(walls), "openings": copy.deepcopy(door)}}
    d["sections"] = [copy.deepcopy(SECTION)]
    d["drawings"] = [{"id": "section:1-1", "origin": [0, 0]}]
    d["sheets"] = [{"id": "A-201", "name": "MẶT CẮT 1-1", "drawing": "section:1-1"}]
    return d


def tu_ban_ve(d, reading, answers=ANSWERS):
    """The table with the section taken from the drawing instead."""
    d = copy.deepcopy(d)
    d["floors"] = {}
    for k in ("walls", "openings", "stairs"):
        d["types"][k] = {}
    d["doc"] = {NAME: {"reading": "doc/x.json", "units": 1.0, "layers": {}, "floors": {}, "confirmed": True}}
    d["sections"] = [{**copy.deepcopy(SECTION), "from": NAME, **copy.deepcopy(answers)}]
    d["_ban_ve"] = {NAME: reading}
    return d


def profile(d):
    todo = []
    sec = d["sections"][0]
    if sec.get("from"):
        got = mat_cat.tu_ban_ve(d, sec, d["_ban_ve"][NAME], todo)
        if got is None:
            return None, todo
        d, floors = got
    else:
        floors = {lv["name"]: bang_so.Floor(d, lv["name"]) for lv in d["levels"]}
    return mat_cat.lat_cat(d, sec, floors, todo), todo


def tom(lat):
    """What two profiles must share: walls (level, s0, s1), openings (lo, hi), stairs."""
    walls = sorted((w["level"], round(w["s0"]), round(w["s1"]), tuple((o["lo"], o["hi"]) for o in w["openings"]))
                   for w in lat["walls"])
    stairs = sorted((s["level"], s["risers"], tuple(s["flights"])) for s in lat["stairs"])
    return walls, stairs


def gan(a, b):
    return len(a) == len(b) and all(x[0] == y[0] and abs(x[1] - y[1]) <= 10 and abs(x[2] - y[2]) <= 10 and x[3] == y[3]
                                    for x, y in zip(a, b))


def part_one(tmp):
    oks = []

    def say(ok, what, got=None):
        print(f"{'ok  ' if ok else 'FAIL'} {what}" + ("" if ok else f": {got}"))
        oks.append(ok)

    t = pathlib.Path(tmp)
    (t / "a").mkdir()
    (t / "b").mkdir()
    A = ve_nha(t / "a" / NAME)
    B = ve_nha(t / "b" / NAME, moved=True)
    ra, rb = doc_ban_ve.doc(A), doc_ban_ve.doc(B)
    cut = doc_ban_ve.lat_cat(ra, "L1", (X_CUT, -1000), (X_CUT, 9000))
    fl = cut["stairs"]
    say(len(fl) == 1 and fl[0]["lines"] == 8 and abs(fl[0]["tread"] - 260) <= 1 and fl[0]["side"] == [-450, 450]
        and fl[0]["beside"] and fl[0]["beside"]["lines"] == 8 and fl[0]["beside"]["side"] == [-1450, -550],
        "bộ đọc thấy hai vế thang trên đường cắt: mỗi vế 8 nét, cách 260, rộng 900", fl)

    d = bang()
    rep = params_check.check(d)
    say(not rep.errors, "bảng số của ngôi nhà qua trình kiểm", rep.errors[:3])
    lat_bang, _ = profile(d)
    db = tu_ban_ve(d, ra)
    rep = params_check.check({k: v for k, v in db.items() if k != "_ban_ve"})
    say(not rep.errors, "bảng số có mặt cắt lấy từ bản vẽ (doc, from, câu trả lời) qua trình kiểm", rep.errors[:3])
    lat_ve, todo = profile(db)
    a_, b_ = (tom(lat_bang), tom(lat_ve)) if lat_ve else ((), ())
    say(lat_ve is not None and gan(a_[0], b_[0]),
        "mặt cắt từ bảng số và từ bản vẽ: cùng tường (vị trí, bề dày) và cùng cửa ở tường B", (a_, b_, todo))
    say(lat_ve is not None and a_[1] == b_[1] == [("L1", 16, (8, 8))],
        "cùng thang: chữ U, hai vế 8 bậc, từ bản vẽ", (a_[1] if a_ else None, b_[1] if b_ else None))

    lat, todo = profile(tu_ban_ve(d, ra, {"stairs": ANSWERS["stairs"]}))
    say(lat is None and any("chưa vẽ" in x and "L1" in x and "sections[].openings" in x for x in todo),
        "ô cửa trên đường cắt chưa có câu trả lời: tờ dừng, nói ô cửa ở đâu", todo)
    lat, todo = profile(tu_ban_ve(d, ra, {"openings": ANSWERS["openings"]}))
    say(lat is not None and not lat["stairs"] and any("chưa vẽ: thang tầng L1" in x and "up" in x for x in todo),
        "thang chưa có chiều lên: bỏ khỏi tờ và nói ra", todo)
    far = tu_ban_ve(d, ra)
    far["sections"][0]["path"] = [[["2", 300], ["A", -1000]], [["2", 300], ["C", 1800]]]
    lat, todo = profile(far)
    say(sum("không qua bức tường nào ở tầng" in x for x in todo) == 2, "đường cắt ngoài đầu tường: nói từng tầng", todo)

    project = t / "du-an"
    project.mkdir()
    (project / "params.json").write_text(json.dumps({"schema": "cad-params/1", "levels": [
        {"name": "L2", "elevation": 3300, "height": 3300, "kind": "typical", "by": "user"}]}), encoding="utf-8")
    lines = doc_ban_ve.gop(ra, project)
    p = json.loads((project / "params.json").read_text(encoding="utf-8"))
    lv = {x["name"]: x for x in p["levels"]}
    say(p["doc"][NAME]["reading"] == f"doc/{ra['source']['sha256'][:12]}.json" and lv["L1"]["elevation"] == 0
        and lv["L1"]["by"] == "drawing" and lv["L2"]["elevation"] == 3300 and lv["L1"]["height"] == 3300
        and any("giữ số KTS" in x and "3600" in x for x in lines) and "_O" in p["grid"]["x"] and p["grid"]["y"]["C"] == 7200,
        "--gop ghi bản vẽ vào doc, cốt tầng 1 theo bản vẽ, giữ cốt tầng 2 KTS đã cho và nói chỗ lệch", (lines, p.get("levels")))
    doc_ban_ve.save(ra, project / "doc")
    lines = doc_ban_ve.gop(rb, project)
    say(any("dời +200 mm" in x and "trục C" in x for x in lines) and any("thêm cửa" in x and "trục C" in x for x in lines),
        "đọc lại bản sửa: in tường trục C dời 200 và cửa mới", lines)
    p["doc"][NAME]["confirmed"] = True  # confirmed once: a version asking nothing new stays confirmed, one that does not
    (project / "params.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
    doc_ban_ve.gop(ra, project)
    still = json.loads((project / "params.json").read_text(encoding="utf-8"))["doc"][NAME]["confirmed"]
    rc = copy.deepcopy(rb)
    rc["source"]["sha256"] = "c" * 64
    rc["unknown_layers"] = rc["unknown_layers"] + ["LAYER-MOI"]
    doc_ban_ve.gop(rc, project)
    again = json.loads((project / "params.json").read_text(encoding="utf-8"))["doc"][NAME]["confirmed"]
    say(still and not again, "bản sửa có layer mới chưa rõ vai trò: phải xác nhận lại cách đọc", (still, again))

    (t / "du-an-2").mkdir()
    (t / "du-an-2" / "params.json").write_text(json.dumps({"schema": "cad-params/1", "levels": [
        {"name": "L1", "elevation": 0, "height": 3300, "kind": "ground", "by": "user"},
        {"name": "L2", "elevation": 3300, "height": 3000, "kind": "typical", "by": "model"}]}), encoding="utf-8")
    lines = doc_ban_ve.gop(ra, t / "du-an-2")
    lv = {x["name"]: x for x in json.loads((t / "du-an-2" / "params.json").read_text(encoding="utf-8"))["levels"]}
    say(lv["L2"]["elevation"] == 3300 and any("giữ số KTS" in x and "L2" in x for x in lines),
        "KTS đã cho tầng 1 cao 3300, bản vẽ ghi tầng 2 ở +3.600: giữ chuỗi cao độ của KTS, nói chỗ lệch", (lines, lv))
    bad = tu_ban_ve(d, ra)
    bad["sections"][0]["path"] = [[["D", 0], ["A", -1000]], [["D", 0], ["C", 1800]]]
    lat, todo = profile(bad)
    say(lat is None and any("trục D" in x and "không có trục đó" in x for x in todo),
        "đường cắt gọi trục bản vẽ không có: nói ra, không ngã", todo)
    ro = copy.deepcopy(ra)
    for f in ro["floors"]:
        f["grid"]["y"]["O"] = 16800  # a real grid line named O
    lat_o, _ = profile(tu_ban_ve(d, ro))
    say(lat_o is not None and tom(lat_o) == tom(lat_ve), "bản vẽ có trục thật tên O: gốc bản đọc không lẫn với nó",
        tom(lat_o) if lat_o else None)
    import dung
    prints = []
    for r in (ra, rb):
        L = Lenh(d["project"]["scale"])
        mat_cat.mat_cat(L, tu_ban_ve(d, r), tu_ban_ve(d, r)["sections"][0], (0, 0))
        prints.append(dung.content_fingerprint(L.cmds))
    say(prints[0] != prints[1], "tờ cắt qua tường C ra khác khi bản vẽ đổi", prints)
    return oks


def part_two(tmp):
    import dung
    folder = pathlib.Path(tmp) / "mat-cat-ban-ve"
    folder.mkdir()
    A = ve_nha(pathlib.Path(tmp) / NAME)
    d = bang()
    d["floors"] = {}
    for k in ("walls", "openings", "stairs"):
        d["types"][k] = {}
    d["sections"] = [{**copy.deepcopy(SECTION), "from": NAME, **copy.deepcopy(ANSWERS)}]
    (folder / "params.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    with contextlib.redirect_stdout(io.StringIO()):
        code_gop = doc_ban_ve.main([str(A), "--gop", str(folder)])
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = dung.main(["dung", str(folder), "--date", "2026-11-15"])
    text = out.getvalue()
    ok = code_gop in (0, 1) and code == 0 and (folder / "to" / "A-201.dxf").exists()
    print(f"{'ok  ' if ok else 'FAIL'} tờ mặt cắt dựng qua CADCraft từ bản vẽ"
          + ("" if ok else f": {code_gop}, {code}\n{text[-1500:]}"))
    ok2 = "thang đọc từ bản vẽ" in text and "KIỂM" in text
    print(f"{'ok  ' if ok2 else 'FAIL'} lệnh dựng kiểm thang đọc từ bản vẽ" + ("" if ok2 else f":\n{text[-1500:]}"))
    return [ok, ok2]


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
