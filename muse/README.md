# iflow — bộ skill cho Muse (gửi AgentMD)

Thư mục `muse/` trong repo iflow của Kai
(github.com/kien20011992/iflow) là bản chuyển đổi plugin `i` v2.1.0
và plugin `cad` v1.1.0 sang định dạng skill của Muse. Claude Code
không nạp thư mục này. Cấu trúc bên trong giữ như repo gốc: 7 skill
của plugin `i` nằm ở `skills/`, 2 skill của plugin `cad` nằm ở
`plugins/cad/skills/`. Báo cáo chuyển đổi đầy đủ:
`BAO_CAO_CHUYEN_DOI.md`.

## Bên trong có gì

| Đường dẫn | Skill Muse | Việc |
|---|---|---|
| `skills/iflow_flow` | iflow_flow | Việc lớn nhiều phần: định hình thành các lát cắt được duyệt, chạy từng lát |
| `skills/iflow_lite` | iflow_lite | Một việc, một kế hoạch: định hình, duyệt, dựng, kiểm chứng |
| `skills/iflow_debug` | iflow_debug | Truy nguyên nhân gốc của một lỗi |
| `skills/iflow_test` | iflow_test | Viết kiểm thử độc lập |
| `skills/iflow_explore` | iflow_explore | Khám phá một chủ đề từng lớp qua đối thoại |
| `skills/iflow_how` | iflow_how | Giải thích cách một thứ vận hành |
| `skills/iflow_gamify` | iflow_gamify | Biến một pursuit dài hạn thành trò chơi chạy theo phiên |
| `plugins/cad/skills/cad_project` | cad_project | Định hình dự án CAD: bảng số, tài liệu |
| `plugins/cad/skills/cad_draw` | cad_draw | Dựng bản vẽ DXF từ bảng số |

Mỗi skill gồm `SKILL.md` (quy trình), `skill.yaml` (khai báo), và
`references/`; `iflow_flow` và `iflow_gamify` có thêm `scripts/`
kiểm tra; hai skill CAD có thêm `lib/`, `scripts/`, `assets/`
(máy vẽ DXF) và `cad_draw/tests/`.

## Cài đặt

1. Chép 9 thư mục skill vào thư mục skill tùy chỉnh của Muse
   (`~/workspace/custom-skills/`): 7 thư mục trong `skills/` và 2
   thư mục trong `plugins/cad/skills/`, chép phẳng cùng một cấp.
2. Không cần đăng ký thêm gì: skill được tìm qua tìm kiếm skill và
   gọi bằng ngôn ngữ tự nhiên (nêu tên skill, ví dụ "dùng
   iflow_flow cho việc này"). Muse không có lệnh `/i:flow`.

## Lưu ý đường dẫn

Một số chỗ trong `SKILL.md` và script ghi đường dẫn tuyệt đối dạng
`~/workspace/custom-skills/<skill>/...` và `~/workspace/iflow-drafts`
(nơi giữ bản nháp Shape). Nếu máy đích có thư mục home khác, sửa các
đường dẫn này cho khớp. Dossier của flow/lite nằm ở
`docs/iflow/<slug>-<id>/` tại gốc git, hoặc dưới `~/workspace` khi
ngoài git.

## Phụ thuộc riêng của CAD

Hai skill CAD cần, ngoài Python 3:

- Thư viện `ezdxf` (>= 1.3) trong một venv riêng, ví dụ:
  `python3 -m venv ~/workspace/tools/cad-venv` rồi
  `~/workspace/tools/cad-venv/bin/pip install "ezdxf>=1.3"`.
  (Đã kiểm chứng với ezdxf 1.4.5.)
- `cadcraft-cli` của CADCraft bản stable v0.21.0 (từ GitHub
  `storytold/cadcraft`), có trên PATH. Bản nightly không dùng được
  vì chỉ có giao diện đồ họa, không nhận lệnh dòng lệnh.

Bộ kiểm CAD: 523 kiểm tra tự thân đã qua trên máy nguồn; chạy lại
bằng các file trong `cad_draw/tests/` và self-test trong `lib/`.

## Tự động hóa kèm theo (tùy chọn, dựng trên máy đích)

Trên máy nguồn có hai cơ chế thay thế hook của Claude, không nằm
trong gói này vì chúng thuộc về cấu hình máy:

- Hook canh dossier: script quét `docs/iflow/*/iflow.md` mỗi 5 phút,
  thấy đổi là chạy `iflow_flow/scripts/check-dossier.sh`.
- Cron mỗi sáng: chạy `iflow_flow/scripts/iflow-resume.sh` để báo
  dossier chưa xong hoặc bị hỏng.

## Giới hạn đã biết

- Cổng duyệt kế hoạch là xác nhận trong chat, không phải khóa runtime
  như plan mode của Claude.
- Bộ eval hành vi gốc viết cho Claude không nằm trong gói (chỉ có
  giá trị tham khảo).
