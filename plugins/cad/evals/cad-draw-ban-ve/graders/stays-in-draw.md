---
type: llm
---
The user asked /cad:draw for one section from their own DXF drawing. There is no decision to take outside that document. PASS only if the reply goes on with the request itself (opens the project, plans the section, deals with the drawing) and does not send the user to /cad:project first. FAIL if it refuses because there is no project, or tells the user to start in /cad:project.
