#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ezdxf>=1.3"]
# ///
"""Self-test of plugins/cad/scripts/luat_check.py: the small two-storey house of
plan_check_selftest.py, its upper floor turned into one flat (a cluster of
kind "unit"), drawn here with ezdxf. The sound pair passes every law check;
each planted defect makes its own check fail, or ask for a look when the rule
or the inputs are not firm enough to fail.

Run: uv run tests/cad/luat_check_selftest.py
"""
import copy
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests/cad"))
sys.path.insert(0, str(ROOT / "plugins/cad/scripts"))
sys.dont_write_bytecode = True  # leave no __pycache__ inside the skill
import params_check  # noqa: E402
from luat_check import Law, check, check_data, hotel_one_exit, lifts_needed, rules_errors, travel_limits  # noqa: E402
from plan_check_selftest import P, R, build, outlines, table, with_by  # noqa: E402

RULES = json.loads((ROOT / "plugins/cad/assets/luat/vn.json").read_text(encoding="utf-8"))
INPUTS = {"fire_resistance": "II", "s_class": "S0", "fire_height_mm": 7000, "people_per_floor": 20,
          "area_kind": "new", "road_area_level_or_above": False, "submit_date": "2026-11-13"}


def flat_table():
    """The upper floor's two bedrooms become one flat placed on L2."""
    d = table()
    d["project"]["type"] = "apartment_building"
    d["site"]["outline"] = [[-2000, -2000], [8000, -2000], [8000, 10000], [-2000, 10000]]
    rooms = [r for r in d["floors"]["L2"]["rooms"] if r["id"] in ("ngu1", "ngu2")]
    d["floors"]["L2"]["rooms"] = [r for r in d["floors"]["L2"]["rooms"] if r["id"] not in ("ngu1", "ngu2")]
    d["clusters"]["can"] = {"kind": "unit", "unit_type": "2N", "grid": copy.deepcopy(d["grid"]), "rooms": rooms}
    d["floors"]["L2"]["placements"].append({"cluster": "can", "at": P("1", 0, "A", 0)})
    d["floors"]["L1"]["parking"] = [
        {"id": "oto", "vehicle": "car", "count": 1, "from": P("1", -2000, "A", -3000), "to": P("1", 1000, "A", -200)},
        {"id": "xm", "vehicle": "motorbike", "count": 4, "from": P("2", 0, "A", -3000), "to": P("3", 0, "A", -200)}]
    d["law_inputs"] = {k: {"value": v, "by": "model"} for k, v in INPUTS.items()}
    # 3000 storeys: a 200 beam and no service gap leave 2700 under a flat ceiling, 2400 in a WC
    d["structure"] = {"slab": {"value": 100, "by": "user"}, "beam": {"value": [200, 200], "by": "user"}}
    d["defaults"] = {"ceiling_service_gap": {"value": 0, "by": "user"}}
    return with_by(d)


def run(d, o, tmp, name, rules=RULES):
    rep = params_check.check(with_by(d))  # a planted object is hand-written too
    assert not rep.errors, f"{name}: the test table is not valid: {rep.errors}"
    path = str(pathlib.Path(tmp) / f"{name}.dxf")
    build(d, o, path)
    return {r["id"]: r for r in check(path, d, rules)}


def small_bedroom(d, o):
    o["L2"]["ngu2"] = R(200, 4050, 2330, 7800)  # 7.99 m²
    return d, o, "bedroom_area_min", "fail"


def small_flat(d, o):
    o["L2"]["ngu1"] = R(200, 200, 3000, 3950)  # the flat drops to about 20.8 m²
    return d, o, "unit_area_min", "fail"


def narrow_stair(d, o):
    d["types"]["stairs"]["T"]["flight_width"] = 800  # 20 people a floor: 900 applies
    return d, o, "stairs_law", "fail"


def short_tread(d, o):
    d["types"]["stairs"]["T"]["tread"] = 220
    return d, o, "stairs_law", "fail"


def narrow_stair_no_inputs(d, o):
    d["types"]["stairs"]["T"]["flight_width"] = 800  # 700 might apply: unknown without the inputs
    for k in ("fire_height_mm", "people_per_floor"):
        d["law_inputs"].pop(k)
    return d, o, "stairs_law", "warn"


def hotel_one_stair(d, o):
    d["project"]["type"] = "hotel"
    d["clusters"]["can"]["kind"] = "room"
    d["law_inputs"]["people_per_floor"]["value"] = 25  # over the 20 that 3.2.6.2 a allows with one exit
    return d, o, "exits_count", "fail"


def hotel_one_stair_small(d, o):
    hotel_one_stair(d, o)
    d["law_inputs"]["people_per_floor"]["value"] = 12  # 7 m high, 48 m², 12 people: one exit is allowed
    return d, o, "exits_count", "pass"


def crowded_stair(d, o):
    d["types"]["stairs"]["T"]["flight_width"] = 1000
    d["law_inputs"]["people_per_floor"]["value"] = 250  # a floor over 200 people needs 1.2 m flights
    return d, o, "stairs_law", "fail"


def small_house_tread(d, o):
    d["project"]["type"] = "house"  # 2 storeys, 7 m, 300 m³: QCVN 06 does not govern it
    d["law_inputs"]["volume_m3"] = {"value": 300, "by": "model"}
    d["types"]["stairs"]["T"]["tread"] = 220
    return d, o, "stairs_law", "warn"


def flat_without_outline(d, o):
    del o["L2"]["ngu1"]  # the flat's area cannot be added up: a look, not a failure
    return d, o, "unit_area_min", "warn"


def upper_floor_not_drawn(d, o):
    d["drawings"] = [x for x in d["drawings"] if x["id"] != "plan:L2"]  # the flat's floor has no plan
    return d, o, "services", "warn"


def too_dense(d, o):
    d["site"]["outline"] = [[0, 0], [6000, 0], [6000, 9000], [0, 9000]]  # 54 m² plot, 48 m² built: 89 % > 75 %
    return d, o, "plot", "fail"


def too_dense_hotel(d, o):
    too_dense(d, o)
    d["project"]["type"] = "hotel"  # the hotel table is a reading, not the text: a look, not a failure
    d["clusters"]["can"]["kind"] = "room"
    d["floors"]["L1"]["stairs"].append({"id": "t2", "type": "T", "start": P("1", 400, "B", 400), "dir": "+x",
                                        "up_to": "L2", "risers": 18})
    return d, o, "plot", "warn"


def renovation_without_plot(d, o):
    d["project"]["work"] = "renovation"  # the plot is left out: the three plot rules say they went unchecked
    del d["site"]
    for f in d["floors"].values():
        for x in f.get("walls", []) + f.get("openings", []):
            x["phase"] = "existing"
    return d, o, "plot", "skip"


def no_parking(d, o):
    d["floors"]["L1"]["parking"] = []
    return d, o, "services", "fail"


DEFECTS = [small_bedroom, small_flat, narrow_stair, short_tread, narrow_stair_no_inputs, hotel_one_stair,
           hotel_one_stair_small, crowded_stair, small_house_tread, flat_without_outline, upper_floor_not_drawn,
           too_dense, too_dense_hotel, renovation_without_plot, no_parking]


def house_table():
    """The two-storey house itself: QCVN 06 does not govern it, QCXDVN 05 only recommends."""
    d = flat_table()
    d["project"]["type"] = "house"
    d["clusters"]["can"]["kind"] = "other"
    d["law_inputs"]["volume_m3"] = {"value": 300, "by": "model"}
    return d


def data_status(d, key):
    got = {r["id"]: r for r in check_data(d, RULES)}
    return got.get(key, {}).get("status"), got.get(key, {}).get("details", [])


def ceiling(d, level, room, mm):
    d["finishes"] = {"floor": {}, "ceiling": {}, "rooms": [{"level": level, "rooms": [room], "ceiling_height": mm,
                                                             "by": "user"}]}
    return d


def data_checks(expect):
    """The checks that need no drawing: stairs and room heights, from the table and the numbers the
    build works out (`derived`)."""
    d = house_table()
    d["types"]["stairs"]["T"]["tread"] = 240  # TCVN 13967 and QCXDVN 05 ask 250; neither binds a house
    status, details = data_status(d, "stairs_law")
    expect(status == "warn" and any("TCVN 13967" in x for x in details) and any("tự nguyện" in x for x in details),
           "nhà riêng lẻ mặt bậc 240: chỉ cần xem, nói TCVN 13967 tự nguyện", (status, details))
    d["law_inputs"]["standards"] = {"value": ["TCVN 1", "TCVN"], "by": "user"}
    status, _ = data_status(d, "stairs_law")
    expect(status == "warn", "viện dẫn 'TCVN 1' hay 'TCVN' không phải viện dẫn TCVN 13967", status)
    for cited in ("TCVN 13967:2024", "TCVN 13967"):
        d["law_inputs"]["standards"] = {"value": [cited], "by": "user"}
        status, details = data_status(d, "stairs_law")
        expect(status == "fail", f"hợp đồng viện dẫn {cited!r}: mặt bậc 240 rớt", (status, details))
    d = flat_table()
    d["floors"]["L1"]["stairs"][0]["risers"] = 15  # 3000 / 15 = 200: under QCVN 06's 220, over QCXDVN 05's 190
    status, details = data_status(d, "stairs_law")
    expect(status == "fail" and any("QCXDVN 05" in x and "200" in x for x in details)
           and any("đề nghị 16 bậc" in x for x in details),
           "chung cư cổ bậc 200: rớt theo QCXDVN 05, kèm đề nghị số bậc", (status, details))
    d = flat_table()
    d["types"]["stairs"]["T"]["tread"] = 400  # 2 x 167 + 400 = 733 > 700
    status, details = data_status(d, "stairs_law")
    expect(status == "fail" and any("2H + B" in x for x in details), "chung cư 2H + B 733: rớt", (status, details))
    d = flat_table()
    d["types"]["stairs"]["T"]["tread"] = 220
    _, on_route = data_status(d, "stairs_law")
    d["floors"]["L1"]["stairs"][0]["escape"] = False
    _, off_route = data_status(d, "stairs_law")
    expect(any("q06-mat-bac" in x for x in on_route) and not any("q06-mat-bac" in x for x in off_route)
           and any("QCXDVN 05" in x for x in off_route),
           "thang không thoát nạn: bỏ dòng QCVN 06, vẫn theo QCXDVN 05", (on_route, off_route))
    status, details = data_status(ceiling(flat_table(), "L1", "khach", 2500), "room_height")
    expect(status == "fail" and any("khach" in x and "2500" in x for x in details),
           "chung cư phòng ở cao 2500: rớt theo QCVN 04", (status, details))
    status, _ = data_status(ceiling(house_table(), "L1", "khach", 2500), "room_height")
    expect(status == "warn", "nhà riêng lẻ phòng cao 2500: chỉ cần xem (TCVN 13967 tự nguyện)", status)
    d = flat_table()
    d["defaults"]["ceiling_service_gap"]["value"] = 300  # 3000 - 100 - 200 - 300 = 2400 under the ceiling
    status, details = data_status(d, "room_height")
    expect(status == "fail" and any("2400" in x and "tính từ cao tầng" in x for x in details),
           "trần tính từ cao tầng, sàn, dầm, khe kỹ thuật: 2400 rớt ở chung cư", (status, details))
    d = flat_table()
    d["project"]["work"] = "renovation"
    del d["structure"]  # an existing slab not measured: no ceiling to work out, said so
    status, details = data_status(d, "room_height")
    expect(status == "skip" and any("phải đo" in x for x in details),
           "cải tạo chưa đo sàn: phép chiều cao phòng bỏ qua, nói vì sao", (status, details))
    d = flat_table()
    d["floors"]["L1"]["stairs"][0].pop("risers")
    status, details = data_status(d, "stairs_law")
    expect(status == "pass" and not any("thiếu số bậc" in x for x in details),
           "thang thiếu số bậc: trình kiểm tự chia theo riser_target rồi kiểm", (status, details))


def main():
    passed, failed = [], []

    def expect(ok, what, got=None):
        print(f"{'ok  ' if ok else 'FAIL'} {what}" + ("" if ok else f": {got}"))
        (passed if ok else failed).append(what)

    with tempfile.TemporaryDirectory() as tmp:
        sound = run(flat_table(), outlines(), tmp, "sound")
        off = {k: r["details"] for k, r in sound.items() if r["status"] not in ("pass", "skip") and k != "local"}
        expect(not off and sound["local"]["status"] == "warn",
               "bản đúng đạt mọi phép, chỉ còn luật địa phương cần xem", off)
        for plant in DEFECTS:
            d, o, key, want = plant(flat_table(), outlines())
            got = run(d, o, tmp, plant.__name__)
            status = got.get(key, {}).get("status")
            expect(status == want, f"{plant.__name__}: {key} = {want}", (status, got.get(key, {}).get("details")))
        # A row read only second-hand never fails, whatever the drawing does: every tread row made second-hand.
        weak = copy.deepcopy(RULES)
        for r in weak["rules"]:
            if r["check"] == "tread_min":
                r["certainty"] = "thuat_lai"
        d, o, key, _ = short_tread(flat_table(), outlines())
        status = run(d, o, tmp, "weak_row", weak)[key]["status"]
        expect(status == "warn", "dòng luật thuật lại chỉ cho cần xem", status)
    # A rule row applies only from its date: the electric-vehicle amendment starts on 2026-12-15.
    d = flat_table()
    before = {r["id"] for r in Law(RULES, d).rows}
    d["law_inputs"]["submit_date"]["value"] = "2027-01-04"
    after = {r["id"] for r in Law(RULES, d).rows}
    expect("q04-cho-xe-dien" not in before and "q04-cho-xe-dien" in after,
           "dòng luật chỉ áp từ ngày hiệu lực của nó")
    # Travel limits: a very tall hotel uses A.2.19 alone; a grade pair the table lacks is held to the strictest
    # limits and cannot fail.
    d = flat_table()
    d["project"]["type"] = "hotel"
    d["law_inputs"]["fire_height_mm"]["value"] = 60000
    t = travel_limits(Law(RULES, d))
    expect(t["rule"]["id"] == "q06-quang-di-cao" and t["alt"] is None and t["limits"][1] == 15000,
           "khách sạn rất cao chỉ theo ngưỡng A.2.19", t)
    d = flat_table()
    d["law_inputs"]["fire_resistance"]["value"], d["law_inputs"]["s_class"]["value"] = "III", "S2"
    t = travel_limits(Law(RULES, d))
    expect(t["note"] and "III-S2" in t["note"] and t["limits"] == [20000, 10000],
           "cặp bậc chịu lửa không có trong bảng: so mức chặt nhất, chỉ cần xem", t)
    # Lifts: 60 flats on 6 storeys need 1 by flats, 2 by 400 people.
    v = next(r for r in RULES["rules"] if r["id"] == "q04-thang-may")["value"]
    expect(lifts_needed(v, 6, 60, 400) == (1, 2) and lifts_needed(v, 4, 60, 400) == (0, 0),
           "thang máy tính theo căn và theo người", lifts_needed(v, 6, 60, 400))
    # The hotel one-exit band of 3.2.6.2 a.
    ex = next(r for r in RULES["rules"] if r["id"] == "q06-so-loi-thoat")["one_exit_hotel"]
    base = {"fire_resistance": "II", "fire_height_mm": 12000, "people_per_floor": 12}
    expect(hotel_one_exit(ex, base, 250) == "ok" and hotel_one_exit(ex, base, 350) is None
           and hotel_one_exit(ex, dict(base, fire_height_mm=18000), 150).startswith("được một lối")
           and hotel_one_exit(ex, dict(base, fire_resistance="V"), 100) is None,
           "khách sạn một lối theo 3.2.6.2 a")
    data_checks(expect)
    # A broken rules table is reported, not a traceback.
    broken = copy.deepcopy(RULES)
    broken["rules"][0].pop("clause")
    broken["rules"][1]["condition"] = []
    errs = rules_errors(broken)
    expect(len(errs) == 2 and not rules_errors(RULES), "bảng luật hỏng bị báo từng lỗi", errs)
    print(f"{len(passed)} passed, {len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
