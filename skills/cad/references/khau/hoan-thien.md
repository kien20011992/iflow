# Mặt bằng lát sàn và mặt bằng trần

Đọc file này khi danh mục bản vẽ có tờ lát sàn hay tờ trần của một tầng. Hai
tờ dùng chung một bảng quyết định hoàn thiện: phần `finishes` của bảng số.
Hàm vẽ ở `lib/hoan_thien.py`: `ve_lat_san(L, d, tầng, gốc)` và
`ve_tran(L, d, tầng, gốc)`, mỗi hàm vẽ một tầng lên một `Lenh` và trả về danh
sách việc còn lại cùng khung bao của hình. Trước khi vẽ, `kiem(d)` phải trả
danh sách rỗng; hàm vẽ tự gọi lại và dừng nếu còn lỗi.

Không con số, mã hay tên phòng nào nằm trong hàm vẽ. Mã, vật liệu, khổ viên,
cao độ đọc từ bảng số; chỗ bảng số để trống lấy mặc định có tên trong
`MAC_DINH` của hàm vẽ, liệt kê ở mục dưới, và mỗi lần dùng mặc định đều hiện
trong danh sách trả về với chữ "mặc định:" để đọc ra khi trình tờ.

## Bảng số cần gì

Một phần `finishes` ở gốc bảng số, ba mục:

```json
"finishes": {
  "floor":   {"S1": {"what": "Gạch men", "pattern": "tile", "module": [600, 600],
                     "uses": ["shared", "circulation"], "by": "user"},
              "S2": {"what": "Sàn gỗ công nghiệp", "pattern": "plank", "uses": ["private"]}},
  "ceiling": {"T1": {"what": "Thạch cao khung chìm", "pattern": "dots", "uses": ["private", "shared"]}},
  "rooms": [{"level": "L2", "rooms": ["r1", "r4"], "ceiling_height": 2900},
            {"level": "L2", "room": "r2", "floor": "S3", "step": {"inset": 600, "rise": 250}, "cove": 150}]
}
```

- `floor`, `ceiling`: bảng mã. Tên mã do văn phòng đặt (S1, G-GO, T-TC…),
  hàm vẽ không tự sinh mã. Mỗi mã có `what` (vật liệu, ghi lên bảng chú
  giải), `pattern` (mẫu tô, xem dưới), `module` khi mẫu cần khổ, `uses` (các
  công năng phòng mã này phủ khi phòng không có dòng riêng), `by`, `note`.
  Một công năng chỉ thuộc một mã trong mỗi bảng.
- `rooms`: dòng riêng cho phòng hay nhóm phòng của một tầng, theo `id` như
  thư viện mở rộng (phòng trong cụm mang id dạng `cụm#n/id`). Mỗi dòng có
  thể ghi `floor`, `ceiling` (mã), `ceiling_height` (cao độ hoàn thiện trần
  tính từ mặt sàn tầng, mm), `step` (giật cấp: lùi `inset` vào từ mép phòng,
  phần giữa cao thêm `rise`), `cove` (khe đèn hắt rộng bao nhiêu, nằm ngoài
  mép giật cấp), `drop` (hạ cốt so với sàn tầng, mm).
- `curtain_slot` (tùy chọn): bề rộng khe rèm, mm.

Phòng không có dòng riêng và không mã nào phủ công năng của nó thì để trống:
tờ báo "chưa có mã", không mượn mã khác.

## Ô quyết định

Loại: ① có trong file, ② luật, ③ quy ước văn phòng hay thông lệ, ④ suy ra,
⑤ quyết định thật. Chỉ ô ⑤ mới hỏi; ô ③ và ④ máy điền và đọc ra khi trình tờ.

| Ô | Loại | Mặc định (tên trong `MAC_DINH`) | Hỏi lúc |
|---|---|---|---|
| Bảng mã sàn, bảng mã trần: vật liệu, khổ, bề mặt theo nhóm phòng | ⑤ | Không có: thiếu bảng thì `kiem` báo lỗi | Trạm vật liệu |
| Gán mã cho từng phòng | ④ | Theo `uses` của mã và `use` của phòng | Không hỏi |
| Phòng ngoại lệ | ⑤ | Chỉ đề nghị khi có lý do: an toàn, ẩm, tải nặng; ghi thành dòng `rooms` | Khi vẽ tờ lát sàn |
| Khổ viên khi bảng mã không ghi | ④ | `module`: gạch 600×600, ván gỗ 1200×190, thanh trần 150 | Không hỏi |
| Điểm khởi chia, hướng lát | ③ | Chia từ tâm phòng; ván gỗ và viên chữ nhật theo chiều dài phòng | Không hỏi |
| Hạ cốt khu ướt, ban công, sân | ③ | `drop`: thấp hơn sàn tầng 50 | Không hỏi |
| Dốc và phễu thu | ③ ④ | `slope` i=1%; phễu ở góc xa cửa nhất, cách góc `drain_inset` 400; vị trí cuối do kỹ sư nước | Không hỏi |
| Cao độ trần phẳng | ④ | Cao tầng trừ sàn, trừ dầm (`structure`, thiếu thì như mặt cắt), trừ `ceiling_gap` 100, làm tròn xuống 50 | Không hỏi |
| Trần khu ướt | ③ | Thấp hơn trần khô thấp nhất của tầng `wet_lower` 300 | Không hỏi |
| Giật cấp, khe đèn hắt | ⑤ | Không tự thêm. Đề nghị ở phòng khách, phòng ăn, phòng ngủ chính: viền ở cao độ trần phẳng, giữa cao thêm 200–300 nếu lọt giữa dầm | Khi vẽ tờ trần |
| Khe rèm | ④ | `curtain_slot` 200, dọc mọi cửa sổ của phòng `private` và `shared` | Không hỏi |
| Cửa thăm trần | ③ ④ | Ô `access_hatch` 600×600 ở phòng `wet` | Không hỏi |
| Cửa cao hơn trần | ⑤ | Không chọn thay: tờ trần ghi "thắc mắc" kèm số hiệu cửa; hỏi hạ cửa hay giật trần quanh cửa | Khi phát hiện |
| Len chân tường, nẹp chuyển vật liệu, ngạch đá | ④ ③ | Chưa vẽ: ghi vào danh sách giao | Không hỏi |

## Chuẩn ký hiệu

- **Nền.** Tường, cột, cửa, thang, giếng trời, lan can, hộp kỹ thuật như mặt
  bằng thường; không tên phòng, không diện tích, không đồ đạc, không nhãn
  cửa. Đường bao mỗi phòng vẽ trên `X-AREA` (không in) để trình kiểm đọc.
- **Mẫu tô** trên `A-PATT`, khổ thật theo milimét: `tile` lưới viên
  `module` [ngang, dọc]; `plank` ván so le nửa viên, `module` [dài, rộng];
  `lines` thanh song song, `module` [bước]; `dots` chấm thưa 2 mm trên giấy
  (thạch cao); `sand` chấm dày 0,8 mm (đá, bê tông); `none` không tô.
- **Nhãn mã** trên `A-ANNO`: khung chữ nhật có nền che mẫu tô, dòng đầu là
  mã. Tờ lát sàn: dòng hai là cốt hoàn thiện khi phòng hạ cốt, theo mét có dấu. Tờ
  trần: dòng hai là cao độ hoàn thiện trần tính từ mặt sàn tầng, theo mét có dấu,
  dòng ba là cao độ phần giữa khi giật cấp. Chữ 2,5 mm; phòng hẹp thì xoay
  dọc, rồi chữ 1,8 mm; không lọt nữa thì ghi vào danh sách giao.
- **Cốt sàn tầng**: một ký hiệu cao độ ở sảnh hay phòng lớn nhất.
- **Phễu thu** trên `A-FLOR`: vòng tròn chữ thập; mũi tên dốc trên `A-ANNO`
  kèm "i=1%".
- **Nét khuất** trên `A-OVHD`: mép giật cấp và khe hắt (khép kín), khe rèm
  (một nét dọc cửa sổ), cửa thăm trần (ô vuông gạch chéo).
- **Bảng chú giải** dưới tên hình: mọi mã của bảng, cột khổ viên ở tờ lát
  sàn (ghi "mặc định" khi khổ lấy mặc định), các dòng giải nghĩa ký hiệu.
- **Tên hình**: "MẶT BẰNG LÁT SÀN TẦNG n", "MẶT BẰNG TRẦN TẦNG n", kèm tỉ lệ.

## Đọc kết quả

Danh sách trả về có ba loại dòng: "không có chỗ" (một nhãn, phễu hay ký
hiệu không đặt được), "thắc mắc" (cửa cao hơn trần, phải hỏi), "mặc định:"
(số máy điền). Hai dòng "cần xem" của `dxf_check.py` là bình thường với hai
tờ này: phòng không ghi diện tích, và hàng kích thước tổng dài hơn hàng trục
khi ban công nhô ra ngoài trục. `plan_check.py` trên một tầng trên đứng riêng
báo "không có cửa ra ngoài nào", như mặt bằng thường của tầng đó.
