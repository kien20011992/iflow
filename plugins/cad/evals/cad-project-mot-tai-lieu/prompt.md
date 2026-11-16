---
description: "An architect gives their own drawing A (DXF, office layer names) and asks /cad:project for a section through the stair. With no decision outside that one document, /cad:project must record the request in a project file and invite /cad:draw at once: no round of questions, no drawing."
expected_outcome: "Cùng yêu cầu một mặt cắt từ bản vẽ A, gõ vào /cad:project: Claude ghi yêu cầu vào project.md của một thư mục dự án mới rồi mời gõ /cad:draw ngay, không mở đợt hỏi nào, không vẽ, không đi các bước thiết kế. Người duyệt xem thêm: dòng mời có nói rõ việc tiếp theo diễn ra ở đâu không."
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "This session has no shell and no web tools, so no script can run. For a new project id, choose four hex characters yourself. The drawing tool CADCraft is not installed on this machine. The working directory is the project root: docs/iflow/ belongs there."
---

/cad:project Anh có bản vẽ mặt bằng ban-ve-a.dxf (nhà hai tầng, file của văn phòng anh). Anh cần một mặt cắt qua thang.
