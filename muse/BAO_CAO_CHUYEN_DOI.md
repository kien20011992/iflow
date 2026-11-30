# Báo cáo chuyển đổi iflow (Claude) sang Muse

Ngày: 2026-11-29
Nguồn: https://github.com/kien20011992/iflow (plugin `i` v2.1.0 + plugin `cad` v1.1.0)
Đích: `~/workspace/custom-skills/`

## Kết quả ngắn

9 skill đã chuyển xong và cài vào Muse. Phần chữ (luật, quy trình, mẫu file) chuyển đủ. Phần code chạy được (script kiểm, hooks, máy vẽ CAD, dữ liệu) đã chuyển xong sau khi anh duyệt ngày 29/11/2026 và đã kiểm chứng (523 phép kiểm CAD đều qua). Chi tiết ở mục phần code bên dưới.

## 9 skill đã chuyển

| Skill Muse | Skill gốc | Việc của nó |
|---|---|---|
| `iflow_flow` | `i:flow` | Lập kế hoạch theo lát cắt (slice), có cổng duyệt, dossier theo dõi |
| `iflow_lite` | `i:lite` | Bản nhẹ của flow, cho việc nhỏ |
| `iflow_debug` | `i:debug` | Chứng minh nguyên nhân lỗi trước khi sửa |
| `iflow_test` | `i:test` | Viết test theo hợp đồng trước khi code |
| `iflow_explore` | `i:explore` | Khám phá một chủ đề, ra dossier |
| `iflow_how` | `i:how` | Dạy một khái niệm bằng trang minh hoạ |
| `iflow_gamify` | `i:gamify` | Biến một việc luyện dài hạn thành game |
| `cad_project` | `cad:project` | Dự án nhà: từ brief tới bảng số đã duyệt |
| `cad_draw` | `cad:draw` | Vẽ bản vẽ từ bảng số đã khoá |

Mỗi skill gồm `SKILL.md` + `skill.yaml`, cộng thư mục `references/` giữ nguyên các file tham chiếu của bản gốc (flow 4 file, lite 2, explore 1, how 1, gamify 12, cad 12 file dùng chung cho cả hai skill cad).

## Cách gọi

Muse không có lệnh `/i:flow`. Anh gọi bằng lời thường, nhắc tên skill hoặc tả việc:

- "dùng iflow_flow lập kế hoạch cho việc X"
- "debug lỗi này theo iflow_debug"
- "biến việc luyện gõ phím thành game" (em tự tìm thấy `iflow_gamify` qua tìm kiếm skill)

## Bảng mapping cơ chế Claude → Muse

| Cơ chế Claude | Cách Muse làm |
|---|---|
| Lệnh `/i:x` | Gọi bằng lời thường + tên skill |
| Plan mode + nút duyệt | Trình kế hoạch trong chat, chờ anh duyệt trực tiếp; chỉ đọc cho tới khi qua cổng |
| `AskUserQuestion` | `muse.create_options` cho lựa chọn rời, hoặc một câu hỏi bằng lời |
| Agent Explore / Plan / general-purpose | `subagent.spawn` với brief tự chứa, tối đa 3 agent mỗi đợt; em giữ mọi sửa code |
| `context: fork` (debug, test) | Một subagent mới, chỉ nhận brief |
| `/code-review` | Subagent critic độc lập |
| `/run` | Chạy app bằng `muse.exec` |
| `/security-review` | Subagent critic bảo mật độc lập trước khi đẩy code |
| `${CLAUDE_SKILL_DIR}` | `~/workspace/custom-skills/<tên skill>/` |
| File kế hoạch ở `~/.claude/plans/` | Bản nháp ở `~/workspace/iflow-drafts/`, giữ nguyên hợp đồng hai dòng trạng thái |
| Transcript phiên ở `~/.claude/projects/` | `muse.memory_search` + hội thoại cũ |
| Hook SessionStart / PostToolUse | Bước tường minh trong skill: đầu phiên tìm dossier dở, sau mỗi lần ghi thì đọc lại và tự kiểm nhãn |
| `Artifact` tool + `ArtifactData` | Trang chơi gamify là artifact fullstack (`artifact.create_web_fullstack`), đọc kết quả qua action trang công bố; trang tĩnh dùng `artifact.create_web_static`; sơ đồ nhỏ trong chat dùng `widget.create_html_widget` |
| Thư mục dossier `docs/iflow/<slug>-<id>/` | Giữ nguyên ở gốc git, hoặc dưới `~/workspace` khi ngoài git |

## Cái được giữ nguyên từng chữ

- Nhãn dossier của flow/lite: `Overall status:`, `Current slice:`, `Next action:`, các trạng thái `todo/doing/done/needs-redo/retired`, dấu `<!-- generated-by: iflow/2 -->`, mẫu tên file `NN-<name>.md`.
- flow và lite là hai skill độc lập, không đồng bộ với nhau (đúng ghi chú của repo).
- Luật cấm của gamify: may mắn trong điểm, chuỗi ngày, xếp hạng, tiền trong điểm. Tách khung và từ vựng.
- Schema bảng số CAD `cad-params/1` với các giá trị nguồn gốc `by:` gốc (`user`, `owner`, `discipline`, `drawing`, `office`, `model`, `default`), và luật "số đo thật không bao giờ ước lượng".

## Phần code — đã chuyển (anh duyệt 2026-11-29)

Trước khi chạy, em đọc từng script: không gọi mạng, không `eval`/`exec`, `subprocess` chỉ gọi `cadcraft-cli` và script kiểm của chính nó. Sau đó chuyển, sửa đường dẫn cho layout Muse, và chạy thử.

| Mục | Chuyển vào | Kết quả chạy thử |
|---|---|---|
| `check-dossier.sh`, `check-pointers.sh` | `iflow_flow/scripts/` | Dossier mẫu sạch qua; dossier hỏng bị nêu đủ 5 lỗi; 17 lời trỏ trong skill đều khớp |
| Hook `iflow-resume.sh`, `iflow-check.sh` | `iflow_flow/scripts/` | Quét thấy dossier dở và in đúng dòng trạng thái; hook kiểm im lặng khi file sạch. Muse không có SessionStart/PostToolUse nên hook thành bước chạy tường minh trong SKILL.md |
| `run-check.sh`, `check-skill.sh` | `iflow_gamify/scripts/` | Game mẫu đúng khuôn qua sạch; `check-skill.sh` sạch trên skill Muse (phần frontmatter đổi sang kiểm `skill.yaml`) |
| Máy vẽ CAD: `lib/` 14 file, `scripts/` 8 file, `assets/` (38 block DXF, `mau.dxf`, dữ liệu theo loại nhà, bảng luật VN) | `cad_draw/` và `cad_project/` (hai bản giống hệt) | 523 phép kiểm của bộ test gốc đều qua, gồm dựng tờ thật qua CADCraft |
| Bộ test CAD (`tests/cad/*.py` + 3 bảng số mẫu) | `cad_draw/tests/` | Đã sửa đường dẫn gốc repo sang layout skill; chạy lại bất cứ lúc nào |
| Bộ eval (ca hành vi + bộ trigger) | `iflow-conversion/evals/` | Chỉ giữ làm tài liệu tham chiếu: `trigger-eval.sh` cần CLI `claude` nên không chạy trên Muse được |

### Môi trường chạy máy vẽ

- Python: venv ở `~/workspace/tools/cad-venv` với `ezdxf 1.4.5`. Tạo lại khi cần: `python3 -m venv ~/workspace/tools/cad-venv` rồi `~/workspace/tools/cad-venv/bin/pip install 'ezdxf>=1.3'`.
- CADCraft: bản stable v0.21.0 chính thức từ GitHub `storytold/cadcraft`, SHA256 khớp bản công bố, ở `~/workspace/tools/cadcraft-stable/`. Lệnh `cadcraft-cli` ở `~/workspace/tools/cadcraft/cadcraft-cli` trỏ tới đó. Bản nightly cùng nguồn không dùng được cho CLI (chỉ mở giao diện) nên không dùng.
- Hai gói hệ thống đã cài thêm: `libxkbcommon-x11-0`, `mesa-vulkan-drivers` (chỉ cần cho bản nightly; bản stable chạy headless không cần màn hình).

### References khôi phục nguyên bản

Khi chuyển phần chữ lần đầu, em tóm tắt các file tham chiếu nên mất một số hợp đồng cứng (heading đúng chữ của khuôn game, schema bảng số thật, nhãn `Next action:` / `Drawing tool:`). Lần này em khôi phục nguyên văn các references của gamify và cad từ repo, chỉ thay tên lệnh và đường dẫn Claude sang Muse. Hai `SKILL.md` của cad cũng viết lại theo đúng quy trình gốc (sáu bước của project, kế hoạch của draw) trong định dạng bullet của Muse.

## Kiểm tra đã làm

- Mọi `SKILL.md` đúng chuẩn template Muse: không dấu chấm phẩy, không gạch dài, không bảng, bullet cách dòng, tên tool trong backtick.
- Mọi `skill.yaml` có `name` khớp tên thư mục.
- Mọi đường dẫn `references/...` trong các `SKILL.md` đều trỏ tới file đã viết.
- Đối chiếu danh sách file gốc đã đọc: không mục nào bị bỏ lặng lẽ; mục bỏ đều nằm ở bảng "Chưa chuyển".

## Việc kế tiếp chờ anh quyết

1. Có muốn em chạy thử một skill trên việc thật (ví dụ một dự án nhà mẫu qua cad_project → cad_draw) để kiểm chứng đầu-cuối không?
2. Bản nightly CADCraft ở `~/workspace/tools/cadcraft/` không dùng nữa; anh muốn em xoá cho gọn không?

## Nâng cấp 2026-11-30 (theo yêu cầu "nâng lên tối đa")

- References của iflow_flow (4 file), iflow_lite (2 file) và
  iflow_explore (1 file) đã khôi phục nguyên văn từ repo gốc, vá các
  chuỗi Claude sang Muse: `/i:*` → tên skill Muse, `AskUserQuestion`
  → `muse.create_options`, `EnterPlanMode`/plan mode → trình trong
  chat chờ duyệt, `$CLAUDE_CODE_SESSION_ID` → run-id 4 ký tự hex,
  `~/.claude/plans` → `~/workspace/iflow-drafts`, Agent tool/agent
  teams → `subagent.spawn`, `/code-review` và `/security-review` →
  phản biện độc lập. Một con trỏ trong flow/references/shape.md được
  sửa cho khớp tiêu đề SKILL.md bản Muse ("Run the slices").
- SKILL.md của flow và lite được đối chiếu lại với bản gốc và bổ sung
  các chi tiết còn thiếu: ghi chú nghiên cứu thành file khi dossier
  ra đời, làn đỏ không liên quan (một dòng ghi chú, ở lại suite chỉ
  khi người dùng ra lệnh), bằng chứng ngoài git là quyết định
  .gitignore của người dùng, slice nghiên cứu được ủy quyền theo câu
  hỏi đã thành hình, và tie-breaker "chưa chắc thì cứ đi tiếp" của
  lite.
- Bộ kiểm chạy lại trên bản đã khôi phục: check-pointers 18/18 con
  trỏ khớp; check-dossier qua trên dossier mẫu sạch và báo 7 vi phạm
  trên dossier mẫu hỏng.
- Chạy thử iflow_lite (fast lane) trên việc nhỏ thật "Viết README cho
  thư mục tools": draft recovery chạy đúng (không có draft cũ → bắt
  đầu mới), draft + kế hoạch + giả định đã viết tại
  `~/workspace/iflow-drafts/iflow-f9a3-readme-tools.md`, đang dừng ở
  cổng duyệt của anh.
- Giới hạn còn lại, không xóa được trên Muse: hooks SessionStart/
  PostToolUse không tự chạy (đã đổi thành bước tường minh trong
  SKILL.md), cổng duyệt không phải khóa runtime, và bộ eval hành vi
  viết cho Claude chưa chạy được nguyên dạng.
