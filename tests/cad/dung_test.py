#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ezdxf>=1.3"]
# ///
"""Test of the build command (plugins/cad/lib/dung.py): one file per sheet.

1. Without CADCraft: the paper picked for a drawing, revisions and statuses across
   rebuilds and approvals, the approvals text, and the title block's tags equal to
   the attributes of assets/blocks/KHUNG-TEN.dxf; a content fingerprint ignores where
   the plugin is installed.
2. Through CADCraft, on the townhouse with finish codes and six sheets (a list, a plan,
   a floor finish plan, a ceiling plan, the door schedule, and an elevation no step
   draws): five files, each with one title block whose attributes read back as the
   table says (number, name, stage, lead, manager, approvals); the elevation listed as
   not drawn; the list sheet names every sheet; no sheet fails dxf_check. A rebuild with
   nothing changed keeps every revision. Two approval steps make a sheet approved;
   approving a file changed after the build is refused. A ceiling height changed in the
   table moves only the ceiling sheet to its next revision and back to `recheck`; the
   approved plan stays approved. Two sheets with one name stop the build.
3. A flat under renovation (walls kept and one knocked down) builds its plan and its
   floor finish plan; the B&B hotel builds a plan at 1:200.
4. Edits sheet by sheet, on the townhouse's plan: a room label moved, a note added, a
   door tag hidden, a door dimensioned, and an edit on a room that does not exist
   reported as an orphan; only the plan sheet takes a new revision, the floor finish
   plan of the same floor does not. A room name moved by hand in the plan's file stops
   the build with nothing written; --absorb turns it into a move edit of that room and
   rebuilds; a second hand edit with --keep leaves the file to the architect, and later
   builds neither stop on it nor overwrite it.

Exit 77 (skipped) when cadcraft-cli is missing, once part 1 has passed. Run:
uv run tests/cad/dung_test.py
"""
import contextlib
import copy
import io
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
from chay import find_cli  # noqa: E402
from hoan_thien_test import cai_tao, table as nha_pho  # noqa: E402

SKIP = 77
SHEETS = [{"id": "A-000", "name": "DANH MỤC BẢN VẼ", "drawing": "list"},
          {"id": "A-101", "name": "MẶT BẰNG TẦNG 1", "drawing": "plan:L1"},
          {"id": "A-301", "name": "MẶT BẰNG LÁT SÀN TẦNG 1", "drawing": "finish:L1"},
          {"id": "A-401", "name": "MẶT BẰNG TRẦN TẦNG 1", "drawing": "ceiling:L1"},
          {"id": "A-701", "name": "BẢNG THỐNG KÊ CỬA", "drawing": "door_schedule"},
          {"id": "A-801", "name": "MẶT ĐỨNG TRỤC A", "drawing": "elevation:-y"}]
TITLE = {"firm": "Văn phòng thử", "lead": "KTS chủ trì", "manager": "KTS chủ nhiệm", "approvals": ["Kiểm", "Duyệt"]}


def say(ok, text):
    print(f"{'ok  ' if ok else 'FAIL'} {text}")
    return ok


def part_one():
    oks = []
    oks.append(say(dung.paper_for((0, 0, 30000, 15000), 100, 0) == ("A3", True)
                   and dung.paper_for((0, 0, 50000, 30000), 100, 0) == ("A2", True)
                   and dung.paper_for((0, 0, 50000, 30000), 100, 0, "A3") == ("A3", False),
                   "khổ giấy: nhỏ nhất lọt hình, khổ chỉ định mà không lọt thì báo"))
    n, revs, changed = dung.revision(None, "x", None, "15/11/2026")
    oks.append(say((n, changed) == (0, True) and revs == [[0, "Phát hành lần đầu", "15/11/2026"]], "tờ mới: lần 0"))
    prev = {"content": "x", "revision": 0, "revisions": revs}
    oks.append(say(dung.revision(prev, "x", None, "16/11/2026")[:3:2] == (0, False), "dấu vân không đổi: giữ lần sửa"))
    n, revs2, _ = dung.revision(prev, "y", "Sửa trần", "16/11/2026")
    oks.append(say(n == 1 and revs2[-1] == [1, "Sửa trần", "16/11/2026"], "dấu vân đổi: lần sửa tiếp theo, kèm lý do"))
    appr = {"approved": {"content": "x"}}
    oks.append(say(dung.status_after(appr, "x", False) == "approved" and dung.status_after(appr, "y", False) == "recheck"
                   and dung.status_after(None, "x", False) == "done" and dung.status_after(appr, "x", True) == "failed",
                   "trạng thái: đã duyệt giữ khi không đổi, phải xem lại khi đổi, lỗi kiểm là failed"))
    oks.append(say(dung.approvals_text(["Kiểm", "Duyệt"], {"Kiểm": "15/11/2026"}) == "Kiểm: 15/11/2026; Duyệt: -",
                   "ô phê duyệt ghi từng bước"))
    vals = dung.title_values({"project": {"name": "Nhà", "depth": "permit"}, "title_block": TITLE},
                             SHEETS[1], 100, "A3", 0, "15/11/2026", ["Kiểm", "Duyệt"], {})
    block = ezdxf.readfile(str(ROOT / "plugins/cad/assets/blocks/KHUNG-TEN.dxf"))
    tags = tuple(a.dxf.tag for a in block.modelspace().query("ATTDEF"))
    oks.append(say(set(vals) == set(dung.TAGS) and tags == dung.TAGS and vals["GIAI_DOAN"] == "Xin phép, thiết kế cơ sở"
                   and vals["CHU_TRI"] == "KTS chủ trì" and vals["HANG_MUC"] == "-",
                   f"khung tên: {len(tags)} thuộc tính của block khớp dung.TAGS, ô thiếu để \"-\""))
    a = ['insert {"name": "KHUNG-TEN", "file": "/x/blocks/KHUNG-TEN.dxf"}']
    b = ['insert {"name": "KHUNG-TEN", "file": "/y/blocks/KHUNG-TEN.dxf"}']
    oks.append(say(dung.content_fingerprint(a) == dung.content_fingerprint(b), "dấu vân nội dung không phụ thuộc chỗ cài plugin"))
    # Recognising hand edits, on two small files: rooms sharing a name told apart by place,
    # an area moved with its name carried by the move, a text moved alone reported.
    from types import SimpleNamespace as NS
    def doc(texts):
        x = ezdxf.new("R2018")
        for t, (px, py) in texts:
            x.modelspace().add_mtext(t, dxfattribs={"insert": (px, py), "layer": "A-TEXT"})
        return x
    floors = {"L1": NS(rooms=[{"id": "r2", "name": "WC", "at": (1000, 1000)}, {"id": "r5", "name": "WC", "at": (8000, 1000)},
                              {"id": "r1", "name": "Khách", "at": (4000, 5000)}])}
    sheet = {"drawing": "plan:L1"}
    given = doc([("WC", (1000, 1000)), ("WC", (8000, 1000)), ("Khách", (4000, 5000)), ("20,00 m²", (4000, 4600)),
                 ("P1", (6000, 6000))])
    edited = doc([("WC", (1500, 1000)), ("WC", (8000, 1000)), ("Khách", (4200, 5000)), ("20,00 m²", (4200, 4600)),
                  ("P1", (6300, 6000))])
    edits, left = dung.recognize(given, edited, sheet, floors)
    oks.append(say({"op": "move", "room": "r2", "dx": 500, "dy": 0} in edits and not any(e.get("room") == "r5" for e in edits),
                   f"hai phòng cùng tên WC: chỗ dời nhận đúng phòng r2: {edits}"))
    oks.append(say({"op": "move", "room": "r1", "dx": 200, "dy": 0} in edits and left == ["chữ 'P1' dời (300, 0)"],
                   f"diện tích dời cùng tên phòng thì theo lời dời; nhãn cửa dời một mình thì báo không quy được: {left}"))
    L = dung.Lenh(100)
    L.ma = ("note", "r1")
    L.mtext((50000, 50000), "ghi chú xa", 250, "A-ANNO")
    big = dung.grow((0, 0, 10000, 10000), L, {("note", "r1")})
    oks.append(say(big[2] > 50000 and big[3] > 50000 and big[:2] == (0, 0), f"khung bao nở theo ghi chú thêm: {big}"))
    return oks


def build(folder, *extra):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = dung.main(["dung", str(folder), "--date", "2026-11-15", *extra])
    return code, out.getvalue()


def duyet(folder, sid, *extra):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = dung.main(["duyet", str(folder), sid, "--date", "2026-11-16", *extra])
    return code, out.getvalue()


def state(folder):
    return json.loads((folder / dung.STATE).read_text(encoding="utf-8"))["sheets"]


def project(tmp, name, d):
    folder = pathlib.Path(tmp) / name
    folder.mkdir()
    (folder / "params.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return folder


def texts(path):
    return [e.plain_text().strip() for e in ezdxf.readfile(str(path)).modelspace().query("MTEXT")]


def part_two(tmp):
    oks = []
    d = nha_pho()
    d["sheets"], d["title_block"] = copy.deepcopy(SHEETS), dict(TITLE)
    folder = project(tmp, "nha-pho", d)
    code, out = build(folder)
    files = sorted(p.stem for p in (folder / "to").glob("*.dxf"))
    oks.append(say(files == ["A-000", "A-101", "A-301", "A-401", "A-701"], f"năm tờ vẽ được thành năm file: {files}"))
    st = state(folder)
    oks.append(say(st["A-801"]["status"] == "not_drawn" and "A-801: chưa có khâu" in out,
                   "tờ mặt đứng: báo chưa có khâu, không dựng"))
    oks.append(say(code == 0 and all(st[s]["status"] == "done" for s in files),
                   f"không tờ nào trượt dxf_check, lệnh dựng thoát 0: mã {code}, "
                   f"{ {s: st[s].get('checks') for s in files if st[s]['status'] != 'done'} }"))
    bad = []
    for sh in SHEETS[:5]:
        r = dung.title_read(folder / "to" / f"{sh['id']}.dxf")
        want = {"SO_HIEU": sh["id"], "TEN_TO": sh["name"], "GIAI_DOAN": "Kỹ thuật thi công", "CHU_TRI": "KTS chủ trì",
                "CHU_NHIEM": "KTS chủ nhiệm", "PHE_DUYET": "Kiểm: -; Duyệt: -", "LAN_SUA": "0"}
        bad += [f"{sh['id']}.{k}={r.get(k)!r}" for k, v in want.items() if r.get(k) != v]
    oks.append(say(not bad, "mỗi tờ một khung tên, đọc lại đúng số hiệu, tên, giai đoạn, chủ trì, chủ nhiệm, phê duyệt"
                   + (f": {bad}" if bad else "")))
    listed = texts(folder / "to" / "A-000.dxf")
    oks.append(say(all(s["id"] in listed for s in SHEETS) and "chưa có khâu" in listed,
                   "tờ danh mục có mọi số hiệu, tờ chưa có khâu ghi rõ"))
    before = {s: st[s]["revision"] for s in files}
    code, out = build(folder)
    st = state(folder)
    oks.append(say({s: st[s]["revision"] for s in files} == before and out.count("không đổi") == 5,
                   "dựng lại mà bảng số không đổi: mọi tờ giữ lần sửa"))
    list_rev = st["A-000"]["revision"]
    for sid in ("A-101", "A-401"):
        duyet(folder, sid)
        duyet(folder, sid)
    st = state(folder)
    oks.append(say(st["A-101"]["status"] == "approved" and st["A-401"]["status"] == "approved",
                   "hai bước Kiểm, Duyệt: tờ thành đã duyệt"))
    r = dung.title_read(folder / "to" / "A-101.dxf")
    oks.append(say(r["PHE_DUYET"] == "Kiểm: 16/11/2026; Duyệt: 16/11/2026" and r["LAN_SUA"] == "0",
                   "duyệt xong thì khung tên trong file ghi các bước, cùng lần sửa"))
    oks.append(say(st["A-000"]["revision"] == list_rev, "duyệt không làm danh mục sang lần sửa mới"))
    doc = ezdxf.readfile(str(folder / "to" / "A-301.dxf"))
    doc.modelspace().add_line((0, 0), (1000, 1000), dxfattribs={"layer": "A-ANNO"})
    doc.saveas(str(folder / "to" / "A-301.dxf"))
    code, out = duyet(folder, "A-301")
    oks.append(say(code == 3 and "file khác" in out, "duyệt một file đã bị sửa sau khi dựng: dừng"))
    duyet(folder, "A-701")  # one of two steps, then the schedule changes
    d["types"]["openings"]["P1"]["what"] = "Cửa gỗ, mở quay"  # shown in the schedule only
    d["finishes"]["rooms"][0]["ceiling_height"] = 2900
    (folder / "params.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    code, out = build(folder, "--sheets", "A-101,A-401,A-701", "--reason", "Hạ trần phòng khách")
    st = state(folder)
    oks.append(say(st["A-701"]["steps"] == {} and dung.title_read(folder / "to" / "A-701.dxf")["PHE_DUYET"]
                   == "Kiểm: -; Duyệt: -", "bước duyệt dở dang mất khi tờ đổi nội dung"))
    oks.append(say(st["A-401"]["status"] == "recheck" and st["A-401"]["revision"] == 1
                   and st["A-401"]["revisions"][-1][1] == "Hạ trần phòng khách"
                   and st["A-101"]["status"] == "approved" and st["A-101"]["revision"] == 0,
                   "đổi một cao trần: chỉ tờ trần sang lần 1 và phải xem lại; mặt bằng giữ đã duyệt"))
    r = dung.title_read(folder / "to" / "A-401.dxf")
    oks.append(say(r["LAN_SUA"] == "1" and r["PHE_DUYET"] == "Kiểm: -; Duyệt: -",
                   "khung tên tờ trần: lần sửa 1, các bước duyệt cũ xoá"))
    code, out = build(folder, "--sheets", "A-401")
    oks.append(say(state(folder)["A-401"]["status"] == "recheck", "dựng lại không đổi gì: tờ phải xem lại vẫn phải xem lại"))
    before = {f.name: f.read_bytes() for f in (folder / "to").glob("*.dxf")}
    st_before = (folder / dung.STATE).read_text(encoding="utf-8")
    real_run, calls = dung.run, []
    def failing(cmds, path, *a, **k):
        calls.append(path)
        return (1, "", "lỗi giả") if len(calls) == 2 else real_run(cmds, path, *a, **k)
    dung.run = failing
    try:
        code, out = build(folder, "--sheets", "A-101,A-301", "--reason", "thử lỗi")
    finally:
        dung.run = real_run
    after = {f.name: f.read_bytes() for f in (folder / "to").glob("*.dxf")}
    oks.append(say(code == 4 and after == before and (folder / dung.STATE).read_text(encoding="utf-8") == st_before,
                   "CADCraft lỗi giữa chừng: không file nào bị ghi, trạng thái giữ nguyên"))
    real_checks = dung.combined_checks
    dung.combined_checks = lambda *a: ["plan_check.py báo: phòng không có lối vào"]
    try:
        code, out = build(folder, "--sheets", "A-101")
    finally:
        dung.combined_checks = real_checks
    oks.append(say(code == 5 and "phòng không có lối vào" in out, "trình kiểm trên bản gộp báo lỗi thì lệnh dựng thoát 5"))
    doc = ezdxf.readfile(str(folder / "to" / "A-101.dxf"))
    for e in list(doc.modelspace().query('INSERT[name=="KHUNG-TEN"]')):
        doc.modelspace().delete_entity(e)
    doc.saveas(str(folder / "to" / "A-101.dxf"))
    code, out = build(folder, "--sheets", "A-401")
    oks.append(say(code == 5 and "không đọc được khung tên" in out, "khung tên của một tờ bị xoá: danh mục báo, không ngã"))
    twin = copy.deepcopy(d)
    twin["sheets"][2]["name"] = twin["sheets"][1]["name"]
    folder2 = project(tmp, "trung-ten", twin)
    code, out = build(folder2)
    oks.append(say(code == 1 and "trùng" in out and not (folder2 / "to").exists(), "hai tờ trùng tên: dừng, không ghi tờ nào"))
    return oks


def part_three(tmp):
    oks = []
    d = cai_tao()
    d["sheets"] = [{"id": "A-101", "name": "MẶT BẰNG CẢI TẠO", "drawing": "plan:L1"},
                   {"id": "A-301", "name": "MẶT BẰNG LÁT SÀN", "drawing": "finish:L1"}]
    folder = project(tmp, "cai-tao", d)
    code, out = build(folder)
    st = state(folder)
    oks.append(say(code == 0 and all(st[s]["status"] == "done" for s in ("A-101", "A-301")),
                   f"căn hộ cải tạo có tường giữ và tường phá: hai tờ dựng được: mã {code}"))
    d = json.loads((ROOT / "tests/cad/bang-so/bnb-ktdd5.json").read_text(encoding="utf-8"))
    d["sheets"] = [{"id": "A-101", "name": "MẶT BẰNG TẦNG 1", "drawing": "plan:L1"}]
    folder = project(tmp, "khach-san", d)
    code, out = build(folder)
    st = state(folder)
    r = dung.title_read(folder / "to" / "A-101.dxf") if (folder / "to" / "A-101.dxf").exists() else {}
    oks.append(say(st.get("A-101", {}).get("status") in ("done", "failed") and r.get("TI_LE") == "1:200"
                   and r.get("GIAI_DOAN") == "Phương án",
                   f"khách sạn B&B: tờ mặt bằng 1:200, giai đoạn phương án: {st.get('A-101', {}).get('status')}, {r}"))
    return oks


def part_four(tmp):
    oks = []
    d = nha_pho()
    d["sheets"] = [{"id": "A-000", "name": "DANH MỤC BẢN VẼ", "drawing": "list"},
                   {"id": "A-101", "name": "MẶT BẰNG TẦNG 1", "drawing": "plan:L1"},
                   {"id": "A-301", "name": "MẶT BẰNG LÁT SÀN TẦNG 1", "drawing": "finish:L1"}]
    folder = project(tmp, "sua-tung-to", d)
    build(folder)
    plan, finish = folder / "to" / "A-101.dxf", folder / "to" / "A-301.dxf"
    f = dung.Floor(d, "L1")
    room = next(r for r in f.rooms if r["id"] == "r1")
    door = f.openings[0]
    def at_of(path, text):
        return [(round(e.dxf.insert.x), round(e.dxf.insert.y)) for e in ezdxf.readfile(str(path)).modelspace().query("MTEXT")
                if e.plain_text().strip() == text]
    def count(path, query):
        return len(ezdxf.readfile(str(path)).modelspace().query(query))
    name_at, tags_before, dims_before = at_of(plan, room["name"]), at_of(plan, door.label), count(plan, "DIMENSION")
    finish_bytes = finish.read_bytes()
    d["sheets"][1]["edits"] = [{"op": "move", "room": "r1", "dx": -300, "dy": -300},
                               {"op": "note", "room": "r1", "text": "ốp gỗ chân tường", "dx": 0, "dy": -1200},
                               {"op": "hide", "door": door.id},
                               {"op": "dim", "door": door.id},
                               {"op": "move", "room": "r99", "dx": 100}]
    (folder / "params.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    code, out = build(folder, "--reason", "Lời sửa của KTS")
    st = state(folder)
    moved = at_of(plan, room["name"])
    oks.append(say(len(name_at) == 1 and moved == [(name_at[0][0] - 300, name_at[0][1] - 300)],
                   f"dời nhãn phòng: tên phòng dời đúng (-300, -300): {name_at} -> {moved}"))
    oks.append(say(bool(at_of(plan, "ốp gỗ chân tường")), "thêm ghi chú cạnh phòng"))
    oks.append(say(len(at_of(plan, door.label)) == len(tags_before) - 1, f"ẩn nhãn cửa {door.id}"))
    oks.append(say(count(plan, "DIMENSION") == dims_before + 1, f"thêm một kích thước neo vào cửa {door.id}"))
    oks.append(say("MỒ CÔI move room r99" in out, "lời sửa cho phòng không có: báo mồ côi, bỏ qua"))
    oks.append(say(st["A-101"]["revision"] == 1 and st["A-301"]["revision"] == 0 and finish.read_bytes() == finish_bytes,
                   "chỉ tờ mặt bằng sang lần sửa 1; tờ lát sàn cùng tầng không đổi một byte"))
    doc = ezdxf.readfile(str(plan))
    e = next(x for x in doc.modelspace().query("MTEXT") if x.plain_text().strip() == room["name"])
    e.dxf.insert = (e.dxf.insert.x + 500, e.dxf.insert.y, 0)
    doc.saveas(str(plan))
    hand = plan.read_bytes()
    code, out = build(folder, "--reason", "Dựng lại")
    oks.append(say(code == 3 and "DỪNG  A-101" in out and plan.read_bytes() == hand and finish.read_bytes() == finish_bytes,
                   "KTS sửa tay tờ mặt bằng: lệnh dựng dừng, không ghi tờ nào"))
    code, out = build(folder, "--absorb", "A-101", "--reason", "Mang theo sửa tay")
    edits = json.loads((folder / "params.json").read_text(encoding="utf-8"))["sheets"][1]["edits"]
    st = state(folder)
    oks.append(say("MANG THEO  A-101" in out and {"op": "move", "room": "r1", "dx": 500, "dy": 0} in edits
                   and dung.van(plan)["all"] == st["A-101"]["file"] and at_of(plan, room["name"])
                   == [(moved[0][0] + 500, moved[0][1])] and (folder / "sua-tay" / "A-101-lan-1.dxf").exists(),
                   "mang theo: chỗ dời tay thành lời sửa của tờ, dựng lại đúng chỗ đó, bản KTS lưu ở sua-tay/"))
    doc = ezdxf.readfile(str(plan))
    doc.modelspace().add_line((0, 0), (2000, 2000), dxfattribs={"layer": "A-ANNO"})
    doc.saveas(str(plan))
    hand = plan.read_bytes()
    code, out = build(folder, "--keep", "A-101")
    st = state(folder)
    oks.append(say(st["A-101"]["status"] == "kts_keeps" and plan.read_bytes() == hand, "KTS giữ tờ: lệnh dựng không ghi đè"))
    code, out = build(folder, "--reason", "Lượt sau")
    oks.append(say(code != 3 and plan.read_bytes() == hand and "KTS giữ tờ này" in out and "sẽ khác" not in out,
                   "lượt dựng sau: tờ KTS giữ không chặn, không bị ghi đè"))
    oks.append(say("số AI chọn" in out, "lệnh dựng nói bảng số còn bao nhiêu số AI chọn chưa ai xem"))
    p_ = json.loads((folder / "params.json").read_text(encoding="utf-8"))
    p_["floors"]["L1"]["rooms"][0]["name"] += " MỚI"
    (folder / "params.json").write_text(json.dumps(p_, ensure_ascii=False), encoding="utf-8")
    code, out = build(folder, "--reason", "Đổi tên phòng")
    oks.append(say(plan.read_bytes() == hand and "bản dựng mới sẽ khác tờ KTS đang giữ" in out,
                   "bảng số đổi chỗ tờ KTS đang giữ: lệnh dựng không ghi đè mà nói tờ đó sẽ khác"))
    code, out = build(folder, "--release", "A-101", "--reason", "KTS trả lại tờ")
    st = state(folder)
    oks.append(say(st["A-101"]["status"] != "kts_keeps" and plan.read_bytes() != hand and "TRẢ LẠI  A-101" in out,
                   "KTS trả lại tờ: lệnh dựng dựng lại và ghi đè"))
    # Two hand edits in one run: one carried into the table, one kept by the architect.
    for path in (plan, finish):
        doc = ezdxf.readfile(str(path))
        doc.modelspace().add_mtext("sửa tay", dxfattribs={"insert": (room["at"][0], room["at"][1] - 2000), "layer": "A-ANNO"})
        doc.saveas(str(path))
    finish_hand = finish.read_bytes()
    code, out = build(folder, "--absorb", "A-101", "--keep", "A-301", "--reason", "Hai lối")
    st = state(folder)
    oks.append(say(code in (0, 5) and st["A-301"]["status"] == "kts_keeps" and finish.read_bytes() == finish_hand
                   and "MANG THEO  A-101" in out and "A-301: GHI" not in out,
                   f"mang theo một tờ, KTS giữ tờ kia trong cùng lượt: mã {code}"))
    (folder / ".giao" / "A-101.dxf").unlink()
    doc = ezdxf.readfile(str(plan))
    doc.modelspace().add_line((0, 0), (500, 500), dxfattribs={"layer": "A-ANNO"})
    doc.saveas(str(plan))
    code, out = build(folder, "--absorb", "A-101")
    oks.append(say(code == 3 and "không có bản giao" in out, "không có bản giao để so: nói rõ, chỉ còn giữ hay bỏ file"))
    raw = json.loads((folder / dung.STATE).read_text(encoding="utf-8"))
    raw["sheets"]["A-101"].pop("file")
    (folder / dung.STATE).write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    code, out = build(folder, "--keep", "A-101")
    oks.append(say(state(folder)["A-101"]["status"] == "kts_keeps", "file chưa từng ghi mà KTS bảo giữ: giữ được"))
    return oks


def main():
    oks = part_one()
    if not find_cli():
        print(f"skipped: cadcraft-cli không có trên máy ({sum(oks)} passed, {len(oks) - sum(oks)} failed)")
        return 1 if not all(oks) else SKIP
    with tempfile.TemporaryDirectory() as tmp:
        oks += part_two(tmp)
        oks += part_three(tmp)
        oks += part_four(tmp)
    print(f"{sum(oks)} passed, {len(oks) - sum(oks)} failed")
    return 0 if all(oks) else 1


if __name__ == "__main__":
    sys.exit(main())
