#!/usr/bin/env python3
"""so_tay.py <type> <work> [--regime <value>] — the handbook of snags for one kind of job: what the data
(`overlooked` in assets/du-lieu-theo-loai.json) holds for this building type and kind of work, and for the
special regime when there is one (social housing and its kin, `regimes`), each under its angle of
references/luat-hoi.md, with how it is handled (looked up, computed, requested or asked) and its sources.

  so_tay.py house new
  so_tay.py apartment_building new --regime noxh

A kind of job the handbook lacks is said in one line, with what to do instead: walk the seven angles, look
up with sources, record what was found in the project. The handbook is written by the plugin's keeper,
never at run time.

Exit 0 = printed; 1 = refused (a type, work or regime the data does not know); 2 = the handbook is unreadable.
"""
import argparse
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "lib"))
sys.dont_write_bytecode = True
import du_lieu  # noqa: E402
from params_check import PROJECT_TYPES, WORKS  # noqa: E402

KINDS = {"law": "Luật: tra", "derived": "Suy: tính", "request": "Xin", "decision": "Quyết: hỏi, kèm đề nghị"}
RANKS = ("chính thức", "chính gốc", "thứ cấp", "liệt kê", "nước ngoài")
CORNERS = range(1, 8)  # the seven angles of references/luat-hoi.md, "Góc chung"


def loi(items, data=None):
    """What makes handbook items unusable, as lines; empty when they are sound. An item stands on one
    official source or on two sources."""
    data = data or du_lieu.DATA
    types, regimes = set(data["types"]), set(data["regimes"]["values"])
    errs, seen = [], set()
    if not isinstance(items, list):
        return ["overlooked.value phải là một danh sách"]
    for n, it in enumerate(items):
        if not isinstance(it, dict):
            errs.append(f"mục {n}: không phải một object")
            continue
        iid = it.get("id", f"mục {n}")
        if iid in seen:
            errs.append(f"{iid}: trùng id")
        seen.add(iid)
        errs += [f"{iid}: thiếu {k}" for k in ("item", "detail") if not str(it.get(k) or "").strip()]
        a = it.get("applies") if isinstance(it.get("applies"), dict) else {}
        t, reg = a.get("types"), a.get("regime")
        if not (isinstance(t, list) and t and all(isinstance(x, str) for x in t) and set(t) <= types):
            errs.append(f"{iid}: applies.types phải là danh sách khoá loại của 'types' ({', '.join(sorted(types))})")
        if "regime" in a and not (isinstance(reg, list) and reg and all(isinstance(x, str) for x in reg)
                                  and set(reg) <= regimes):
            errs.append(f"{iid}: applies.regime phải là danh sách chế độ của 'regimes' ({', '.join(sorted(regimes))})")
        c = it.get("corner")
        if c is not None and not (type(c) is int and c in CORNERS):
            errs.append(f"{iid}: corner phải là góc 1–7 hay null")
        if it.get("kind") not in KINDS:
            errs.append(f"{iid}: kind phải là một trong {', '.join(KINDS)}")
        src = it.get("sources")
        if not isinstance(src, list) or not all(isinstance(x, dict) and str(x.get("doc") or "").strip()
                                                and x.get("rank") in RANKS for x in src):
            errs.append(f"{iid}: sources phải là danh sách {{doc, rank}}, rank thuộc {', '.join(RANKS)}")
        elif not (any(x["rank"] == "chính thức" for x in src) or len(src) >= 2):
            errs.append(f"{iid}: cần một nguồn chính thức hay hai nguồn")
    return errs


def ap(type_, work, regime=None, data=None):
    """(name of the kind of job, the items that apply, the pending items of that type)."""
    data = data or du_lieu.DATA
    key = next((k for k, t in data["types"].items() if t["phieu"] == {"type": type_, "work": work}), None)
    name = data["types"][key]["name"] if key else f"{type_}, {work}"
    items = [it for it in data["overlooked"]["value"] if key in it["applies"]["types"]
             and ("regime" not in it["applies"] or regime in it["applies"]["regime"])]
    pending = [p for p in (data.get("overlooked_pending") or {}).get("value") or []
               if key and isinstance(p, dict) and p.get("type") == key]
    return name, items, pending


def nguon(it):
    return "; ".join(f"{x['doc']} ({x['rank']})" for x in it["sources"])


def in_ra(type_, work, regime=None, data=None):
    """The lines to print."""
    data = data or du_lieu.DATA
    name, items, pending = ap(type_, work, regime, data)
    out = []
    if regime:
        out.append(f"Chế độ đặc thù: {regime}, {data['regimes']['values'][regime]}.")
    if not items:
        out.append(f"Sổ tay chưa có loại việc này ({name}): đi bảy góc chung của references/luat-hoi.md, tra có "
                   "nguồn như luật hỏi đòi, ghi kết quả tra vào project.md. Không tự thêm mục sổ tay.")
    else:
        out.append(f"Sổ tay: {name}, {len(items)} vướng mắc có nguồn. Đi cùng bảy góc chung của "
                   "references/luat-hoi.md; mỗi mục dưới đây nằm dưới góc của nó.")
        for corner in [*CORNERS, None]:
            group = [it for it in items if it.get("corner") == corner]
            if not group:
                continue
            out.append(f"Góc {corner}" if corner else "Ngoài bảy góc")
            for it in group:
                out += [f"  {it['id']} {it['item']} [{KINDS[it['kind']]}]", f"      {it['detail']}",
                        f"      Nguồn: {nguon(it)}"]
    if regime and not any("regime" in it["applies"] for it in items):
        out.append(f"Sổ tay chưa có mục riêng cho chế độ {regime} với loại việc này: tra luật của chế độ đó có "
                   "nguồn (dòng applies.regime của assets/luat/vn.json, rồi văn bản), ghi vào project.md.")
    if pending:
        out.append("Chờ nguồn, chỉ là ví dụ khi đi qua góc chung, chưa phải luật:")
        out += [f"  - {p['item']}" + (f" (góc {p['general_corner']})" if p.get("general_corner") else "")
                for p in pending]
    return out


def main(argv=None):
    ap_ = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap_.add_argument("type", help=", ".join(PROJECT_TYPES))
    ap_.add_argument("work", help=", ".join(WORKS))
    ap_.add_argument("--regime")
    args = ap_.parse_args(argv)
    data = du_lieu.DATA
    try:
        regimes = data["regimes"]["values"]
        errs = loi(data["overlooked"]["value"], data) if isinstance(regimes, dict) else \
            ["regimes.values phải là một bảng {giá trị: nghĩa}"]
    except (KeyError, TypeError, AttributeError) as e:
        errs, regimes = [f"thiếu phần {e} trong file dữ liệu"], {}
    if errs:
        print("không đọc được sổ tay trong assets/du-lieu-theo-loai.json:", *errs, sep="\n  ", file=sys.stderr)
        return 2
    wrong = [f"loại công trình {args.type!r} không thuộc {', '.join(PROJECT_TYPES)}"] * (args.type not in PROJECT_TYPES)
    wrong += [f"kiểu việc {args.work!r} không thuộc {', '.join(WORKS)}"] * (args.work not in WORKS)
    wrong += [f"chế độ {args.regime!r} không thuộc {', '.join(regimes)}"] * (bool(args.regime) and args.regime not in regimes)
    if wrong:
        print("không in:", *wrong, sep="\n  ", file=sys.stderr)
        return 1
    print("\n".join(in_ra(args.type, args.work, args.regime, data)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
