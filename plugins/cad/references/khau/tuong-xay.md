# Mặt bằng tường xây

Thư viện chưa có hàm vẽ tờ tường xây. Tới khi có, tờ này mang nhãn "anh tự làm" với
lý do "thư viện vẽ chưa có loại hình đó" (luật hỏi, mục "Nhãn tờ"). Các ô dưới đây là
thứ khâu này sẽ cần, đã xếp loại để phần hỏi không hỏi thừa ngay từ bây giờ.

## Ô quyết định

Loại theo sáu loại của [luat-hoi.md](../luat-hoi.md).

| Ô | Loại | Bảng số, rồi khoá dữ liệu | Hỏi lúc |
|---|---|---|---|
| Bề dày từng tường | Có sẵn | `types.walls`, đo từ bản vẽ KTS | Không hỏi |
| Vật liệu xây, vách | Quyết | Nhóm tường chốt ở trạm 5; đề nghị theo `wall_material` | Trạm 5 |
| Kích thước từng đoạn, ô chờ cửa | Suy | Tính từ bảng số | Không hỏi |
| Lanh tô, giằng, trụ bổ tường | Văn phòng, Suy | Lanh tô trên mọi ô cửa mới; tường vượt ngưỡng `masonry_stiffener` thì đánh dấu; mọi chỗ ghi "theo kết cấu" | Không hỏi |
| Chân tường khu ướt | Suy | `wet_wall_base` | Không hỏi |
| Ký hiệu tô | Văn phòng | Một mẫu tô cho mỗi loại tường hay vách có trong bảng số | Không hỏi |
| Tường chắn mái | Suy | Cao theo `structure.parapet`, cùng số mặt cắt dùng | Không hỏi |
| Tường lửng khác | Có sẵn, Suy | Đọc bản vẽ hay bảng số; tường lửng làm lan can thì không thấp hơn chiều cao lan can đã chốt | Không hỏi |
