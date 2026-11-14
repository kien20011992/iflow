# Tờ: khung tên, bảng sửa đổi, danh mục

Thư viện chưa có hàm vẽ khung tên. Tới khi có, tờ cần khung tên mang nhãn "anh tự
làm" với lý do "thư viện vẽ chưa có loại hình đó", hoặc "anh đã có, em gắn khung" khi
KTS gửi khung của văn phòng (luật hỏi, mục "Nhãn tờ"). Các ô dưới đây là thứ khâu
này sẽ cần, đã xếp loại để phần hỏi không hỏi thừa ngay từ bây giờ.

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
