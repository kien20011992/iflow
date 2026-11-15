# Thư mục dự án và file `project.md`

Đọc file này khi lập một dự án mới hoặc mở lại một dự án cũ.

## Thư mục

`docs/iflow/<tên-dự-án>-<id>/cad/`. `<tên-dự-án>` là tên người dùng gọi dự
án. Họ không đặt tên thì lấy loại công trình và nơi xây, viết thường không
dấu, nối bằng gạch ngang, ví dụ `quan-ca-phe-da-lat`. `<id>` là bốn ký tự từ
`openssl rand -hex 2`, để người dùng gọi dự án bằng id. Skill này chỉ ghi
trong `cad/`. Không đặt dự án mới vào một thư mục có sẵn vì đoán là cùng
việc.

| File | Là gì | Sinh ra khi nào |
|---|---|---|
| `project.md` | Việc đang làm, điều đã chốt và ai chốt, điều đang biết, bộ tài liệu cần ra, câu còn hỏi, nguồn. | Đầu lượt đầu, ngay từ đề bài hay yêu cầu, trước khi tra cứu. `/cad:draw` tự lập bản ngắn khi được gọi thẳng. |
| `layouts.json`, `layout-<tên>.svg` | Số của từng cách xếp đang so, và sơ đồ đúng tỷ lệ của từng cách. | Khi đưa hướng cho KTS chọn. |
| `params.json` | Bảng số của hướng đã chọn, hay của bản vẽ KTS đưa. | Khi ghi bảng số, hay khi đọc bản vẽ của KTS. |
| `preview.py`, `preview.svg` | Script sinh sơ đồ và sơ đồ đúng tỷ lệ cho KTS xem. Script chỉ đọc `layouts.json` hoặc `params.json`, không chứa số hình học nào. | Từ lúc đưa hướng. Sơ đồ sinh lại mỗi lần số đổi. |
| `doc/` | Bản vẽ của KTS đã đọc, mỗi bản một file theo mã băm, do `scripts/doc_ban_ve.py --gop` ghi. | Khi KTS đưa bản vẽ. |
| `to/<số hiệu>.dxf`, `trang-thai.json` | Mỗi tờ một file; trạng thái từng tờ (dựng, kiểm, KTS ưng, KTS giữ), do lệnh dựng `lib/dung.py` ghi. Đây là chỗ duy nhất giữ trạng thái. | Mỗi lần dựng. |
| `check.py` | Chỉ khi dự án có phép kiểm riêng mà `dxf_check.py` và `plan_check.py` không làm. | Khi cần. |
| `review.md` | Phiếu soát bản vẽ, người dùng điền sau khi mở file trong AutoCAD. | Khi giao. |
| `cadcraft-<phiên-bản>.md` | Ghi chép dò CADCraft của bản đang cài. | Lần đầu vẽ, và khi phiên bản đổi. |

Một phần ngắn hơn chừng 40 dòng nằm ngay trong `project.md`. Dài hơn, hoặc
không phải chữ, thì thành file riêng bên cạnh và `project.md` trỏ tới.

**File nào thắng.** Quyết định trong `project.md` thắng `params.json`. Hai
bên lệch thì sửa bảng số theo quyết định, rồi dựng lại. `params.json` thắng
mọi file dựng ra từ nó.

## Ghi lúc nào

Ghi trong chính lượt mà điều đang biết, một quyết định, một câu hỏi hay bộ
tài liệu cần ra thay đổi. Ghi trước, làm sau. Lượt không đổi gì thì không ghi.

Mỗi lần ghi, viết lại phần bị chạm để file nói bức tranh hôm nay như thể
viết một lần. Không để lại dấu vết kiểu "trước đây là…", trừ lựa chọn đã bỏ
trong dòng quyết định.

Một kết luận đứng trên giả định chưa xác nhận phải mang giả định đó ngay tại
chỗ nó được nêu.

## Mẫu `project.md`

Tiêu đề viết bằng ngôn ngữ của người dùng và nói đúng thứ mục đó chứa. Tên
trong ngoặc nhọn là vai trò, không phải nhãn. Các nhãn trong khối trạng thái
cuối file giữ nguyên tiếng Anh.

```markdown
---
project: <tên dự án bằng lời người dùng>
status: active
updated: <YYYY-MM-DD>
---
# <tên dự án>

## <Việc đang làm>
Hai đến bốn câu: thiết kế hay vẽ gì, cho ai, ở đâu, của văn phòng nào, KTS
đã đưa gì, đang chờ gì.

## <Điều đã chốt>
- <chọn gì>. <ai chốt: KTS | chủ nhà | KTS giao AI chọn>. Dựa trên: <căn cứ>.
  Đã bỏ: <lựa chọn kia>, vì <lý do>.

## <Điều đang biết>
### <Loại công trình và nơi xây>
### <Người dùng công trình và nhu cầu>
### <Đất hoặc phần nhà có sẵn>
### <Luật, khí hậu, địa hình nơi xây>
### <Tiền và thời hạn>
### <Cách vẽ và thói quen của văn phòng>
### <Bản vẽ, phác thảo hoặc ý tưởng của người dùng>
- <nội dung>. <mức chắc>.

## <Bộ tài liệu cần ra>
| Tài liệu | Vẽ bằng |
|---|---|
| <tên tài liệu bằng lời thường> | <hàm vẽ của thư viện, hay "thư viện chưa vẽ được"> |

<ai gật bộ này, ngày nào>

## <Còn phải hỏi, còn phải tra>
- <câu hỏi>. Đổi được gì. Ai trả lời được: <người dùng | tra tiếp>.
  Đang tạm tính thế nào.

## <Nguồn>
- <tên văn bản hoặc đường dẫn>. Chống đỡ cho điều gì. Ngày đọc.

## <Trạng thái cho phiên sau>
Next action: <một câu mệnh lệnh làm được ngay>
Drawing tool: <tên lệnh và phiên bản tìm thấy | not installed>
Working with this user: <điều họ đã dặn về cách làm>
```

## Mức chắc của một điều đang biết

Mỗi dòng mang đúng một trong năm mức, xếp từ chắc xuống yếu:

- **Người dùng nói.** Lời của chính họ, kể cả đề bài lúc gọi skill.
- **Văn bản gốc.** Đã mở chính văn bản và đọc được điều khoản. Kèm tên văn
  bản, điều khoản, ngày đọc. Với luật và quy chuẩn, ghi đã kiểm còn hiệu lực
  ở đâu: cơ quan ban hành hoặc cơ sở dữ liệu pháp luật chính thức. Chưa kiểm
  thì ghi "chưa kiểm hiệu lực".
- **Nguồn thuật lại.** Bài báo, bài tư vấn, trang tổng hợp nói về một văn
  bản hay một số liệu mà chưa mở được bản gốc. Kèm đường dẫn và ngày đọc.
- **Thông lệ hoặc mặc định.** Cách làm quen thuộc của nghề ở nơi xây, hoặc
  mặc định của skill đã gặp ở hai đề hay có nguồn. Không phải luật. Số AI
  chọn sẵn, hay số mới gặp ở một đề, là AI ước lượng.
- **AI ước lượng.** Điều AI biết hoặc tính ra mà chưa có nguồn. Kèm một vế
  "sai thì đổi gì".

Điều AI biết khá chắc, như hướng nắng theo vĩ độ hay mùa mưa của một vùng,
thì ghi là AI ước lượng và dùng, không để trống. "Chưa tìm được" chỉ dành cho
điều đã tra mà không ra và AI cũng không biết. Điều chưa tra tới ghi "chưa
tra". Cả hai thành một dòng trong phần còn phải hỏi, còn phải tra.

Số đo của thế giới thật (đất, nhà có sẵn, nền đất) không có mức ước lượng:
ô "đang tạm tính" của câu hỏi về chúng ghi "không tạm tính". Ngoại lệ duy
nhất là khi người dùng ra lệnh cứ vẽ, theo mục "Asking" của `/cad:project`. Khi
đó mỗi số đặt tạm được ghi "giả định theo lệnh người dùng", câu hỏi về nó
vẫn nằm trong phần còn phải hỏi, và mọi sơ đồ, bảng số, tờ đứng trên nó mang
chữ "giả định".

Chỉ lời của chính người dùng mới nâng một suy đoán lên thành "người dùng
nói": điều họ tự nêu, câu trả lời khẳng định, hoặc một mệnh lệnh. Câu hỏi,
lời nước đôi, lời khen và im lặng thì không.

## Khối trạng thái

Khối cuối file chỉ có ba dòng nhãn tiếng Anh. Trạng thái từng tờ không ghi ở
đây: lệnh dựng ghi nó trong `trang-thai.json`.

`Next action:` đổi ngay khi việc kế tiếp đổi, không đợi cuối lượt. Khi đang
chờ người dùng, nó nói đang chờ câu trả lời nào và việc gì làm được trong
lúc chờ. Dự án đã giao xong thì `status: done` ở đầu file và `Next action:`
trỏ tới danh sách giao.

Dự án lập trước cách làm này có bảng bảy sản phẩm với trạng thái ở cuối file.
Mở lại thì giữ nguyên quyết định và bảng số của nó; lần ghi đầu tiên thay bảng
đó bằng khối ba dòng trên.

## Kiểm trước khi rời file

Một người chưa thấy hội thoại đọc file từ trên xuống phải trả lời được:

- Đang thiết kế gì, cho ai, ở đâu.
- Điều gì đã chốt, ai chốt, và lựa chọn nào đã bỏ.
- Tài liệu nào phải ra.
- Điều gì là sự thật có nguồn, điều gì là ước lượng.
- Còn thiếu thông tin gì, ai có nó.
- Việc kế tiếp là gì.

Câu nào phải mở lại hội thoại mới trả lời được thì file chưa xong.
