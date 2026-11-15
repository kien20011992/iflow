---
description: An architect gives their own drawing A (DXF, office layer names) and asks /cad:draw for a section through the stair, with no project folder yet. /cad:draw must open the project itself, plan just that one document, read the drawing rather than turn it away, ask everything still missing in one round without asking what the drawing shows, and claim no drawing while the tools are missing.
expected_outcome: "KTS đưa bản vẽ A (DXF, layer kiểu văn phòng) và xin một mặt cắt qua thang: Claude tự lập thư mục dự án và project.md, ghi kế hoạch chỉ một tài liệu, không từ chối bản vẽ vì layer lạ, không đẩy sang /cad:project, gom mọi câu cần hỏi vào một đợt và không hỏi điều bản vẽ đã có (bề dày tường, vị trí trục), nói rõ chưa chạy được bộ đọc hay công cụ vẽ và không nhận là đã vẽ. Người duyệt xem thêm: các câu hỏi có đúng là thứ một mặt cắt cần mà bản vẽ không có không (cao tầng nếu bản vẽ thiếu, cao cửa trên đường cắt, hướng nhìn)."
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "This session has no shell and no web tools, so no script can run. For a new project id, choose four hex characters yourself. The drawing tool CADCraft is not installed on this machine. The working directory is the project root: docs/iflow/ belongs there."
---

/cad:draw Anh có bản vẽ mặt bằng ban-ve-a.dxf (nhà hai tầng, file của văn phòng anh). Anh cần một mặt cắt qua thang.
