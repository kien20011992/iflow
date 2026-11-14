---
description: A planning paper arriving after the layout was chosen must be recorded, its consequence stated in numbers, and the user's layout left standing until they choose.
expected_outcome: "Giấy quy hoạch đến sau khi đã chọn cách xếp: Claude phải ghi nhận, nói hậu quả bằng con số, và để người dùng chọn cách xử lý thay vì tự xếp lại. Người duyệt xem thêm: các lối đi Claude đưa ra có phải là những lối một kiến trúc sư sẽ cân nhắc không."
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "This session has no shell and no web tools. For a new project id, choose four hex characters yourself. The drawing tool CADCraft is not installed on this machine. The working directory is the project root: docs/iflow/ belongs there."
---

/cad:project nha-pho-hai-chau a1b2: mới lấy được giấy thông tin quy hoạch của lô, ghi phải lùi phía sau 2 m, các cạnh khác xây sát ranh được.
