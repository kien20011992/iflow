# Tờ: khung tên, bảng sửa đổi, danh mục

Lệnh dựng `lib/dung.py` làm khâu này: mỗi tờ trong `sheets` của bảng số thành một file
`to/<số hiệu>.dxf`, có khung là block `KHUNG-TEN` (dựng bằng `assets/dung_mau.py`, mỗi trường
của `title_block_fields` một ô, gồm chủ trì, chủ nhiệm và phê duyệt nhiều bước) và bảng sửa đổi
ngay trên khung tên. Tờ danh mục (`"drawing": "list"`) dựng sau cùng từ khung tên đọc lại của
các tờ; tờ nào khung tên lệch bảng số thì lệnh dựng báo. Mỗi tờ có dấu vân nội dung trong
`trang-thai.json`: dựng lại mà nội dung không đổi thì giữ lần sửa; đổi thì sang lần sửa sau, và
tờ đã duyệt thành "phải xem lại". Chữ ký vẫn là việc của KTS (bảng "Who does what" của
`/cad:project`). Cách viết `sheets` và `title_block` nằm ở mục "Tờ và khung tên" của
[bang-so.md](../bang-so.md).

## Ô quyết định

Loại theo sáu loại của [luat-hoi.md](../luat-hoi.md). Không sinh câu hỏi khi đọc
được khung tên trong file của văn phòng, hay đã xin được file mẫu ở trạm 1. KTS nói
văn phòng không có mẫu thì báo một dòng "đang dùng khung mặc định".

| Ô | Loại | Bảng số, rồi khoá dữ liệu | Hỏi lúc |
|---|---|---|---|
| Khung tên: các trường, logo | Văn phòng | File mẫu văn phòng; không có thì `title_block_fields` | Không hỏi |
| Người ký | Có sẵn, Văn phòng | Khung tên trong file của văn phòng | Không hỏi |
| Mã tờ, nhóm tờ | Văn phòng | File mẫu; không có thì `sheet_codes`, nhóm theo danh mục nháp của dự án | Không hỏi |
| Tỉ lệ theo loại tờ | Văn phòng | File mẫu; không có thì `scales` | Không hỏi |
| Khổ giấy | Văn phòng, Suy | `paper_size`; tính từ kích thước hình ở tỉ lệ của tờ | Không hỏi |
| Mã lần sửa | Văn phòng | File mẫu; không có thì `revision_codes` | Không hỏi |
| Ghi chú chung trên tờ | Văn phòng | `general_note` | Không hỏi |
| Hình nào chung một tờ | Suy | Một tầng một tờ; chi tiết gom theo nhóm | Không hỏi |
| Giai đoạn, ngày phát hành | Có sẵn | `project.depth`; ngày lúc phát hành | Không hỏi |
