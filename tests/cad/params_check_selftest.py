#!/usr/bin/env python3
"""Self-test of plugins/cad/scripts/params_check.py: the three sample number
tables in tests/cad/bang-so/ must come out with no error, and each copy with
one planted defect must come out with exactly one error, at the planted spot.

Standard library only. Run: python3 tests/cad/params_check_selftest.py
"""
import copy
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins/cad/scripts"))
sys.dont_write_bytecode = True  # leave no __pycache__ inside the skill
from params_check import check, load as load_file  # noqa: E402

SAMPLES = ROOT / "tests/cad/bang-so"


def load(name):
    return json.loads((SAMPLES / name).read_text(encoding="utf-8"))


def opening(d, level, oid):
    return next(o for o in d["floors"][level]["openings"] if o["id"] == oid)


def wrong_version(d):
    d["schema"] = "cad-params/0"
    return "schema"


def missing_levels(d):
    del d["levels"]
    return "levels"


def odd_phase(d):
    d["floors"]["L1"]["walls"][0]["phase"] = "half-built"
    return "floors.L1.walls[0].phase"


def decimal_mm(d):
    opening(d, "L1", "o2")["offset"] = 1000.5
    return "floors.L1.openings[1].offset"


def unknown_grid(d):
    d["floors"]["L2"]["rooms"][0]["at"][0][0] = "7"
    return "floors.L2.rooms[0].at"


def unknown_type(d):
    d["floors"]["L3"]["walls"][4]["type"] = "brick300"
    return "floors.L3.walls[4].type"


def opening_on_missing_wall(d):
    opening(d, "L2", "o3")["wall"] = "wZ"
    return "floors.L2.openings[2].wall"


def opening_overflows_wall(d):
    opening(d, "L1", "o1")["offset"] = 1000  # 1000 + 4000 > 5000 - 100
    return "floors.L1.openings[0].offset"


def duplicate_id(d):
    d["floors"]["L2"]["rooms"][1]["id"] = "r1"
    return "floors.L2.rooms[1].id"


def cluster_contains_itself(d):
    d["clusters"]["can-2N"]["placements"] = [
        {"cluster": "tang-dien-hinh", "at": [["a", 0], ["m", 0]], "by": "user"}]
    # The loop is reported from whichever cluster the search starts at.
    return ("clusters.can-2N.placements", "clusters.tang-dien-hinh.placements"), "tự chứa"


def setback_on_missing_edge(d):
    d["site"]["setbacks"].append({"edge": 9, "mm": 100, "by": "user"})
    return "site.setbacks[4].edge"


def negative_width(d):
    d["types"]["openings"]["P1"]["width"] = -800
    return "types.openings.P1.width"


def bool_rotation(d):
    d["floors"]["L1"]["furniture"][0]["rotate"] = False
    return "floors.L1.furniture[0].rotate"


def placements_not_a_list(d):
    d["placements"] = 5
    return "placements"


def placement_id_not_text(d):
    d["clusters"]["tang-dien-hinh"]["placements"][0]["id"] = [1]
    return "clusters.tang-dien-hinh.placements[0].id"


def beam_not_a_pair(d):
    d["structure"]["beam"]["value"] = 300
    return "structure.beam.value"


def odd_law_input(d):
    d["law_inputs"] = {"fire_resistance": {"value": "VI", "by": "model"}}
    return "law_inputs.fire_resistance.value"


def odd_regime(d):
    d["law_inputs"] = {"regime": {"value": "xa_hoi", "by": "user"}}  # not one of the data's regimes
    return "law_inputs.regime.value"


def wall_material_not_text(d):
    d["types"]["walls"]["int"]["material"] = 110  # a thickness typed where the material goes
    return "types.walls.int.material"


def odd_cluster_kind(d):
    d["clusters"]["can-2N"]["kind"] = "flat"
    return "clusters.can-2N.kind"


def unknown_default_key(d):
    d["defaults"] = {"curtain_pocket": {"value": 150, "by": "user"}}
    return "defaults.curtain_pocket"


def permit_without_height(d):
    d["project"]["depth"] = "permit"
    del d["types"]["openings"]["P1"]["height"]
    return "types.openings.P1.height"


def renovation_structure_assumed(d):
    d["project"]["work"] = "renovation"
    d["structure"]["beam"]["by"] = "user"  # the beam measured, the slab still the section's default
    return "structure.slab.by"


def renovation_default_guessed(d):
    d["project"]["work"] = "renovation"
    d["structure"]["slab"]["by"] = d["structure"]["beam"]["by"] = "user"
    d["defaults"] = {"wet_ceiling_drop": {"value": 300, "by": "model"}}
    return "defaults.wet_ceiling_drop.by"


def renovation_structure_not_a_table(d):
    d["project"]["work"] = "renovation"
    d["structure"] = [d["structure"]]
    return "structure"


def work_not_a_word(d):
    d["project"]["work"] = ["new"]
    d["defaults"] = {"curtain_slot": {"value": 150, "by": "user"}}
    return "project.work"


def object_without_by(d):
    del d["floors"]["L1"]["walls"][0]["by"]
    return "floors.L1.walls[0].by"


def unknown_by(d):
    d["floors"]["L1"]["walls"][0]["by"] = "kts"
    return "floors.L1.walls[0].by"


def level_without_by(d):
    del d["levels"][0]["by"]
    return "levels[0].by"


def renovation_slab_by_model(d):
    d["project"]["work"] = "renovation"
    d["structure"]["slab"]["by"] = "model"
    d["structure"]["beam"].update(by="discipline", discipline="kết cấu")
    return "structure.slab.by"


def discipline_without_name(d):
    d["floors"]["L1"]["walls"][0]["by"] = "discipline"
    return "floors.L1.walls[0].discipline"


def discipline_as_prefix(d):
    d["floors"]["L1"]["walls"][0]["by"] = "discipline:kết cấu"  # the name goes in its own field
    return "floors.L1.walls[0].by"


def by_a_discipline(d):
    """Sound: a discipline is a person who gives numbers, even a renovation's measured slab."""
    d["floors"]["L1"]["walls"][0].update(by="discipline", discipline="kết cấu")
    d["project"]["work"] = "renovation"
    for k in ("slab", "beam"):
        d["structure"][k].update(by="discipline", discipline="kết cấu")


def by_the_owner(d):
    """Sound: the owner is a person too."""
    d["types"]["openings"][next(iter(d["types"]["openings"]))]["by"] = "owner"


def house_renovation_without_plot(d):
    """Sound: a house renovation within its storeys keeps its plot outside the work, so no `site` is asked."""
    d["project"]["work"] = "renovation"
    for k in ("slab", "beam"):
        d["structure"][k]["by"] = "user"
    del d["site"]
    for f in d["floors"].values():
        for x in f.get("walls", []) + f.get("openings", []):
            x["phase"] = "existing"


def fit_out_flat(d):
    """Sound: a bare flat fitted out, its slab and beam measured, no plot."""
    d["project"].update(type="apartment", work="fit_out")
    for k in ("slab", "beam"):
        d["structure"][k]["by"] = "user"
    del d["site"]


def leaves_as_text(d):
    d["types"]["openings"]["P3"]["leaves"] = "2"
    return "types.openings.P3.leaves"


def own_foundation_misspelt(d):
    d["defaults"] = {"foundation": {"value": "coc", "by": "user"}}
    return "defaults.foundation.value"


def on_piles(d):
    """Sound: the structure's party chose piles."""
    d["structure"]["foundation"] = {"value": "pile", "by": "discipline", "discipline": "kết cấu"}


def section_only(d):
    """Only what the long section needs: no plot, no plan sheet, two door types off the cut without heights."""
    del d["site"]
    d["sheets"] = [{"id": "A-201", "name": "MẶT CẮT 1-1", "drawing": "section:1-1"}]
    for k in ("P1", "P2"):
        del d["types"]["openings"][k]["height"]


def section_only_with_plan(d):
    section_only(d)
    for k in ("P1", "P2"):
        d["types"]["openings"][k]["height"] = 2200
    d["sheets"].append({"id": "A-101", "name": "MẶT BẰNG TẦNG 1", "drawing": "plan:L1"})
    return "site"


def section_only_with_door_list(d):
    section_only(d)
    d["types"]["openings"]["P1"]["height"] = 2200
    d["sheets"].append({"id": "A-701", "name": "BẢNG THỐNG KÊ CỬA", "drawing": "door_schedule"})
    return "types.openings.P2.height"


def flights_not_adding_up(d):
    d["floors"]["L1"]["stairs"][0]["flights"] = [9, 12]  # 21 risers per flight against 20 in all
    return "floors.L1.stairs[0].flights"


def three_flights_on_a_u_turn(d):
    d["floors"]["L1"]["stairs"][0]["flights"] = [6, 7, 7]  # 20 risers, but a U-turn has two flights
    return ("floors.L1.stairs[0].flights", "2 vế")


def unknown_assembly(d):
    d["assemblies"] = {"S1": {"what": "Sàn tầng", "layers": [{"material": "Gạch", "thickness": 20}], "by": "user"}}
    d["levels"][1]["assembly"] = "S9"
    return "levels[1].assembly"


def assembly_total_off():
    """The sample's own slip: layers of 10, 5 and 33 written as 50 in all. A warning, not an error."""
    d = load("pho-da-nang.json")
    d["assemblies"] = {"S1": {"what": "Sàn lát gạch", "total": 50, "by": "user",
                              "layers": [{"material": "Gạch", "thickness": 10}, {"material": "Keo", "thickness": 5},
                                         {"material": "Vữa", "thickness": 33},
                                         {"material": "Sàn BTCT", "thickness": None}]}}
    rep = check(d)
    return rep.errors, [w for w in rep.warnings if w["path"] == "assemblies.S1.total"]


SOUND = [("pho-da-nang.json", section_only), ("pho-da-nang.json", by_a_discipline), ("pho-da-nang.json", by_the_owner),
         ("pho-da-nang.json", house_renovation_without_plot), ("pho-da-nang.json", fit_out_flat),
         ("pho-da-nang.json", on_piles)]


def new_house_without_plot(d):
    del d["site"]
    return "site"


def foundation_misspelt(d):
    d["structure"]["foundation"] = {"value": "coc", "by": "user"}
    return "structure.foundation.value"


def renovation_adds_a_storey(d):
    d["project"]["work"] = "renovation"
    for k in ("slab", "beam"):
        d["structure"][k]["by"] = "user"
    del d["site"]
    for name in ("L1", "L2"):  # the two lower storeys stand; L3, all new walls, is added
        for x in d["floors"][name]["walls"] + d["floors"][name]["openings"]:
            x["phase"] = "existing"
    return ("site", "L3")


def opening_on_kept_wall_without_phase(d):
    d["floors"]["L1"]["walls"][0]["phase"] = "existing"
    i = next(k for k, o in enumerate(d["floors"]["L1"]["openings"]) if o["wall"] == d["floors"]["L1"]["walls"][0]["id"])
    return f"floors.L1.openings[{i}].phase"


def fit_out_slab_by_model(d):
    d["project"].update(type="apartment", work="fit_out")
    del d["site"]
    d["structure"]["slab"]["by"] = "model"
    d["structure"]["beam"]["by"] = "user"
    return "structure.slab.by"


def sheet_on_missing_level(d):
    d["sheets"] = [{"id": "A-101", "name": "MẶT BẰNG", "drawing": "plan:L9"}]
    return "sheets[0].drawing"


def sheet_twice(d):
    d["sheets"] = [{"id": "A-101", "name": "MẶT BẰNG", "drawing": "plan:L1"},
                   {"id": "A-101", "name": "MẶT BẰNG KHÁC", "drawing": "plan:L2"}]
    return "sheets[1].id"


def approvals_not_a_list(d):
    d["title_block"] = {"lead": "KTS", "approvals": "Duyệt"}
    return "title_block.approvals"


def edit_on_two_objects(d):
    d["sheets"] = [{"id": "A-101", "name": "MẶT BẰNG", "drawing": "plan:L1",
                    "edits": [{"op": "move", "room": "r1", "door": "o1", "dx": 100}]}]
    return "sheets[0].edits[0]"


def note_without_text(d):
    d["sheets"] = [{"id": "A-101", "name": "MẶT BẰNG", "drawing": "plan:L1", "edits": [{"op": "note", "room": "r1"}]}]
    return "sheets[0].edits[0].text"


def dimension_on_a_room(d):
    d["sheets"] = [{"id": "A-101", "name": "MẶT BẰNG", "drawing": "plan:L1", "edits": [{"op": "dim", "room": "r1"}]}]
    return "sheets[0].edits[0]"


def edit_offset_not_whole(d):
    d["sheets"] = [{"id": "A-101", "name": "MẶT BẰNG", "drawing": "plan:L1",
                    "edits": [{"op": "move", "room": "r1", "dx": "300"}]}]
    return "sheets[0].edits[0].dx"


def edit_bad_face(d):
    d["sheets"] = [{"id": "A-101", "name": "MẶT BẰNG", "drawing": "plan:L1",
                    "edits": [{"op": "dim", "door": "o1", "face": "trên"}]}]
    return "sheets[0].edits[0].face"


def drawing_twice(d):
    d["drawings"].append({"id": "plan:L1", "origin": [0, 90000]})
    return "drawings[4].id"


DEFECTS = [
    ("pho-da-nang.json", section_only_with_plan),
    ("pho-da-nang.json", section_only_with_door_list),
    ("pho-da-nang.json", flights_not_adding_up),
    ("pho-da-nang.json", unknown_assembly),
    ("pho-da-nang.json", three_flights_on_a_u_turn),
    ("pho-da-nang.json", wrong_version),
    ("pho-da-nang.json", missing_levels),
    ("pho-da-nang.json", odd_phase),
    ("pho-da-nang.json", decimal_mm),
    ("pho-da-nang.json", unknown_grid),
    ("pho-da-nang.json", unknown_type),
    ("pho-da-nang.json", opening_on_missing_wall),
    ("pho-da-nang.json", opening_overflows_wall),
    ("pho-da-nang.json", duplicate_id),
    ("chung-cu-ktdd5.json", cluster_contains_itself),
    ("pho-da-nang.json", setback_on_missing_edge),
    ("pho-da-nang.json", negative_width),
    ("pho-da-nang.json", bool_rotation),
    ("pho-da-nang.json", placements_not_a_list),
    ("chung-cu-ktdd5.json", placement_id_not_text),
    ("pho-da-nang.json", drawing_twice),
    ("pho-da-nang.json", beam_not_a_pair),
    ("pho-da-nang.json", odd_law_input),
    ("pho-da-nang.json", odd_regime),
    ("pho-da-nang.json", wall_material_not_text),
    ("chung-cu-ktdd5.json", odd_cluster_kind),
    ("pho-da-nang.json", unknown_default_key),
    ("pho-da-nang.json", permit_without_height),
    ("pho-da-nang.json", renovation_structure_assumed),
    ("pho-da-nang.json", renovation_default_guessed),
    ("pho-da-nang.json", renovation_structure_not_a_table),
    ("pho-da-nang.json", work_not_a_word),
    ("pho-da-nang.json", object_without_by),
    ("pho-da-nang.json", unknown_by),
    ("pho-da-nang.json", level_without_by),
    ("pho-da-nang.json", renovation_slab_by_model),
    ("pho-da-nang.json", new_house_without_plot),
    ("pho-da-nang.json", fit_out_slab_by_model),
    ("pho-da-nang.json", renovation_adds_a_storey),
    ("pho-da-nang.json", foundation_misspelt),
    ("pho-da-nang.json", leaves_as_text),
    ("pho-da-nang.json", own_foundation_misspelt),
    ("pho-da-nang.json", opening_on_kept_wall_without_phase),
    ("pho-da-nang.json", discipline_without_name),
    ("pho-da-nang.json", discipline_as_prefix),
    ("pho-da-nang.json", sheet_on_missing_level),
    ("pho-da-nang.json", sheet_twice),
    ("pho-da-nang.json", approvals_not_a_list),
    ("pho-da-nang.json", edit_on_two_objects),
    ("pho-da-nang.json", note_without_text),
    ("pho-da-nang.json", dimension_on_a_room),
    ("pho-da-nang.json", edit_offset_not_whole),
    ("pho-da-nang.json", edit_bad_face),
]


def section_from_unknown_drawing(d):
    d["sections"][0]["from"] = "khong-co.dxf"
    return "sections[0].from"


def section_opening_without_height(d):
    d["sections"][0]["openings"] = [{"level": "L1", "at": 1000, "kind": "door", "sill": 0, "by": "user"}]
    return "sections[0].openings[0].height"


def section_stair_up_not_a_direction(d):
    d["sections"][0]["stairs"] = [{"level": "L1", "at": 1000, "up": "lên", "by": "user"}]
    return "sections[0].stairs[0].up"


def section_stair_flights_as_text(d):
    d["sections"][0]["stairs"] = [{"level": "L1", "at": 1000, "up": "+y", "flights": "9+9", "by": "user"}]
    return "sections[0].stairs[0].flights"


def drawing_entry_not_a_table(d):
    d["doc"] = {"A.dxf": "doc/aa.json"}
    return "doc.A.dxf"


def drawing_confirmed_as_text(d):
    d["doc"] = {"A.dxf": {"reading": "doc/aa.json", "confirmed": "rồi"}}
    return "doc.A.dxf.confirmed"


def measure_from_office(d):
    d["project"]["work"] = "renovation"
    d["defaults"] = {"wet_ceiling_drop": {"value": 300, "by": "office"}}  # renovated: a measurement
    for k in ("slab", "beam"):
        d["structure"][k]["by"] = "user"
    return ("defaults.wet_ceiling_drop.by", "thư viện văn phòng")


def office_on_a_level(d):
    d["levels"][0]["by"] = "office"  # a storey height is no office habit
    return "levels[0].by"


DEFECTS += [("pho-da-nang.json", measure_from_office), ("pho-da-nang.json", office_on_a_level)]
DEFECTS += [("pho-da-nang.json", f) for f in (section_from_unknown_drawing, section_opening_without_height,
                                               section_stair_up_not_a_direction, section_stair_flights_as_text,
                                               drawing_entry_not_a_table, drawing_confirmed_as_text)]


def matches(err, where):
    paths, words = (where if isinstance(where, tuple) else ((where,), None))
    if isinstance(paths, str):
        paths = (paths,)
    return err["path"] in paths and (words is None or words in err["msg"])


def duplicate_key(tmp):
    """A key written twice is lost by plain json.load; the loader names it."""
    text = (SAMPLES / "pho-da-nang.json").read_text(encoding="utf-8")
    text = text.replace('"2": 5000', '"2": 5000, "2": 5200', 1)
    path = pathlib.Path(tmp) / "dup.json"
    path.write_text(text, encoding="utf-8")
    d, dups = load_file(path)
    return check(d, dups).errors


def main():
    passed = failed = 0
    samples = sorted(p.name for p in SAMPLES.glob("*.json"))
    if len(samples) != 3:
        print(f"FAIL  expected the three sample tables in {SAMPLES}, found {samples}")
        return 1
    for sample in samples:
        rep = check(*load_file(SAMPLES / sample))
        if rep.errors:
            print(f"FAIL  {sample} should be clean: {rep.errors}")
            failed += 1
        else:
            passed += 1
    for sample, plant in DEFECTS:
        d = copy.deepcopy(load(sample))
        where = plant(d)
        errs = check(d).errors
        if len(errs) == 1 and matches(errs[0], where):
            passed += 1
        else:
            print(f"FAIL  {plant.__name__}: expected one error at {where}, got {errs}")
            failed += 1
    for sample, change in SOUND:
        d = copy.deepcopy(load(sample))
        change(d)
        errs = check(d).errors
        if errs:
            print(f"FAIL  {change.__name__}: expected no error, got {errs}")
            failed += 1
        else:
            passed += 1
    errs, warns = assembly_total_off()
    if not errs and len(warns) == 1 and "48" in warns[0]["msg"]:
        passed += 1
    else:
        print(f"FAIL  assembly_total_off: expected no error and one warning (48 against 50), got {errs} {warns}")
        failed += 1
    with tempfile.TemporaryDirectory() as tmp:
        errs = duplicate_key(tmp)
    if len(errs) == 1 and errs[0]["path"] == "2" and "hai lần" in errs[0]["msg"]:
        passed += 1
    else:
        print(f"FAIL  duplicate_key: expected one error for key '2', got {errs}")
        failed += 1
    print(f"{passed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
