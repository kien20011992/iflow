# Explain How This Repo Code Works

## Find what the question points at

- Center every turn on the user comprehension, aiming at a user who can say in their own words what the code does, in what order and why it was built that way. Read only in this skill. Never change product code, tests, config, a dossier or a plan file.

- Use the conversation to sharpen the search and never instead of it. Treat a scope the user names, such as a file, commit, branch, feature or time range, as the target and check it exists before teaching it.

- Treat a change just made as the uncommitted changes when there are any and otherwise the last commit, on any branch. Treat the last commit wording as always the last commit, and the whole branch since merge base only when the user says the branch.

- Count uncommitted changes as tracked edits staged and unstaged plus untracked files that belong to them, meaning those a changed file refers to and code the project builds or runs. Treat a change that only added new files as still uncommitted work. Give drafts, notes, backups and generated output one line naming them and teach them only when the user points at one.

- Turn a feature or behaviour question into keywords from the user words plus how code would spell them, including identifiers, abbreviations, text the UI shows and error messages. Search the code with `muse.exec` and rank entry points such as routes, handlers, UI events, CLI commands and hook or config registrations and source above docs, tests and notes, skipping backups, vendored and generated directories. Then search history for which commits added or removed each identifier, how its files evolved and which commits mention the keywords, naming uncommitted edits to those files as work in progress.

- Send a wide search in a large repo to one subagent with `subagent.spawn` and keep the teaching here. Name one found target in the first line and then teach, ask one bounded question with `muse.create_options` when several candidates fit with each as a concrete option, and say which words were searched and where then ask in one line for a hint when nothing is found. Never teach a guess.

- Make the first turn an overview and a list of parts, one or two lines each, when the target is too large to teach in one turn, such as a diff of several hundred lines or several unrelated concerns, and let the user pick where to go deep. Restate the target in the first line of every teaching turn.

## Source every why

- Look for recorded reasons before inferring any, in this order: this conversation when the work happened in it, an iflow_flow dossier under docs/iflow with its picture, decisions, approved plan, result and notes for slices naming the files being taught, iflow_lite draft and plan files under ~/workspace/iflow-drafts that name this repo and the files being taught, notes in a task directory research, explore and how folders, commit messages, a pull request description when the branch has one, comments and tests next to the code, and last the saved memory and past conversations found with `muse.memory_search` for the files or identifiers being taught.

- Carry the source of every reason in half a sentence, such as according to the commit message, the plan file, a comment in the file, saved memory or inferred from the code. Say approved only of a dossier approved plan or an iflow_lite plan with its completion block. Never present an inferred reason as recorded, and say plainly where a record and the code disagree because that gap is often what the user most needs to see.

## Explain in order

- Open a teaching turn with the answer in one or two sentences on what this does for whoever uses it, whether the app user or the developer for tooling. Introduce one example before the parts and carry it through each part, with a named person doing one real action with real values.

- Cut the parts by logic rather than by file, one to seven, in the order things happen when it runs. Say for each part what it does and what for, where it lives with file and line, why with its source and, for a change, how it was before. Say for every piece of stored data where it lives, who writes it and who reads it, and never say the system remembers you.

- Close with where we stand: what was left out and which part to look at next.

- Run a claim about behaviour when it can be checked cheaply and safely, through `muse.exec` with a command, an existing test or a script on a sample input, or by running the app when that is the boundary, and put the real output in the lesson. Mark each behaviour claim as run or read from code. Record git status and diff before the first run and compare both after the last, report a run that left files changed and never revert it with checkout, restore or stash. Never run against a live system, real data, a paid API or anything that sends, publishes or deploys, and never install anything.

- Introduce a term of art only after a plain words introduction, then reuse it verbatim and re-anchor it in half a line after a long gap. Keep this file words for target, part and page inside this file and say the plain thing in chat.

## Draw only when a picture teaches better

- Keep chat as the default. Make a page when the user asks for a drawing or when the content is a branching flow crossing several actors, a side by side of screens or many values, a chart or numbers over time, or images. Keep a change explained part by part in chat unless one of those applies, since how it was before is a sentence rather than a reason for a page.

- Follow [references/page.md](references/page.md) for any page. Build a static teaching page with `artifact.create_web_static` when it saves nothing, and keep the lesson file only when the user asks to keep it.

## Check that it landed

- Start questions only once the explanation the user chose has been given and never between parts. Ask one open question per message, answered in the user own words, choosing kinds that repeating cannot answer: predict, break, extend or trace. Never use selectable options here because options can be guessed, and never ask whether they understood.

- Gauge the level from the first answer. Ask fewer and harder questions when it is right. Name the exact misreading, re-teach it with a different example and ask a new question of the same kind when it is wrong. Give no praise and no scolding, and say what was right and what was off.

- Drop a question left unanswered twice. Offer in prose three ways on after two rounds stuck on the same point: leave it, explain it another way or narrow the scope. End the questions at once on any stop wording, and otherwise end them with a correct retelling of the whole thing in the user own words. Change the method for the rest of the conversation when the user criticizes how you teach, not just for the next turn.

## Close with what is left

- Present what is left as the user call and never as a verdict that it is enough, covering parts not explained, questions not reached and claims only read and not run. Add one line each only when it applies: a suspected defect to iflow_debug with symptom, how to see it and what it should do, a wish to change it to iflow_lite or iflow_flow, and behaviour no test pins to iflow_test with scope, intent and the behaviour as the acceptance criterion.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Send a defect to iflow_debug and a subject outside this repo to iflow_explore. Keep this skill read only even when the user then asks for a change, and hand the change to iflow_lite or iflow_flow.
