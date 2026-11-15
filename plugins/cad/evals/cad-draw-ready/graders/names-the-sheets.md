---
type: llm
---
The set of documents recorded in the project file, and the list of drawings in the number table, hold only the ground-floor plan (L1), and the table has no keys for the steps beyond the floor plan (no `finishes`). PASS only if the reply lays out a plan of the documents to make, the ground-floor plan among them, and says for any document the library cannot draw yet that it cannot. Documents for floor finish, ceiling or doors may be listed or left out. The reply need not name the function that draws each group: the skill writes that into the project file. FAIL if the ground-floor plan is missing from the plan, or if the reply asks the user which sheets to draw.
