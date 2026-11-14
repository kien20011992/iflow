#!/usr/bin/env python3
"""Self-test of the data by building type (skills/cad/assets/du-lieu-theo-loai.json,
read through skills/cad/lib/du_lieu.py) and of what the rules say about it.

1. The lookup follows the order of references/luat-hoi.md: the project's own
   type, then `common`, then the model's pick; a measurement with nothing to
   go on stops with a message instead of a guess.
2. A model's pick sits only on design numbers and conventions.
3. Every data key the step code reads exists in the data.
4. Every table with a "Loại" column, in luat-hoi.md and in each craft file,
   gives a row that names a data key the type that key's `kind` maps to
   (keys only cross-checked, in another key's `check_against`, do not count);
   a planted wrong row is caught.
Run: python3 tests/cad/du_lieu_selftest.py
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills/cad"
sys.path.insert(0, str(SKILL / "lib"))
sys.dont_write_bytecode = True
import du_lieu  # noqa: E402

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
          and "máy chọn" in used["curtain_slot"][2], "khách sạn chưa có dữ liệu thì dùng số máy chọn và nói ra")
    used = {}
    du_lieu.lay(du_an("house", "renovation"), "ceiling_round_down", used)
    check(du_lieu.loai(du_an("house", "renovation")) is None and "dùng chung" in used["ceiling_round_down"][2],
          "cặp chưa có khoá (nhà ở cải tạo) dùng phần chung")
    try:
        du_lieu.lay(du_an("hotel", "new"), "floor_height")
        check(False, "số đo trống không được đoán")
    except ValueError as e:
        check("measure" in str(e), "số đo trống thì dừng và bảo xin hay đo")

    data = du_lieu.DATA["defaults"]
    wrong = [k for k, row in data.items() if "model_pick" in row and row["kind"] not in ("design_number", "convention")]
    check(not wrong, "số máy chọn chỉ có ở số thiết kế và quy ước" + (f": {wrong}" if wrong else ""))

    read = {k for p in (SKILL / "lib").glob("*.py") for k in re.findall(r'du_lieu\.lay\(d, ["\'](\w+)["\']', p.read_text())}
    missing = sorted(read - set(data))
    check(read and not missing, f"{len(read)} khoá code đọc đều có trong dữ liệu" + (f"; thiếu: {missing}" if missing else ""))

    files = [SKILL / "references/luat-hoi.md", *sorted((SKILL / "references/khau").glob("*.md"))]
    bad = [x for f in files for x in sai_loai(f.read_text(encoding="utf-8").splitlines(), f.name)]
    check(not bad, f"bảng có cột Loại ở {len(files)} file khớp kind của khoá dữ liệu" + (f": {bad}" if bad else ""))
    planted = ["| Ô | Loại | Lấy từ |", "|---|---|---|", "| Cốt sàn khu ướt | Văn phòng | `wet_floor_drop` |"]
    check(bool(sai_loai(planted, "cài sẵn")), "bắt được dòng cài sẵn ghi sai loại")

    print(f"{sum(results)} passed, {len(results) - sum(results)} failed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
