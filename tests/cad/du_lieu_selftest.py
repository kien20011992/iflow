#!/usr/bin/env python3
"""Self-test of the data by building type (plugins/cad/assets/du-lieu-theo-loai.json,
read through plugins/cad/lib/du_lieu.py) and of what the rules say about it.

1. The lookup follows the order of references/luat-hoi.md: the project's own
   type, then its kind of work, then `common`, then the model's pick; a
   measurement with nothing to go on stops with a message instead of a guess,
   also where a renovation or a bare flat fitted out (fit_out) turns a design
   number into a measurement. A cell
   called a convention was seen in two projects or has a source.
2. A model's pick sits only on design numbers and conventions.
3. Every data key the step code reads exists in the data.
4. Every table with a "Loại" column, in luat-hoi.md and in each craft file,
   gives a row that names a data key the type that key's `kind` maps to
   (keys only cross-checked, in another key's `check_against`, do not count);
   a planted wrong row is caught.
5. Every sheet of the draft catalog names the stages it belongs to, from the
   same three values the brief form and the number table accept; a permit
   set holds the elevations but no floor finish or ceiling sheet.
Run: python3 tests/cad/du_lieu_selftest.py
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
SKILL = ROOT / "plugins/cad"
sys.path.insert(0, str(SKILL / "lib"))
sys.path.insert(0, str(SKILL / "scripts"))
sys.dont_write_bytecode = True
import du_lieu  # noqa: E402
import mat_cat  # noqa: E402
from params_check import DEPTHS  # noqa: E402

KIND_TO_TYPES = {"design_number": ("Suy",), "convention": ("Văn phòng",), "decision": ("Quyết",),
                 "request": ("Xin",), "measure": ("Có sẵn", "Xin")}


def du_an(type_, work):
    return {"project": {"type": type_, "work": work}}


def sai_loai(lines, name):
    """Rows whose type column misses the type of a data key they name."""
    data, col, out = du_lieu.DATA["defaults"], None, []
    for n, line in enumerate(lines, 1):
        if not line.startswith("|"):
            col = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if col is None:
            col = cells.index("Loại") if "Loại" in cells else -1
            continue
        if col < 0 or set(cells[0]) <= set("-: "):
            continue
        keys = [k for k in re.findall(r"`([a-z_]+)`", line) if k in data]
        checks = {c for k in keys for c in data[k].get("check_against", [])}
        out += [f"{name}:{n}: `{k}` là {data[k]['kind']}, dòng ghi Loại {cells[col]!r}" for k in keys
                if k not in checks and not any(t in cells[col] for t in KIND_TO_TYPES[data[k]["kind"]])]
    return out


def main():
    results = []

    def check(ok, text):
        print(f"{'ok  ' if ok else 'FAIL'} {text}")
        results.append(ok)

    used = {}
    check(du_lieu.lay(du_an("house", "new"), "ceiling_service_gap", used) == 100
          and "nhà ở riêng lẻ" in used["ceiling_service_gap"][2], "nhà ở xây mới đọc ô của chính loại đó")
    check(du_lieu.lay(du_an("apartment", "renovation"), "wet_floor_drop") == 0, "căn hộ cải tạo không hạ cốt khu ướt")
    used = {}
    check(du_lieu.lay(du_an("hotel", "new"), "curtain_slot", used) == du_lieu.DATA["defaults"]["curtain_slot"]["model_pick"]
          and "AI chọn" in used["curtain_slot"][2], "khách sạn chưa có dữ liệu thì dùng số AI chọn và nói ra")
    used = {}
    du_lieu.lay(du_an("house", "renovation"), "ceiling_round_down", used)
    check(du_lieu.loai(du_an("house", "renovation")) is None and "dùng chung" in used["ceiling_round_down"][2],
          "cặp chưa có khoá (nhà ở cải tạo) dùng phần chung")
    used, d = {}, {**du_an("hotel", "new"), "defaults": {"curtain_slot": {"value": 150, "by": "user"}}}
    check(du_lieu.lay(d, "curtain_slot", used) == 150 and "bảng số của dự án" in used["curtain_slot"][2],
          "số của chính dự án trong bảng số thắng mọi lớp của dữ liệu")
    import params_check  # the checker's own copy of the rule
    vals = ["user", "owner", "discipline", "discipline:kết cấu", "model", "default", None, "kts", 3]
    people = [v for v in vals if du_lieu.nguoi_dua(v)]
    check(all(du_lieu.nguoi_dua(v) == params_check.is_person(v) for v in vals)
          and people == ["user", "owner", "discipline"],
          f"thư viện và trình kiểm cùng một luật người đưa: {people}")
    try:
        du_lieu.lay({**du_an("hotel", "renovation"), "defaults": {"slab": {"value": 100, "by": "model"}}}, "slab")
        check(False, "cải tạo: số AI ghi ở defaults không thay được số đo")
    except ValueError as e:
        check("by của người" in str(e), "cải tạo: số AI ghi ở defaults không thay được số đo")
    used = {}
    check(du_lieu.lay(du_an("house", "renovation"), "wet_floor_drop", used) == 0
          and "mọi công trình cải tạo" in used["wet_floor_drop"][2],
          "nhà ở cải tạo nhận điều đúng cho mọi công trình cải tạo (sàn có sẵn không hạ được)")
    # The foundation kind: a tall block stands on piles; a house takes the model's pick, said out loud.
    used = {}
    check(du_lieu.lay(du_an("apartment_building", "new"), "foundation") == "pile"
          and du_lieu.lay(du_an("hotel", "new"), "foundation") == "pile"
          and du_lieu.lay(du_an("house", "new"), "foundation", used) == "strip" and "AI chọn" in used["foundation"][2],
          "kiểu móng: chung cư, khách sạn móng cọc; nhà ở theo số AI chọn, móng băng, và nói ra")
    # Splitting a stair the table leaves without risers: a target riser (170 with its source for a new
    # house, the model's 175 where no source is held), and at most 18 risers a flight, both conventions.
    used, used2, rows = {}, {}, du_lieu.DATA["defaults"]
    check(du_lieu.lay(du_an("house", "new"), "riser_target", used) == 170 and "có nguồn" in used["riser_target"][2]
          and du_lieu.lay(du_an("hotel", "new"), "riser_target", used2) == 175 and "AI chọn" in used2["riser_target"][2]
          and du_lieu.lay(du_an("hotel", "new"), "flight_risers_max") == 18
          and rows["riser_target"]["kind"] == rows["flight_risers_max"]["kind"] == "convention",
          "cổ bậc mục tiêu: nhà ở 170 có nguồn, khách sạn 175 AI chọn; tối đa 18 bậc một vế; đều là quy ước")
    # The office's habit (by: office) stands for a decision, never for a measurement.
    door = du_lieu.lay({**du_an("house", "new"), "defaults": {"door_head_interior": {"value": 2200, "by": "office"}}},
                       "door_head_interior")
    try:
        du_lieu.lay({**du_an("apartment", "renovation"), "defaults": {"wet_ceiling_drop": {"value": 300, "by": "office"}}},
                    "wet_ceiling_drop")
        refused = False
    except ValueError as e:
        refused = "thư viện văn phòng" in str(e)
    check(door == 2200 and refused, "thói quen văn phòng nhận cho ô quyết định, không thay số đo")
    # The six cells researched for a new house (part 14 of the program): a value, a certainty from the
    # list, a source when sourced, the word "Ước" when not.
    six = ("riser_target", "flight_risers_max", "guard_height", "wet_ceiling_drop", "ceiling_service_gap", "wet_floor_drop")
    cells = [du_lieu.DATA["defaults"][k]["house_new"] for k in six]
    check(all(c["value"] is not None and c["certainty"] in du_lieu.DATA["certainty_values"]
              and (c.get("source") if c["certainty"] in ("có nguồn", "thông lệ, có nguồn") else c.get("note", "").startswith("Ước"))
              for c in cells),
          "sáu ô của nhà ở riêng lẻ xây mới có số, mức chắc trong danh sách, nguồn hay chữ Ước")
    # A bare flat fitted out (fit_out): the structure stands, so its slab, beams and wet floors are as cast.
    used = {}
    check(du_lieu.lay(du_an("apartment", "fit_out"), "wet_floor_drop", used) == 0
          and "nhận thô" in used["wet_floor_drop"][2], "căn nhận thô không hạ cốt khu ướt, theo lớp kiểu việc fit_out")
    for key in ("slab", "beam", "floor_height"):
        try:
            du_lieu.lay(du_an("apartment", "fit_out"), key)
            check(False, f"nhận thô: {key} trống là số đo, không đoán")
        except ValueError as e:
            check("measure" in str(e), f"nhận thô: {key} trống là số đo, không đoán")
    try:
        du_lieu.lay({**du_an("apartment", "fit_out"), "defaults": {"slab": {"value": 100, "by": "model"}}}, "slab")
        check(False, "nhận thô: số AI ghi ở defaults không thay được số đo")
    except ValueError as e:
        check("by của người" in str(e), "nhận thô: số AI ghi ở defaults không thay được số đo")
    copies = (du_lieu.CO_SAN, params_check.ON_EXISTING)
    check(len(set(copies)) == 1 and set(du_lieu.DATA["works"]) == set(params_check.WORKS) == {"new", *du_lieu.CO_SAN},
          f"thư viện và trình kiểm bảng số cùng một tập kiểu việc trên kết cấu có sẵn: {copies[0]}")
    try:
        du_lieu.lay(du_an("hotel", "renovation"), "wet_ceiling_drop")
        check(False, "cải tạo: trần khu ướt là số đo, không lấy số AI chọn")
    except ValueError as e:
        check("measure" in str(e), "cải tạo: trần khu ướt là số đo, không lấy số AI chọn")
    try:
        du_lieu.lay(du_an("hotel", "renovation"), "floor_height")
        check(False, "số đo trống không được đoán")
    except ValueError as e:
        check("measure" in str(e), "số đo trống thì dừng và bảo xin hay đo")
    try:
        du_lieu.lay(du_an("hotel", "new"), "floor_height")
        check(False, "xây mới: cao tầng chưa định là câu hỏi")
    except ValueError as e:
        check("decision" in str(e), "xây mới: cao tầng chưa định là câu hỏi, không đoán")

    def de(origin):
        return {g for g, pat in (("biệt thự", r"\b(a2|b1)\b"), ("căn hộ cải tạo", r"\bb3")) if re.search(pat, origin)}

    def o_thong_le(o):
        if isinstance(o, dict):
            if o.get("certainty") == "thông lệ, chưa có nguồn" and "origin" in o and len(de(o["origin"])) < 2:
                yield o["origin"]
            for v in o.values():
                yield from o_thong_le(v)
        elif isinstance(o, list):
            for v in o:
                yield from o_thong_le(v)
    lone = list(o_thong_le(du_lieu.DATA))
    check(not lone, "ô ghi 'thông lệ' đều gặp ở hai đề" + (f"; một đề: {lone}" if lone else ""))

    data = du_lieu.DATA["defaults"]
    wrong = [k for k, row in data.items() if "model_pick" in row and row["kind"] not in ("design_number", "convention")]
    check(not wrong, "số AI chọn chỉ có ở số thiết kế và quy ước" + (f": {wrong}" if wrong else ""))

    read = {k for p in (SKILL / "lib").glob("*.py") for k in re.findall(r'du_lieu\.lay\(d, ["\'](\w+)["\']', p.read_text())}
    read |= set(mat_cat.KET_CAU)  # the section reads its structure sizes by name
    missing = sorted(read - set(data))
    check(read and not missing, f"{len(read)} khoá code đọc đều có trong dữ liệu" + (f"; thiếu: {missing}" if missing else ""))

    files = [SKILL / "references/luat-hoi.md", *sorted((SKILL / "references/khau").glob("*.md"))]
    bad = [x for f in files for x in sai_loai(f.read_text(encoding="utf-8").splitlines(), f.name)]
    check(not bad, f"bảng có cột Loại ở {len(files)} file khớp kind của khoá dữ liệu" + (f": {bad}" if bad else ""))
    planted = ["| Ô | Loại | Lấy từ |", "|---|---|---|", "| Cốt sàn khu ướt | Văn phòng | `wet_floor_drop` |"]
    check(bool(sai_loai(planted, "cài sẵn")), "bắt được dòng cài sẵn ghi sai loại")

    cat = du_lieu.DATA["draft_catalog"]
    rows = cat["common"]["value"] + [r for v in cat.values() if isinstance(v, dict) and isinstance(v.get("value"), dict)
                                     for r in v["value"].get("add", [])]
    bad = [r["sheet"] for r in rows if not r.get("stages") or not set(r["stages"]) <= set(DEPTHS)]
    check(not bad, f"{len(rows)} loại tờ của danh mục nháp đều có giai đoạn trong {DEPTHS}" + (f"; sai: {bad}" if bad else ""))
    lost = [r["sheet"] for r in rows if "drawn_by" not in r or "step" in r
            or (r["drawn_by"] and not (SKILL / "lib" / f"{r['drawn_by']}.py").exists())]
    check(not lost, "mỗi loại tờ ghi mô-đun vẽ nó ở drawn_by, hay null khi thư viện chưa vẽ được; không còn khoá step"
          + (f"; sai: {lost}" if lost else ""))
    permit = [r["sheet"] for r in rows if "permit" in r["stages"]]
    check(not any("lát sàn" in s or "trần" in s for s in permit) and any("Mặt đứng ngoài" in s for s in permit),
          "hồ sơ xin phép có mặt đứng, không có tờ lát sàn hay tờ trần")

    print(f"{sum(results)} passed, {len(results) - sum(results)} failed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
