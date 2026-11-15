#!/usr/bin/env python3
"""Test of the handbook of snags by kind of job (`overlooked` in plugins/cad/assets/du-lieu-theo-loai.json,
printed by plugins/cad/scripts/so_tay.py):
- every item has its conditions, its angle, how it is handled, and one official source or two sources;
  three planted faults are caught (one secondary source alone, a regime the data lacks, a type key the
  data lacks), and a broken handbook stops the command with code 2;
- a new house gets N1–N12 with N8 under angle 4; a flat renovation gets C1–C12 and its pending item marked
  as not yet a rule; a new apartment building gets X1–X10 only as social housing;
- a kind of job the handbook lacks (a hotel, a house renovation, a commercial apartment building) is said
  so; a regime without items of its own is said so; an unknown regime is refused.
Run: uv run tests/cad/so_tay_test.py
"""
import contextlib
import copy
import io
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins/cad/scripts"))
sys.path.insert(0, str(ROOT / "plugins/cad/lib"))
sys.dont_write_bytecode = True
import du_lieu  # noqa: E402
import so_tay  # noqa: E402


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = so_tay.main(list(argv))
    return code, out.getvalue() + err.getvalue()


def ids(text):
    return re.findall(r"^  ([NCX]\d+) ", text, re.M)


def under(text, iid):
    """The angle heading an item is printed under."""
    head = None
    for line in text.splitlines():
        if line.startswith("Góc ") or line == "Ngoài bảy góc":
            head = line
        elif line.startswith(f"  {iid} "):
            return head
    return None


def main():
    oks = []

    def say(ok, what, got=None):
        print(f"{'ok  ' if ok else 'FAIL'} {what}" + ("" if ok else f": {got}"))
        oks.append(ok)

    items = du_lieu.DATA["overlooked"]["value"]
    errs = so_tay.loi(items)
    say(not errs and len(items) == 34, f"{len(items)} mục của sổ tay đều đúng khuôn và qua luật nguồn", errs)
    planted = copy.deepcopy(items[:3])
    planted[0]["sources"] = [{"doc": "một bài báo", "rank": "thứ cấp"}]
    planted[1]["applies"]["regime"] = ["xa_hoi"]
    planted[2]["applies"]["types"] = ["house"]
    errs = so_tay.loi(planted)
    say(len(errs) == 3 and "nguồn chính thức hay hai nguồn" in errs[0] and "applies.regime" in errs[1]
        and "applies.types" in errs[2], "ba lỗi cài sẵn bị bắt: một nguồn thứ cấp, chế độ lạ, khoá loại lạ", errs)

    two = copy.deepcopy(items[:2])
    two[0]["applies"] = {"types": ["house"], "regime": ["xa_hoi"]}  # both wrong on one item: both named
    two[1]["corner"] = True  # equal to 1, still not an angle
    errs = so_tay.loi(two)
    say(len(errs) == 3 and sum("applies." in e for e in errs) == 2 and "corner" in errs[2],
        "một mục sai cả loại lẫn chế độ thì nêu cả hai; corner true không phải góc", errs)
    own = copy.deepcopy(du_lieu.DATA)
    own["types"]["house_new"]["phieu"] = {"type": "house", "work": "fit_out"}  # a data set of its own
    name, got, _ = so_tay.ap("house", "fit_out", data=own)
    say(name == "Nhà ở riêng lẻ xây mới" and len(got) == 12, "ap() đọc loại việc từ chính bộ dữ liệu được đưa", name)

    code, out = run("house", "new")
    say(code == 0 and len(ids(out)) == 12 and set(ids(out)) == {f"N{i}" for i in range(1, 13)}
        and under(out, "N8") == "Góc 4" and "bảy góc" in out.splitlines()[0],
        "nhà ở xây mới: N1–N12, N8 dưới góc 4, đi cùng bảy góc", (code, ids(out), under(out, "N8")))
    code, out = run("apartment", "renovation")
    say(code == 0 and set(ids(out)) == {f"C{i}" for i in range(1, 13)} and "chưa phải luật" in out
        and "Cách âm" in out.split("chưa phải luật")[1],
        "căn hộ cải tạo: C1–C12, mục chờ nguồn ghi rõ chưa phải luật", (code, ids(out)))
    code, out = run("apartment_building", "new", "--regime", "noxh")
    say(code == 0 and set(ids(out)) == {f"X{i}" for i in range(1, 11)} and out.startswith("Chế độ đặc thù: noxh"),
        "chung cư xây mới là nhà ở xã hội: X1–X10, nói chế độ", (code, ids(out)))
    code, out = run("apartment_building", "new")
    say(code == 0 and not ids(out) and "Sổ tay chưa có loại việc này" in out,
        "chung cư thương mại: sổ tay chưa có, không lẫn mục nhà ở xã hội", out)
    for job in (("hotel", "new"), ("house", "renovation")):
        code, out = run(*job)
        say(code == 0 and not ids(out) and "Sổ tay chưa có loại việc này" in out and "project.md" in out,
            f"{' '.join(job)}: sổ tay chưa có, làm theo luật hỏi chung và ghi vào project.md", out)
    code, out = run("house", "new", "--regime", "noxh_ca_nhan")
    say(code == 0 and len(ids(out)) == 12 and "chưa có mục riêng cho chế độ noxh_ca_nhan" in out,
        "nhà ở của cá nhân cho thuê: mục nhà ở vẫn in, kèm dòng chưa có mục riêng cho chế độ này", out[-300:])
    code, out = run("house", "new", "--regime", "xa_hoi")
    say(code == 1 and "không in" in out, "chế độ lạ: từ chối, mã 1", (code, out))
    code, out = run("villa", "new")
    say(code == 1 and "loại công trình" in out, "loại công trình lạ: từ chối, mã 1", (code, out))

    good = du_lieu.DATA
    bad = copy.deepcopy(good)
    bad["overlooked"]["value"][0]["kind"] = "guess"
    so_tay.du_lieu.DATA = bad
    try:
        code, out = run("house", "new")
    finally:
        so_tay.du_lieu.DATA = good
    say(code == 2 and "kind" in out, "sổ tay hỏng: dừng, mã 2, nói chỗ hỏng", (code, out))
    lean = copy.deepcopy(good)
    del lean["overlooked_pending"]
    flat_regimes = copy.deepcopy(good)
    flat_regimes["regimes"]["values"] = list(good["regimes"]["values"])
    codes = []
    for data, argv in ((lean, ("apartment", "renovation")), (flat_regimes, ("house", "new", "--regime", "noxh"))):
        so_tay.du_lieu.DATA = data
        try:
            codes.append(run(*argv)[0])
        finally:
            so_tay.du_lieu.DATA = good
    say(codes == [0, 2], "không có mục chờ nguồn vẫn in; regimes sai khuôn thì mã 2, không vỡ", codes)
    print(f"{sum(oks)} passed, {len(oks) - sum(oks)} failed")
    return 0 if all(oks) else 1


if __name__ == "__main__":
    sys.exit(main())
