# Mặt bằng tường xây

Đọc file này khi danh mục bản vẽ có tờ tường xây của một tầng (`drawing: "masonry:<tầng>"`).
Thợ xây cầm tờ này ra công trường để bật mực, nên nó là tờ dày số nhất bộ hồ sơ. Hàm vẽ ở
`lib/tuong_xay.py`: `ve_tuong_xay(L, d, tầng, gốc)` vẽ một tầng lên một `Lenh`, trả danh sách việc
còn lại cùng khung bao của hình. Tờ dựng từ bảng số, hay thẳng từ bản vẽ DWG hay DXF của KTS khi tờ
ghi `from` (xem mục "Dựng từ bản vẽ của KTS" ở dưới).

## Tờ mang gì

- **Nền là mặt bằng tầng** không tên phòng, không nhãn cửa, không đồ đạc. Nền giữ hai hàng kích thước
  ngoài (trục, tổng) và hàng định vị ô cửa ở mặt ngoài.
- **Tường tô theo loại.** Mỗi loại của `types.walls` một mẫu nét chéo, theo thứ tự trong bảng số: 45°,
  135°, lưới chéo, 45° dày. Ví dụ tường 200 nét chéo 45°, tường 100 nét chéo 135°: thợ nhìn là biết loại,
  không phải đoán. Tường có sẵn để trống.
- **Chuỗi xuyên phòng.** Mỗi phòng một chuỗi ngang, một chuỗi dọc, chạy từ mặt ngoài cùng này tới mặt
  ngoài cùng kia của nhà. Chuỗi ghi mọi khoảng trống và mọi bề dày tường nó đi qua, ví dụ
  `200 | 3000 | 100 | 1500 | 200`, cộng lại ra đúng bề ngang nhà tại đường đó. Đường chuỗi tránh đi qua
  ô cửa, vì đi qua thì bỏ mất bức tường ở đó. Không tránh được thì danh sách việc còn lại ghi lại. Hai
  phòng cho cùng một chuỗi thì chỉ vẽ một.
- **Chuỗi dọc tường có cửa,** cho tường trong nhà; tường mặt ngoài đã có hàng ngoài. Chuỗi ghi mép từng
  ô cửa, mặt các tường vuông góc chạm vào phía đặt chuỗi, và đầu tường, ví dụ `800 | 800 | 3000` dọc
  tường có một cửa đi.
- **Chuỗi trong nhà nằm trên layer `A-DIMS-TX`.** `scripts/dxf_check.py` giữ mỗi điểm đo của chúng
  nằm trên mặt tường.
- **Đám mây ghi "BT" và chiều dài** quanh đoạn tường giữa hai chỗ tựa dài quá ngưỡng của bề dày đó. Chỗ
  tựa là tường vuông góc, cột, hay ô cửa đi chặn khối xây; cửa sổ không chặn, vì tường còn xây dưới
  bệ.
- **Bảng loại tường:** mã, bề dày, vật liệu, mẫu tô. Kèm các ghi chú:
  - kích thước tới mặt tường thô;
  - lanh tô trên mọi ô cửa xây mới, giằng và trụ bổ theo kết cấu;
  - chân tường các phòng ướt;
  - nghĩa của đám mây;
  - giằng ngang khi tầng cao hơn ngưỡng của bề dày tường;
  - dấu `*` cho số AI chọn hay lấy mặc định chưa có nguồn.

Tờ không vẽ chân tường khu ướt, lanh tô, giằng lên hình mà chỉ ghi chú; tường lửng và tường chắn mái
chưa vẽ. Danh sách việc còn lại nói ra các thứ đó.

## Dựng từ bản vẽ của KTS

Tờ ghi `"from": "<tên file>"` thì `lib/tu_ban_ve.py` đọc tầng đó của bản vẽ (`doc_ban_ve.mat_bang`) thành
bảng số rút gọn, rồi vẽ như tờ dựng từ bảng số. Cách đọc:
- Bộ đọc cắt ngang cả tầng tại mọi đầu nét mặt tường, theo cả hai chiều. Mẩu liền nhau có cùng hai mặt nối
  thành một tường; chỗ đường cắt đọc là cửa hay ô trống thành ô cửa của tường.
- Đầu tường chạm mặt trong của tường vuông góc thì kéo tới mặt ngoài của tường đó, nên góc chữ L có nét cắt
  ngắn vẫn kín.
- Loại tường theo bề dày đọc được, mã `BV<bề dày>`; vật liệu theo `wall_material`, hỏi trong đợt hỏi khi trống.
- Phòng: tên trên layer tên phòng, công năng AI đoán từ tên. Không gian kín không có tên mang tên tạm
  "Phòng n", để có chuỗi xuyên phòng.

Giới hạn, mỗi điều đều được nói ra trong danh sách việc còn lại của tờ:
- Tường xiên, tường cong chưa đọc, chỉ đếm số nét.
- Cửa sổ đọc thành ô trống, nên đám mây "BT" coi cửa sổ là chỗ chặn đoạn tường.
- Thang của bản vẽ chưa vẽ.
- Bản vẽ bẩn đọc được một phần: nét lẻ không thành tường được đếm, và không có phòng kín thì không có chuỗi
  xuyên phòng. Đo trên tám bản vẽ thật công khai: ở các đường cắt đã có kích thước, tầng đọc ra khớp 28/34
  tường, bằng cách đọc dọc một đường cắt; bản có layer khung xương nhận nhầm là tường thì không khớp.

Ảnh "đọc thế nào" của bản vẽ (`doc_ban_ve.py --image`) đi cùng tờ để KTS xem trước.

## Cam kết kỹ thuật

Không quy chuẩn bắt buộc nào ra số cho tờ này. Các số dưới đây là thông lệ có nguồn, đọc qua khoá dữ liệu.
Khối xây chịu lực tính theo TCVN 5573:2011 (thiết kế kết cấu gạch đá) và thi công theo TCVN 4085:2011, do
bên kết cấu chịu; plugin chưa đọc nguyên văn hai tiêu chuẩn này.

- **Bề dày tường theo viên gạch:** tường nửa gạch 110, một gạch 220, gạch rưỡi 335, chưa kể trát (giáo
  trình Cấu tạo kiến trúc của Nguyễn Ngọc Bình, tr. 33). Gạch bê tông theo TCVN 6477:2016 cho tường 100
  hay 200. Bề dày từng tường lấy từ bảng số, không lấy mặc định.
- **Ngưỡng giằng và bổ trụ** (`masonry_stiffener`, cùng giáo trình, tr. 33):
  - tường 55 cao tới 1,2 m, dài quá 2 m thì bổ trụ;
  - tường 110 cao tới 3 m, dài quá 3 m thì giằng;
  - tường 220 tới 4 m.
  Câu nguồn mập mờ giữa dài và cao, nên tờ khoanh và ghi chú để bên kết cấu xem, không kết luận.
- **Be chân tường khu ướt** (`wet_wall_base`): giáo trình ghi "nên có be cao lên 15 - 20cm" ở chỗ sàn
  gặp tường và quanh ống (tr. 55).
- **Chuỗi khép:** mỗi chuỗi trong nhà đo từ mặt tường tới mặt tường, và các đoạn nối liền nhau.
  `dxf_check.py` kiểm cả hai.

## Ô quyết định

Loại theo sáu loại của [luat-hoi.md](../luat-hoi.md).

| Ô | Loại | Bảng số, rồi khoá dữ liệu | Hỏi lúc |
|---|---|---|---|
| Bề dày từng tường | Có sẵn | `types.walls`, đo từ bản vẽ KTS | Không hỏi |
| Vật liệu xây, vách | Quyết | `types.walls.<mã>.material`, rồi `wall_material`; trống cả hai thì tờ dừng | Đợt hỏi của `/cad:draw` (`scripts/thieu.py`) |
| Kích thước từng đoạn, ô chờ cửa | Suy | Tính từ bảng số | Không hỏi |
| Lanh tô, giằng, trụ bổ tường | Văn phòng, Suy | Lanh tô trên mọi ô cửa mới; đoạn và tầng vượt `masonry_stiffener` thì khoanh hay ghi chú; mọi chỗ ghi "theo kết cấu" | Không hỏi |
| Chân tường khu ướt | Suy | `wet_wall_base` | Không hỏi |
| Ký hiệu tô | Văn phòng | Một mẫu tô cho mỗi loại tường hay vách có trong bảng số | Không hỏi |
| Tường chắn mái | Suy | Cao theo `structure.parapet`, cùng số mặt cắt dùng | Không hỏi |
| Tường lửng khác | Có sẵn, Suy | Đọc bản vẽ hay bảng số; tường lửng làm lan can thì không thấp hơn chiều cao lan can đã chốt | Không hỏi |

## Lỗi thường gặp

- **Không có chú giải loại tường:** tường 220 và 110 tô cùng một mẫu, thợ phải đoán vật liệu.
- **Chuỗi không khép:** cộng các đoạn không ra khoảng trục hay bề ngang nhà, thường vì quên một bề dày
  tường hay đo tới tim tường ở một đầu mà tới mặt tường ở đầu kia.
- **Đo tới chỗ không có tường:** con số khớp hai điểm của nó nhưng một điểm nằm giữa phòng hay giữa ô
  cửa, sau khi tường đã dời.
- **Chuỗi đi qua ô cửa:** bỏ mất bức tường có cửa ở đó, nên thợ không có số của tường ấy.
