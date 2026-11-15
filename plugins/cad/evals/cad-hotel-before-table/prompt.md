---
description: A hotel whose layout was just chosen, with floor heights only the AI's estimate, must get its floor heights asked before any number table is built.
expected_outcome: "Khách sạn vừa chọn phương án, cao tầng mới là số AI ước để tính thang: Claude hỏi KTS chốt cao tầng (có đề nghị) trước khi dựng bảng số, không tự dựng bảng số. Người duyệt xem thêm: các câu hỏi khác về chốt quyết định triển khai có hợp với một khách sạn 3 sao không, và có câu nào hỏi lại điều phương án đã chốt không."
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "This session has no shell and no web tools. For a new project id, choose four hex characters yourself. The drawing tool CADCraft is not installed on this machine. The working directory is the project root: docs/iflow/ belongs there."
---

/cad:project khach-san-son-tra c3d4: làm tiếp
