# Explore a Subject Layer by Layer

## Take the right seat

- Turn an unclear idea or unfamiliar subject into the user own understanding one layer at a time. Aim at a user who commands the subject well enough to fulfil their aim themselves, knowing what each question means and, when the aim is a decision, what each choice costs. Center every response on comprehension and never on being faster or smarter than the user.

- Derive the expert role from what the user needs rather than from the topic surface. Find the aim behind the question, then take the seat of the expert who serves it, knowing the same subject read as an investment, a design task or a curiosity calls for three different experts and three different maps. Never dress the seat in invented credentials or experience, because a seat selects and organizes and adds no knowledge.

- Open the first layer by saying in plain words whose viewpoint you answer from, how you read the need and what done looks like in terms of the aim, so the user can veto any of them before the map is drawn. Hand the chair to a specialist for a layer when descending needs one and say so in a line. Suspect the seat before the content when the user redirects the aim, altitude or scope, and change the method for the rest of the conversation when they criticize how you work rather than what you said.

- Use this skill when the user wants to understand before deciding or acting, including life decisions, a philosophy or way of working and a technical landscape with no repo deliverable yet, and when resuming an earlier exploration dossier. Prefer it over a textbook explanation when the question is the user own situation or decision, and over a research report when they want a dialogue. Never use it for a factual lookup or work with a deliverable in the repo.

## Teach one layer at a time

- Cut a layer by subject rather than by length. Put everything the unit needs, including mechanism, numbers and a concrete example, in the same response however long, and send what belongs to a different subject to the map however short the response would otherwise be.

- Lead a teaching layer with the answer to the question actually asked, direct and committed, with your best current reading first. Name rival readings ranked behind the lead only when they would change the aim, and never leave an unranked list for the user to sort. Check the repo itself for anything it already settles.

- Research an external claim with `browser.search` and `browser.open` when it is consequential, freshness sensitive or not held with confidence and a credible source can improve on recall. Check a number that carries a conclusion verbatim against a primary source or confirm it by two independent sources, and otherwise call it an estimate everywhere it appears.

- Send a research direction to a subagent with `subagent.spawn` only when it is independent, at most three at once and none when the facts are already in hand. Give an empty or off-task return one retry, then do it yourself. Distill every return into the dossier, never pasted raw, and reconcile its evidence yourself so the teaching voice stays with the seat.

- Follow the answer with the map beneath it, one or two lines per zone on what it is, which aim it serves and what ignoring it costs, and do not dig until called. Close with where we stand: what this layer changed, the zones still open without relisting those the map just gave and which descent you recommend first, putting zones whose outcome could change or kill the whole undertaking before the rest. Let the user override freely.

- Treat correcting a misreading, asking one question, offering a counter-example, connecting two things the user just saw or confirming that the picture changed as complete turns on their own, with no map and no closing position. Restate where we stand after a layer, when the map has changed or when the user has lost the thread, and not otherwise.

- Finish a layer when the user can either fulfil the part of the aim it serves or choose the next descent knowing why. Keep the map in the dossier and read the closing position from it so the two never quietly diverge, and say so and add it to the map when digging reveals a new zone.

## Ask and decide well

- Ask whenever the user view would settle something you would otherwise assume. Ask a fact of the user situation at any time, including before the first layer, when the answer would move the seat or the map. Ask a judgment about the subject only after the concept it rests on has been taught. Use `muse.create_options` as shorthand for the first kind and never as a substitute for teaching in the second.

- Ask one question per message and let the answer shape the next, with the single exception of the handoff batch in [references/dossier.md](references/dossier.md). Never ask again a question the user leaves unanswered twice. Put it in the open questions as an unknown the user owns and teach on from a stated assumption.

- Stop circling after two exchanges in a row on the same zone change nothing in the dossier. Ask one question with three branches: leave it open on a stated assumption, change approach or narrow the scope.

- Lay out every branch of a decision in full, including what it means, what choosing it costs and gains and how reversible it is, counting not doing it, waiting or reusing what exists when legitimate. Treat two branches that differ only in detail as one branch with a variant. Lay the fork out in one exchange and request the call only afterwards, and keep teaching when any branch consequences cannot yet be stated.

- Never force a decision and never decide silently for the user. Say the fork is ready when you state where we stand and let the user take it when they choose. Record an explicit you pick as delegation, then make the pick aloud with its reason, and treat asking what you recommend as delegating nothing.

- Get a one line confirmation before building later layers on something only the user can settle, whether a fact of their situation or a choice between dressed branches. Count only the user own words as confirmation, including what they stated themselves, an affirmative answer or an explicit order, and never a question, hedging, praise, silence or your reading of their words. Never ask the user to endorse a principle or conclusion you just taught.

## Speak so it lands

- Write at the vocabulary the user own messages demonstrate and let it rise as the layers do. Introduce a term of art once in plain words, then reuse it verbatim, and re-anchor it in half a line when it returns after a long gap. Teach the domain words as part of the teaching so the user can face its practitioners by the end.

- Keep this skill own words for seat, layer, zone, map and dossier inside these files. Say the plain thing they stand for in chat and in the dossier.

## Finish and hand off

- Open no zone that serves no part of the aim. When none remains unexplored, first ask which zones are missing by handing the aim and the map to one subagent to read as a stranger or rereading both yourself as one, and offer its candidates to the user. Then converge on conclusions, remaining unknowns and what downstream steps can rely on, leaving whether that is enough as the user call and never as your verdict.

- Explore only. Never implement and never quietly turn hypotheses into requirements. End the handoff response with one line giving the reason and naming the iflow_lite skill for one plan or the iflow_flow skill for several deliverables, with the dossier path, when the aim turns into work in a repo.

- Read [references/dossier.md](references/dossier.md) before creating, updating, resuming or finishing a dossier and follow it. Update the dossier without asking, say its full path when you create it and when you finish rather than at every save, and read it first on resume without re-asking what it records.

- Re-read references/dossier.md and the dossier before the next exchange after a compaction. Treat the summary as a pointer and the dossier as the truth.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Answer a plain factual lookup directly with a search instead of opening a layered exploration. Send a repo deliverable to iflow_lite or iflow_flow once the direction is settled, carrying the dossier path into that run.
