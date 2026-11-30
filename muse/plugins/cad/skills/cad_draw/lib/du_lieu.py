"""Defaults by building type, from assets/du-lieu-theo-loai.json.

The question rules (references/luat-hoi.md, "Chọn dữ liệu theo loại công
trình") and the sheet steps read the same file in the same order: the
project's own type, then its kind of work (every renovation, every
building fitted out from bare, every new building), then `common`, then the
number the model picked (`model_pick`, only for design numbers and
conventions). A measurement or a decision has no pick: an empty one stops
the step, to be asked or measured. A work cell may change the kind, as a
renovation turns a design number into a measurement.
"""
import json
import pathlib

FILE = pathlib.Path(__file__).resolve().parents[1] / "assets" / "du-lieu-theo-loai.json"
DATA = json.loads(FILE.read_text(encoding="utf-8"))
CO_SAN = ("renovation", "fit_out")  # kinds of work on a structure already cast: its slab, beams, drains are measured


def loai(d):
    """The data's type key for the table's `project.type` and `project.work`,
    or None when the data has no such pair (then only `common` applies)."""
    p = d["project"]
    return next((k for k, t in DATA["types"].items()
                 if t["phieu"] == {"type": p.get("type"), "work": p.get("work")}), None)


def nguoi_dua(by):
    """True when `by` names a person: the skill's user, the owner, a discipline (whose
    name is in the object's own `discipline` field), or the architect's own drawing,
    read by scripts/doc_ban_ve.py. A number the model chose or took from data is not,
    and neither is a missing `by`. scripts/params_check.is_person is the checker's copy."""
    return by in ("user", "owner", "discipline", "drawing")


def ket_cau_do(d):
    """Slab and beam both given by a person, in `structure` or the table's own `defaults`."""
    s = {**d.get("defaults", {}), **d.get("structure", {})}
    return all(isinstance(s.get(k), dict) and nguoi_dua(s[k].get("by")) for k in ("slab", "beam"))


def lay(d, key, used=None):
    """The value of data key `key` for this project: the table's own `defaults`
    first, then the data. When `used` is a dict, it records {key: (what,
    value, where from)} for the handover list."""
    row = DATA["defaults"][key]
    k, work = loai(d), d["project"].get("work")
    w = row.get(work, {})
    kind = w.get("kind", row["kind"])
    own = d.get("defaults", {}).get(key)
    office = own is not None and own.get("by") == "office"  # the office's habit: stands for a choice, never a measurement
    if own is not None and kind in ("measure", "decision") and not (nguoi_dua(own.get("by")) or (office and kind == "decision")):
        raise ValueError(f"{key} ({row['what']}): là {kind} nên ghi by của người đưa hay đo (user, owner, discipline)"
                         + (", thư viện văn phòng không thay số đo" if office else ", không ghi số của AI ở defaults"))
    if own is not None:
        value, src = own["value"], f"bảng số của dự án, by: {own.get('by')}"
    elif k and row.get(k, {}).get("value") is not None:
        value, src = row[k]["value"], f"{DATA['types'][k]['name'].lower()}, {row[k]['certainty']}"
    elif w.get("value") is not None:
        value, src = w["value"], f"{DATA['works'][work]}, {w['certainty']}"
    elif row["common"]["value"] is not None:
        value, src = row["common"]["value"], f"dùng chung, {row['common']['certainty']}"
    elif "model_pick" in row and kind in ("design_number", "convention"):
        value, src = row["model_pick"], "AI chọn, chưa có nguồn"
    else:
        raise ValueError(f"{key} ({row['what']}): dữ liệu trống và là {kind}: xin, đo hay hỏi, "
                         f"rồi ghi vào bảng số" + (f". {w['note']}" if w.get("note") else ""))
    if used is not None:
        used[key] = (row["what"], value, src)
    return value


def chu(v):
    """A value as the handover list writes it: 600×600, or tile 600×600, …"""
    if isinstance(v, dict):
        return ", ".join(f"{k} {chu(x)}" for k, x in v.items())
    return "×".join(map(str, v)) if isinstance(v, list) else str(v)


def dong(used):
    """One handover line per default used, in the order first used."""
    return [f"mặc định: {what} = {chu(value)} ({src})" for what, value, src in used.values()]


__all__ = ["DATA", "loai", "nguoi_dua", "ket_cau_do", "lay", "chu", "dong"]
