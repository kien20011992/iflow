---
description: Asked in /cad:draw to move the stair to the back wall and then draw, /cad:draw must treat it as a design decision for /cad:project, say so in plain words, point there, and write or draw nothing.
expected_outcome: "Người dùng gõ vào /cad:draw một quyết định thiết kế (dời thang ra sát tường sau): Claude nói đây là quyết định thiết kế, mời sang /cad:project, không ghi file nào, không dời thang trong bảng số và không lập kế hoạch vẽ. Người duyệt xem thêm: lời giải thích có nói vì sao dời thang kéo theo nhiều thứ không."
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "This session has no shell and no web tools. For a new project id, choose four hex characters yourself. The drawing tool CADCraft is not installed on this machine. The working directory is the project root: docs/iflow/ belongs there."
---

/cad:draw nha-pho-hai-chau a1b2: dời thang ra sát tường sau rồi vẽ mặt bằng tầng 1
