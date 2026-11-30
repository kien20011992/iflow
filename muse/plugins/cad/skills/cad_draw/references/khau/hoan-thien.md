# Mặt bằng lát sàn và mặt bằng trần

Đọc file này khi danh mục bản vẽ có tờ lát sàn hay tờ trần của một tầng. Hai
tờ dùng chung phần `finishes` của bảng số: bảng mã hoàn thiện đã chốt ở trạm 5.
Hàm vẽ ở `lib/hoan_thien.py`: `ve_lat_san(L, d, tầng, gốc)` và
`ve_tran(L, d, tầng, gốc)`, mỗi hàm vẽ một tầng lên một `Lenh` và trả về danh
sách việc còn lại cùng khung bao của hình. Trước khi vẽ, `kiem(d)` phải trả
danh sách rỗng; hàm vẽ tự gọi lại và dừng nếu còn lỗi.

Không con số, mã hay tên phòng nào nằm trong hàm vẽ. Mã, vật liệu, khổ viên,
cao độ đọc từ bảng số. Chỗ bảng số để trống lấy từ dữ liệu theo loại công trình
(`assets/du-lieu-theo-loai.json`, đọc qua `lib/du_lieu.py`), theo khoá ghi ở mục
"Ô quyết định". Số của chính dự án cho một khoá dữ liệu bất kỳ ghi ở phần `defaults`
của bảng số (`references/bang-so.md`). Mỗi số lấy như vậy hiện trong danh sách trả về với chữ "mặc
định:" kèm nguồn, để đọc ra khi trình tờ.

## Bảng số cần gì

Một phần `finishes` ở gốc bảng số, ba mục:

```json
"finishes": {
  "floor":   {"S1": {"what": "Gạch men", "pattern": "tile", "module": [600, 600],
                     "uses": ["shared", "circulation"], "by": "user"},
              "S2": {"what": "Sàn gỗ công nghiệp", "pattern": "plank", "uses": ["private"], "by": "model"}},
  "ceiling": {"T1": {"what": "Thạch cao khung chìm", "pattern": "dots", "uses": ["private", "shared"],
                     "by": "user"}},
  "rooms": [{"level": "L2", "rooms": ["r1", "r4"], "ceiling_height": 2900, "by": "user"},
            {"level": "L2", "room": "r2", "floor": "S3", "step": {"inset": 600, "rise": 250}, "cove": 150,
             "by": "model"}]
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
  mép giật cấp), `drop` (hạ cốt so với sàn tầng, mm), `drain` ([x, y] mm của phễu đo được, cùng hệ toạ
  độ với `at` của phòng), `beam` (cao dầm thấp nhất trên phòng, mm; 0 khi phòng không có dầm),
  `by`.
- Mỗi mã và mỗi dòng `rooms` phải có `by`. Cao trần hay cốt hạ không do người
  đưa (`user`, `owner`, `discipline`), kể cả khi lấy mặc định, mang dấu `*`
  trên nhãn, và bảng chú thích có một dòng giải thích dấu đó.

Phòng không có dòng riêng và không mã nào phủ công năng của nó thì để trống:
tờ báo "chưa có mã", không mượn mã khác.

## Ô quyết định

Loại theo sáu loại của [luat-hoi.md](../luat-hoi.md): Có sẵn, Luật, Văn phòng, Suy,
Xin, Quyết. Chỉ ô Quyết mới hỏi. Ô Văn phòng và Suy tự điền: số của bảng số trước,
rồi khoá dữ liệu ghi ở cột thứ ba.

| Ô | Loại | Bảng số, rồi khoá dữ liệu | Hỏi lúc |
|---|---|---|---|
| Bảng mã sàn, bảng mã trần: vật liệu, khổ, bề mặt theo nhóm phòng | Quyết | `finishes.floor`, `finishes.ceiling`; đề nghị theo `material_groups`. Thiếu thì `kiem` báo lỗi | Trạm 5 |
| Gán mã cho từng phòng | Suy | `uses` của mã và `use` của phòng | Không hỏi |
| Phòng ngoại lệ | Quyết | Chỉ đề nghị khi có lý do: người dùng dễ tổn thương, ẩm, tải nặng; ghi thành dòng `rooms` | Khi vẽ tờ lát sàn |
| Khổ viên khi bảng mã không ghi | Suy | `module` của mã; trống thì `tile_sizes` theo mẫu tô | Không hỏi |
| Điểm khởi chia, hướng lát | Văn phòng | Hàm vẽ luôn chia từ tâm phòng, ván và viên chữ nhật theo chiều dài phòng, là một cách trong `tile_layout`; chưa đọc cách khác. Văn phòng chia khác thì ghi chú trên tờ | Không hỏi |
| Hạ cốt khu ướt, ban công, sân | Suy | `drop` của dòng `rooms`; trống thì `wet_floor_drop` cho phòng `wet` và `outdoor`. Cải tạo hay nhận thô, mọi loại công trình: dữ liệu ghi 0, vì sàn có sẵn không hạ được | Không hỏi |
| Dốc và phễu thu | Có sẵn, Văn phòng, Suy | Mọi phòng `wet` và `outdoor` có phễu, kể cả khi sàn không hạ. Phễu ở `drain` của dòng `rooms` khi đã đo; không thì ở góc xa cửa nhất, cách góc `drain_inset`, và khi cải tạo hay nhận thô thì danh sách trả về xin số đo nếu phễu có sẵn. Nhãn dốc theo `floor_slope`. Vị trí cuối do bên làm cấp thoát nước | Không hỏi |
| Cao độ trần phẳng | Có sẵn, Suy | `ceiling_height` của dòng `rooms`; trống thì cao tầng trừ sàn, trừ dầm (`beam` của dòng phòng; không có thì dầm của `structure`, thiếu nữa thì như mặt cắt), trừ `ceiling_service_gap`, làm tròn xuống theo `ceiling_round_down`. Cải tạo hay nhận thô: sàn và dầm phải là số đo (`structure` hay `defaults` với `by` của người đo), hay mỗi phòng có `ceiling_height` đo được; thiếu thì khâu dừng và xin số đo | Không hỏi |
| Trần khu ướt | Suy | Thấp hơn `wet_ceiling_drop` so với trần thấp nhất của các phòng khô mà cửa khu ướt mở ra, và so với trần phẳng dưới dầm của chính nó. Phòng xa không kéo nó xuống. Cải tạo hay nhận thô: đây là số đo (`kind` của ô `renovation`, `fit_out`); khu ướt thiếu `ceiling_height` thì tờ trần dừng và xin số đo, tờ lát sàn vẫn vẽ | Không hỏi |
| Giật cấp, khe đèn hắt | Quyết | Không tự thêm. Đề nghị theo `ceiling_feature` của loại, chỉ khi cao trần còn dư đủ một bậc; ghi thành `step`, `cove` của dòng `rooms` | Khi vẽ tờ trần |
| Khe rèm | Suy | `curtain_slot`. Dọc mọi cửa sổ của phòng `private` và `shared` | Không hỏi |
| Cửa thăm trần | Suy | Một ô vuông cạnh `access_panel` ở mỗi phòng `wet`, vì bảng số chưa có vị trí van và thiết bị | Không hỏi |
| Cửa cao hơn trần | Quyết | Không chọn thay: tờ trần ghi "thắc mắc" kèm số hiệu cửa; hỏi hạ cửa hay giật trần quanh cửa. Vướng giữa hai số tự điền thì sửa trước khi trình, theo mục kiểm chéo của luật hỏi | Khi phát hiện |
| Len chân tường, nẹp chuyển vật liệu, ngạch | Văn phòng, Suy | `skirting`, `transition_strip`, `threshold`. Chưa vẽ: danh sách trả về ghi một dòng "chưa vẽ" | Không hỏi |

## Chuẩn ký hiệu

- **Nền.** Mặt bằng thường của tầng (`build_mau.ve_tang`, kể cả kích thước,
  lưới trục, cốt sàn, hướng bắc), tắt tên phòng, nhãn cửa và đồ đạc. Đường
  bao mỗi phòng do tờ tự vẽ trên `X-AREA` (không in) rồi tô.
- **Mẫu tô** trên `A-PATT`, khổ thật theo milimét: `tile` lưới viên
  `module` [ngang, dọc]; `plank` ván so le nửa viên, `module` [dài, rộng];
  `lines` thanh song song, `module` [bước]; `dots` chấm thưa 2 mm trên giấy
  (thạch cao); `sand` chấm dày 0,8 mm (đá, bê tông); `none` không tô.
- **Nhãn mã** trên `A-ANNO`: khung chữ nhật có nền che mẫu tô, dòng đầu là
  mã. Tờ lát sàn: dòng hai là cốt hoàn thiện khi phòng hạ cốt, theo mét có dấu. Tờ
  trần: dòng hai là cao độ hoàn thiện trần tính từ mặt sàn tầng, theo mét có dấu,
  dòng ba là cao độ phần giữa khi giật cấp. Chữ 2,5 mm; phòng hẹp thì xoay
  dọc, rồi chữ 1,8 mm; không lọt nữa thì ghi vào danh sách giao.
- **Phễu thu** trên `A-FLOR`: vòng tròn chữ thập; mũi tên dốc trên `A-ANNO`
  kèm "i=1%".
- **Nét khuất** trên `A-OVHD`: mép giật cấp và khe hắt (khép kín), khe rèm
  (một nét dọc cửa sổ), cửa thăm trần (ô vuông gạch chéo).
- **Bảng chú giải** dưới tên hình: mọi mã của bảng, cột khổ viên ở tờ lát
  sàn (ghi "mặc định" khi khổ lấy mặc định), các dòng giải nghĩa ký hiệu.
- **Tên hình**: "MẶT BẰNG LÁT SÀN TẦNG n", "MẶT BẰNG TRẦN TẦNG n", kèm tỉ lệ.

## Đọc kết quả

Danh sách trả về có sáu loại dòng: "không có chỗ" (một nhãn, phễu hay ký
hiệu không đặt được); "thắc mắc" (cửa cao hơn trần, cả hai số do KTS đưa: hỏi);
"kiểm chéo" (vướng do một số AI chọn: sửa số đó trước khi trình, không hỏi); "chưa
vẽ" (phần tờ chưa có); "phễu … do AI đặt chỗ" (cải tạo hay nhận thô: thành một dòng Xin số đo);
"mặc định:" (số tự điền, kèm nguồn: bảng số, loại công trình, kiểu việc, dùng chung, hay AI
chọn). Thiếu một số đo mà khâu cần thì hàm vẽ dừng, và lời báo nói phải đo gì. Hai dòng "cần xem" của `dxf_check.py` là bình thường với hai
tờ này: phòng không ghi diện tích, và hàng kích thước tổng dài hơn hàng trục
khi ban công nhô ra ngoài trục. `plan_check.py` trên một tầng trên đứng riêng
báo "không có cửa ra ngoài nào", như mặt bằng thường của tầng đó.
