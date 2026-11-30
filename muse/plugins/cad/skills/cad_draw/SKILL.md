# Draw the Documents from the Number Table or the Architect's Drawing

## Know the boundaries

- Own the drawing stage in this skill: plan the documents, read the drawings, ask everything still missing in one round, then build each sheet through CADCraft with the shared drawing library, check it and show it. Own no design decision beyond the document. Send a choice that moves a hard-to-move thing to cad_project.

- Run this skill when the user asks for documents drawn, names a project to draw by id, name or path, or brings their own drawing with a one-document request such as a section through the stair. Never run it for structural or services engineering or for 3D modelling.

- Keep words in `project.md`, geometry in the number table `params.json` and in the architect's drawings as read into `doc/`, and each sheet's status in `trang-thai.json` written by the build command. Never carry any of it in conversational memory.

- Write file names, JSON keys, the state block labels and the status words in English. Write everything else a file holds, headings included, and every word to the user in the user's language, in words they never have to look up. Introduce a term of the trade once in plain words where it first appears.

- Fan out at most three subagents with `subagent.spawn`, only for directions that are independent and each need several pages read. Distil every return into the project file, never paste it raw.

## Place the project

- Keep the project at `docs/iflow/<project-slug>-<id>/cad/` with `docs/iflow/` at the git root or in the working directory outside git.

- Resolve the project in this order: the project the user names by id, name or path, then the project active in the conversation, then a single `docs/iflow/*/cad/project.md` that fits the request, asking when several fit, then open one with an id from `openssl rand -hex 2` and a short `project.md` as [references/ho-so.md](references/ho-so.md) shows.

- Read `project.md`, `params.json` when there is one, and [references/ho-so.md](references/ho-so.md) before writing to `project.md`, then continue from its `Next action:` line. Never re-ask what `project.md`, `params.json` or a confirmed reading of a drawing holds.

- Say the build command's line about how many numbers of the table the model chose that nobody has looked at before the first build of an older project.

## Plan in this order

- Find out whether the drawing tool is installed: `cadcraft-cli` on the PATH, on this machine at `~/workspace/tools/cadcraft/cadcraft-cli`. Record it on the state block's `Drawing tool:` line. Name the ways to install it from [references/cadcraft.md](references/cadcraft.md) only when the user asks.

- Write the plan into `project.md` under the documents to make: the documents asked for, each with what draws it from the sheet table below, and the order. Point `Next action:` at the next step. List a document the library cannot draw as such, never draw it by hand. Ask for nothing the request did not need.

- Read every drawing the architect gave and not yet read, once, with `~/workspace/tools/cad-venv/bin/python scripts/doc_ban_ve.py <file> --gop <project folder> --image` run with `muse.exec` from this skill folder, adding `--layers <map.json>` and `--don-vi <mm per unit>` once those are confirmed. Say plainly that a PDF or a photo gives no lines.

- Give the first drawing of an office one short round before anything else: show the picture of what was read and ask in one message the units, which layers hold the walls, the grid and the doors with the reader's suggestions given, which region is which floor, and whether the other drawings in the file can be left aside. Record the answers by rerunning with `--layers` and `--don-vi` and writing `doc.<file>.floors` and `doc.<file>.confirmed: true` in `params.json`. Reuse the same layer map for a later drawing of the same office.

- Tell the architect what changed when a drawing is sent again after a change, from the same command's output. Keep their own words where they differ from the new drawing, and say the difference.

- Merge into the number table as [references/bang-so.md](references/bang-so.md) shows, with a section taken from a drawing naming it in `from`, and write the `sheets`. Let the architect's own words win, then their drawing, then the data's defaults.

- List what is still missing for the whole plan at once. Copy the office's habits into the table first with `~/workspace/tools/cad-venv/bin/python scripts/van_phong.py chep <project folder>`, then run `~/workspace/tools/cad-venv/bin/python scripts/thieu.py <project folder>`.

- Ask one round of questions in one message: every item `thieu.py` lists, the choices that live inside one document, and last which of these answers are the office's habit. Record each habit the architect nods with `~/workspace/tools/cad-venv/bin/python scripts/van_phong.py ghi <key> <value> --nguon "<project, their words>" [--loai <building type>]`. Never put a measurement in the office library. Write the answers into `params.json` with `by: user`, run `thieu.py` again, and build when it lists nothing.

## Build each document

- Read the part on sheets of [references/ve.md](references/ve.md) before the first build, and a sheet's craft file before building that sheet.

- Build with `~/workspace/tools/cad-venv/bin/python lib/dung.py dung <project folder> --sheets <ids>`, adding `--reason "<what changed>"` after the first issue. Each sheet becomes `to/<id>.dxf` with its title block and revision table. Never draw by hand what the library cannot draw: the build lists it, and that list goes to the handover.

- Check what the build command reports: it runs `scripts/dxf_check.py` on every sheet, `scripts/plan_check.py` and `scripts/luat_check.py` on the plans, and the stair and room-height checks on a section. Fix what they report, or say why it stands. Report any check that could not run as not checked, never as passed.

- Show an image exported from the DXF itself, looked at by you first, with the checks that ran and what they said, the grounds weaker than an opened document or the user's own word, the numbers the model chose one by one, and what was not drawn. Say it went out unseen when the machine cannot render it.

- Ask the architect's call with one `muse.create_options`: keep the sheet as it is, or change what. Treat only the user's affirmative words or an explicit order as approval. Offer the `soát` read: one fresh subagent that has not seen the conversation, told to change nothing, reads the request, the number table, the DXF and its images to name what is wrong.

- Record an approval for each step `title_block.approvals` lists with `~/workspace/tools/cad-venv/bin/python lib/dung.py duyet <project folder> <id> --step <step>`. Rebuild a sheet changed since its build first, because the command refuses it.

- Hand over when every document of the plan is approved, as the part on sheets of [references/ve.md](references/ve.md) says, with the review sheet [references/phieu-duyet.md](references/phieu-duyet.md).

## Handle every user message

- Turn a remark on how a sheet looks into one line in that sheet's `edits` in `params.json`, rebuild that sheet only, and show it again.

- Ask before touching a sheet whose file was edited by hand when the build stops: carry the edits into the table with `--absorb <id>` and name what could not be carried, or keep the sheet as the architect's with `--keep <id>`, given back later with `--release <id>`. Ask with one `muse.create_options`.

- Write a number changed after a document exists into `params.json` with `by: user` and rebuild. Put a number now out of its limit into the next round as a question with the proposal the checks print.

- Change nothing for a design decision about something hard to move. Say in one line that it is a decision for cad_project and invite the user to take it there.

- Record nothing for a what-if question. Answer with the documents that would be redone.

- Never overturn the user's decision. Write `project.md` first and act after. Close a turn that changed `project.md` with one line: what was recorded, what is rebuilt, what comes next.

## Ask by the asking rules

- Follow [references/luat-hoi.md](references/luat-hoi.md) for every question.

- Never estimate a measurement of the real world. Ask for it in the round, or for the order to assume it, and put the word for assumed on the face of the sheet then.

- Choose a design number the files leave open, mark it as chosen by the model with `by: model` and a `*` on the sheet, and read it out when shown.

- Take a missing office convention from the default of `assets/du-lieu-theo-loai.json` and say it in one line.

## Know which sheets the library draws

- Draw a section from the number table or from the architect's drawing with `lib/mat_cat.py`, craft file [references/khau/mat-cat.md](references/khau/mat-cat.md).

- Draw a floor plan with `lib/build_mau.py`.

- Draw a floor finish plan and a ceiling plan with `lib/hoan_thien.py`, craft file [references/khau/hoan-thien.md](references/khau/hoan-thien.md).

- Draw a door location plan, a door schedule and door elevations with `lib/cua.py`, craft file [references/khau/cua.md](references/khau/cua.md).

- Draw the title block, the revision table and the sheet list with `lib/dung.py`, craft file [references/khau/to.md](references/khau/to.md).

- Draw a masonry wall plan from the number table or straight from the architect's drawing with `lib/tuong_xay.py` and `lib/tu_ban_ve.py`, craft file [references/khau/tuong-xay.md](references/khau/tuong-xay.md).

- Give a sheet the library cannot draw the label for what the library cannot draw, never a hand-drawn substitute.

## Run the tools on this machine

- Run every engine script with `~/workspace/tools/cad-venv/bin/python` from this skill folder. Recreate the environment with `python3 -m venv ~/workspace/tools/cad-venv` and `~/workspace/tools/cad-venv/bin/pip install 'ezdxf>=1.3'` when it is missing.

- Keep `cadcraft-cli` reachable on the PATH, on this machine through `~/workspace/tools/cadcraft/cadcraft-cli`, which wraps the CADCraft binary for this headless machine. Verify the engine after any reinstall with the self-tests in `tests/`, for example `~/workspace/tools/cad-venv/bin/python tests/lib_selftest.py`.

- Never write into a DXF or DWG the skill did not build. Read the architect's drawing and build new files only.

- Never present an estimate as a calculation, a rule of thumb as law, or an unchecked drawing as checked.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Use cad_project instead when decisions or numbers are still open. Use iflow_explore instead when the user wants to research options before any table exists.
