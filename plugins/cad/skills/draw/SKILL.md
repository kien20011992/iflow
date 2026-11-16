---
name: draw
description: >-
  Make the documents an architect asks for — a section, a floor plan, a door
  schedule — from their own drawing (DWG or DXF, layers as their office
  names them) or from the project's number table: plan the documents, read
  the drawings, ask everything still missing in one round, then build each
  sheet through CADCraft with the shared drawing library, check it and show
  it. Takes a one-document request directly ("I have drawing A, I need a
  section through the stair") and opens the project folder itself when there
  is none. Reads and writes docs/iflow/<project>-<id>/cad/. Not for a design
  decision that moves a wall, a stair or the grid (that is /cad:project),
  structural or services engineering, or 3D modelling.
argument-hint: "<yêu cầu, hay dự án cần vẽ: id, tên hoặc đường dẫn>"
disable-model-invocation: true
---

# cad:draw — plan the documents, ask once, build them

`/cad:project` settles the decisions; this skill makes the documents. Core
invariant: **words live in `project.md`, geometry lives in the number table
(`params.json`) and in the architect's drawings as read into `doc/`, and
each sheet's status lives in `trang-thai.json`, written by the build
command** — never in conversational memory. Drawing decides nothing beyond
the document: a choice that moves a hard-to-move thing goes to
`/cad:project`.

Language: file names, JSON keys, the state block's labels and the status
words are English. Everything else a file holds, headings included, and
every word spoken to the user follow the user's language, in words they
never have to look up. This skill's own vocabulary — number table, reading,
round — stays in these files: in chat and in documents say the plain thing.
A term of the trade is introduced once in plain words where it first
appears.

Agents: never pass a `name`; at most three per fan-out, and only for
directions that are independent and each need several pages read — none
when the facts are in hand; an empty or off-task return gets one retry,
then do it inline. Every return is distilled into the project file, never
pasted raw.

## The project

The parts this skill shares with `/cad:project` — `lib/`, `scripts/`,
`assets/`, `references/` — sit in the plugin folder,
`${CLAUDE_SKILL_DIR}/../..`.

The project is the folder `docs/iflow/<project-slug>-<id>/cad/`. Resolve in
this order: the project the user names, by id, name or path → the project
active in the conversation → a single `docs/iflow/*/cad/project.md` that
fits the request (ask when several fit) → none: open one, with `<id>` from
`openssl rand -hex 2`, and a short `project.md` as
[ho-so.md](../../references/ho-so.md) shows: what is asked and by whom, the
documents to make, the state block.

Read `project.md`, `params.json` when there is one, and `ho-so.md` before
writing to `project.md`, then continue from its `Next action:`. Never
re-ask what `project.md`, `params.json` or a confirmed reading of a drawing
holds.

A project from before this way of working — its `project.md` lists seven
products with statuses — still draws: take its decisions and number table
as they stand, approved or not. The build command prints how many numbers
of the table the model chose that nobody has looked at; say that line
before the first build.

## After a compaction

Before the next exchange, re-read `${CLAUDE_SKILL_DIR}/SKILL.md`,
`project.md`, the craft file of the document in work, and the part on
sheets of [ve.md](../../references/ve.md). The compaction summary is a
pointer, not a source of truth.

## The plan, in this order

1. **The drawing tool.** Find out whether it is installed — `cadcraft-cli`,
   or `cadcraft.cli` under snap — and record it on the state block's
   `Drawing tool:` line. Never install it yourself; name the ways
   ([cadcraft.md](../../references/cadcraft.md)) only when the user asks.
2. **Write the plan.** The documents asked for, each with what draws it
   (the table under "Sheets the library draws") and the order, into
   `project.md` under the documents to make; point `Next action:` at the
   next step. A document the library cannot draw is listed as such, never
   drawn by hand. Ask for nothing the request did not need: one section
   asked is one section planned.
3. **Read every drawing the architect gave and not yet read**, once:
   `uv run ${CLAUDE_SKILL_DIR}/../../scripts/doc_ban_ve.py <file>
   --gop <project folder> --image`, with `--layers <map.json>` and
   `--don-vi <mm per unit>` once those are confirmed. It turns a DWG into
   DXF, reads the office's layers by their names, finds the plans and
   their floors, and records the reading in `params.json` (`doc`), with
   the levels written on the plans and the grid. A PDF or a photo gives no
   lines: say so; a number printed on it is used only as "not yet
   checked", confirmed in the round.
   - **The first drawing of an office** — `doc.<file>.confirmed` is not
     true — gets one short round before anything else: show the picture of
     what was read and ask, in one message, the units, which layers hold
     the walls, the grid and the doors (the reader's suggestions given),
     which region is which floor, and whether the other drawings in the file
     can be left aside. Record the answers: rerun with `--layers` and
     `--don-vi`, write `doc.<file>.floors` (region → floor) and
     `doc.<file>.confirmed: true` in `params.json`. A later drawing of the
     same office reuses the same layer map.
   - **A drawing sent again** after a change: the same command prints what
     changed against the previous reading — a grid line moved, walls
     moved, added or gone, doors added or gone. Tell the architect those
     lines. Where their own words differ from the new drawing, their words
     stay and the difference is said.
4. **Merge into the number table.** The reading already gave the levels
   and the grid, marked `by: drawing`. Write what the documents need as
   [bang-so.md](../../references/bang-so.md) shows — a section taken from a
   drawing names it in `from` — and the `sheets`. Who wins: the architect's
   own words, then their drawing, then the data's defaults.
5. **List what is still missing, for the whole plan at once.** First copy
   the office's habits into the table: `uv run
   ${CLAUDE_SKILL_DIR}/../../scripts/van_phong.py chep <project folder>`
   (`by: office`, once the table says the building type; what the project
   already holds stays; a habit kept for another building type is only
   named, to glance at in the round; an empty library says so). Then `uv run
   ${CLAUDE_SKILL_DIR}/../../scripts/thieu.py <project folder>`. It sorts
   each item: what the architect has and has not given, the real choices
   with a proposal, and what the table still lacks.
6. **One round of questions**, one message: every item `thieu.py` lists,
   the choices that live inside one document (where the cut runs and which
   way it looks when the request did not say, the type of rail, the door
   heights on the cut), and, last, one question: which of these answers
   are the office's habit, for every project or for this kind of building.
   Record each one the architect nods with `uv run
   ${CLAUDE_SKILL_DIR}/../../scripts/van_phong.py ghi <key> <value>
   --nguon "<project, their words>" [--loai <building type>]`; a
   measurement never goes in. Never ask what `project.md`, `params.json` or the
   drawing already holds: wall thickness, grid spacing, room names, the
   floors, the steps of each flight (each tread line drawn is one step).
   Write the answers into `params.json` with
   `by: user`, run `thieu.py` again; when it lists nothing, build.

## Each document

Read the part on sheets of [ve.md](../../references/ve.md) before the first
build, and a sheet's craft file before building that sheet.

1. **Build** with `uv run ${CLAUDE_SKILL_DIR}/../../lib/dung.py dung
   <project folder> --sheets <ids>`, adding `--reason "<what changed>"`
   after the first issue. Each sheet becomes `to/<id>.dxf` with its title
   block and revision table; the list sheet is rebuilt from the title
   blocks. What the library cannot draw is never drawn by hand: the build
   lists it, and that list goes to the handover.
2. **Check.** The build command runs `scripts/dxf_check.py` on every
   sheet, `scripts/plan_check.py` and `scripts/luat_check.py` (give it
   `law_inputs`) on the plans, and the stair and room-height checks on a
   section, including a stair read from a drawing; it prints what fails,
   and a sheet that fails is `failed`. Fix what they report, or say why it
   stands. CADCraft's `audit` and any check that could not run — no shell,
   no `uv`, no CADCraft — are reported as not checked, never as passed.
3. **Show** an image exported from the DXF itself, looked at by you first;
   with it the picture of how the drawing was read when one was, the
   checks that ran and what they said, the grounds weaker than an opened
   document or the user's own word, the numbers the model chose one by
   one, and what was not drawn. When the machine cannot render it, say it
   went out unseen.
4. **The architect's call.** One `AskUserQuestion`: keep the sheet as it
   is, or change what. Only the user's affirmative words or an explicit
   order approve; questions, praise, hedging and silence do not. When the
   user answers `soát`, one general-purpose agent that has not seen the
   conversation, told to change nothing, reads the request, the number
   table, the DXF and its images to name what is wrong; fold in what
   holds, give each rejected finding one line. Record an approval for each
   step `title_block.approvals` lists (one "Duyệt" when it lists none):
   `uv run ${CLAUDE_SKILL_DIR}/../../lib/dung.py duyet <project folder>
   <id> --step <step>`. A sheet changed since its build is refused: rebuild
   it first.

When every document of the plan is approved, hand over as the part on
sheets of `ve.md` says, with the review sheet
[phieu-duyet.md](../../references/phieu-duyet.md).

## Every user message

- A remark on how a sheet looks — move a label, add a note, add a
  dimension — → one line in that sheet's `edits` in `params.json`
  ([bang-so.md](../../references/bang-so.md), "Tờ và khung tên"), rebuild
  that sheet only, and show it again.
- The build stops because a sheet's file was edited by hand → never
  overwrite it unasked: ask whether to carry the edits into the table
  (`--absorb <id>`, then name what could not be carried) or to keep the
  sheet as the architect's (`--keep <id>`, given back later with
  `--release <id>`), one `AskUserQuestion`.
- A number changed after a document exists — a floor height, a door
  height → write it into `params.json` (`by: user`) and rebuild. The build
  prints which sheets changed, and says so when a sheet the architect keeps
  would now come out different. The checks print the consequence in
  numbers, for instance "riser 180 over the limit, one more riser, the
  flight 260 longer"; a number now out of its limit goes into the next
  round, as a question with that proposal.
- A design decision about something hard to move — move the stair, add or
  remove a wall, change the grid, change how a room is reached → change
  nothing; say in one line that it is a decision for `/cad:project`, and
  invite the user to type it there.
- A question such as "what if the door were wider?" → record nothing;
  answer with the documents that would be redone.
- Never overturn the user's decision. Write `project.md` first, act after.
  A turn that changed `project.md` closes with one line: what was
  recorded, what is rebuilt, what comes next.

## Asking

Short form of [luat-hoi.md](../../references/luat-hoi.md) for drawing.

- **A measurement of the real world is never estimated.** A document that
  needs one the files lack asks for it in the round, or for the order to
  assume it — then the word for "assumed" goes on the face of the sheet.
- **A design number** the files leave open is chosen, marked as chosen by
  the model (`by: model`, a `*` on the sheet), and read out when shown.
- A missing office convention takes the default of
  `assets/du-lieu-theo-loai.json`, said in one line.

## Sheets the library draws

| Sheet | Draws it | Craft file |
|---|---|---|
| Section, from the number table or from the architect's drawing (`from`) | `lib/mat_cat.py` | [mat-cat.md](../../references/khau/mat-cat.md) |
| Floor plan | `lib/build_mau.py` | — |
| Floor finish plan and ceiling plan | `lib/hoan_thien.py` | [hoan-thien.md](../../references/khau/hoan-thien.md) |
| Door location plan, door schedule, door elevations | `lib/cua.py` | [cua.md](../../references/khau/cua.md) |
| Title block, revision table, sheet list | `lib/dung.py` | [to.md](../../references/khau/to.md) |
| Masonry wall plan, from the number table or straight from the architect's drawing (`from` on the sheet) | `lib/tuong_xay.py`, `lib/tu_ban_ve.py` | [tuong-xay.md](../../references/khau/tuong-xay.md) |

A craft file's "Ô quyết định" types each cell as in
[luat-hoi.md](../../references/luat-hoi.md). A "none yet" sheet takes the
label for what the library cannot draw.

## Who does what

Whoever the user named for structure, fire or services calculates and
answers for them. The model draws geometry, dimensions, text, the title
block and the DXF of each sheet; the architect does plotting, large-scale
details, line polish, and signs. Never present an estimate as a
calculation, a rule of thumb as law, or an unchecked drawing as checked.

## Out of scope

Editing a DXF or DWG the skill did not build: it reads the architect's
drawing and builds new files; it never writes into theirs. After the
architect has edited a delivered file by hand, a rebuild does not carry
those edits unless asked (`--absorb`).
