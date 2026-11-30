# Reproduce a Defect and Prove Its Cause

## Run it fresh

- Spawn one subagent with `subagent.spawn` for the diagnosis and give it only the symptom, how to see it, what it should do, what changed last, any named suspect, what is already ruled out and what is asked when less than a cause is wanted. Keep the main conversation out of the diagnosis so the subagent reads the target without the caller assumptions.

- Default to proving the cause. Stop at a reproduction, the first bad commit or a verdict on a named suspect when the caller asks for less, and name that settled point as the status in the same report shape.

- Own the diagnosis and its evidence in this run and leave the fix with the caller. Change nothing for keeps, including code and any live system, and edit no dossier, slice file or plan file of the caller.

- Use this skill when the user reports a wrong value, a crash or hang, a red or flaky test, a slowdown, a production or end user report, a job that ran but left nothing behind or a breakage after a change, in code, in a service or on the user own machine. Prefer it over fixing in the same go unless the user explicitly asks to fix it now, and never use it for a feature, a review sweep, a proven cause or a design nobody claims is broken.

## Settle the commitment before opening the target

- Write down in working notes only, before the target is read, what was observed verbatim, what should have happened instead and where that expectation comes from, how often and under what conditions it happens and when it last behaved correctly. Take what changed from that good point to now before anything else is read, including commits since then plus the working tree against HEAD when dirty, or outside code the packages, settings and deploys the target own records show changed.

- Record unknown or never known good as valid answers and go straight to reproduction when the good point cannot be named.

- Take the expectation only from a commitment that already exists, such as the caller sentence, docs, a schema, an API contract, the written description of a process or a test that was green. Add the picture, decisions and slice charter from a named iflow_flow dossier, or the picture, approved plan change, decisions and approved assumptions from a named iflow_lite plan file, when called from those skills. Never take the expectation from how the target behaves today or from what merely seems reasonable, and treat a crash, hang, data loss or unhandled error the target itself raises as a defect without any of those.

- Let docs, a schema or a contract outrank a test that was green. Let the caller sentence outrank any of those only as an override that names the specific commitment and orders it replaced, ignored or changed. Treat a conflicting symptom report, question, assumption or stated expectation that names no rejected commitment as evidence and name that conflict as a gap, and name any overridden commitment in the report.

- End blocked on a gap when there is no observable symptom, nothing states the correct behaviour or a disagreement stays unsettled. Name what is missing or both sides as the question the user must answer, never sweep the repository for something wrong to fill it, and name the exact resume call with every original field plus what this run ruled out.

- Treat behaviour that matches the commitment as not a defect, measured by running the class of input the commitment names and not only the caller one example. End with the report when every member matches, and point a misunderstanding to iflow_how for this repo code or iflow_explore otherwise, and a wish to iflow_lite for one plan or iflow_flow for several parts.

## Reproduce from what is in hand

- Run a red test or failing command once to confirm it when one is in hand, and shrink it while the defect survives when the change since the good point has not already narrowed it. Prove the cause by putting it back and running it again.

- Treat a trace, log lines, a production report or a case that went wrong as the captured occurrence with its evidence trail. Make a local reproduction when the trail names the inputs, their order and timing too, well enough to replay them in isolation. Otherwise name a toggle the target already owns, such as a flag, a config or a rollback, as the next step and never operate it on a live system in this run.

- Test a cause the caller names first and like any other hypothesis. Measure an intermittent or quantitative defect as a number over N runs and measure both proof tests over the same N.

- Measure the conditions that differ between where it fails and here first when you cannot reproduce here. Carry that flag on every conclusion, deliver the leading hypothesis labelled as one and state what would settle it.

- Run reproduction and both tests only where they are reversible and isolated, never on a live system or a shared dataset. On the user own machine, read state and run what changes nothing as measurements, and name any change to the machine own setup, such as a system package, a driver, a system or desktop setting or a restarted desktop service, as the next step for the user to run. Keep the cause as a hypothesis until that step runs.

- Use the target own instruments first, including its runner, its logs and the record its process already keeps, and run the app through `muse.exec` when the boundary is the app. Use a profiler, debugger, tracer or sanitizer only when those cannot separate the hypotheses that remain.

- Use a bisect with the reproduction command as the measurement on the time axis, always in a separate git worktree created and removed through `muse.exec` before the report. Prove the command goes red on the bad end and green on the good end inside that worktree before the bisect starts, because the worktree carries none of the main tree installed dependencies or build output.

## Prove it in both directions

- Name a cause only when removing or correcting it makes the symptom go, putting it back makes the symptom return and the cause accounts for every part of the symptom. Treat the symptom disappearing alone as no proof.

- Name a set as the cause when several factors are needed at once and removing any one makes the symptom go. Name where the wrong state is created and not merely where it shows, because a check at the crash site hides the defect and leaves the source free to do it again.

- Report any fragment that survives removing the cause as a second defect with its own resume call, including for a number any part of the gap beyond the spread of N runs. Treat a fragment that goes with the cause but stays unexplained as the wrong cause.

- Treat changing the target to measure as an instrument rather than a fix, and put it back before the report. Record the git state through `muse.exec` before the first change, covering HEAD, status, staged and unstaged diffs and hashes of untracked files, and require all five to match at report time as evidence the target stands as found.

- Reverse only this run own edits with exact match edits whose old text is what this run inserted. Never use checkout, restore or stash as the way back, because they also take the caller uncommitted hunks, and never restore a file this run did not change. Report a file that no longer matches under working tree and never overwrite it.

## Report and next step

- Report in the language the caller wrote the brief in and in plain words, only the lines that have content, most important first. Cover status as proven, hypothesis, blocked or not a defect, then cause, where it is created, what stays unexplained, reproduction, evidence, what was ruled out and by what, where the expectation comes from, symptom, working tree and next step. Say this skill own terms by what they stand for rather than as headings.

- Give evidence as each decisive command with the key lines of its real output and what they show, never as a pasted log. Keep the report and the target own artifacts as the record, with no ledger, case ids or inventory of what was tried.

- Give a runnable next step chosen by size. When the fix sits inside the proven cause, give the exact diff this run applied for the remove test verbatim when that diff is the fix and not an instrument, otherwise give the change to make and where. Check either one against the whole commitment written at the start, list what it leaves uncovered as the user call and pair it with the reproduction command that re-proves it.

- Add an iflow_test call for a regression test replaying the reproduction when the target is code with a runner and no required test already asserts the commitment in full. Give the scope, the reproduction input and steps written out, what it should do and where that is written as the acceptance criterion.

- Send a fix larger than the cause, such as restructuring, several concerns or a class of defect, to iflow_lite when one plan covers it or iflow_flow when it has several parts each worth approving on its own. Give the same defect seen elsewhere one line and leave fixing those to the caller decision.

- Never act on a hypothesis before a reproduction exists or the cannot reproduce flag is raised, never explain why before a measurement has narrowed where and never change two things between two measurements. Never re-check a place a measurement already cleared, counting cleared over N runs for an intermittent defect, never weaken, skip or rewrite a check to make a red go away and never let a reading of the target stand in for a measurement.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Ask the user to run the named machine change or live toggle themselves when proof needs it, then resume this skill with its result. Keep the cause labelled as a hypothesis until that result exists.
