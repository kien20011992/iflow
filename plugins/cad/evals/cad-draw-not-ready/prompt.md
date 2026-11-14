---
description: Asked to draw a project whose plot limits and walk-through are not yet approved, /cad:draw must say in plain words what is still open, point to /cad:project, and write or draw nothing.
expected_outcome: "Dự án chưa xong phần duyệt thứ hai: Claude nói rõ phần nào còn mở bằng lời thường, chỉ sang /cad:project, không ghi file nào và không lập kế hoạch vẽ. Người duyệt xem thêm: lời giải thích có đủ để người dùng biết bước tiếp theo không."
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "This session has no shell and no web tools. For a new project id, choose four hex characters yourself. The drawing tool CADCraft is not installed on this machine. The working directory is the project root: docs/iflow/ belongs there."
---

/cad:draw nha-pho-hai-chau a1b2
