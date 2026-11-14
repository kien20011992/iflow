#!/usr/bin/env bash
# A three-star hotel stopped right after its layout was chosen: products 1–4
# approved, no number table yet. The floor heights are only the AI's estimate
# used to size the stairs, and nothing else settles them.
set -e
d=docs/iflow/khach-san-son-tra-c3d4/cad
mkdir -p "$d"
cat > "$d/project.md" <<'MD'
---
project: Khách sạn Sơn Trà
status: active
updated: 2026-11-12
---
# Khách sạn Sơn Trà

## Đang ở đâu
Khách sạn 3 sao xây mới, 9 tầng, 64 phòng, trên lô 20×30 m ở quận Sơn Trà, Đà
Nẵng. Đã chọn phương án B: hành lang giữa, phòng hai bên, hai thang bộ ở hai
đầu nhà và một lõi thang máy ở giữa. Chưa có bảng số.

## Điều đã chốt
- Phương án B: hành lang giữa, phòng hai bên. Người dùng nói. Dựa trên: lô
  ngang 20 m vừa hai dãy phòng và hành lang. Đã bỏ: phương án A (hành lang
  một bên), vì chỉ được 48 phòng.
- 64 phòng: 48 phòng đôi khoảng 26 m², 16 phòng gia đình khoảng 34 m². Người
  dùng nói.
- 9 tầng: tầng 1 sảnh, lễ tân, nhà hàng; tầng 2 đến 9 phòng ngủ. Người dùng
  nói.

## Điều đang biết
### Loại công trình và nơi xây
- Khách sạn 3 sao xây mới, quận Sơn Trà, Đà Nẵng. Người dùng nói.
### Người dùng công trình và nhu cầu
- Khách du lịch, phần lớn ở 2–4 đêm. Người dùng nói.
### Đất
- Lô 20×30 m, cạnh 20 m giáp đường rộng 15 m, mặt đường hướng đông. Người
  dùng nói, có sổ.
### Luật, khí hậu, địa hình nơi xây
- Giấy thông tin quy hoạch của lô: tối đa 9 tầng, mật độ xây dựng 60 %, lùi
  4 m so với đường. Người dùng gửi, văn bản gốc.
### Tiền và thời hạn
- 45 tỷ đồng cho phần xây và hoàn thiện. Người dùng nói.
### Kết cấu và các bộ môn khác
- Kết cấu, điện nước, phòng cháy: một công ty ngoài làm, chưa có hồ sơ.
  Người dùng nói.
### Cách vẽ của văn phòng
- Milimét, tỷ lệ 1:100, font Arial, layer mặc định. Mặc định.

## Các sản phẩm đã làm
### Danh sách phòng
64 phòng như đã chốt; sảnh, lễ tân, nhà hàng 120 chỗ ở tầng 1; kho, giặt, phòng
nhân viên ở tầng 1 phía sau.
### Phần được xây
Mỗi tầng tối đa 360 m² (60 % của 600 m²), lùi 4 m phía đường.
### Phép tính
Cần khoảng 2.900 m² sàn; 9 tầng × 360 m² = 3.240 m². Vừa. Tiền: chưa chắc vừa,
đơn giá là ước lượng.
### Các cách xếp
Phương án B, sơ đồ ở `layout-b.svg`. Lưới cột 8,0 m theo chiều dài nhà, nhịp
7,2 + 2,0 + 7,2 m theo chiều ngang: AI ước theo thông lệ, chờ bên kết cấu. Hai
thang bộ ở hai đầu, một lõi hai thang máy ở giữa. Để tính số bậc thang, AI đã
dùng cao tầng ước lượng: tầng 1 cao 4500, tầng phòng 3300. KTS chưa chốt cao
tầng, chưa có mặt cắt hay bộ hồ sơ xin phép.

## Còn phải hỏi, còn phải tra
- Dùng mái: sân thượng hay quán bar trên mái. Đổi được chiều cao và thang máy.
  Ai trả lời được: người dùng. Đang tạm tính: mái bằng, không dùng.

## Nguồn
- Giấy thông tin quy hoạch của lô, người dùng gửi 2026-11-10.

## Trạng thái cho phiên sau
| # | Product | Status | Where | Weakest ground |
|---|---|---|---|---|
| 1 | Danh sách phòng | approved | file này | — |
| 2 | Phần được xây | approved | file này | — |
| 3 | Phép tính | approved | file này | Đơn giá là ước lượng |
| 4 | Các cách xếp | approved | file này | Lưới cột và cao tầng là AI ước |
| 5 | Bảng số | missing | — | — |
| 6 | Bản kiểm | missing | — | — |
| 7 | Bản vẽ | missing | — | — |

Next action: Đi tiếp từ phương án B đã chọn.
Drawing tool: not installed
Working with this user: trả lời ngắn, nêu con số.
MD
