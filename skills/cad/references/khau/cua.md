# Mặt bằng định vị cửa, bảng thống kê cửa, hình đứng cửa

Đọc file này khi danh mục bản vẽ có tờ cửa. Ba tờ đọc cùng một chỗ của
bảng số: các mã trong `types.openings` và mọi ô cửa của từng tầng, kể cả ô
cửa nằm trong cụm đặt lặp. Hàm vẽ ở `lib/cua.py`:

- `ve_dinh_vi(L, d, tầng, gốc)`: mặt bằng định vị cửa của một tầng.
- `ve_bang_cua(L, d, gốc)`: bảng thống kê cửa của cả công trình.
- `ve_chi_tiet(L, d, gốc)`: hình đứng từng mã cửa, bảng thống kê bên dưới.
  Vẽ với `Lenh(50)` để ra tỉ lệ 1:50.

Mỗi hàm trả về danh sách việc còn lại và khung bao của hình. `kiem(d)` phải
trả danh sách rỗng; hàm vẽ tự gọi lại và dừng nếu còn lỗi. `dem(d)` trả số
cửa theo mã và theo tầng, để đọc ra khi trình tờ.

Không con số, mã hay tên phòng nào nằm trong hàm vẽ. Kích thước, mã và số
lượng đọc từ bảng số. Chỗ bảng để trống lấy mặc định có tên trong
`MAC_DINH`, và mỗi lần dùng hiện trong danh sách trả về với chữ "mặc định:".

## Bảng số cần gì

Không cần phần mới. Mỗi mã trong `types.openings` có thể ghi thêm hai khoá
của khâu này:

```json
"openings": {"Đ1": {"kind": "door", "width": 850, "height": 2100,
                    "leaves": 1, "what": "Cửa gỗ công nghiệp, mở quay", "by": "user"}}
```

- `leaves`: số cánh, số nguyên dương. Chỉ cửa đi và cửa sổ có cánh.
- `what`: vật liệu và kiểu mở, ghi nguyên văn vào bảng thống kê.

Một mã là một loại cửa: cùng loại, cùng rộng, cao, bệ, số cánh, vật liệu.
Một ô cửa ghi thêm `width`, `height` hay `sill` khác với mã của nó là lỗi:
bản vẽ chỉ hiện mã, nên hai cửa khác cỡ mang cùng mã sẽ bị đặt làm sai.

## Ô quyết định

Loại: ① có trong file, ② luật, ③ quy ước văn phòng hay thông lệ, ④ suy ra,
⑤ quyết định thật. Chỉ ô ⑤ mới hỏi; ô ③ và ④ máy điền và đọc ra khi trình tờ.

| Ô | Loại | Mặc định (tên trong `MAC_DINH`) | Hỏi lúc |
|---|---|---|---|
| Mã, loại, rộng, cao, bệ của từng loại cửa | ① | Đọc từ `types.openings` | Không hỏi |
| Số lượng mỗi mã trên mỗi tầng | ④ | Đếm từ ô cửa đứng sau khi xong việc, cụm đặt lặp tính đủ từng lần | Không hỏi |
| Vật liệu, kiểu mở của mỗi mã (`what`) | ⑤ | Không có: bảng ghi "chưa chọn", danh sách giao nêu mã khi hồ sơ là `construction` | Trạm vật liệu |
| Số cánh (`leaves`) | ⑤ | `leaves` 1, như mặt bằng vẽ cánh đơn | Khi vẽ hình đứng |
| Một cửa khác cỡ với mã của nó | ⑤ | Không chọn thay: `kiem` báo lỗi; đặt mã mới hay sửa cửa | Khi phát hiện |
| Cửa trên lối thoát nạn | ② | Không chọn ở tờ này: `luat_check.py` kiểm theo bảng luật | Theo phép kiểm luật |
| Chiều cao cửa ở hồ sơ `scheme` | ④ | Không đoán: hình đứng bỏ mã thiếu chiều cao, ghi vào danh sách giao | Không hỏi |
| Cửa có sẵn giữ lại (cải tạo) | ⑤ | Chưa tách: đếm chung với cửa mới | Khi dự án là cải tạo |

## Chuẩn ký hiệu

- **Mặt bằng định vị.** Mặt bằng thường của tầng (`build_mau.ve_tang`), tắt
  đồ đạc; giữ tên phòng để tìm chỗ. Mỗi ô cửa mang mã loại của nó trong vòng
  tròn 6 mm, đặt như mặt bằng thường. Dưới tên hình một dòng giải nghĩa vòng
  tròn. Kích thước ô cửa trên mặt tiền như mặt bằng thường; cửa trong nhà
  chưa có kích thước định vị.
- **Bảng thống kê** trên `A-TEXT`, kẻ trên `A-ANNO`: một dòng mỗi mã có mặt
  trên bản vẽ, theo thứ tự trong `types.openings`. Cột: mã, loại, rộng × cao
  (lỗ mở thô, mm), bệ cửa sổ, số cánh, một cột mỗi tầng có cửa, tổng, vật
  liệu và kiểu mở. Dòng cuối cộng từng tầng và cả công trình.
- **Hình đứng** trên `A-DOOR` (cửa đi, cửa cuốn, ô trống) hay `A-GLAZ` (cửa
  sổ), mặt sàn trên `A-ELEV`: khung lỗ mở, nét chia cánh; cánh cửa đi có hai
  nét đứt từ hai góc cạnh khoá về giữa cạnh bản lề, đỉnh chỉ phía bản lề
  (thông lệ; tay mở thật của từng cửa xem mặt bằng); cửa cuốn có nét ngang
  tượng trưng. Kích thước rộng bên dưới, cao và bệ bên trái. Mã trong vòng
  tròn dưới mỗi hình. Tên hình "HÌNH ĐỨNG CÁC LOẠI CỬA" kèm tỉ lệ.

## Đọc kết quả

Danh sách trả về có ba loại dòng: "không có chỗ" (một nhãn cửa không đặt
được; tờ định vị cần đủ nhãn, nên đọc từng dòng này ra khi trình tờ),
"chưa chọn" (ô ⑤ còn mở), "mặc định:" (số máy điền). Trước khi trình, đọc
tổng của bảng và so với số ô cửa của bảng số: hai số phải bằng nhau. Trên
tờ hình đứng, `dxf_check.py` báo "cần xem" hàng kích thước hở: kích thước
rộng của mọi hình nằm cùng một cao độ nhưng không phải một hàng.
