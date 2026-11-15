#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ezdxf>=1.3", "numpy"]
# ///
"""Test of the office library (plugins/cad/scripts/van_phong.py), on a library file in a scratch
folder (CAD_VAN_PHONG), never the user's own:
- an empty library says "chưa có văn phòng xác nhận";
- a habit nodded for every project, and one for houses, are copied into a new house project's table
  with `by: office`; the table passes the checker, and the step reads that cell without asking;
- a number a person gave stays; a habit kept for another building type is not applied, only named;
- a measurement of the real world is refused; the build-up table and the layer map are copied;
- a project keeps what was copied when the library changes later.
Run: uv run tests/cad/van_phong_test.py
"""
import contextlib
import copy
import io
import json
import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins/cad/scripts"))
sys.path.insert(0, str(ROOT / "plugins/cad/lib"))
sys.dont_write_bytecode = True
import params_check  # noqa: E402
import van_phong  # noqa: E402


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = van_phong.main(list(argv))
    return code, out.getvalue() + err.getvalue()


def main():
    oks = []

    def say(ok, what, got=None):
        print(f"{'ok  ' if ok else 'FAIL'} {what}" + ("" if ok else f": {got}"))
        oks.append(ok)

    with tempfile.TemporaryDirectory() as tmp:
        t = pathlib.Path(tmp)
        os.environ["CAD_VAN_PHONG"] = str(t / "thu-vien" / "van-phong.json")
        code, out = run("xem")
        say(code == 0 and "chưa có văn phòng xác nhận" in out, "thư viện trống: chưa có văn phòng xác nhận", out)
        code1, _ = run("ghi", "door_head_interior", "2200", "--nguon", "nhà phố Hải Châu, KTS gật 2026-11-16")
        code2, _ = run("ghi", "tile_sizes", '"600x600"', "--loai", "house_new", "--nguon", "nhà phố Hải Châu")
        code3, _ = run("ghi", "window_sill", "900", "--loai", "hotel_new", "--nguon", "khách sạn Sơn Trà")
        code4, out4 = run("ghi", "floor_height", "3300", "--nguon", "nhà phố Hải Châu")
        code5, _ = run("ghi", "assemblies", json.dumps({"S1": {"what": "Sàn tầng", "layers": [
            {"material": "Gạch granite 600x600", "thickness": 10}]}}), "--nguon", "nhà phố Hải Châu")
        code6, _ = run("ghi", "layers", json.dumps({"TUONG": "tuong", "KT-TRUC": "truc"}), "--nguon", "bản vẽ A")
        say([code1, code2, code3, code5, code6] == [0] * 5 and code4 == 1 and "số đo" in out4,
            "ghi thói quen KTS gật; số đo thế giới thật bị từ chối", (code1, code2, code3, code4, code5, code6, out4))

        mau = json.loads((ROOT / "tests/cad/bang-so/pho-da-nang.json").read_text(encoding="utf-8"))
        folder = t / "du-an"
        folder.mkdir()
        d = copy.deepcopy(mau)
        d["defaults"] = {"tile_sizes": {"value": "800x800", "by": "user"}}
        (folder / "params.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        code, out = run("chep", str(folder))
        p = json.loads((folder / "params.json").read_text(encoding="utf-8"))
        rep = params_check.check(p)
        say(code == 0 and p["defaults"]["door_head_interior"] == {"value": 2200, "by": "office"}
            and p["defaults"]["tile_sizes"] == {"value": "800x800", "by": "user"} and "window_sill" not in p["defaults"]
            and "hotel_new" in out and "chưa áp" in out and p["assemblies"]["S1"]["by"] == "office"
            and json.loads((folder / "layers.json").read_text(encoding="utf-8"))["TUONG"] == "tuong" and not rep.errors,
            "chép vào dự án nhà ở: by: office, giữ số người đưa, mục của khách sạn chỉ nêu, bảng cấu tạo, layer; "
            "bảng số qua trình kiểm", (out, p.get("defaults"), rep.errors[:2]))
        import du_lieu
        used = {}
        say(du_lieu.lay(p, "door_head_interior", used) == 2200 and "by: office" in used["door_head_interior"][2],
            "khâu vẽ đọc cao cửa đi từ thói quen văn phòng, không hỏi lại", used)
        run("ghi", "door_head_interior", "2400", "--nguon", "dự án sau")
        (folder / "layers.json").write_text('{"TUONG-RIENG": "tuong"}', encoding="utf-8")  # the project's own map
        code, out = run("chep", str(folder))  # /cad:draw copies again on every plan
        p2 = json.loads((folder / "params.json").read_text(encoding="utf-8"))
        say(p2["defaults"]["door_head_interior"]["value"] == 2200 and "giữ 2200" in out
            and json.loads((folder / "layers.json").read_text(encoding="utf-8")) == {"TUONG-RIENG": "tuong"},
            "thư viện đổi về sau, chép lại: dự án giữ số đã chép và ánh xạ layer riêng của nó", (out, p2["defaults"]))
        bare = t / "du-an-moi"
        bare.mkdir()
        code, out = run("chep", str(bare))
        say(code == 0 and "chưa chép" in out and not (bare / "params.json").exists(),
            "bảng số chưa có loại công trình: chưa chép, không đẻ file", out)
        code_a, _ = run("ghi", "wet_ceiling_drop", "300", "--loai", "house_new", "--nguon", "nhà phố")
        code_b, out_b = run("ghi", "wet_ceiling_drop", "300", "--loai", "apartment_renovation", "--nguon", "căn hộ")
        reno = t / "can-ho"
        reno.mkdir()
        r = copy.deepcopy(mau)
        r["project"]["work"] = "renovation"
        (reno / "params.json").write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
        run("ghi", "ceiling_service_gap", "120", "--nguon", "mọi dự án")
        code, out = run("chep", str(reno))
        say(code_a == 0 and code_b == 1 and "số đo" in out_b,
            "ô là số thiết kế với nhà mới ghi được; với căn hộ cải tạo là số đo thì từ chối", (code_a, code_b, out_b))
        code_c, out_c = run("ghi", "assemblies", '"S1"', "--nguon", "x")
        say(code_c == 1 and "bảng cấu tạo" in out_c, "bảng cấu tạo sai khuôn bị từ chối, không làm hỏng lần chép sau", out_c)
        pathlib.Path(os.environ["CAD_VAN_PHONG"]).write_text("{hỏng", encoding="utf-8")
        code, out = run("chep", str(folder))
        say(code == 2 and "không đọc được" in out, "thư viện hỏng: mã 2, không đọc được", (code, out))
    print(f"{sum(oks)} passed, {len(oks) - sum(oks)} failed")
    return 0 if all(oks) else 1


if __name__ == "__main__":
    sys.exit(main())
