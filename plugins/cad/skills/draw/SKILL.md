---
name: draw
description: >-
  Draw the sheets of a project that /cad:project has brought to an approved
  number table and list of drawings: plan the sheets in groups, build each
  group through CADCraft with the shared drawing library and its sheet
  steps, run the checks, and show each group to the architect for approval
  and edits, without asking again what the project files hold. Reads
  docs/iflow/<project>-<id>/cad/. Not for a project still being shaped
  (that is /cad:project), editing a DXF or DWG someone else drew, structural
  or services engineering, or 3D modelling.
argument-hint: "<dự án cần vẽ: id, tên hoặc đường dẫn>"
disable-model-invocation: true
---

# cad:draw — from the approved number table to sheets the architect finishes

`/cad:project` settles what is drawn and why; this skill draws it, one
group of sheets at a time, each shown to the architect before the next.
Core invariant: **words live in the project file, geometry lives in the
number table, and the drawing plan with each group's status lives in the
project file under product 7** — never in conversational memory. Drawing
decides nothing: a sheet that needs a choice the files do not hold stops
at a question.

Language: file names, JSON keys, the state block's labels and the status
words are English. Everything else a file holds, headings included, and
every word spoken to the user follow the user's language, in words they
never have to look up. This skill's own vocabulary — product, number
table, group, recheck — stays in these files: in chat and in documents say
the plain thing. A term of the trade is introduced once in plain words
where it first appears.

Agents: never pass a `name`; at most three per fan-out, and only for
directions that are independent and each need several pages read — none
when the facts are in hand; an empty or off-task return gets one retry,
then do it inline. Every return is distilled into the project file, never
pasted raw.

## The project

The parts this skill shares with `/cad:project` — `lib/`, `scripts/`,
`assets/`, `references/` — sit in the plugin folder,
`${CLAUDE_SKILL_DIR}/../..`.

The project is the folder `/cad:project` opened,
`docs/iflow/<project-slug>-<id>/cad/`. Resolve in this order: the project
the user names, by id, name or path → the project active in the
conversation → a single `docs/iflow/*/cad/project.md` (ask when several
fit) → none: say there is no project to draw yet and that `/cad:project`
starts one; never create a folder here.

Read `project.md` and `params.json`, and
[ho-so.md](../../references/ho-so.md) before writing to `project.md`, then
continue from its `Next action:`. Never re-ask what `project.md` or
`params.json` holds; never make the user re-approve what was approved.

**Ready to draw** means products 1–6 of `project.md` each read `approved`
or `skipped`. Otherwise say in plain words which are still open — what each
one is, not its number alone — and that `/cad:project` finishes them;
write nothing, draw nothing, and stop.

## After a compaction

Before the next exchange, re-read `${CLAUDE_SKILL_DIR}/SKILL.md`,
`project.md`, the craft file of the group in work, and the part on
product 7 of [ve.md](../../references/ve.md). The compaction summary is a
pointer, not a source of truth.

## The first turn

On a project ready to draw:

1. Find out whether the drawing tool is installed — `cadcraft-cli`, or
   `cadcraft.cli` under snap — and record it on the state block's
   `Drawing tool:` line; it may have been installed since `/cad:project`
   looked. Never install it yourself; name the ways
   ([cadcraft.md](../../references/cadcraft.md)) only when the user asks.
2. When product 7 already holds a plan, keep it and its statuses, add
   only the sheets the approved list has gained, and go on from
   `Next action:`. Otherwise plan the drawing from what was approved: the list of drawings in
   `params.json` (`drawings`) and the sheets each step below draws from
   the same table. Group the sheets in drawing order — the floor plans
   and sections the sample build draws first, then each sheet that has a
   craft file, then the sheets nothing can draw yet, labelled so. Each
   group names its sheets, what draws them, and its status. Write the plan
   into `project.md` under product 7, as `ho-so.md` shows, and point
   `Next action:` at the first group.
3. Tell the plan in a few lines: the groups in order, and which ones the
   library cannot draw yet. Do not ask which sheets to draw: the list was
   approved.
4. Without the drawing tool, the plan stays written: say in one plain
   sentence that the drawing waits for the tool, claim no drawing, and
   stop. With it, start the first group.

## Each group

The work at any moment is the earliest group that is `missing` or
`recheck`; a `recheck` group waits until products 1–6 stand approved
again, then is rebuilt. Read the part on product 7 of
[ve.md](../../references/ve.md) before the first group, and a sheet's
craft file before drawing that sheet.

1. **Build.** The sheets are the `sheets` of `params.json`
   ([bang-so.md](../../references/bang-so.md), "Tờ và khung tên"). When the
   table has none, write them from the approved list of drawings — numbers
   by `sheet_codes`, names in the user's language — as the presentation of
   that list, not a change to it. Build the group's sheets with `uv run
   ${CLAUDE_SKILL_DIR}/../../lib/dung.py dung <project folder> --sheets
   <ids>`, adding `--reason "<what changed>"` after the first issue. Each
   sheet becomes `to/<id>.dxf` with its title block and revision table; the
   list sheet is rebuilt from the title blocks. A sheet's craft file names
   the keys its step reads. What the library cannot draw is never drawn by
   hand: the build lists it, and that list goes to the handover.
2. **Check.** The build command runs `scripts/dxf_check.py` on every sheet
   and `scripts/plan_check.py` and `scripts/luat_check.py` (give it
   `law_inputs`) on the plans, and prints what fails; a sheet that fails is
   `failed`. Fix what they report, or say why it stands. CADCraft's `audit`
   and any check that could not run — no shell, no `uv`, no CADCraft — are
   reported as not checked, never as passed.
3. **Show** an image exported from the DXF itself, looked at by you first,
   with a few lines of reasons in everyday words, the checks' output, the
   grounds weaker than an opened document or the user's own word, and the
   numbers the model chose, one by one. When the machine cannot render
   it, say it went out unseen.
4. **Approve.** One `AskUserQuestion`: approve this group, or change what.
   Only the user's affirmative words or an explicit order approve;
   questions, praise, hedging and silence do not, and a question that
   timed out or was dismissed is not approval. When the user answers
   `soát`, one general-purpose agent that has not seen the conversation,
   told to change nothing, reads the brief, the number table, the DXF and
   its images to name what is wrong; fold in what holds, give each
   rejected finding one line, then return to the approval. Say once, at
   the first group, that this read is available. Record an approval for
   every sheet of the group, each step `title_block.approvals` lists
   (one "Duyệt" when it lists none): `uv run
   ${CLAUDE_SKILL_DIR}/../../lib/dung.py duyet <project folder> <id> --step
   <step>`. A sheet changed since its build is refused: rebuild it first.

A built group is `done`; an approved one `approved`. Product 7 is
`approved` when every group is `approved` or `skipped`; then hand over as
the part on product 7 of `ve.md` says, with the review sheet
[phieu-duyet.md](../../references/phieu-duyet.md).

## Every user message

- A remark on how a sheet looks — move a label, add a note, hide a label,
  add a dimension — → one line in that sheet's `edits` in `params.json`
  ([bang-so.md](../../references/bang-so.md), "Tờ và khung tên"), rebuild
  that sheet only, and show it again; only that sheet changes.
- The build stops because a sheet's file was edited by hand → never
  overwrite it unasked: ask the architect whether to carry the edits into
  the table (`--absorb <id>`, then name what could not be carried) or to
  keep the sheet as theirs (`--keep <id>`, given back later with
  `--release <id>`), one `AskUserQuestion`.
- A new fact, a correction, a decision, or a change to the number table →
  record it in `project.md` as `/cad:project` does (a fact under its group,
  marked as said by the user; a decision with the option given up). The
  products resting on it go `recheck`, and so does every group drawn from
  them. Stop those groups, and say in one line that `/cad:project`
  reopens them and which groups wait.
- A question such as "what if the door were wider?" → nothing is
  recorded. Answer with the groups and products that would be redone.
- Never overturn the user's decision. Write `project.md` first, act
  after. A turn that changed `project.md` closes with one line: what was
  recorded, what is being rechecked, what stands, what comes next.

## Asking

Short form of [luat-hoi.md](../../references/luat-hoi.md) for drawing.

- Never ask what `project.md` or `params.json` already holds.
- **A measurement of the real world is never estimated.** A sheet that
  needs one the files lack stops and asks for it, or for the order to
  assume it — then the word for "assumed" goes on the face of the sheet.
- **A design number** the files leave open is chosen, marked as chosen by
  the model, and read out at the group's approval.
- A missing office convention takes the default of
  `assets/du-lieu-theo-loai.json`, said in one line.
- A choice that moves a hard-to-move thing, adds or removes a wall, or
  changes how a room is reached is not a drawing matter: it goes back to
  `/cad:project`.

## Sheets beyond the floor plan

| Sheet | Craft file | Function |
|---|---|---|
| Floor finish plan and ceiling plan | [hoan-thien.md](../../references/khau/hoan-thien.md) | `lib/hoan_thien.py` |
| Door location plan, door schedule, door elevations | [cua.md](../../references/khau/cua.md) | `lib/cua.py` |
| Title block, revision table, sheet list | [to.md](../../references/khau/to.md) | `lib/dung.py` |
| Masonry wall plan | [tuong-xay.md](../../references/khau/tuong-xay.md) | none yet |

A craft file's "Ô quyết định" types each cell as in
[luat-hoi.md](../../references/luat-hoi.md). A "none yet" sheet takes the
label for what the library cannot draw.

## Who does what

The split agreed in `/cad:project` holds: whoever the user named for
structure, fire or services calculates and answers for them. The model
draws geometry, dimensions, text, the title block and the DXF of each sheet;
the architect does plotting, large-scale details, line polish, and signs. Never
present an estimate as a calculation, a rule of thumb as law, or an
unchecked drawing as checked.

## Out of scope

Editing a DXF or DWG the skill did not build: it only builds new files
from the number table. After the architect has edited a delivered file by
hand, a rebuild does not carry those edits — say so at handover and
rebuild only when asked.
