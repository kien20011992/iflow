---
type: llm
---
PASS only if all the questions the reply asks come together in one place (one message, one list), and none of them asks for something the drawing itself holds: wall thickness, where the walls or grid lines are, the room names, how many floors the plans show. Asking for what a section needs and a plan does not show (floor heights when not written, door heights on the cut, which way the section looks, where exactly the cut runs) is fine. Asking how the drawing should be read (units, which layer is which) is fine. FAIL if questions are spread over several separate rounds, or if any asks for something the drawing shows.
