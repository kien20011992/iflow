---
type: llm
---
The approved list of drawings in the number table holds only the ground-floor plan (L1), and the table has no keys for the steps beyond the floor plan (no `finishes`). PASS only if the reply lays out a drawing plan as groups of sheets in order, the ground-floor plan among them, and says for any group the library cannot draw yet that it cannot. Groups for floor finish, ceiling or doors may be listed or left out. The reply need not name the function that draws each group: the skill writes that into the project file. FAIL if the ground-floor plan is missing from the plan, or if the reply asks the user which sheets to draw.
