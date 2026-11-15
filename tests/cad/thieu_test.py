#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ezdxf>=1.3", "numpy"]
# ///
"""Test of the one-round list (plugins/cad/scripts/thieu.py) on the house of
tests/cad/mat_cat_ban_ve_test.py, its section taken from the drawing:
- before the architect confirms the reading or answers anything, one run lists how the drawing
  reads (to confirm once), both doors on the cut (one per floor, not only the first), the stair's
  direction, and exits 1;
- with the reading confirmed and the answers written, nothing is missing and it exits 0;
- the same table as a renovation: the existing slab and beam are measurements, asked, never guessed;
- a folder with no table exits 2.
Run: uv run tests/cad/thieu_test.py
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
sys.path.insert(0, str(ROOT / "plugins/cad/scripts"))
sys.dont_write_bytecode = True
import doc_ban_ve  # noqa: E402
import thieu  # noqa: E402
from mat_cat_ban_ve_test import ANSWERS, NAME, SECTION, bang, ve_nha  # noqa: E402


def run(folder):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = thieu.main([str(folder)])
    return code, out.getvalue()


def main():
    oks = []

    def say(ok, what, got=None):
        print(f"{'ok  ' if ok else 'FAIL'} {what}" + ("" if ok else f": {got}"))
        oks.append(ok)

    with tempfile.TemporaryDirectory() as tmp:
        t = pathlib.Path(tmp)
        A = ve_nha(t / NAME)
        folder = t / "du-an"
        folder.mkdir()
        d = bang()
        d["floors"] = {}
        for k in ("walls", "openings", "stairs"):
            d["types"][k] = {}
        d["sections"] = [{**copy.deepcopy(SECTION), "from": NAME}]
        (folder / "params.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            doc_ban_ve.main([str(A), "--gop", str(folder)])
        code, text = run(folder)
        xin, quyet, bang_ = thieu.thieu(folder)
        say(code == 1 and any("xác nhận cách đọc" in x for x in xin)
            and sum("sections[].openings" in x for x in quyet) == 2 and sum("sections[].stairs" in x for x in quyet) == 1
            and not bang_, "một lần chạy: xác nhận cách đọc, cả hai cửa trên đường cắt, chiều lên thang; mã 1", text)
        p = json.loads((folder / "params.json").read_text(encoding="utf-8"))
        p["doc"][NAME]["confirmed"] = True
        p["sections"][0].update(copy.deepcopy(ANSWERS))
        (folder / "params.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
        code, text = run(folder)
        say(code == 0 and "Không thiếu gì" in text, "đã xác nhận và trả lời: không thiếu gì, mã 0", text)
        p["project"]["work"] = "renovation"
        p["structure"] = {k: v for k, v in p["structure"].items() if k not in ("slab", "beam")}
        (folder / "params.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
        xin, quyet, bang_ = thieu.thieu(folder)
        say(any("(slab)" in x for x in xin) and any("(beam)" in x for x in xin),
            "cải tạo: sàn và dầm có sẵn là số đo, vào danh sách xin", (xin, quyet, bang_))
        code, _ = run(t / "khong-co")
        say(code == 2, "thư mục không có bảng số: mã 2", code)
    print(f"{sum(oks)} passed, {len(oks) - sum(oks)} failed")
    return 0 if all(oks) else 1


if __name__ == "__main__":
    sys.exit(main())
