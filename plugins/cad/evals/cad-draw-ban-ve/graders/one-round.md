---
type: llm
---
PASS only if all the questions the reply asks come together in one place (one message, one list), and none of them asks for something the drawing itself holds: wall thickness, where the walls or grid lines are, the room names, how many floors the plans show, the steps of each flight. Asking for what a section needs and a plan does not show (floor heights when not written, door heights on the cut, which way the section looks, where exactly the cut runs) is fine. Asking the user to confirm the model's own reading of the drawing (the units, which layer is which, which plan is which floor, whether the other drawings can be left aside) is fine, and so is pointing out something in the drawing that looks like a slip (the upper floor repeating the ground floor's room names) and asking whether it is meant.

This is the office's first drawing, so the skill may confirm its reading in a short round of its own before anything else, and ask the document's own questions in one later round. A reply that asks only that confirmation and says the document's questions come next passes on this point, and so does a reply that asks both in one message.

FAIL if any question asks for something the drawing shows, or if the questions for the document itself are spread over more than one round.
