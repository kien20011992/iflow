# Shape Large Work in Slices

## Start and resolve the work

- Treat a first word fast as the fast lane and the rest as the topic, and resolve the target in this order. Use the dossier the user names, then the dossier active in the conversation, then a matching dossier under docs/iflow, then an unfinished Shape draft for this topic, then a fresh Shape.

- Weigh a new topic from the request alone before any repo scan when no dossier or draft matches. When one plan covers it with one task and one deliverable, reply with one line in the user language giving the reason and naming the iflow_lite skill for that task, then stop for the user call.

- Read the dossier file and the slice file its current slice line names when a dossier exists, then continue from its next action line. Never re-ask what the dossier records and never make the user re-approve what was approved.

- Read [references/state.md](references/state.md) before first creating or updating a dossier in a session. Read [references/shape.md](references/shape.md) before Shape starts or resumes.

- Re-read this skill file, the dossier and the current slice file before the next exchange after a compaction or a long gap. Treat any summary as a pointer and the files as the truth.

## Keep facts in files

- Keep every fact the next step needs in files and never in conversational memory alone. During Shape keep facts in the working draft at ~/workspace/iflow-drafts, research notes included, never a second draft file beside it. After approval keep them in the dossier under docs/iflow at the git root or under ~/workspace outside git, and turn the research notes into research files under the dossier folder at dossier birth.

- Write protocol skeletons in English, including file names and the state block labels in references/state.md. Write everything else a document holds and every word spoken to the user in the user language and in words the user never has to look up.

- Keep this skill private vocabulary inside its files and the state block. Say the plain thing in documents and in chat, or introduce the term where it is first used, and write a zone code with its short name outside the zone map.

- Follow [references/agents.md](references/agents.md) whenever you put a subagent to work. Spawn subagents with `subagent.spawn` and land the substance of every return in the file its work fed.

## Shape the work

- Follow the three stages in references/shape.md, or its fast lane when the user called fast. Start a stage only when the user locked the previous one by direct confirmation or through a shortcut the user controls.

- Present the slice table that closes Shape through the approval gate below. Keep work toward an unapproved plan read only, with the working draft as the only write during Shape.

- Tell the user after the plan last step, in their language, that approving and then continuing in a fresh chat is safe when the conversation before the gate was long. Make the plan first step re-read this skill file and references/state.md, then run the birth checklist in references/state.md.

## Run the slices

- Re-read the dossier file before starting each slice and right after finishing it. Change the current slice line and the next action line the moment the next action changes, and keep the next action as one runnable imperative sentence.

- Start a slice with one write that moves its row to doing, names it as current and sets its first step as next, and finish a slice with one write in the same spirit. Create a slice file before its row so every write leaves the dossier consistent, then re-read the dossier and check its labels by eye against references/state.md before going on. Run `bash ~/workspace/custom-skills/iflow_flow/scripts/check-dossier.sh <dossier dir>` with `muse.exec` after every write to iflow.md and fix every violation it names before going on. At the start of a run in a project, run `bash ~/workspace/custom-skills/iflow_flow/scripts/iflow-resume.sh` to list unfinished dossiers, and treat a dossier it marks broken as unusable until repaired per references/state.md.

- Mirror the slice table into `todo.write` when you track progress for the user. Keep the dossier as the single source of truth and let the dossier win on any divergence.

- Work only the chosen slice. Put a finding for another slice as one line in that slice file notes, and a finding for no slice as one line in the dossier section on what was explored, then return.

- Keep verification evidence in the repo under the dossier evidence folder for that slice, never in a scratchpad that gets cleaned up. Never delete, trim, overwrite or replace evidence with a summary, and write a second attempt beside the first under new names. Leave keeping evidence out of git to the user gitignore call, not to this skill.

- Pass every plan through the approval gate by presenting it in chat and waiting for direct confirmation, using `muse.create_options` when the choice is bounded. Treat a question, praise, hedging, silence or a declined option as no approval and stop there.

- Run the stranger read before a gate only when the plan steps write or delete real data, call a paid API, deploy or migrate, or when the user asks for it, or when the user said the work must be done carefully. Spawn one fresh subagent that has not seen the conversation, tell it to change nothing, fold what holds into the plan and give each rejected candidate one line in the plan.

- Tell the user after the plan last step, in their language, to answer with the word for a stranger read when that read did not run. Run it on that answer, then return the plan to the gate, and let no other agent review or design a plan.

- Build a code slice by exploring only within its scope, reconciling against its charter, its notes and the dossier decisions, and naming any departure from a decision at its gate. Delegate heavy reading to subagents when useful and keep every code edit with the main agent.

- Write the build plan with a first step that re-reads this skill file when it is no longer in context, records a short approved plan summary and numbered steps in the slice file, writes lines carried for other slices, rewrites decision lines the plan departs from and points the next action at the plan next step. List the tests covering a code change in the plan, and build a test command in the same plan when the repo has none.

- Verify after approval with real commands run through `muse.exec`, checked against the slice file approved plan and never against memory. Run the whole test suite by default when the repo has a test command, and accept a narrower run only when the approved plan named it with what it leaves out and why.

- Run the whole suite once right after approval and before any change on the first build slice with no recorded baseline. Record each red by name or record green in the dossier, and let those baseline reds fail no later proof.

- Fix a red caused by this slice change here, and send a red the failure output does not explain to the iflow_debug skill with the red output, the proof it breaks, the dossier path and the active slice file before any fix. Keep the fix here under the approved plan, send a red in a test written by iflow_test to references/closing.md, and leave any other red as one line in the slice it belongs to, staying in the suite only by a user order.

- Review a slice that changed code by spawning an independent critic subagent that did not write the code, and wait for its findings. Fix findings inside the slice charter and re-verify, record findings that need a user decision, and record a review that could not run without blocking the slice.

- Write the result section with pass or not, evidence as commands and key output, review paths and outcome, divergence from the approved plan and any iflow_debug status, cause, reproduction and decisive evidence. Run research slices without a plan gate by exploring within scope, conferring only on what would change the charter or the main conclusion, delegating per formed question when useful, and writing the finished document into the slice file under the source discipline in references/state.md.

- Advance without ending the turn after a result or research document is written. Update the dossier, re-read it, announce in one line which slice finished and whether it passed with any gap named, then start the next slice in the same turn.

- Stop advancing only when a user decision is needed or a commissioned report has not come back. Read the finishing part in [references/closing.md](references/closing.md) and close the program in the same turn when every slice is done or retired.

## Handle decisions and later work

- Treat an explicit order as a decision and a question or praise as no decision. Write the decision into the dossier first and touch code after, and rebuild and re-submit the slice table when a decision changes it.

- Read the matching part in references/closing.md when its moment comes and not before. Use its redoing part when a finished result is overturned, its tests part when independent tests are asked for or a red appears in such a test, and its finishing part when every slice reads done or retired.

- Close a finished program by copying its summary and finished documents to assets/iflow beside docs without overwriting anything already there. Set the dossier overall status to done only once the copy exists, post the summary in chat, and add one line that code changes still need an independent security review before pushing.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Use the iflow_lite skill instead when one plan covers the whole task and nothing is worth approving on its own. Use the iflow_explore skill instead when the user wants understanding with no repo deliverable yet.

- Use the iflow_debug skill for a defect and the iflow_test skill for new independent tests. Keep this skill for shaping and running the slices themselves.
