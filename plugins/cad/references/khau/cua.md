# Mặt bằng định vị cửa, bảng thống kê cửa, hình đứng cửa

Đọc file này khi danh mục bản vẽ có tờ cửa. Ba tờ đọc cùng một chỗ của
bảng số: các mã trong `types.openings` và mọi ô cửa của từng tầng, kể cả ô
cửa nằm trong cụm đặt lặp. Hàm vẽ ở `lib/cua.py`:

- `ve_dinh_vi(L, d, tầng, gốc)`: mặt bằng định vị cửa của một tầng.
- `ve_bang_cua(L, d, gốc)`: bảng thống kê cửa của cả công trình. Các tầng điển hình liền
  nhau có cùng số cửa từng mã chung một cột, ô ghi số mỗi tầng, cột TỔNG đã nhân số tầng.
- `ve_chi_tiet(L, d, gốc)`: hình đứng từng mã cửa, bảng thống kê bên dưới.
  Vẽ với `Lenh(50)` để ra tỉ lệ 1:50.

Mỗi hàm trả về danh sách việc còn lại và khung bao của hình. `kiem(d)` phải
trả danh sách rỗng; hàm vẽ tự gọi lại và dừng nếu còn lỗi. `dem(d)` trả số
cửa phải làm theo mã và theo tầng, để đọc ra khi trình tờ; `dem(d, giu=True)`
trả số cửa giữ lại (`phase: existing`).

Không con số, mã hay tên phòng nào nằm trong hàm vẽ. Kích thước, mã và số
lượng đọc từ bảng số. Mặt bằng vẽ đúng số cánh của mã: một cánh, hay một block hai
cánh `CUA-<rộng>-2-T/P` (rộng 1200 tới 2400); cửa ba cánh trở lên chưa có block, hàm vẽ
báo. Số cánh bảng để trống thì là một cánh, như mặt bằng vẽ (`CANH_MAT_BANG`). Ghi chú phụ kiện lấy từ dữ liệu theo loại công
trình qua `lib/du_lieu.py`. Cả hai hiện trong danh sách trả về với chữ "mặc
định:". Cỡ và cao bệ của một mã không do người đưa (`by` là `model` hay `default`)
mang dấu `*` trong bảng thống kê, kèm một dòng giải thích dưới bảng.

## Bảng số cần gì

Không cần phần mới. Mỗi mã trong `types.openings` có thể ghi thêm hai khoá
của khâu này:

```json
"openings": {"Đ1": {"kind": "door", "width": 900, "height": 2100,
                    "leaves": 1, "what": "Cửa gỗ công nghiệp, mở quay", "by": "user"}}
```

- `leaves`: số cánh, số nguyên dương. Chỉ cửa đi và cửa sổ có cánh.
- `what`: vật liệu và kiểu mở, ghi nguyên văn vào bảng thống kê.

Một mã là một loại cửa: cùng loại, cùng rộng, cao, bệ, số cánh, vật liệu.
Một ô cửa ghi thêm `width`, `height` hay `sill` khác với mã của nó là lỗi:
bản vẽ chỉ hiện mã, nên hai cửa khác cỡ mang cùng mã sẽ bị đặt làm sai.

## Ô quyết định

Loại theo sáu loại của [luat-hoi.md](../luat-hoi.md): Có sẵn, Luật, Văn phòng, Suy,
Xin, Quyết. Chỉ ô Quyết mới hỏi. Ô Văn phòng và Suy tự điền: số của bảng số trước,
rồi khoá dữ liệu ghi ở cột thứ ba.

| Ô | Loại | Bảng số, rồi khoá dữ liệu | Hỏi lúc |
|---|---|---|---|
| Vị trí, bề rộng, chiều mở từng ô cửa | Có sẵn | Bản vẽ KTS, đã vào `openings` của từng tầng; cải tạo mà giữ ô cũ thì số đo | Không hỏi |
| Mã cửa | Văn phòng | File mẫu văn phòng; không có thì `door_codes` | Không hỏi |
| Mã, loại, bề rộng của từng loại cửa | Có sẵn | `types.openings`; cao và bệ ở hai dòng dưới | Không hỏi |
| Gom cửa thành loại | Suy | Cùng loại, rộng, cao, bệ, số cánh, vật liệu là một mã | Không hỏi |
| Một ô cửa khác cỡ với mã của nó | Quyết | Không chọn thay: `kiem` báo lỗi; hỏi đặt mã mới hay sửa cửa | Khi phát hiện |
| Số lượng mỗi mã trên mỗi tầng | Suy | Đếm ô cửa đứng sau khi xong việc, cụm đặt lặp tính đủ từng lần | Không hỏi |
| Cao cửa | Quyết | `height` của mã. Đường đầu cửa chốt ở trạm 5 theo `door_head_interior`, `door_head_exterior` | Trạm 5 |
| Cao cửa ở hồ sơ `scheme` | Suy | Không đoán: hình đứng bỏ mã thiếu chiều cao, ghi vào danh sách giao | Không hỏi |
| Cao bệ cửa sổ; kính an toàn hay lan can khi bệ thấp | Luật, Quyết | `sill` của mã, chốt ở trạm 5 theo `window_sill` và `guard_height`; `luat_check.py` kiểm với bảng luật | Trạm 5 |
| Vật liệu khung, kính, kiểu mở của mỗi mã (`what`) | Quyết | Nhóm cửa chốt ở trạm 5. Chưa có thì bảng ghi "chưa chọn", danh sách giao nêu mã khi hồ sơ là `construction` | Trạm 5 |
| Số cánh (`leaves`), chia ô cố định và ô mở | Có sẵn, Suy | Bản vẽ nếu đã vẽ; trống thì một cánh. Mặt bằng vẽ một hay hai cánh theo ô này. Chia ô theo `window_opening`; hình đứng chưa vẽ chia ô | Không hỏi |
| Phụ kiện | Văn phòng | `hardware_note`, ghi dưới bảng thống kê | Không hỏi |
| Ngạch cửa | Văn phòng | `threshold`; tờ cửa chưa vẽ ngạch | Không hỏi |
| Cửa trên lối thoát nạn | Luật | `luat_check.py` kiểm theo bảng luật | Theo phép kiểm luật |
| Cửa có sẵn: giữ hay thay | Quyết | `phase` của ô cửa (`existing` giữ, `demolish` phá). Cửa giữ lại nằm trong bảng "Cửa hiện trạng giữ lại" dưới bảng thống kê, không vào số cửa phải làm, không có hình đứng | Trạm 5, khi dự án là cải tạo hay nhận thô |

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

Danh sách trả về có bốn loại dòng: "không có chỗ" (một nhãn cửa không đặt
được; tờ định vị cần đủ nhãn, nên đọc từng dòng này ra khi trình tờ),
"chưa chọn" (ô Quyết còn mở), "chưa vẽ" (mã thiếu chiều cao, không có hình
đứng), "mặc định:" (số tự điền, kèm nguồn). Trước khi trình, đọc
tổng của bảng và so với số ô cửa của bảng số: hai số phải bằng nhau. Trên
tờ hình đứng, `dxf_check.py` báo "cần xem" hàng kích thước hở: kích thước
rộng của mọi hình nằm cùng một cao độ nhưng không phải một hàng.
