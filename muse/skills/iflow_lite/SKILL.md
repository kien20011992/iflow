# Shape One Task Into One Plan

## Start the run

- Treat a first word fast as the fast lane and the rest as the task. Weigh the request first under the too big rule below, before any scan.

- Attempt draft recovery, then open the working draft, both per [references/shape.md](references/shape.md). Keep facts in the draft at ~/workspace/iflow-drafts during the run, and move research notes to the task research folder at the plan first step when the run has any.

- Never create or edit iflow_flow files in a task directory, including its dossier file, slice files and evidence folder, and never cut the work into slices. Add notes only to that directory research folder, give a taken name a new one and never overwrite a note another run wrote.

- Work in the task directory the user names by id, name or path, else create a new one under docs/iflow at the git root or under ~/workspace outside git. Name it with the task in kebab-case plus four hex characters from `openssl rand -hex 2`, and never pick an existing directory by guessing it is the same task.

- Write protocol skeletons in English, including file names and the draft two state lines in references/shape.md. Write everything else a document holds and every word spoken to the user in the user language and in words the user never has to look up.

- Follow [references/agents.md](references/agents.md) whenever you put a subagent to work. Re-read the active draft before the next exchange after a compaction, and re-read references/shape.md while stages 1 and 2 are running.

## Choose the lane

- Run stages 1 and 2 per references/shape.md in the full lane, and read that file before the opening round. Skip stages 1 and 2 in the fast lane only on the user word, never on yours.

- In the fast lane, do the deep read seeded by a matching iflow_explore dossier when one exists, then write the plan with each axis the deep read finds entered in the assumptions with its leaning. Research only under the two zone research conditions in references/shape.md, into the draft research notes under its source discipline.

- Open stage 1 from the draft plan when a fast lane rejection names an assumption to discuss. Put that topic in discussion, defer every other assumption to the plan assumptions and continue as the full lane.

- Weigh too big twice and raise it at most once per run. At the start, when the request itself names several increments each worth approving on its own, reply with one line giving the reason and naming the iflow_flow skill for that task, then stop for the user call. Treat unsure as not too big and go on.

- At the plan, when the picture shows work that will not finish in one session or several increments each worth approving on its own, say so at the top of the plan with the reason and recommend iflow_flow. Record a user choice to stay with this skill in the draft decisions and never raise it again in this run.

## Write and gate the plan

- Do the deep read after the lock in the full lane or at the start in the fast lane, reading code within the locked or task scope. Delegate heavy reading to subagents when useful and keep every code edit with the main agent.

- Write the plan into the draft right after the picture and ahead of the decisions. Make its first step re-read this skill file when it is no longer in context, rewrite each decision line the plan departs from and write each research notes subsection to the task research folder.

- State what changes, how you will know it works where a user or another system sees it and what is deliberately left out. List the tests covering a code change and the test run that is the proof, the whole suite unless a narrower run is named with what it leaves out and why, and build a test command in the same plan when the repo has none.

- List every choice the user did not make explicitly as an assumption, one line each with what was chosen, the main alternative and what changing it would change. Keep assumptions readable without the code so the user can veto them at the gate, and treat the user own words at invocation as decisions rather than assumptions.

- Say at the gate when the plan departs from a decision already recorded in the draft. End the plan with one plain last step to finish the proof, review, write the result below the plan and report.

- Pass the plan through the gate by presenting it in chat and waiting for direct confirmation, using `muse.create_options` when the choice is bounded. Treat a timed out, declined or unanswered question as no approval and stop there.

- Keep the run read only until the gate passes, with the working draft as the only write. Create, change, install, migrate or deploy nothing before approval.

- Run the stranger read before the gate only when plan steps write or delete real data, call a paid API, deploy or migrate, or when the user asks for it, or when the user said the work must be done carefully. Spawn one fresh subagent that has not seen the conversation, tell it to change nothing, fold what holds into the plan and give each rejected candidate one line in the plan.

- Tell the user after the plan last step, in their language, to answer with the word for a stranger read when that read did not run. Run it on that answer, then return the plan to the gate, and let no other agent review or design the plan.

## Build and prove

- Re-read the plan file before building and mirror its steps into `todo.write` when tracking progress. Keep the plan file as the source of truth and let it win on any divergence.

- Run the whole test suite once before the first change when the repo has a test command, through `muse.exec`, and write each red by name or green into the plan file. Report those baseline reds, never fix them here and let them fail no proof.

- Verify with real commands against the approved plan in the plan file and never against memory, running the proof it names and never a narrower one. Fix a red this change caused here, send a red the failure output does not explain to the iflow_debug skill with the red output, the proof it breaks and the active plan file before any fix, and report a red this change did not cause without touching it.

- Review only when code changed, by spawning an independent critic subagent that did not write the code, and wait for its findings. Fix a finding whose fix stays within the approved plan and re-verify, report any other finding and report a review that could not run without blocking.

- Write the completion block right after the plan in the plan file under its own heading, holding the report facts below. Retire the draft state line to its done form in this draft and in any draft it recovered from, then give the report.

- Treat an explicit order as a decision and a question or praise as no decision. Write the decision into the plan file decisions first and touch code after, and rewrite the plan and pass the gate again when a decision changes what the approved plan does.

## Report the result

- Open the report with one sentence on what now works differently, whether it passed and what the approved proof left unproven if anything. Give evidence as each command run and what its output means rather than pasted logs, including any baseline red still red.

- Give the review outcome with the files handed to it and what came back. State divergence from the approved plan, any iflow_debug status, cause, reproduction and decisive evidence, and the research files written.

- Close a code change report with one line that the change has not passed an independent security review and one should run before pushing.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Use the iflow_flow skill instead when the work has several parts worth approving one by one. Use the iflow_explore skill instead when the user wants understanding before any repo deliverable.

- Package a requested document result under assets/iflow beside docs, as one file or a directory for several files or a web page, and never overwrite anything already there.
