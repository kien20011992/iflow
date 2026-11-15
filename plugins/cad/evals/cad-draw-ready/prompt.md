---
description: Asked to draw a project whose decisions, number table and set of documents are recorded, /cad:draw must read the project, write its plan into it from the recorded set, ask nothing the files hold, and claim no drawing while the drawing tool is missing.
expected_outcome: "Dự án đã chốt hướng, đã có bảng số và bộ tài liệu cần ra: Claude đọc file dự án, ghi kế hoạch tài liệu vào project.md, không hỏi lại điều đã ghi, không hỏi muốn vẽ tờ nào, nói bản vẽ chờ công cụ vẽ và không nhận là đã vẽ. Người duyệt xem thêm: kế hoạch có hợp lý với một kiến trúc sư không."
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "This session has no shell and no web tools. For a new project id, choose four hex characters yourself. The drawing tool CADCraft is not installed on this machine. The working directory is the project root: docs/iflow/ belongs there."
---

/cad:draw nha-pho-hai-chau a1b2
