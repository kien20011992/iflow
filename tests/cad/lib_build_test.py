#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ezdxf>=1.3"]
# ///
"""Build test of the drawing library: draw three sets through CADCraft with
lib/build_mau.py (the townhouse ground floor; the whole townhouse with its
section; the apartment block's basement, ground and typical floors with its
section), then read each file back with the two checkers that are not
CADCraft (scripts/dxf_check.py, scripts/plan_check.py) and with CADCraft's
own audit. No check may fail; warnings are listed. A door type with two
leaves comes out as one block holding both leaves, which plan_check.py finds
where the table puts the door.

Exit 77 (skipped) when cadcraft-cli is not installed. Run:
uv run tests/cad/lib_build_test.py
"""
import contextlib
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins/cad/lib"))
sys.path.insert(0, str(ROOT / "plugins/cad/scripts"))
sys.dont_write_bytecode = True  # leave no __pycache__ inside the skill
import build_mau  # noqa: E402
import ezdxf  # noqa: E402
import dxf_check  # noqa: E402
import plan_check  # noqa: E402
from chay import find_cli  # noqa: E402

SKIP = 77


def audit(cli, dxf, timeout=600):
    """CADCraft's own structure check on the saved file: its error count, or
    None when CADCraft gave no count it could be read from (crash, hang, other
    output format). tests/cad/loop/diem_may.py uses this too."""
    try:
        r = subprocess.run([cli, "run", str(dxf), "--cmd", "audit {}"], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return None
    for line in r.stdout.splitlines():
        line = line.strip()
        if line.startswith("{") and "errors" in line:
            try:
                n = json.loads(line).get("errors")
            except ValueError:
                continue
            if isinstance(n, int):
                return n
    return None


CASES = [  # (name, sample table, drawings kept: None = all)
    ("nhà phố, tầng 1", "pho-da-nang.json", {"plan:L1"}),
    ("nhà phố, ba tầng và mặt cắt", "pho-da-nang.json", None),
    ("chung cư, hầm, tầng 1, tầng điển hình, mặt cắt", "chung-cu-ktdd5.json", None),
]


def main():
    cli = find_cli()
    if cli is None:
        print("skipped: cadcraft-cli không có trên máy")
        return SKIP
    passed = failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        for k, (name, table, keep) in enumerate(CASES):
            d = json.loads((ROOT / "tests/cad/bang-so" / table).read_text(encoding="utf-8"))
            if keep:
                d["drawings"] = [x for x in d["drawings"] if x["id"] in keep]
            params, out = pathlib.Path(tmp) / f"p{k}.json", pathlib.Path(tmp) / f"b{k}.dxf"
            params.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
            log = io.StringIO()
            with contextlib.redirect_stdout(log):
                code = build_mau.main([str(params), str(out)])
            if code != 0 or not out.exists():
                print(log.getvalue())
                print(f"FAIL  {name}: build_mau.py exit {code}")
                failed += 1
                continue
            results = dxf_check.check(str(out), "X-AREA", "A-WALL", "AC1032") + plan_check.check(str(out), d)
            bad = [r for r in results if r["status"] == "fail"]
            for r in bad:
                print(f"FAIL  {name}: {r['title']}: {r['details'][:5]}")
            errors = audit(cli, out)
            if errors:
                print(f"FAIL  {name}: CADCraft audit báo {errors} lỗi")
            ok = not bad and errors == 0
            passed += ok
            failed += not ok
            warned = [r["title"] for r in results if r["status"] == "warn"]
            print(f"{'ok  ' if ok else 'FAIL'} {name}: {len(results) - len(bad)}/{len(results)} phép đạt hoặc cần xem"
                  + (f"; cần xem: {', '.join(warned)}" if warned else ""))
        # A two-leaf door: the plan draws the pair of leaves its type says, one block at the hinge jamb.
        d = json.loads((ROOT / "tests/cad/bang-so/pho-da-nang.json").read_text(encoding="utf-8"))
        d["types"]["openings"]["P3"].update(width=1400, leaves=2)  # o3, the way in from the street
        d["drawings"] = [x for x in d["drawings"] if x["id"] == "plan:L1"]
        params, out = pathlib.Path(tmp) / "hai-canh.json", pathlib.Path(tmp) / "hai-canh.dxf"
        params.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            code = build_mau.main([str(params), str(out)])
        ok = code == 0 and out.exists()
        if ok:
            msp = ezdxf.readfile(str(out)).modelspace()
            pair = [e for e in msp.query('INSERT[layer=="A-DOOR"]') if e.has_attrib("ID")
                    and e.get_attrib_text("ID") == "o3"]
            arcs = [v for e in pair for v in e.virtual_entities() if v.dxftype() == "ARC"]
            results = plan_check.check(str(out), d)
            ok = (len(pair) == 1 and pair[0].dxf.name.startswith("CUA-1400-2-") and len(arcs) == 2
                  and not [r for r in results if r["status"] == "fail"])
        print(f"{'ok  ' if ok else 'FAIL'} cửa hai cánh: một block hai cánh ở má bản lề, plan_check không phép nào trượt")
        passed += ok
        failed += not ok
        # A project keeps a copy of build_mau.py as build.py and runs it from its own folder.
        proj = pathlib.Path(tmp) / "du-an"
        (proj / "out").mkdir(parents=True)
        (proj / "build.py").write_text((ROOT / "plugins/cad/lib/build_mau.py").read_text(encoding="utf-8"),
                                       encoding="utf-8")
        d = json.loads((ROOT / "tests/cad/bang-so/pho-da-nang.json").read_text(encoding="utf-8"))
        d["drawings"] = [x for x in d["drawings"] if x["id"] == "plan:L1"]
        (proj / "params.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        env = dict(os.environ, CAD_SKILL_DIR=str(ROOT / "plugins/cad"))
        r = subprocess.run([sys.executable, "build.py", "params.json", "out/a-01.dxf"], cwd=proj, env=env,
                           capture_output=True, text=True)
        ok = r.returncode == 0 and (proj / "out/a-01.dxf").exists() and not list(proj.rglob("*.bak"))
        print(f"{'ok  ' if ok else 'FAIL'} bản chép build.py chạy từ thư mục dự án"
              + ("" if ok else f": {r.returncode} {r.stdout[-300:]} {r.stderr[-300:]}"))
        passed += ok
        failed += not ok
    print(f"{passed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
