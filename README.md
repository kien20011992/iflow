# iflow

Claude Code plugin `i` — eight skills, invoked as `/i:<name>`:

| Skill | Use it for |
|---|---|
| `i:flow` | Shape a large or unsettled undertaking into approved vertical slices, then run them; state lives in `docs/iflow/<topic>-<id>/iflow.md`, and the finished result is copied to `assets/iflow/`. Every task directory ends in a short id, so you can point any skill at a task by it ("nhiệm vụ a7f3"); no skill joins an existing task directory on its own. `/i:flow fast <topic>` skips the discussion and goes straight to the list of parts for your approval. User-invoked only; recommends `/i:lite` when one plan is enough. |
| `i:lite` | Settle one unclear task with you, then build and prove it under a single plan you approve; `/i:lite fast <task>` skips the discussion. For several parts approved one by one, use `i:flow`. User-invoked only. |
| `i:debug` | Reproduce a defect and prove its cause from a fresh context; the fix stays with the caller. |
| `i:test` | Write new tests in the project's own test runner; expected results come from your requirements and docs, and are written down before the code is read. With no scope named it tests what just changed, up to three unrelated surfaces one after another. `/i:test <scope> · only what is missing` lists what has no test yet and writes nothing. |
| `i:explore` | Understand an unfamiliar topic layer by layer before deciding anything. |
| `i:gamify` | Turn a months-long pursuit into a game a Claude session runs. User-invoked only. |
| `i:how` | Learn how this repo's code works or what a recent change did, part by part with the reason behind each part, then answer its questions until you can explain it yourself; draws a page when a picture explains better. Call it by name: `/i:how vừa làm gì vậy?`, `/i:how luồng đăng ký chạy thế nào?`. Reads only. User-invoked only. |

A `SessionStart` hook prints resume pointers for unfinished `i:flow` dossiers in the current project, and stays silent when there are none. A `PostToolUse` hook runs the dossier checker after every `Edit` or `Write` to a `docs/iflow/*/iflow.md` and hands any violation back to Claude; it ignores every other file.

## Keeping the context small

`i:flow` and `i:gamify` keep every fact the next step needs in files, so the conversation before a gate can be thrown away once the gate passes:

- `i:flow`: at the plan-mode approval prompt pick the option that clears the context; every plan it submits reminds you of this. The next step re-reads its SKILL.md and the dossier (`docs/iflow/<topic>-<id>/iflow.md` plus the slice file) and continues. Worth it when the conversation before the gate was long: the Shape discussion, or the slices already built.
- `i:gamify`: between two slices type `/clear`, then `/i:gamify <game> dựng tiếp`; between two play sessions, `/clear` then `/i:gamify <game> chơi tiếp`. Both resume from `gamemaster/plan.md`.

`i:lite` has one plan, and the context before its gate is mostly the code reading its build still needs, so clearing gains nothing there. `i:debug` and `i:test` already start from an empty context (`context: fork`). `i:how` and `i:explore` are dialogues: clearing loses the thread, so leave them alone.

## Behaviour evals

`claude plugin eval` runs the cases under `evals/*/` (each a `prompt.md` plus `graders/`) in a fresh headless session with only this plugin loaded, and grades what the run did. The four cases check behaviour that ends on its own, because a headless run cannot pass an approval gate:

| Case | What must happen |
|---|---|
| `flow-too-light` | `/i:flow` on a one-plan task answers with one line pointing at `/i:lite` and writes nothing. |
| `lite-too-big` | `/i:lite` on a request naming several parts to approve one by one answers with one line pointing at `/i:flow` and writes nothing. |
| `flow-fast-to-gate` | `/i:flow fast` on a fixture repo writes a draft carrying `Shape draft:`, `Repo:` and a slice table, edits no code and creates nothing under `docs/` before the gate. Plan mode is unavailable headless, so the case tells the session its plans directory is `.plans`. |
| `flow-resume-dossier` | `/i:flow nhiệm vụ a7f3` on a fixture dossier reads `iflow.md` and the slice file `Current slice:` points at, asks nothing, and starts no new Shape. |

Run them from the plugin root; `--scaffold` lets the two fixture cases build their repo, `--allow-tools Write` lets the draft be written, `--ablation none` skips the no-plugin baseline these cases do not need:

```
claude plugin eval . --scaffold --allow-tools Write --ablation none --no-publish
```

Each case runs three times by default (`--runs 1` while iterating); one full run is about twelve sessions. Results land in `evals/results/`, which is gitignored. `Bash` is not granted: the OS sandbox it needs is refused on a machine without `socat`, and none of the cases needs it.

## The cad plugin

The marketplace also carries a second plugin, `cad` (`plugins/cad/`, install with `claude plugin install cad@iflow`), for architectural drafting beside an architect. It has two skills, both user-invoked only, sharing one drawing library, its checkers and its data in the plugin folder; a project's state lives in `docs/iflow/<project>-<id>/cad/`.

| Skill | What it does |
|---|---|
| `cad:project` | Settles what a project decides before anything is drawn: the facts a design rests on, with sources; the questions usually overlooked, asked in one round; directions that fit, for you to choose; the number table and the set of documents to make. A request for one document with nothing to decide outside it is recorded and handed to `cad:draw` at once. |
| `cad:draw` | Makes the documents you ask for, from your own DWG or DXF (layers as your office names them) or from the number table: plans them, reads the drawing, asks everything missing in one round, then builds, checks and shows each sheet through CADCraft. Takes a one-document request directly and opens the project folder itself. Needs CADCraft installed. |

### Testing the cad plugin

The cad plugin has its own tests, kept apart from the cases above so that the command above still costs what it says. Three layers, cheapest first:

| Layer | Command | Cost | What it tells you |
|---|---|---|---|
| Free checks | `tests/cad.sh` | seconds, no API call | The two skills' files and the plugin's manifest entry keep the contracts the fixtures and `CLAUDE.md` rely on, every pointer resolves, and each checker still names its planted defects. |
| Behaviour cases | `tests/cad/run-evals.sh` | eleven sessions per run of the suite, about 7–9 USD (estimate) | What Claude does with eleven kinds of opening message, graded by what it wrote and by a judge model; then one page to review. |
| A delivered drawing | `uv run plugins/cad/scripts/dxf_check.py FILE.dxf`, then the sheet in `plugins/cad/references/phieu-duyet.md` | free, plus fifteen minutes of an architect | Whether the file is sound when read by something that is not CADCraft, and whether an architect could use it in AutoCAD. |

The behaviour cases live in `plugins/cad/evals/`; eight open with `/cad:project`, three with `/cad:draw`:

| Case | What must happen |
|---|---|
| `cad-brief` | A bare brief opens a project file, puts a first cut on the table with its guesses marked, and asks only facts the owner holds — nothing about layers or fonts, no planning figure stated as verified. |
| `cad-sketch-defects` | An architect's sketch carrying three planted defects (building wider than its plot, a bedroom nobody can reach, windows on the boundary) becomes a number table whose report names all three, asks instead of moving a wall, and claims no drawing. |
| `cad-owner-assumed` | An owner with an unmeasured house who says "just draw it" gets rough work marked as assumed, a list of what to measure, and no exact-looking layouts. |
| `cad-late-fact` | On a fixture project, a planning paper arriving after the layout was chosen is recorded, its consequence is given in numbers, and the user's decisions stand until they choose. |
| `cad-what-if` | On the same fixture, "what if we add a floor?" is answered with what would have to be redone, and nothing is written or edited. |
| `cad-quick-fact` | A one-turn factual question gets a direct answer that states how sure it is, and opens no project folder. |
| `cad-hotel-before-table` | On a hotel fixture whose layout was just chosen and whose floor heights are only the AI's estimate, `/cad:project` asks for the floor heights before building any number table. |
| `cad-draw-not-ready` | On the same fixture, "move the stair to the back wall, then draw" typed into `/cad:draw` is named a design decision for `/cad:project`, and nothing is written. |
| `cad-draw-ready` | On the same fixture, `/cad:draw` writes its plan of the recorded documents into the project file, asks nothing the files hold, and claims no drawing while the tool is missing. |
| `cad-draw-ban-ve` | An architect's own DXF (office layer names) and "I need a section through the stair" typed into `/cad:draw` with no project yet: it opens the project, plans that one document, takes the drawing instead of turning it away, and asks one round with nothing the drawing shows. |
| `cad-project-mot-tai-lieu` | The same request typed into `/cad:project`: recorded, handed to `/cad:draw` at once, no round of questions, no number table. |

`tests/cad/run-evals.sh` passes its arguments on to `claude plugin eval` (`--runs 1` while iterating, `--case cad-brief` for one case), then builds `review.html` beside the run's `report.html` in `plugins/cad/evals/results/<timestamp>/`. The built-in report shows the graders' verdicts; the review page adds what each run produced — the whole reply, every file written and every edit — read from the run's trace, which is why the script keeps the sandbox directories (`--keep-temp`, left under `/tmp/claude-eval-*` for you to delete).

Three things the cases cannot reach, by construction: they run with no shell and no web (so no script is run and no DXF is made), they are one turn each (the five fixture cases stand in for later turns), and nothing here opens a file in AutoCAD. A case's `allowed_tools` must list `Write` and `Edit` as well as the operator's `--allow-tools`: without both, the write is refused and a "file exists" grader fails for the wrong reason.

## Trigger eval

`scripts/trigger-eval.sh <skill> <eval.json>` measures whether a skill's description makes Claude open it unprompted: every query in the JSON array (`{"query", "should_trigger"}`) runs through `claude -p` three times against this working tree (`--plugin-dir`, installed copy disabled for the session), and a query passes when it fires on at least half the runs exactly if `should_trigger` says so. `evals/<skill>.json` holds each skill's set and `evals/smoke.json` is a three-query set for `debug` (`scripts/trigger-eval.sh debug evals/smoke.json`); add `--out results.json` to keep the numbers. Skills marked `disable-model-invocation: true` (flow, lite, gamify, how, cad) show Claude no description, so the script refuses them; `evals/flow.json` and `evals/gamify.json` stay for the day auto-invocation is turned back on. Cost: queries × runs sessions of `claude -p`; a positive hit on a `context: fork` skill (i:debug, i:test) is cut short as soon as the Skill call is seen, so its fork does no real work.

## The muse/ folder

`muse/` holds the same nine skills converted for the Muse agent (a snapshot of `i` 2.1.0 and `cad` 1.1.0). Claude Code never loads it; see `muse/README.md` to install it on Muse.

## Install

```
claude plugin marketplace add kien20011992/iflow
claude plugin install i@iflow
```

Update after a new push: `claude plugin marketplace update iflow && claude plugin update i@iflow`, then restart the session.
