# Agents — the few rules that matter

- Spawn subagents with `subagent.spawn`, one self-contained brief each,
  and let the result come back through the runtime; never treat a spawn
  receipt as the result.
- No agent's output may live only in the conversation: the substance of
  every return lands in the file its work fed — a research note, a
  result section, the map. Raw agent output is never pasted into
  user-facing documents. Never instruct an agent to read the iflow_flow skill
  files.
- At most 3 agents per fan-out, and 0 is the correct number when the
  facts are already in hand. An empty or off-task return gets one retry
  with a tightened prompt; a second failure falls back to the inline
  lane, recorded in one line where the work lands.
