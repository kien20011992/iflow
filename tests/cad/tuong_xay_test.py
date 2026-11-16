#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ezdxf>=1.3", "numpy"]
# ///
"""Test of the masonry wall step (plugins/cad/lib/tuong_xay.py) on the townhouse sample,
tests/cad/bang-so/pho-da-nang.json, which was never written for it.

1. Without CADCraft:
   - the chains inside the ground floor are the ones worked by hand from the table (below),
     each closed point to point;
   - a wall panel longer than the data's threshold for its thickness gets a cloud (the upper
     floor's front wall, 200 thick, 4.600 between its columns, a window not breaking it), a
     panel a door breaks does not (the ground floor's inner wall: 800 and 3.000);
   - 100 walls on a 3.600 storey get the note on a horizontal tie;
   - the B&B hotel, whose table and data give no wall material, stops and thieu.py asks it;
   - a flat under renovation with every wall kept hatches nothing and says so;
   - the step is hooked into the build (lib/dung.py), the data keys it declares exist, and the
     checker's layer for inner chains is the step's.
2. Through CADCraft: the ground floor builds; dxf_check.py fails nothing and its inner-chain
   check passes; both wall types have hatch lines and a legend row; CADCraft's audit counts no
   error.
Exit 77 (skipped) when cadcraft-cli is missing, once part 1 has passed.
Run: uv run tests/cad/tuong_xay_test.py
"""
import copy
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins/cad/lib"))
sys.path.insert(0, str(ROOT / "plugins/cad/scripts"))
sys.path.insert(0, str(ROOT / "tests/cad"))
sys.dont_write_bytecode = True
import ezdxf  # noqa: E402
import dung  # noqa: E402
import du_lieu  # noqa: E402
import dxf_check  # noqa: E402
import thieu  # noqa: E402
import tuong_xay  # noqa: E402
from chay import find_cli, run  # noqa: E402
from lenh import Lenh  # noqa: E402
from lib_build_test import audit  # noqa: E402

SKIP = 77
SAMPLE = ROOT / "tests/cad/bang-so/pho-da-nang.json"
# Worked by hand from the table's ground floor: outer walls 200 (faces at x 0/200 and 4800/5000,
# y 0/200 and 14800/15000), inner walls 100 centred on B (y 3950/4050), on C (y 7950/8050, from
# x 2900), the WC's two walls (y 12700/12800 from x 3200; x 3200/3300 from y 12700); the door
# o2 in wB at x 1000-1800, the WC door o4 in wWCy at x 3950-4650, the shop's shutter in wA at
# x 500-4500 (every vertical line through the WC crosses it, so that chain starts at wB). The WC
# wall's chain may stand on either side: inside the WC it starts at wWCx's face (3300); outside,
# nothing meets that face, so it starts at the wall's own end (3200). Each name: the axis and the
# chains it may be.
EXPECT = {
    "across the shop": ("x", [[0, 200, 4800, 5000]]),
    "across the WC": ("x", [[0, 200, 3200, 3300, 4800, 5000]]),
    "up through the WC": ("y", [[3950, 4050, 7950, 8050, 12700, 12800, 14800, 15000]]),
    "along wB": ("x", [[200, 1000, 1800, 4800]]),
    "along the WC wall": ("x", [[3300, 3950, 4650, 4800], [3200, 3950, 4650, 4800]]),
}


def table():
    return json.loads(SAMPLE.read_text(encoding="utf-8"))


def ve(d, level):
    L = Lenh(d["project"]["scale"])
    L.setup()
    todo, ext = tuong_xay.ve_tuong_xay(L, d, level, (0, 0))
    return L, todo, ext


def chains(L):
    """The inner chains drawn, as {(axis, line): sorted points}, read from the commands."""
    layer, rows = None, {}
    for c in L.cmds:
        cid, _, arg = c.partition(" ")
        if cid == "layer.current":
            layer = json.loads(arg)["name"]
        elif cid == "dimlinear" and layer == tuong_xay.DIMS:
            k = json.loads(arg)
            ax = "x" if k["rotation"] == 0 else "y"
            i = 0 if ax == "x" else 1
            rows.setdefault((ax, round(k["at"][1 - i])), []).append(tuple(sorted((k["p1"][i], k["p2"][i]))))
    out = {}
    for key, spans in rows.items():
        spans.sort()
        out[key] = ([spans[0][0]] + [b for _, b in spans], all(abs(b - a2) < 0.5 for (_, b), (a2, _) in zip(spans, spans[1:])))
    return out


def say(ok, what, got=None):
    print(f"{'ok  ' if ok else 'FAIL'} {what}" + ("" if ok else f": {got}"))
    return ok


def part_one():
    res = []
    d = table()
    L, todo, _ = ve(d, "L1")
    got = chains(L)
    for name, (axis, alts) in EXPECT.items():
        res.append(say(any(a == axis and [round(p) for p in v[0]] in alts for (a, _), v in got.items()),
                       f"tầng 1, chuỗi {name}: {' hay '.join(map(str, alts))}", sorted((k, [round(p) for p in v[0]]) for k, v in got.items())))
    res.append(say(all(closed for _, closed in got.values()), "mọi chuỗi trong nhà liền điểm nối điểm"))
    res.append(say(not any("tường wB" in t and "đoạn dài" in t for t in todo),
                   "tường wB tầng 1 bị cửa chia thành 800 và 3.000: không khoanh", todo))
    res.append(say(any("tường dày 100 cao quá 3.000 (tầng cao 3.600)" in t for t in todo),
                   "tường 100 trên tầng cao 3.600: ghi giằng ngang theo kết cấu", todo))
    L2, todo2, _ = ve(d, "L2")
    revs = sum(c.startswith("revcloud") for c in L2.cmds)
    res.append(say(any("tường wA dày 200: đoạn dài 4.600 quá 4.000" in t for t in todo2) and revs == 1
                   and not any("tường w1 " in t for t in todo2),
                   "tầng 2: tường mặt trước 4.600 giữa hai cột (cửa sổ không chia) bị khoanh, một đám mây; "
                   "tường bên tựa cột mỗi 4 m thì không", (revs, todo2)))
    hotel = json.loads((ROOT / "tests/cad/bang-so/bnb-ktdd5.json").read_text(encoding="utf-8"))
    try:
        ve(hotel, "L1")
        stopped = ""
    except ValueError as e:
        stopped = str(e)
    with tempfile.TemporaryDirectory() as tmp:
        hotel["sheets"] = [{"id": "A-201", "name": "MẶT BẰNG TƯỜNG XÂY TẦNG 1", "drawing": "masonry:L1"}]
        (pathlib.Path(tmp) / "params.json").write_text(json.dumps(hotel, ensure_ascii=False), encoding="utf-8")
        xin, quyet, bang = thieu.thieu(tmp)
    res.append(say("wall_material" in stopped and any("wall_material" in q for q in quyet),
                   "khách sạn chưa có vật liệu tường: tờ dừng, thieu.py hỏi wall_material trong đợt hỏi",
                   (stopped, quyet)))
    reno = table()
    reno["project"]["work"] = "renovation"
    for f in reno["floors"].values():
        for x in f.get("walls", []) + f.get("openings", []):
            x["phase"] = "existing"
    reno["structure"] = {"slab": {"value": 100, "by": "user"}, "beam": {"value": [200, 300], "by": "user"}}
    Lr, todo_r, _ = ve(reno, "L1")
    texts = " ".join(json.loads(c.partition(" ")[2])["text"] for c in Lr.cmds if c.startswith("mtext "))
    patt = 0
    layer = None
    for c in Lr.cmds:
        if c.startswith("layer.current"):
            layer = json.loads(c.partition(" ")[2])["name"]
        elif c.startswith("line") and layer == tuong_xay.PATT:
            patt += 1
    res.append(say(patt == 0 and "Tường có sẵn không tô" in texts and "không tô (có sẵn)" in texts,
                   "căn cải tạo giữ mọi tường: không tô tường nào, chú giải nói vậy", patt))
    # A wall type built new only upstairs is not listed on the ground floor as a wall that stands.
    up = table()
    up["types"]["walls"]["mong"] = {"thickness": 150, "material": "Gạch nhẹ", "by": "user"}
    up["floors"]["L2"]["walls"].append({"id": "wX", "type": "mong", "from": [["1", 1000], ["B", 1500]],
                                        "to": [["1", 1000], ["B", 2500]], "by": "user"})
    Lu, _, _ = ve(up, "L1")
    t1 = " ".join(json.loads(c.partition(" ")[2])["text"] for c in Lu.cmds if c.startswith("mtext "))
    Lu2, _, _ = ve(up, "L2")
    t2 = " ".join(json.loads(c.partition(" ")[2])["text"] for c in Lu2.cmds if c.startswith("mtext "))
    res.append(say("mong" not in t1.split() and "có sẵn" not in t1 and "Gạch nhẹ" in t2,
                   "loại tường chỉ xây ở tầng 2: bảng tầng 1 không ghi, bảng tầng 2 ghi vật liệu", t1[-300:]))
    # Every wall type has its own material: the round does not ask wall_material.
    hotel2 = json.loads((ROOT / "tests/cad/bang-so/bnb-ktdd5.json").read_text(encoding="utf-8"))
    for t in hotel2["types"]["walls"].values():
        t["material"] = "Gạch không nung"
    hotel2["sheets"] = [{"id": "A-201", "name": "MẶT BẰNG TƯỜNG XÂY TẦNG 1", "drawing": "masonry:L1"}]
    with tempfile.TemporaryDirectory() as tmp:
        (pathlib.Path(tmp) / "params.json").write_text(json.dumps(hotel2, ensure_ascii=False), encoding="utf-8")
        _, quyet2, _ = thieu.thieu(tmp)
    res.append(say(not any("wall_material" in q for q in quyet2),
                   "mọi loại tường có vật liệu riêng: đợt hỏi không hỏi wall_material", quyet2))
    res.append(say(not any("]×[" in t for t in todo) and any("masonry_stiffener" in t or "giằng" in t
                                                             for t in todo if t.startswith("mặc định")),
                   "dòng bàn giao của ngưỡng giằng đọc được", [t for t in todo if t.startswith("mặc định")]))
    keys = set(du_lieu.DATA["defaults"])
    res.append(say(set(tuong_xay.DOC["data"]) <= keys and dxf_check.INNER_DIMS == tuong_xay.DIMS
                   and "masonry" in dung.STEPS and "masonry" in thieu.STEP_DATA,
                   "khâu nối vào lệnh dựng và thieu.py; khoá dữ liệu có thật; layer chuỗi trong nhà khớp trình kiểm"))
    return sum(res), len(res) - sum(res)


def part_two(cli):
    res = []
    d = table()
    with tempfile.TemporaryDirectory() as tmp:
        L, todo, _ = ve(d, "L1")
        out = pathlib.Path(tmp) / "A-201.dxf"
        code, _, err = run(L.cmds, out, cli=cli)
        if not say(code == 0 and out.exists(), "tờ tường xây tầng 1 dựng qua CADCraft" + (f": {err[-300:]}" if code else "")):
            return 0, 1
        results = {r["id"]: r for r in dxf_check.check(str(out), "X-AREA", "A-WALL", "AC1032")}
        fails = [f"{r['title']}: {r['details'][:3]}" for r in results.values() if r["status"] == "fail"]
        res.append(say(not fails and results["inner_dims"]["status"] == "pass",
                       "dxf_check.py không phép nào trượt; mọi điểm đo của chuỗi trong nhà nằm trên mặt tường",
                       (fails, results["inner_dims"])))
        looks = {k: r["details"][:3] for k, r in results.items() if r["status"] == "warn"}
        print(f"     cần xem: {looks}" if looks else "     không phép nào cần xem")
        msp = ezdxf.readfile(str(out)).modelspace()
        patt = len(msp.query(f'LINE[layer=="{tuong_xay.PATT}"]'))
        legend = " ".join(e.plain_text() for e in msp.query('MTEXT[layer=="A-TEXT"]'))
        res.append(say(patt > 0 and all(w in legend for w in ("ext", "int", "nét chéo 45°", "nét chéo 135°", "gạch")),
                       f"hai loại tường có nét tô ({patt} nét) và dòng trong bảng loại tường", legend[:300]))
        n = audit(cli, out)
        res.append(say(n == 0, f"CADCraft audit {n} lỗi"))
    return sum(res), len(res) - sum(res)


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
