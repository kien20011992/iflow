#!/usr/bin/env python3
"""van_phong.py ghi|chep|xem … — the office library: the habits an architect nodded "for every
project" or "for this kind of building", kept in one file outside every repo, and copied into a
project's number table when used.

  van_phong.py ghi <key> <value as JSON> --nguon "<project, the architect's words>" [--loai <type>]
  van_phong.py chep <project folder>
  van_phong.py xem

The file is ${XDG_DATA_HOME:-~/.local/share}/cad/van-phong.json (CAD_VAN_PHONG names another), one
office, one file. An entry: key, value, scope (every project, or one building type of
assets/du-lieu-theo-loai.json such as `house_new`), source, date. A key is a data key of that file,
`assemblies` (the build-up table) or `layers` (the layer map for doc_ban_ve.py). A measurement of the
real world never goes in: the library holds choices, not what a site measures.

`chep` copies what applies to the project into its params.json: a data key into `defaults` with
`by: office`, the build-ups into `assemblies`, the layer map into layers.json beside it. A number a
person gave stays. An entry kept for another building type is not applied: one line says so, for the
architect to glance at in the round. The library changes later; a project keeps what was copied.

Exit 0 = done; 1 = refused (a measurement, an unknown key); 2 = unreadable.
"""
import argparse
import datetime
import json
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lib"))
sys.dont_write_bytecode = True
import du_lieu  # noqa: E402
SCHEMA = "cad-office/1"
EXTRA = ("assemblies", "layers")  # keys that are not data keys
EMPTY = "chưa có văn phòng xác nhận"


class Hong(Exception):
    """The library or the project's table cannot be read."""


def noi():
    """Where the library lives."""
    if os.environ.get("CAD_VAN_PHONG"):
        return pathlib.Path(os.environ["CAD_VAN_PHONG"])
    base = os.environ.get("XDG_DATA_HOME") or str(pathlib.Path.home() / ".local/share")
    return pathlib.Path(base) / "cad" / "van-phong.json"


def _json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise Hong(f"{path}: hỏng JSON ({e})") from e


def doc():
    p = noi()
    if not p.exists():
        return {"schema": SCHEMA, "entries": []}
    lib = _json(p)
    if not isinstance(lib, dict) or lib.get("schema") != SCHEMA or not isinstance(lib.get("entries"), list):
        raise Hong(f"{p}: không phải thư viện {SCHEMA}")
    return lib


def kieu(key, work):
    """The kind of a data key for one kind of work (new, renovation, fit_out), or for every work when
    `work` is None: a work cell may turn a design number into a measurement."""
    row = du_lieu.DATA["defaults"][key]
    cell = row.get(work) if work else None
    return cell.get("kind", row["kind"]) if isinstance(cell, dict) else row["kind"]


def dung_khuon(key, value):
    """Why a value cannot be kept for `assemblies` or `layers`, or None when it can."""
    if key == "assemblies":
        ok = isinstance(value, dict) and all(isinstance(a, dict) and isinstance(a.get("layers"), list) for a in value.values())
        return None if ok else "bảng cấu tạo là {mã: {what, layers: [{material, thickness}]}}"
    if key == "layers":
        ok = isinstance(value, dict) and all(isinstance(k, str) and (v is None or isinstance(v, str)) for k, v in value.items())
        return None if ok else "ánh xạ layer là {tên layer: vai trò hay null}"
    return None


def ghi(key, value, nguon, loai=None, today=None):
    """Record one habit; the line to print. Raises ValueError for a key or value that cannot go in."""
    rows = du_lieu.DATA["defaults"]
    if key not in rows and key not in EXTRA:
        raise ValueError(f"không có khoá {key!r} trong dữ liệu theo loại công trình (hay {', '.join(EXTRA)})")
    if loai is not None and loai not in du_lieu.DATA["types"]:
        raise ValueError(f"loại công trình {loai!r} không có; dùng một trong {', '.join(du_lieu.DATA['types'])}")
    if key in rows:
        work = du_lieu.DATA["types"][loai]["phieu"]["work"] if loai else None
        if kieu(key, work) == "measure":
            raise ValueError(f"{key} ({rows[key]['what']}) là số đo thế giới thật"
                             + (f" với {loai}" if loai else "") + ": thư viện văn phòng không giữ số đo")
    wrong = dung_khuon(key, value)
    if wrong:
        raise ValueError(wrong)
    if not str(nguon).strip():
        raise ValueError("cần --nguon: dự án và lời KTS đã gật")
    lib = doc()
    scope = loai or "all"
    lib["entries"] = [e for e in lib["entries"] if not (e["key"] == key and e["scope"] == scope)]
    lib["entries"].append({"key": key, "value": value, "scope": scope, "source": nguon,
                           "date": today or datetime.date.today().isoformat()})
    p = noi()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(lib, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, p)
    where = "mọi dự án" if scope == "all" else scope
    return f"Đã ghi vào thư viện văn phòng: {key} = {json.dumps(value, ensure_ascii=False)} ({where})"


def chep(folder):
    """Copy what applies into the project's params.json; the lines to print. A project keeps what
    was copied: a cell already filled by a person or by an earlier copy stays; only a number the model
    chose or took from data gives way. Needs the table's project block, which says the building type."""
    folder = pathlib.Path(folder)
    lib = doc()
    if not lib["entries"]:
        return [f"Thư viện văn phòng: {EMPTY}; dự án dùng số của dữ liệu theo loại công trình"]
    path = folder / "params.json"
    d = _json(path) if path.exists() else None
    if not isinstance(d, dict) or not isinstance(d.get("project"), dict) or not d["project"].get("type"):
        return ["Thư viện văn phòng: chưa chép, vì bảng số chưa có loại công trình (project.type, project.work); "
                "chép lại sau khi ghi phần project"]
    loai, work = du_lieu.loai(d), d["project"].get("work")
    out, defaults = [], d.setdefault("defaults", {})
    # a habit kept for this building type wins over one kept for every project
    for e in sorted(lib["entries"], key=lambda e: e["scope"] != "all"):
        key, value = e.get("key"), e.get("value")
        if e.get("scope") not in ("all", loai):
            out.append(f"Thư viện có {key} = {json.dumps(value, ensure_ascii=False)} cho {e.get('scope')}, "
                       "không phải loại công trình này: chưa áp, hỏi KTS có dùng không")
            continue
        if key not in du_lieu.DATA["defaults"] and key not in EXTRA:
            out.append(f"Thư viện có khoá {key!r} mà dữ liệu không còn: bỏ qua")
            continue
        if dung_khuon(key, value):
            out.append(f"Thư viện có {key} không đúng khuôn: bỏ qua ({dung_khuon(key, value)})")
            continue
        if key == "layers":
            if (folder / "layers.json").exists():
                out.append("layers.json của dự án giữ nguyên; ánh xạ layer của văn phòng không đè")
            else:
                (folder / "layers.json").write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n",
                                                    encoding="utf-8")
                out.append("Ánh xạ layer của văn phòng chép vào layers.json (cho doc_ban_ve.py --layers)")
        elif key == "assemblies":
            have = d.setdefault("assemblies", {})
            new = [code for code in value if code not in have]
            for code in new:
                have[code] = {**value[code], "by": "office"}
            if new:
                out.append(f"Bảng cấu tạo của văn phòng chép vào assemblies: {', '.join(new)}")
        elif kieu(key, work) == "measure":
            out.append(f"{key}: là số đo với dự án này, thói quen văn phòng không áp")
        else:
            own = defaults.get(key)
            if isinstance(own, dict) and (du_lieu.nguoi_dua(own.get("by")) or own.get("by") == "office"):
                if own.get("value") != value:
                    out.append(f"{key}: giữ {own.get('value')} đã có trong dự án (by: {own.get('by')}); thư viện nay ghi "
                               f"{json.dumps(value, ensure_ascii=False)}")
                continue
            defaults[key] = {"value": value, "by": "office"}
            out.append(f"{key} = {json.dumps(value, ensure_ascii=False)} theo thói quen văn phòng ({e.get('source')})")
    path.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return out


def xem():
    lib = doc()
    if not lib["entries"]:
        return [f"Thư viện văn phòng ({noi()}): {EMPTY}"]
    return [f"Thư viện văn phòng ({noi()}):"] + [
        f"  {e['key']} = {json.dumps(e['value'], ensure_ascii=False)} — {'mọi dự án' if e['scope'] == 'all' else e['scope']}; "
        f"{e['source']}, {e['date']}" for e in lib["entries"]]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="lenh", required=True)
    g = sub.add_parser("ghi")
    g.add_argument("key")
    g.add_argument("value", help="giá trị dạng JSON, ví dụ 2200 hay '\"i=2%%\"'")
    g.add_argument("--nguon", required=True)
    g.add_argument("--loai")
    c = sub.add_parser("chep")
    c.add_argument("project")
    sub.add_parser("xem")
    args = ap.parse_args(argv)
    try:
        if args.lenh == "ghi":
            try:
                value = json.loads(args.value)
            except json.JSONDecodeError:
                value = args.value
            lines = [ghi(args.key, value, args.nguon, args.loai)]
        elif args.lenh == "chep":
            lines = chep(args.project)
        else:
            lines = xem()
    except Hong as e:
        print(f"không đọc được: {e}", file=sys.stderr)
        return 2
    except ValueError as e:
        print(f"không ghi: {e}", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"không đọc được: {e}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
