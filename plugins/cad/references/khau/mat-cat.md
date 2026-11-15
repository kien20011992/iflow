# Mặt cắt

Đọc file này khi danh mục bản vẽ có tờ mặt cắt (`section:<tên>`). Hàm vẽ ở `lib/mat_cat.py`,
chia hai nửa:

- `lat_cat(d, mặt cắt, các tầng, danh sách việc)` dựng lát cắt từ bảng số: các đoạn tường bị
  cắt kèm ô cửa, các tấm sàn kèm chỗ hở và dầm, các thang bị cắt dọc hay ngang vế, các phòng và
  giếng trời đường cắt đi qua, mã cấu tạo của từng sàn.
- `ve_lat_cat(L, d, lát cắt, danh sách việc)` vẽ lát cắt đó.
- `mat_cat(L, d, mặt cắt, gốc)` làm cả hai, trả danh sách việc còn lại và khung bao của hình.

Không con số nào nằm trong hàm vẽ. Kích thước đọc từ bảng số; ô bảng số để trống lấy từ dữ liệu
theo loại công trình qua `lib/du_lieu.py`, hiện trong danh sách trả về với chữ "mặc định:", và
mang dấu `*` trên tờ. Hằng `DOC` của `lib/mat_cat.py` kê các khoá dữ liệu và các phần bảng số
mặt cắt đọc.

## Tờ mang gì

Theo tờ mặt cắt của hồ sơ thiết kế kỹ thuật:

- Tường, sàn, dầm, bản thang bị cắt, tô đặc. Ô cửa trên đường cắt có đáy và đầu cửa đúng cao,
  bệ của mã.
- Thang bị cắt dọc vế: vế bị cắt tô đặc kèm lan can, vế phía sau vẽ nét bậc. Thang bị cắt ngang
  vế: mặt cắt của vế tại bậc đường cắt đi qua, rộng bằng vế, kèm lan can ở mép vế; chiếu nghỉ đường
  cắt đi qua vẽ cả tấm.
- Cao độ sàn từng tầng, sân, đỉnh tường chắn mái, kèm tên tầng.
- Ba chuỗi kích thước đứng: chuỗi chi tiết sát nhà (bệ, đầu cửa, đáy dầm của bức tường đầu tiên
  đường cắt gặp, cao độ chiếu nghỉ), chuỗi tầng, và tổng. Ba chuỗi khép về cùng một tổng.
- Khoảng trục và tổng chiều ngang, vòng tên trục.
- Tên mọi phòng đường cắt đi qua, nhãn giếng trời.
- Bảng cấu tạo, mỗi lớp một dòng từ trên xuống, và vòng mã chỉ vào từng sàn, mái, vế, chiếu nghỉ.
- Móng: móng băng chỉ vẽ khi bên kết cấu đưa bề sâu và bề rộng. Thiếu số, hay móng cọc, móng bè,
  thì một nhãn "… THEO HỒ SƠ KẾT CẤU".
- Ghi chú cuối tờ: sàn, dầm, bản thang, lan can thang, móng, kèm dấu `*` cho số không do người đưa;
  số bậc và cổ bậc từng thang; dòng giải thích dấu `*`.

## Bảng số cần gì

Các phần chung của `references/bang-so.md` (`levels`, `grid`, `floors`, `types.stairs`,
`sections`). Không cần khu đất: thiếu `site` thì mặt đất kéo quá nhà mỗi bên 2000 và nằm ở cốt
±0.000, danh sách trả về nói ra. Ô cửa đường cắt đi qua cần `height` của mã, cửa sổ cần thêm `sill`;
thiếu thì mặt cắt không dựng và nêu mã thiếu gì. Mã cửa không nằm trên đường cắt không cần hai khoá
đó, khi kế hoạch không có tờ nào khác cần chúng.

Khoá riêng của khâu này, ở gốc bảng số:

```json
"assemblies": {
  "S1": {"what": "Sàn tầng", "by": "user",
         "layers": [{"material": "Gạch granite 800x800", "thickness": 20},
                    {"material": "Vữa lát mác 75", "thickness": 20},
                    {"material": "Sàn BTCT theo kết cấu", "thickness": null},
                    {"material": "Trần thạch cao khung chìm", "thickness": 9}],
         "total": 49}
}
```

- Mỗi mã có `what`, các lớp từ trên xuống (`material`, `thickness` milimét; lớp kết cấu để `null`),
  `total` nếu hồ sơ ghi. `params_check.py` cảnh báo khi `total` lệch tổng các lớp.
- Gán mã: `levels[].assembly` cho sàn cả tầng, `rooms[].assembly` cho sàn dưới một phòng (thắng mã
  của tầng), `assembly` và `landing_assembly` của một loại thang cho vế và chiếu nghỉ. Mã gán phải có
  trong `assemblies`.

Ở mỗi thang: `risers` số bậc cả tầng, `flights` số bậc từng vế (ví dụ `[9, 14]`, cộng ra `risers`),
`escape: false` khi thang không nằm trên đường thoát nạn, `outside: true` khi thang ở ngoài nhà.

## Cam kết kỹ thuật

Mọi ngưỡng nằm ở `assets/luat/vn.json`, mỗi dòng ghi mức ràng buộc (`binding`). Phép kiểm chạy theo
dữ liệu (`scripts/luat_check.check_data`), có tờ mặt bằng hay không: lệnh dựng in mỗi lần dựng một
dòng `KIỂM` cho thang và một cho chiều cao phòng. Dòng không ràng buộc với dự án chỉ báo "cần xem".

| Cam kết | Áp cho | Dòng luật |
|---|---|---|
| Cổ bậc, mặt bậc, bề rộng bản thang thoát nạn | Nhà trong phạm vi QCVN 06 | `q06-co-bac`, `q06-mat-bac`, `q06-ban-thang*` |
| Cổ bậc, mặt bậc, 2H + B, chiếu nghỉ, lan can vế thang (thông thủy trên thang: chưa kiểm) | Chung cư, khách sạn bắt buộc; nhà riêng lẻ khuyến khích | `q05-*` (QCXDVN 05:2008) |
| Cùng các cam kết đó, cho nhà riêng lẻ | Nhà riêng lẻ, tự nguyện | `t13967-*` (TCVN 13967:2024) |
| Số bậc một vế | Chung cư, tự nguyện | `t4451-so-bac-ve` |
| Chiều cao thông thủy phòng | Chung cư bắt buộc; nhà riêng lẻ tự nguyện | `q04-cao-phong`, `t13967-cao-phong` |

Hợp đồng hay nhiệm vụ thiết kế viện dẫn một tiêu chuẩn tự nguyện thì ghi tên văn bản vào
`law_inputs.standards`, đủ số hiệu (`TCVN 13967` hay `TCVN 13967:2024`); phép kiểm coi các dòng của văn
bản đó như luật. Cổ bậc lệch ngưỡng thì dòng `KIỂM` nêu số bậc vừa ngưỡng và vế dài thêm hay ngắn đi
bao nhiêu.

Trình kiểm tự tính lại những số bảng số để trống, theo cách riêng của nó, không mượn thư viện vẽ:
- số bậc: cao tầng chia `riser_target`, làm tròn lên;
- trần phòng: số của bảng số (`finishes.rooms`), hay cao tầng trừ sàn, dầm, `ceiling_service_gap`, làm
  tròn xuống; khu ướt thấp thêm `wet_ceiling_drop`. Thư viện còn hạ khu ướt theo phòng khô kề cửa, nên
  tờ trần có thể vẽ khu ướt thấp hơn số trình kiểm dùng.

Khoảng đầu thang chưa kiểm: bảng số chưa ghi dầm hay sàn chắn trên đường thang, và thư viện khoét lỗ
sàn trên bằng cả thang.

## Ô quyết định

Loại theo sáu loại của [luat-hoi.md](../luat-hoi.md).

| Ô | Loại | Bảng số, rồi khoá dữ liệu | Hỏi lúc |
|---|---|---|---|
| Đường cắt qua đâu, nhìn về hướng nào | Quyết | `sections`; nên qua thang và qua chỗ người thợ cần thấy nhất | Đợt hỏi của `/cad:draw` |
| Số bậc cả tầng và từng vế | Có sẵn, Văn phòng | `risers`, `flights` của thang; thiếu thì cao tầng chia `riser_target`, làm tròn lên, vế chia đôi; số AI chia mang dấu `*`. Mỗi vế so với `flight_risers_max` | Không hỏi; cổ bậc lệch ngưỡng thì hỏi kèm đề nghị số bậc |
| Lan can vế thang | Suy | `rail_height` | Không hỏi |
| Kiểu lan can: kính, thanh đứng, tay vịn | Quyết | Chưa có khoá; tờ vẽ một nét lan can | Đợt hỏi của `/cad:draw` |
| Bảng cấu tạo | Có sẵn, Xin | `assemblies`; thiếu thì tờ không có bảng và danh sách trả về xin | Đợt hỏi của `/cad:draw` |
| Sàn, dầm, bản thang, tường chắn mái | Suy, Có sẵn | `structure`; thiếu thì `slab`, `beam`, `stair_waist`, `parapet`. Cải tạo hay nhận thô: sàn và dầm là số đo | Không hỏi; KTS xem dấu `*` |
| Móng | Suy, Xin | `structure.foundation`; móng băng vẽ khi bên kết cấu đưa `footing_depth` và `footing_width`, không thì nhãn | Không hỏi |
| Cao, bệ ô cửa trên đường cắt | Xin | `types.openings`; thiếu thì tờ dừng và xin | Đợt hỏi của `/cad:draw` |
| Cao độ sân | Xin | `site.ground_elevation`; thiếu thì cốt ±0.000 và danh sách trả về nói ra | Đợt hỏi của `/cad:draw` |
| Dời thang, thêm tường, đổi lưới trục, đổi cao tầng | Quyết | Không phải việc của tờ: mời sang `/cad:project` | Khi gặp |

## Lỗi thường gặp

- Chuỗi kích thước đứng không khép về tổng, hay chuỗi chi tiết và chuỗi tầng ra hai tổng khác nhau.
- Mọi tầng ghi một cổ bậc dù cao tầng khác nhau: số bậc của tầng thấp hơn không khớp chi tiết mũi
  bậc.
- Mã cấu tạo chỉ vào sàn mà bảng cấu tạo không có, hay tổng các lớp ghi lệch phép cộng.
- Móng vẽ theo số tự chọn, không theo hồ sơ kết cấu.
- Ký hiệu mặt cắt trên mặt bằng không trỏ tới tờ mặt cắt.

## Chưa vẽ

Danh sách trả về luôn ghi hai dòng "chưa vẽ": phần nhìn thấy phía sau nhát cắt, và kích thước ngang
chi tiết. Gặp thì ghi thêm: thang loại thư viện chưa vẽ được (chữ L), sàn hạ cốt khu ướt (tấm sàn vẽ
phẳng). Bảng số chưa có chỗ cho mái dốc, mái kính, ban công đua, sàn lệch cốt, tầng lửng.
