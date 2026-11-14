"""Defaults by building type, from assets/du-lieu-theo-loai.json.

The question rules (references/luat-hoi.md, "Chọn dữ liệu theo loại công
trình") and the sheet steps read the same file in the same order: the
project's own type, then its kind of work (every renovation, every new
building), then `common`, then the number the model picked (`model_pick`,
only for design numbers and conventions). A measurement or a decision has no
pick: an empty one stops the step, to be asked or measured. A work cell may
change the kind, as a renovation turns a design number into a measurement.
"""
import json
import pathlib

FILE = pathlib.Path(__file__).resolve().parents[1] / "assets" / "du-lieu-theo-loai.json"
DATA = json.loads(FILE.read_text(encoding="utf-8"))


def loai(d):
    """The data's type key for the table's `project.type` and `project.work`,
    or None when the data has no such pair (then only `common` applies)."""
    p = d["project"]
    return next((k for k, t in DATA["types"].items()
                 if t["phieu"] == {"type": p.get("type"), "work": p.get("work")}), None)


def lay(d, key, used=None):
    """The value of data key `key` for this project. When `used` is a dict, it
    records {key: (what, value, where from)} for the handover list."""
    row = DATA["defaults"][key]
    k, work = loai(d), d["project"].get("work")
    w = row.get(work, {})
    kind = w.get("kind", row["kind"])
    if k and row.get(k, {}).get("value") is not None:
        value, src = row[k]["value"], f"{DATA['types'][k]['name'].lower()}, {row[k]['certainty']}"
    elif w.get("value") is not None:
        value, src = w["value"], f"{DATA['works'][work]}, {w['certainty']}"
    elif row["common"]["value"] is not None:
        value, src = row["common"]["value"], f"dùng chung, {row['common']['certainty']}"
    elif "model_pick" in row and kind in ("design_number", "convention"):
        value, src = row["model_pick"], "máy chọn, chưa có nguồn"
    else:
        raise ValueError(f"{key} ({row['what']}): dữ liệu trống và là {kind}: xin, đo hay hỏi, "
                         f"rồi ghi vào bảng số" + (f". {w['note']}" if w.get("note") else ""))
    if used is not None:
        used[key] = (row["what"], value, src)
    return value


def _chu(v):
    if isinstance(v, dict):
        return ", ".join(f"{k} {_chu(x)}" for k, x in v.items())
    return "×".join(map(str, v)) if isinstance(v, list) else str(v)


def dong(used):
    """One handover line per default used, in the order first used."""
    return [f"mặc định: {what} = {_chu(value)} ({src})" for what, value, src in used.values()]


__all__ = ["DATA", "loai", "lay", "dong"]
