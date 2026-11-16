# Luật hỏi KTS: hỏi đủ, dồn theo đợt, cho mọi loại công trình

File này cho partner biết, ở mỗi bước của một dự án, điều gì phải đi qua, điều nào tự
đọc hay tự tính, và điều nào mới đáng hỏi KTS. Nó áp cho mọi loại công trình, xây mới
hay cải tạo. Luật không chứa con số, tên phòng hay danh mục của dự án nào. Số mặc định,
danh mục nháp và giấy tờ cần xin nằm trong [du-lieu-theo-loai.json](../assets/du-lieu-theo-loai.json),
theo loại công trình. Ô của từng khâu vẽ nằm trong file nghề của khâu đó, theo mục "Ô quyết
định của khâu vẽ" dưới đây.

Trong file này, KTS là người partner làm việc cùng, và `by: user` là số người dùng skill đưa,
tức KTS ở đây; số chủ nhà chốt là `by: owner`, số bên làm bộ môn chốt là `by: discipline`. "Người
dùng công trình" là người ở hay dùng công trình. Ở các file khác của skill, "người dùng"
trơn là người dùng skill, tức KTS hay chủ nhà.

## Các bước và các đợt hỏi

`/cad:project` đi sáu bước tới quyết định đã chốt và bộ tài liệu cần ra; `/cad:draw` làm tài
liệu với một đợt hỏi cho cả kế hoạch. Không có trạng thái theo bước, không có lần duyệt bắt buộc:
KTS chốt một điều thì điều đó vào "Điều đã chốt" kèm ai chốt; trạng thái từng tờ do lệnh dựng
ghi ở `trang-thai.json`. Bảng số chỉ ghi khi `project.md` đã có, như điều đã chốt hay có sẵn chứ
không phải số AI ước, hai thứ nó đứng trên: cao tầng và cốt từng sàn; và khi cải tạo, phạm vi làm
mới. Áp cho mọi điểm bắt đầu, kể cả khi KTS mang phác thảo hay bản vẽ.

| Bước | Ra gì | Mục ở dưới |
|---|---|---|
| 1. Nắm câu hỏi | `project.md`; danh mục nháp; khối "Cần anh gửi" | Nhận dự án |
| 2. Xoay câu hỏi | Điều tra được; vướng mắc của sổ tay (`scripts/so_tay.py`) và bảy góc, mỗi dòng tra, tính hay hỏi | Thông tin cần tìm; Góc chung |
| 3. Đưa hướng, KTS chốt | Nhu cầu, phép tính sổ, vài cách xếp; bảng quyết định triển khai | Bài toán; Ý tưởng; Chốt quyết định triển khai |
| 4. Ghi bảng số | Bảng số và đi thử của hướng đã chốt | Bảng số và danh mục |
| 5. Chốt bộ tài liệu | Danh mục tờ, kèm nhãn và hàm vẽ | Bảng số và danh mục |
| 6. Ghi và mời `/cad:draw` | `project.md`, một dòng mời | — |
| `/cad:draw` | Kế hoạch tài liệu; một đợt hỏi do `scripts/thieu.py` gom; từng tờ dựng, kiểm, trình | "Gom câu hỏi thành lượt" |

Yêu cầu một tài liệu (ví dụ "có bản vẽ A, cần mặt cắt") không đi lúc tra thông tin tới 5: `/cad:project` ghi
yêu cầu rồi mời `/cad:draw`, và mọi lựa chọn nằm trong tài liệu đó vào đợt hỏi của `/cad:draw`.

## Chọn dữ liệu theo loại công trình

Khoá dữ liệu ghép từ hai ô của bảng số: `project.type` và `project.work`. Ví dụ `house` với
`new` là khoá `house_new`. Bảng khoá nằm ở mục `types` của file dữ liệu. Mỗi ô đọc theo
thứ tự: ô của loại; rồi ô của kiểu việc (`renovation` cho mọi công trình cải tạo,
`fit_out` cho mọi công trình nhận thô làm nội thất, `new` cho mọi công trình xây mới), vì điều
đúng cho mọi công trình cải tạo không gắn vào một loại; rồi `common`. Ví dụ nhà ở cải tạo chưa có khoá loại, nhưng vẫn nhận "sàn có sẵn không
hạ được" từ ô `renovation`; công trình nhận thô nhận đúng điều đó từ ô `fit_out`, vì sàn đã đổ. Ô
kiểu việc có thể đổi `kind`: cải tạo biến cao trần khu ướt từ số thiết kế thành số đo. Bảng số chép hai ô này vào
`project.type` và `project.work`. Code khâu đọc dữ liệu qua `lib/du_lieu.py` theo đúng thứ
tự của mục này, nên phần hỏi và phần vẽ dùng cùng một số.

Mỗi ô dữ liệu mang một trong năm mức chắc: "có nguồn", "thông lệ, có nguồn", "thông lệ, chưa có nguồn", "một
đề, chưa có nguồn", hay "chưa có — hỏi hoặc dùng chung". Mức chắc đi theo con số tới mọi chỗ nó xuất hiện: tin
nhắn, sơ đồ, bản vẽ.

Ô của loại và của kiểu việc còn trống thì dùng `common`, và báo là "dùng chung". `common`
cũng trống thì làm theo `kind` của ô:

| `kind` | Nghĩa | Ô trống thì làm gì |
|---|---|---|
| `measure` | Số đo thế giới thật: đất, nhà có sẵn, nền | Xin hay đo. Không bao giờ ước. |
| `design_number` | Số thiết kế rẻ, sửa chỉ đổi một tờ | AI chọn, ghi `by: model`, đọc ra khi trình. Không gọi nó là thông lệ. |
| `convention` | Quy ước văn phòng | Xin file mẫu văn phòng. Không có thì AI chọn, báo một dòng. |
| `decision` | Quyết định thật | Hỏi. Đề nghị ghi mức "AI ước lượng", kèm "sai thì đổi gì". |
| `request` | Giấy tờ hay điều KTS biết | Xin. |

**Số AI chọn sẵn.** Khâu vẽ cần một con số mới vẽ được, kể cả khi ô của loại và `common`
đều trống. Với ô `design_number` và `convention`, số AI đã chọn sẵn nằm ở trường
`model_pick` của ô. Dùng nó thì ghi `by: model` và đọc ra "AI chọn, chưa có nguồn". Ô
`measure` và `decision` không bao giờ có `model_pick`: trống thì khâu dừng và báo phải xin,
đo hay hỏi.

Số của một công trình mẫu không phải thông lệ. Dữ liệu chỉ gọi một số là thông lệ khi nó
có nguồn, hoặc đã gặp ở hai đề khác nhau; số chỉ gặp ở một đề mang mức "một đề, chưa có
nguồn", và đọc ra đúng mức đó.

Khi một số của dữ liệu vào `project.md`, nó mang mức chắc của `references/ho-so.md`: ô "có
nguồn" theo nguồn đó (văn bản gốc hay nguồn thuật lại); ô "thông lệ" là "thông lệ hoặc mặc
định"; ô "một đề" và số AI chọn sẵn là "AI ước lượng", kèm nguyên nhãn của ô. Mỗi ô ghi nó đến từ đâu ở trường `origin`.

Dòng của bảng luật `assets/luat/vn.json` mang nhãn riêng ở trường `certainty`. Vào `project.md`
thì đổi như sau: `goc` là "văn bản gốc", kèm văn bản, điều khoản và ngày đọc của dòng;
`thuat_lai` là "nguồn thuật lại"; `cach_hieu` là "AI ước lượng", kèm tên văn bản gốc mà cách
hiểu dựa vào; `dia_phuong` theo nguồn ghi ở chính dòng đó.

Trên tờ, mức chắc đi theo `by` của bảng số: số `model` hay `default` mang dấu `*` ở tờ lát
sàn, tờ trần và bảng cửa, để KTS thấy số nào AI chọn khi xem.

## Sáu loại thông tin

Mỗi điều cần cho dự án thuộc đúng một loại tại một lúc. Số đo thế giới thật chỉ thuộc
"Có sẵn" hay "Xin", không bao giờ "Suy".

| Loại | Là gì | Làm gì |
|---|---|---|
| **Có sẵn** | Đã có trong file KTS gửi hay trong lời KTS | Đọc. |
| **Luật** | Quy chuẩn, luật, quy chế địa phương | Lọc `assets/luat/vn.json` theo loại công trình, rồi mở văn bản gốc. Mức chắc theo `references/ho-so.md`. |
| **Văn phòng** | Quy ước của văn phòng KTS, thông lệ nghề | Thư viện văn phòng đã chép vào dự án (`scripts/van_phong.py chep`, `by: office`), rồi file của văn phòng. Chưa có thì xin file mẫu lúc nhận dự án; KTS nói không có thì lấy dữ liệu theo loại, báo một dòng. Câu trả lời KTS gật là thói quen của văn phòng thì ghi vào thư viện (`van_phong.py ghi`), không bao giờ ghi số đo. |
| **Suy** | Tính hay suy ra được từ thứ đã có | Tính, ghi `by: model`, khoanh mây, đọc ra khi trình. |
| **Xin** | KTS có hay lấy được, mà chưa gửi | Một dòng trong khối "Cần anh gửi". Không phải quyết định. |
| **Quyết** | Quyết định thật của KTS hay chủ nhà | Vào bảng quyết định, có đề nghị sẵn, trong một đợt hỏi. |

**Thứ phải xin có bốn dạng, chung một khối.** Một là giấy tờ, bản vẽ, con số KTS giữ hay
đã định mà chưa gửi. Hai là điều KTS biết mà chưa nói: ai làm từng bộ môn, hạn, đơn giá
văn phòng hay dùng. Ba là thứ chưa ai có, phải đi đo. Bốn là thứ bên thứ ba giữ: cơ quan
cấp phép, ban quản lý toà nhà, chủ cũ. Mỗi thứ một dòng: một giấy tờ là một dòng, một bộ
số đo là một dòng có các mục con. Không tách một giấy tờ thành nhiều câu. Cả khối gửi trong
một lượt. Mỗi dòng nói bốn điều: thứ gì; ai đang giữ; nó mở khoá việc gì; chưa có thì
partner tạm làm thế nào.

**Danh sách đo** đi theo từng phòng, không theo cả công trình: kích thước lọt lòng và hai
đường chéo của mỗi phòng; cao từ sàn tới trần và tới đáy kết cấu; mỗi dầm nằm đâu, rộng
bao nhiêu, đáy cách sàn bao nhiêu; mỗi ô cửa ở đâu, rộng, cao, bệ; ống và thiết bị kỹ
thuật; hướng bắc bằng la bàn; ảnh mỗi phòng. Không đòi số đo phải bắn xuyên tường. Mỗi mục
nói nó mở khoá tờ nào. Thời gian đo lấy từ `measure_time` của loại; ô đó trống thì không
ghi thời gian, và hỏi KTS thường đo mất bao lâu.

**Bản vẽ do bên thứ ba lập** (ban quản lý, chủ cũ, bản bán hàng, bản xin phép cũ) là
"Có sẵn" cho việc bố trí, nhưng là số đo chưa đối chiếu. Kích thước mà một thứ phải lọt
vào (thiết bị, đồ đóng sẵn, thang) chờ số đo tại chỗ. Danh sách đo có thêm các mục để đối
chiếu bản đó với thực tế.

**File DWG hay DXF.** `scripts/doc_ban_ve.py` đọc bản vẽ như văn phòng vẽ: đổi DWG sang DXF,
nhận layer theo tên văn phòng đặt, tìm các mặt bằng trong một file, đọc đơn vị. Chỗ không chắc
thành dòng Xin, lần đầu gặp bản vẽ của một văn phòng thì KTS xác nhận cách đọc một lần. Không
đổi được DWG thì một dòng Xin: "anh lưu giúp em bản DXF 2018". PDF và ảnh không cho số đo: xin
file CAD.

**Một lần tra phải đóng.** Lượt sau lượt mở ra lần tra, điều đó phải là một trong hai: đã
tra ra, kèm nguồn; hay "không tra ra sau ba cách tìm", kèm giả định đang dùng. Không báo
"đang tra" hai lượt liền.

## Khi nào một điều thành câu hỏi

Một điều chỉ thành câu hỏi khi qua cả ba bộ lọc.

1. **Không đọc, tra, suy hay xin được.** Thuộc năm loại kia thì không hỏi.
2. **Đáng hỏi.** Phải đủ hai vế. Vế một: có ít nhất hai lựa chọn mà người trong nghề thật
   sự chọn cho đúng chỗ đó, với đúng người dùng công trình và khí hậu đã ghi trong `project.md`. Lựa
   chọn thay thế mà không ai chọn cho hoàn cảnh ấy thì không tính. Vế hai: chọn khác đi thì
   đổi ít nhất một trong bốn thứ: tiền vượt mức dự phòng, một thứ khó dời, nhiều tờ, hay
   điều chủ nhà nhìn thấy và có gu riêng. Không đủ hai vế thì partner chọn và đọc ra, như
   luật "a design number the user left open" trong SKILL.md của `/cad:project`.
3. **Có việc dùng tới.** Câu trả lời phải phục vụ ít nhất một trong ba việc: một tờ
   partner vẽ (kể cả tờ vẽ nháp để KTS soát), phép tính tiền, hay việc chọn giữa các
   phương án. Ô chỉ phục vụ tờ "anh tự làm" thì không hỏi. Ngoại lệ: một điều làm đổi tiền
   quá mức dự phòng, hay đổi lựa chọn giữa các phương án, vẫn hỏi dù tờ của nó do KTS tự
   làm. Ví dụ: mức hoàn thiện của đồ đóng sẵn.

**Điều đoán.** Partner được đoán để có bản nháp, và ghi chữ "đoán" ở dòng đó. Một điều
đoán thành câu hỏi riêng, có số thứ tự, khi nó làm đổi một trong ba thứ: lựa chọn giữa các
phương án, kết luận về tiền, hay một thứ khó dời. Ví dụ dạng: số người dùng công trình cùng
lúc ở một không gian, khi các phương án khác nhau ở sức chứa. Điều đoán khác ở lại trong khối "Em
đang đoán".

**Hỏi một lần, ở bước sớm nhất cần nó.** Ô đã có giá trị trong `project.md` không bao giờ
hỏi lại, kể cả ở bước sau. `/cad:draw` cũng không hỏi lại điều bảng số đã có. Một điều
đã nằm trong câu chọn phương án thì
bước sau không hỏi lại. Ví dụ: phá hay giữ một bức tường để tạo phương án.

**Câu có điều kiện** chỉ gửi khi điều kiện đã biết là đúng. Trước đó, nó là một dòng trong
khối "Còn chờ": "nếu … thì em sẽ hỏi …".

**Thu nhỏ hay đổi thứ đề bài xin.** Kích thước nhỏ hơn mà món đó vẫn nằm trong cỡ
thông dụng của chính nó, và vẫn làm đúng việc đề bài nêu, là số thiết kế: chọn, đọc
ra kèm con số. Nhỏ hơn cỡ thông dụng, đổi sang món khác, hay bỏ món đó, là câu hỏi.

## Góc chung: điều hay sót ở mọi loại công trình

Đi hết danh sách ở lúc tra thông tin, rồi đi lại cho từng phương án ở lúc đưa phương án và từng lựa chọn ở bước
5. Mỗi góc cho ra một dòng Có sẵn hay Suy, một dòng Xin, hay một câu hỏi qua ba bộ lọc.
Góc không chạm gì trong dự án thì bỏ, không ghi.

1. **Ai ở và ai dùng công trình, cả trong lúc thi công.** Công trình có người đang ở hay
   đang kinh doanh không. Có thì ai phải dời đi, đi đâu, tiền ai trả. Người sắp tới dùng
   (người nhà lên ở cùng, người giúp việc, khách thuê) và hạn gắn với việc của họ. Đến từ:
   phiếu chấm vòng B3.
2. **Ai duyệt ngoài chủ nhà.** Cơ quan cấp phép, ban quản lý toà nhà, đơn vị vận hành,
   chủ đất. Mỗi bên cần hồ sơ gì, khi nào, và họ cấm gì. Đổi thứ đã được duyệt thì phải
   xin lại. Đến từ: vòng A (giấy phép) và vòng B3 (ban quản lý).
3. **Vận chuyển và thi công trong bối cảnh.** Vật liệu và thiết bị đi vào bằng đường nào,
   khổ lớn nhất lọt được bao nhiêu. Giờ được làm, chỗ tập kết, đổ phế thải. Thợ ở nơi xây
   làm được cách làm đó không. Đến từ: vòng A (thợ địa phương) và vòng B3 (thang máy, giờ
   thi công).
4. **Hàng xóm và môi trường xung quanh.** Cửa nhìn sang, nước mưa đổ sang, thấm sang hay
   thấm xuống, tiếng ồn qua tường và sàn, khí thải bếp và cục nóng điều hoà thổi vào đâu.
   Đến từ: vòng A (cửa sổ nhìn sang, nước mưa) và vòng B3 (thấm xuống, thải khí).
5. **Hệ kỹ thuật bị chạm hoặc phải thêm.** Mỗi thứ mới hay dời kéo theo hệ nào: điện (cả
   tải tổng của công trình), cấp nước, nước nóng, thoát nước, thải khí, điều hoà, báo và
   chữa cháy. Thiết bị đang có thì giữ hay thay. Đến từ: vòng A (ống thoát đi trong trần) và
   vòng B3 (đầu phun, hút mùi, bình nóng lạnh, điện tổng).
6. **Tiền dự phòng và chi phí ngoài xây dựng.** Mức dự phòng; phí thiết kế, thuế; phí và
   tiền cọc với bên duyệt; ở tạm; đồ rời và thiết bị không đóng sẵn. Mỗi khoản ghi là nằm
   trong hay ngoài số tiền KTS nói. Đến từ: phiếu chấm vòng B3.
7. **Người dùng công trình dễ tổn thương.** Trẻ nhỏ, người già, người đi lại khó: ở mọi chỗ cao,
   trơn, nóng, có điện, có cạnh sắc. Đến từ: vòng A (người già) và vòng B3 (trẻ nhỏ).

Vướng mắc riêng của từng loại việc nằm ở sổ tay, trường `overlooked` của file dữ liệu. Mỗi
mục có điều kiện áp (loại công trình và kiểu việc, thêm chế độ đặc thù như nhà ở xã hội),
góc chung nó thuộc, cách xử lý và nguồn có hạng. Một mục vào sổ tay khi có một nguồn chính
thức hay hai nguồn. `scripts/so_tay.py <type> <work> [--regime <giá trị>]` in sổ tay cho dự án.
Ví dụ nhà ở xây mới có mục "tường cách ranh dưới 2,0 m thì không mở cửa sổ" dưới góc 4.
Sổ tay chưa có loại việc (ví dụ khách sạn) thì nói rõ một dòng, đi bảy góc, tra có nguồn, ghi
kết quả tra vào `project.md`; không tự ghi mục sổ tay lúc chạy. Điều mới gặp ở một đề nằm ở
`overlooked_pending`: dùng làm ví dụ khi đi qua góc chung, không phải luật.

## Mỗi phương án và mỗi lựa chọn mang theo gì

Áp cho phương án ở lúc đưa phương án và cho mỗi dòng của bảng quyết định ở lúc chốt triển khai.

- **Thứ làm đổi tiền, và hơn hay kém tương đối.** Ví dụ dạng: "đắt hơn phương án kia vì
  cần thêm dầm đỡ", "rẻ nhất vì giữ nguyên kết cấu". Số tiền chỉ ghi khi có đơn giá có nguồn và năm,
  nhân khối lượng tính từ bảng số. Chưa có đơn giá thì không ghi số.
- **Giả định nào sai thì phương án không làm được**, và ai xác nhận giả định đó. Ví dụ
  dạng: "nếu cấu kiện định phá là cấu kiện chịu lực thì không làm được; bên làm kết cấu xác
  nhận".
- **Phương án lùi** khi giả định đó sai.
- **Một giả định chưa xác nhận không được gánh mọi phương án.** Nếu có, hoặc thêm một
  phương án không đứng trên nó, hoặc xin xác nhận giả định đó trước khi bày phương án.
- **Phương án cần bên ngoài duyệt** ghi rõ bên nào, và nếu họ không duyệt thì lùi về đâu.

## Kiểm chéo trước khi trình một bảng

Trước mỗi bảng gửi KTS, partner kiểm các mặc định và số tự chọn theo bốn bước. Chỗ vướng
mà sửa được bằng một số partner có quyền chọn thì sửa và báo. Chỗ còn lại thành câu hỏi.
KTS không bao giờ phải gỡ hai mặc định của chính partner đá nhau.

1. **Mặc định với nhau.** Mỗi ô dữ liệu có danh sách `check_against`. Các cặp luôn kiểm:
   đỉnh cửa không cao hơn trần phẳng của phòng; trần phẳng không cao hơn đáy dầm trừ khoảng
   kỹ thuật; trần hạ ở khu ướt không thấp hơn đỉnh cửa của nó; cốt sàn hoàn thiện mới với
   chân cửa và ngạch; một vùng sàn liền không vách mang một mã, và mã đó chịu được công
   năng khắt khe nhất trong vùng; khổ vật liệu và thiết bị với đường vận chuyển; tỉ lệ với
   khổ giấy; các dòng của bảng tiền với phạm vi của số tiền.
2. **Mặc định với `vn.json`.** Ô có `check_against` dạng `vn:<id>` thì so với dòng luật
   đó. Ô cùng đề tài với một dòng luật của loại công trình này (lọc theo `applies.types`)
   cũng so. Lệch thì luật thắng, và ô dữ liệu được ghi lại để sửa.
3. **Mặc định với số KTS đưa.** Số KTS đưa thắng. Chỗ vướng thành câu hỏi, theo
   mục "Asking" của `/cad:project`.
4. **Khi cải tạo: thứ giữ lại với thứ mới chạm nó.** Ví dụ dạng: cửa giữ lại với sàn mới
   (cắt chân cửa); trần mới với đầu cửa giữ lại; dầm lộ ra sau khi phá tường với trần
   phẳng; phòng đổi công năng với mã vật liệu gán theo công năng cũ.

## Ô quyết định của khâu vẽ

Mỗi khâu vẽ khai mọi ô nó cần trong file nghề của nó, mục "Ô quyết định". Bảng khâu trong
SKILL.md của `/cad:draw` liệt kê các file nghề. Mỗi ô mang một trong sáu loại ở trên. Ô có khoá dữ liệu
thì loại đi theo `kind` của khoá, một đổi một:

| `kind` | Loại |
|---|---|
| `design_number` | Suy |
| `convention` | Văn phòng |
| `decision` | Quyết |
| `request` | Xin |
| `measure` | Có sẵn hay Xin |

`tests/cad.sh` kiểm điều này trên mọi bảng có cột "Loại", ở file này và ở mọi file nghề.
Khoá chỉ dùng để kiểm chéo (nằm trong `check_against` của khoá khác cùng dòng) thì không
tính.

Chỉ ô Quyết còn trống mới vào bảng quyết định, và chỉ khi vẽ tới nhóm tờ cần nó. Ô Quyết
đã chốt ở lúc chốt triển khai thì khâu không hỏi lại. Ô Văn phòng và Suy tự điền: số của bảng số
trước (ô riêng của khâu, hay phần `defaults` cho mọi khoá dữ liệu), rồi dữ liệu theo loại
công trình. Quy ước riêng của một văn phòng ghi vào `defaults` của bảng số, không sửa file
dữ liệu chung. Mỗi số tự điền hiện trong danh sách hàm vẽ trả về,
với chữ "mặc định:" kèm nguồn, để đọc ra khi trình tờ. Trước khi trình tờ của một khâu, kiểm
chéo theo mục trên.

## Nhận dự án

| Điều phải đi qua | Loại | Lấy từ đâu |
|---|---|---|
| Loại công trình | Có sẵn, Suy | Lời KTS. Không nói thì suy từ tài liệu theo `recognize` của từng loại, và đọc ra để KTS sửa. Tài liệu không đủ để suy thì hỏi ngay: mọi mặc định đứng trên nó. Ghi `phieu.type`. |
| Xây mới, cải tạo hay nhận thô | Có sẵn, Suy | Lời KTS. Tài liệu có tường hiện trạng hay tường phá thì là cải tạo (`renovation`). Căn hay toà bàn giao thô, chỉ có kết cấu, hộp kỹ thuật và vỏ ngoài, thì là nhận thô (`fit_out`). Ghi `phieu.work`. |
| Giai đoạn hồ sơ | Có sẵn | Lời KTS, ô giai đoạn trên khung tên. Ghi `depth`: `scheme` (phương án), `permit` (xin phép hay thiết kế cơ sở), `construction` (kỹ thuật thi công). |
| Ai làm từng bộ môn | Xin | Mỗi bộ môn trong `disciplines` mà công trình có, một dòng: văn phòng anh, kỹ sư hay công ty ngoài, nhà thầu, hay chưa có ai. Câu trả lời đặt tên cho nhãn "chờ …" trên tờ, và cho biết tờ của bộ môn đó có vào danh mục không. Không giả định sẵn là kỹ sư làm. |
| File mẫu văn phòng: khung tên, mã tờ, tỉ lệ theo loại tờ, layer, font | Xin, rồi Văn phòng | File KTS gửi mang khung tên của văn phòng thì đọc từ đó. File do bên khác lập thì không mang quy ước văn phòng: xin file mẫu, hay một bộ hồ sơ cũ cùng loại, chỉ khi lời người dùng cho thấy họ là KTS. Chủ nhà, hay chưa rõ là ai, thì không xin, không hỏi. KTS nói không có, hay không xin, thì lấy `title_block_fields`, `sheet_codes`, `scales` của dữ liệu; báo một dòng. |
| KTS mang tới gì | Có sẵn | Đọc từng file DWG hay DXF bằng `scripts/doc_ban_ve.py`. PDF, ảnh và bản của bên thứ ba: theo mục "Sáu loại thông tin". |
| Giấy tờ và nơi xây | Có sẵn, Xin | `documents` của loại. Mỗi giấy tờ một dòng Xin. |
| Hình khối: số tầng, phần trên mái, mái | Có sẵn | Đếm trên bản vẽ. |
| Kết cấu | Có sẵn, Xin | Hồ sơ kết cấu, khi danh mục có tờ cần cao trần hay mặt cắt. Phần đã xây thì đo, không ước. |
| Hướng bắc | Có sẵn, Xin | Giấy tờ hay bản vẽ có mũi tên bắc. Không có thì vào danh sách đo. |
| Người dùng công trình và hạn gắn với việc của họ | Có sẵn, Xin | Lời KTS. Một hạn gắn với việc của người dùng công trình (sinh con, khai trương, chuyển đến) mà chưa có ngày thì xin ngày, khi ngày đó đổi cách chia đợt hay đổi tiền. |
| Danh mục nháp | Suy | `draft_catalog`: các dòng `common` cộng dòng thêm của loại. Chỉ giữ loại tờ mà `stages` có giai đoạn của dự án, rồi xét điều kiện áp. Số tờ ước theo điều đã biết ở bước này: số tầng theo đề hay bản vẽ (tầng giống nhau gộp thành tờ tầng điển hình); số loại cửa, số kiểu khu vệ sinh khi bản vẽ có. Lúc ghi bảng số đếm lại theo bảng số. |
| Nhãn mỗi tờ | Suy | Mục "Nhãn tờ" ngay dưới. Loại tờ có `drawn_by` null trong danh mục nháp là tờ thư viện vẽ chưa có. |
| Nhịp trình | Văn phòng | Mặc định trình theo nhóm tờ; báo một dòng; KTS nói khác thì đổi. |

**Nhãn tờ.** Năm nhãn: "em vẽ"; "em vẽ nháp, anh soát"; "chờ <bên làm bộ môn>"; "anh đã
có, em gắn khung"; "anh tự làm". Nhãn "anh tự làm" phải kèm một trong bốn lý do: KTS đã
nói tự làm; thư viện vẽ chưa có loại hình đó (nêu tên loại hình); tờ cần một quyết định
chưa có mà partner không đề nghị được; tờ cần mắt tại chỗ. Tờ không có lý do nào trong
bốn thì nhãn là "em vẽ nháp, anh soát", và partner đề nghị bằng một câu: "Em vẽ nháp được
những tờ này, anh soát nhé?"

**Góc phải xem:** phạm vi (giai đoạn, bộ môn, ai làm); đầu vào (thiếu file nào, thiếu thì
chặn tờ nào); ai duyệt và đã duyệt chưa; khả năng (bao nhiêu tờ partner làm, tờ nào KTS
tự làm và vì sao); thời gian.

**Ô quyết định:**

| Ô | Chỉ hỏi khi | Đề nghị | Lý do |
|---|---|---|---|
| Giai đoạn hồ sơ | Lời KTS không nói giai đoạn | Phương án nếu chỉ có đề. Bản vẽ đã chốt mà công trình phải xin phép và chưa có giấy phép: xin phép. Bản vẽ đã chốt kèm giấy phép, hay công trình không phải xin phép: thi công | Giai đoạn quyết định tờ nào vào danh mục và mỗi tờ sâu tới đâu |

Lúc nhận dự án ra thẻ dự án, danh mục nháp và khối "Cần anh gửi". Danh mục chỉ trình để xem;
KTS gật bộ tài liệu lúc ghi bảng số.

## Thông tin cần tìm

Dùng bảng "Tra gì, hỏi gì" của `references/thiet-ke.md`, dòng 1 và 2, cộng:

| Điều phải đi qua | Loại | Lấy từ đâu |
|---|---|---|
| Luật áp cho loại công trình | Luật | Lọc `vn.json` theo `applies.types`, và theo `applies.regime` khi dự án có chế độ đặc thù (`law_inputs.regime`): dòng mang `applies.regime` chỉ áp khi chế độ của dự án nằm trong đó. Mỗi dòng còn lại là một điều phải đi qua, kèm đầu vào nó cần (`law_inputs`). Giấy phép đã duyệt thắng bảng. |
| Công trình có thuộc phạm vi của từng quy chuẩn không | Luật, Suy | Tính các đầu vào mà ngưỡng phạm vi của dòng luật đòi (số tầng, chiều cao PCCC, khối tích, số người). Ngoài phạm vi thì ghi một dòng và bỏ các dòng luật đó. |
| Điều chưa có dòng trong `vn.json` | Luật, Văn phòng | Tra văn bản. Chưa tra ra thì lấy dữ liệu theo loại với mức chắc của nó, rồi kiểm chéo lúc tra thông tin. |
| Quy chế địa phương | Luật | Các dòng `dia-phuong-*`. |
| Khí hậu | Luật, Suy | Mỗi điều gắn với một lựa chọn còn mở trong phạm vi: vật liệu, cửa, thông gió, mái. Giữ mọi điều còn gắn được; bỏ điều chỉ gắn với thứ ngoài phạm vi. Không bỏ cả nhóm khí hậu theo loại công trình. |
| Người dùng công trình và nhu cầu | Có sẵn, Suy | Bản vẽ đã chốt đã chứa nhu cầu. Chỉ có đề thì làm bảng nhu cầu nháp (`thiet-ke.md` phần nhu cầu) với dòng "đoán", qua luật "điều đoán". Giải pháp nêu sẵn trong đề: chỉ hỏi nhu cầu đứng sau nó khi câu trả lời đổi lựa chọn giữa phương án, hay đổi thứ bị cắt trước khi không vừa. |
| Tiền | Có sẵn | Lời KTS. Phạm vi của số tiền xét ở lúc làm bài toán. |
| Thông lệ xây ở nơi xây: tường, khung, cao tầng | Luật, Văn phòng | Tra kèm nguồn. Bề dày tường đo trên bản vẽ. Không có số mặc định chung. |
| Kết cấu | Có sẵn, Xin, Suy | Phần đã xây: đo. Phần chưa xây: hồ sơ kết cấu; chưa có thì ước theo nhịp, ghi `by: model`, khoanh "chờ <bên làm kết cấu>". |
| Góc chung | — | Đi hết bảy góc. |

**Khi cải tạo hay nhận thô, thêm:** hiện trạng kết cấu (tường chịu lực, cột, dầm), hộp và trục kỹ
thuật, thiết bị thuộc hệ chung, đều đo, không ước; quy định của từng bên trong `approvers`;
khi một phòng đổi công năng, các dòng luật của loại cho phòng đó. Các dòng luật về lô đất
chỉ bỏ khi lô đất nằm ngoài phạm vi việc.

**Góc phải xem:** pháp lý; khí hậu; địa hình và ngập (khi lô đất trong phạm vi); kết cấu;
lối vào cho người, xe và vật liệu; bảy góc chung.

**Ô quyết định:** không có. Điều tra không ra thành dòng "còn phải tra", kèm giả định đang
dùng, và đóng theo luật "một lần tra phải đóng".

## Bài toán

| Điều phải đi qua | Loại | Lấy từ đâu |
|---|---|---|
| Diện tích cần so với được làm | Suy | Bảng phòng hay bản vẽ KTS; giới hạn của lúc tra thông tin. |
| Bản vẽ KTS có nằm trong các dòng luật đã lọc không | Suy | Bảng số và `scripts/luat_check.py`. |
| Chi phí ước | Luật, Văn phòng, Suy, Xin | Cách tính theo `cost_basis` của loại. Mỗi hạng mục ghi là nằm trong hay ngoài số tiền KTS nói. Có đơn giá có nguồn và năm thì ra số. Không có thì xin đơn giá văn phòng hay dùng; vẫn không có thì ghi khoảng, kèm chữ "AI ước lượng, chưa có đơn giá có nguồn". |
| Dự phòng | Văn phòng, Xin | `contingency` của loại. Trống thì xin mức văn phòng hay dùng. |
| Chi phí ngoài xây dựng | Suy, Xin | Góc chung số 6. |
| Mức hoàn thiện | Quyết | Theo `finish_levels`. Chỉ hỏi khi phần tiền phụ thuộc mức hoàn thiện lớn hơn mức dự phòng. |
| Chiều cao, số tầng so với ngưỡng luật | Luật, Suy | Khi các dòng luật đã lọc có ngưỡng theo chiều cao hay số tầng (phòng cháy, khoảng lùi, mật độ), và luôn ở hồ sơ `permit`. Tính ở đây, trước khi bày phương án ở lúc đưa phương án, vì khoảng lùi và ngưỡng phòng cháy đứng trên nó. Cao tầng chưa chốt thì tính ở hai đầu của dải thông lệ nơi xây đã tra ở lúc tra thông tin; kết luận nào đổi giữa hai đầu thì đưa ô cao tầng của lúc chốt triển khai lên hỏi ngay. |
| Kết luận | Suy | Ba mức, định nghĩa ngay dưới. |

**Ba mức kết luận.** "Vừa": mức cao của khoảng ước, cộng dự phòng, không vượt số tiền.
"Không vừa": mức thấp đã vượt. Ở giữa là "chưa chắc vừa". Khoảng ước không có đơn giá có
nguồn thì kết luận tốt nhất là "chưa chắc vừa". Với "chưa chắc vừa", trước hết hỏi những
điều làm khoảng ước hẹp lại: phạm vi của số tiền, mức hoàn thiện, đơn giá văn phòng. Chỉ
hỏi "cắt gì" khi đã hẹp lại mà vẫn không vừa.

**Góc phải xem:** diện tích; luật; tiền, cả dự phòng và chi phí ngoài xây dựng; thời hạn
gắn với người dùng công trình; xây một đợt hay nhiều đợt.

**Ô quyết định:**

| Ô | Chỉ hỏi khi | Đề nghị | Lý do |
|---|---|---|---|
| Số tiền gồm những gì | KTS cho số tiền mà không nói gồm gì, và hai cách hiểu cho hai kết luận khác nhau | Cách hiểu đang dùng, kèm danh sách hạng mục trong và ngoài | Chỗ dễ cãi nhau nhất với chủ nhà, nên là một câu riêng, không nằm trong văn xuôi |
| Mức hoàn thiện | Như dòng "Mức hoàn thiện" ở bảng trên | Mức hợp với số tiền và người dùng công trình đã ghi | Đổi phần lớn giá ước, kể cả khi tờ của nó do KTS tự làm |
| Cắt gì cho vừa | Vẫn "không vừa" sau khi đã hẹp khoảng ước | Bớt phòng hay món trong nhóm "muốn có" trước; không thu nhỏ mà không nói | `thiet-ke.md`: không vừa thì dừng và hỏi |
| Sửa gì cho đúng luật | Bản vẽ KTS vượt một dòng luật | Cách sửa nhỏ nhất, kèm số tính từ chính bản vẽ đó | Giữ tối đa ý của KTS |

Kết luận "vừa" và không còn ô nào phải hỏi thì bước này không gửi tin riêng.

## Ý tưởng

| Điều phải đi qua | Loại | Lấy từ đâu |
|---|---|---|
| Quan hệ phòng: chung và riêng, ướt và khô, ồn và yên, lối đi | Suy, Có sẵn | `thiet-ke.md` phần cách xếp, việc một. KTS mang bản vẽ thì đọc. |
| Thứ khó dời: thang, khu ướt, kết cấu, lấy sáng, lối vào | Suy, Có sẵn | Tính, ví dụ số bậc nhân cao bậc bằng cao tầng. KTS mang bản vẽ thì đọc. |
| Hai đến bốn phương án | Suy | Chỉ khi chưa có bản vẽ đã chốt. Mỗi phương án mang đủ mục "Mỗi phương án và mỗi lựa chọn mang theo gì". |

Phương án ở bước này là sơ đồ đúng tỷ lệ. Bảng số của phương án chốt dựng ở lúc ghi bảng số, sau khi
lúc chốt triển khai chốt những thứ nó đứng trên.

**Khi cải tạo, thêm:** thứ không được đụng (`keep_untouched`, phần của hệ chung); thứ giữ
vì chọn giữ; dời khu ướt có được không (ống ngang cần dốc, nên phải nâng sàn hay đổi
hướng ống).

**Góc phải xem**, cho từng phương án hay cho bản vẽ KTS: công năng; ánh sáng và thông gió
(phòng không cửa sổ, khu vệ sinh kín); kết cấu (thứ chồng tầng, nhịp, phần nhô ra); chi
phí; pháp lý; thi công (ống đi một trục, khu ướt chồng nhau, thang đủ cao); thoát nạn;
bảo trì (chỗ phải với tới để lau, sửa, thay); bảy góc chung.

**Ô quyết định:**

| Ô | Chỉ hỏi khi | Đề nghị | Lý do |
|---|---|---|---|
| Chọn phương án | Partner dựng phương án | Phương án đang nghiêng về, kèm lý do gắn với dự án | `thiet-ke.md`: không bày một dãy rồi để KTS tự gánh |
| Phá hay thêm tường để tạo phương án | Phương án đổi tường | Nằm trong câu chọn phương án, không hỏi lại ở lúc chốt triển khai. Xác nhận tường không chịu lực là một dòng Xin | Một điều hỏi một lần |

## Chốt quyết định triển khai

Chỉ thứ khó dời hay lan sang nhiều tờ. Ô còn lại để tới khâu, theo mục "Ô quyết định của khâu vẽ".
Bảng số chỉ chờ hai ô của bước này: cao tầng và cốt từng sàn; và khi cải tạo, phạm vi làm mới.
Hai ô đó chốt trước khi dựng bảng số. Ô khác của bước (đường đầu cửa, vật liệu, phong cách, mặt
ngoài, mái, hầm) đi kèm lúc trình bảng số: bảng số mang số mặc định của chúng, ghi "AI chọn", và câu
hỏi của chúng nằm trong cùng tin. Ô nào phương án đã chốt, đề bài hay bản vẽ KTS mang tới đã có
thì là Có sẵn: đọc, không hỏi, không xin. Số AI ước mà phương án dùng, như cao tầng để tính
thang, không phải ô đã chốt.

| Điều phải đi qua | Loại | Lấy từ đâu |
|---|---|---|
| Cao tầng, cốt từng sàn | Có sẵn, Xin | Xây mới: KTS đã định khi vẽ bản vẽ, nên xin (mặt cắt, bộ xin phép). KTS chưa định thì thành ô Quyết, đề nghị lấy từ thông lệ nơi xây đã tra ở lúc tra thông tin. Cải tạo: đo. Ô `floor_height`. |
| Cốt nền so với đất và đường | Có sẵn, Xin, Suy | Chỉ khi lô đất trong phạm vi. Giấy phép, tổng mặt bằng. Không có: chỉ một tờ dùng và sửa rẻ thì Suy; ghi trong giấy phép hay lan nhiều tờ thì Quyết. |
| Cao dầm, bề dày sàn | Có sẵn, Xin, Suy | Hồ sơ kết cấu. Phần đã xây thì đo. Phần chưa xây chưa có hồ sơ thì ước, khoanh "chờ <bên làm kết cấu>". Không hỏi KTS điều bên kết cấu trả lời. |
| Cao trần tối đa từng phòng | Suy | Cao tầng trừ sàn, dầm và `ceiling_service_gap`. |
| Bề dày tường | Có sẵn | Đo trên bản vẽ KTS. |
| Cốt sàn khu ướt | Suy | `wet_floor_drop`. Cải tạo: dữ liệu ghi không hạ được sàn có sẵn. |
| Phạm vi làm mới, khi cải tạo | Quyết | Mỗi phần: sàn, trần, tường, cửa, thiết bị, hệ kỹ thuật. Mỗi phần là một trong bốn: giữ vì không được đụng, giữ vì chọn giữ, sửa, làm mới. Với lớp hoàn thiện, thêm: bóc lớp cũ hay làm đè. |
| Phong cách, màu chủ đạo | Xin, Quyết | KTS có phối cảnh hay ảnh mẫu thì xin. Chưa có thì là ô Quyết, đi trước bảng vật liệu trong cùng lượt. |
| Nhóm vật liệu | Quyết | `material_groups` của loại, qua bộ lọc 2. Nhóm không qua thì vào khối "Em tự chọn", kèm lý do. |
| Đường đầu cửa | Quyết | `door_head_interior`, `door_head_exterior`, sau kiểm chéo với cao trần. |
| Quy ước văn phòng | Văn phòng | Đã đọc hay xin ở lúc nhận dự án. Không hỏi lại. |

**Góc phải xem**, cho mỗi lựa chọn: tiền; thi công (thợ làm được không, thời gian, vận
chuyển); bảo trì (trầy, ẩm, thay thế); khí hậu; kết cấu (tải, cốt sàn); thống nhất trên
cùng một mặt nhìn (đầu cửa thẳng hàng); lan sang tờ nào; bảy góc chung.

**Ô quyết định.** Bảng của bước không cố định; nó gồm những dòng sau, mỗi dòng qua ba bộ
lọc, và mang đủ mục "Mỗi phương án và mỗi lựa chọn mang theo gì":

| Ô | Chỉ hỏi khi | Đề nghị lấy từ | Lý do |
|---|---|---|---|
| Cao tầng | Xây mới, KTS chưa định, không có mặt cắt hay bộ xin phép | Thông lệ nơi xây đã tra, có nguồn | Lan sang mặt cắt, trần, cửa, thang |
| Phạm vi làm mới từng phần | Cải tạo | Đọc từ đề; phần đề không nói thì đề nghị theo tiền và hiện trạng | Đổi tiền, cốt sàn, chân cửa, ngạch |
| Phong cách | Chưa có phối cảnh hay ảnh mẫu | Hướng đọc từ đề, ghi "đoán" | Mọi nhóm vật liệu đứng trên nó |
| Mỗi nhóm vật liệu qua bộ lọc | Có tờ partner vẽ dùng tới, hay đổi tiền quá dự phòng | `material_groups` của loại; trống thì "AI ước lượng" | Gu, tiền, lan sang cốt và chi tiết |
| Đường đầu cửa | Có tờ cửa, mặt cắt hay trần | `door_head_*` của loại | Lan sang mặt cắt, trần, chi tiết cửa |
| Phá tường mà phương án chưa quyết | Cải tạo | Mỗi tường một ô; xác nhận không chịu lực là dòng Xin | Không làm lại được |
| Thang thoát nạn: số thang, loại thang | Hồ sơ `permit` hay `construction`, và dòng luật đã lọc buộc theo chiều cao, số tầng hay số người | Dòng luật trong `vn.json`; chưa có dòng thì tra văn bản, ghi "còn phải tra" | Lan sang mọi mặt bằng và mặt cắt; khó dời sau khi xin phép |
| Dùng mái: sân thượng, tầng tum, mái dốc | Mái nằm trong phạm vi | Đọc từ đề; đề không nói thì đề nghị theo quy chế địa phương về tầng tum và chiều cao | Lan sang mặt cắt, mặt đứng, chiều cao công trình |
| Tầng hầm, chỗ đỗ xe | Loại công trình hay quy chế địa phương buộc chỗ đỗ xe, hay đề có hầm | Dòng luật đỗ xe trong `vn.json`; chưa có dòng thì tra văn bản | Lan sang kết cấu, chiều cao, tiền |
| Lưới cột và hệ kết cấu | Xây mới nhiều tầng, hay nhịp lớn hơn thông lệ nơi xây đã tra | Thông lệ nơi xây cho loại công trình, có nguồn; chốt với bên làm kết cấu | Lan sang mọi mặt bằng, chiều cao tầng, tầng hầm |
| Lõi thang và trục kỹ thuật: số, chỗ | Công trình nhiều tầng hay nhiều căn, phòng | Đọc từ phương án chốt; số thang theo ô thang thoát nạn | Không dời được sau khi xây; chặn mọi mặt bằng tầng |
| Cơ cấu căn hay phòng: số loại, số mỗi loại | Chung cư, khách sạn, hay công trình cho thuê | Đề, loại phòng hay loại căn của đề bài | Đổi doanh thu, tiền, và mọi mặt bằng tầng điển hình |
| Hệ mặt ngoài: tường, kính, lam che | Vỏ ngoài nằm trong phạm vi | Khí hậu và luật đã lọc ở lúc tra thông tin; đề nghị theo tiền | Lan sang mặt đứng, tiền, năng lượng; khó đổi sau khi xin phép |

## Bảng số và danh mục

| Điều phải đi qua | Loại | Lấy từ đâu |
|---|---|---|
| Bảng số | Suy, Có sẵn | Phương án chốt cộng bảng quyết định của lúc chốt triển khai, theo `references/bang-so.md`. KTS mang bản vẽ thì đọc DWG hay DXF vào bảng số. |
| Đi thử | Suy | `ve.md` phần đi thử; `scripts/plan_check.py`. |
| Danh mục cập nhật theo bảng số | Suy | Số tầng, số loại cửa, số kiểu khu vệ sinh, chi tiết riêng mà bảng số có. |
| Mã tờ, cách nhóm | Văn phòng | Đọc hay xin ở lúc nhận dự án. Không có thì `sheet_codes`, nhóm theo danh mục nháp của dự án. |
| Nhãn mỗi tờ | Suy | Như lúc nhận dự án; mỗi tờ "anh tự làm" có lý do. |
| Bộ hồ sơ cho bên duyệt ngoài chủ nhà | Xin, Suy | Khi `approvers` của loại có bên cần hồ sơ: tách thành bộ con trong danh mục. |
| Mốc trình | Văn phòng | Mặc định cuối mỗi nhóm tờ, theo thứ tự nhóm của danh mục. |
| Hạn giao | Có sẵn | Lời KTS nếu có; không hỏi. |

**Góc phải xem:** đủ cho giai đoạn hồ sơ chưa (so với danh mục nháp của loại, hay
`common`); tờ nào chưa có khâu; tờ nào chờ bộ môn; tờ sau cần số của tờ trước (trần cần
dầm); phần KTS tự làm nặng bao nhiêu, và lý do từng tờ.

**Ô quyết định:**

| Ô | Chỉ hỏi khi | Đề nghị | Lý do |
|---|---|---|---|
| Một va chạm đi thử | Cách sửa nhỏ nhất phải dời thứ khó dời, thêm bớt tường, hay đổi lối vào phòng | Cách sửa nhỏ nhất | Luật "Asking" của `/cad:project` |
| Trình một lần: sơ đồ bảng số, kết quả đi thử, danh mục kèm nhãn | Luôn có | Danh mục đủ cho giai đoạn hồ sơ; tờ chưa có khâu là "em vẽ nháp, anh soát" hay "anh tự làm" kèm lý do | KTS xem bảng số trước khi thành tờ: bắt chỗ đọc sai trước khi thành tờ trông chính xác |

Va chạm mà cách xử lý nhỏ nhất không dời gì thì chỉ báo một dòng, và ghi vào lý do của ô
khâu bị ảnh hưởng. Ví dụ dạng: khu ướt tầng trên nằm trên phòng khô tầng dưới, nên ống
đi trong trần phòng dưới; ô trần của phòng đó mang lý do "che ống". Mỗi câu chọn một nhánh
theo `/cad:project`; nhiều câu như thế trong cùng một tin vẫn là một lượt.

## Gom câu hỏi thành lượt

Một lượt là một tin partner gửi rồi chờ KTS trả lời.

- Bước không có câu hỏi không gửi tin riêng. Phần báo của nó đi chung tin kế tiếp có câu
  hỏi.
- Khối "Cần anh gửi" gửi trọn ở lúc nhận dự án. Thứ phát sinh sau thì xin trong lượt của bước phát
  sinh.
- Câu chặn đứng trước câu không chặn. Mỗi câu nói thứ gì dừng lại nếu chưa có trả lời.
- Nhiều câu chọn một nhánh trong cùng một tin vẫn là một lượt; mỗi câu một lựa chọn. Câu
  chọn nhánh đi qua `AskUserQuestion` như `/cad:project` dặn, tới bốn câu trong một lần gọi;
  câu Xin và phần báo nằm trong tin, theo khuôn dưới đây.
- Một câu bỏ ngỏ hai lần thì không hỏi lại: nó nằm trong phần còn phải hỏi, và việc đi
  tiếp trên giả định đã nói (`/cad:project`).

## Khuôn một tin gửi KTS

Theo thứ tự này. Khối nào trống thì bỏ cả tiêu đề.

1. **Một dòng mở đầu:** lượt này cần anh làm gì. Ví dụ dạng: "Anh trả lời hai câu và gửi
   ba thứ; phần còn lại chỉ để đọc."
2. **Câu hỏi**, đánh số. Mỗi câu: câu hỏi; đề nghị; vì sao; thứ làm đổi tiền và hơn hay
   kém; giả định nào sai thì không làm được; phương án lùi; nếu anh muốn khác thì sao.
3. **Cần anh gửi**, đánh số tiếp. Mỗi dòng: thứ gì; ai đang giữ; mở khoá việc gì; chưa có
   thì em tạm làm thế nào.
4. **Em đang đoán, anh sửa nếu sai.** Không đánh số.
5. **Em tự chọn, anh xem lại.** Không đánh số. Mỗi dòng kèm con số và lý do.
6. **Còn chờ và còn dựa trên giả định.** Câu có điều kiện chưa tới lúc hỏi; điều còn phải
   tra; giả định đang dùng.

Không câu hỏi nào nằm trong văn xuôi. Một con số gánh quyết định đứng ở dòng riêng hay ô
bảng riêng, kèm mức chắc. Tin không tự mâu thuẫn: trước khi gửi, so các khối với nhau theo
lúc nhận dự án của mục kiểm chéo.

**Thắc mắc nhỏ giữa phiên** chỉ có ba dòng: đã biết gì; em đề nghị gì; anh cần quyết gì. Ví
dụ dạng: "Đã biết: cửa phòng ngủ cao 2200, trần 2600. Đề nghị: giữ 2200. Cần quyết: giữ hay hạ
cửa." Thắc mắc làm đổi tiền, thứ khó dời hay nhiều tờ thì không còn nhỏ: nó đi theo khuôn sáu
khối ở trên.

**Trang trình.** Bước cần nhìn mới quyết được thì hiện cùng các khối của tin bằng hình: danh
mục nháp ở lúc nhận dự án, sơ đồ phương án đúng tỷ lệ ở lúc đưa phương án, mặt bằng tô màu theo lựa chọn ở lúc chốt triển khai,
sơ đồ bảng số ở lúc ghi bảng số. Kênh mặc định là một file HTML trong thư mục dự án, tự chứa, mở được
không cần mạng. KTS muốn có link để gửi thì hỏi nơi đăng; chỉ đăng khi KTS đồng ý và
máy có sẵn chỗ đăng, không bao giờ bịa link. Trang đăng ra không chứa tên chủ nhà, tên công ty
hay địa chỉ đầy đủ. Phần KTS buộc phải đọc thì đọc hết dưới khoảng 6 phút; phần còn lại gập lại. Câu hỏi trên trang vẫn đánh số như trong tin, và câu trả lời vẫn đi qua tin.

## Đếm câu hỏi khi chấm một lượt chạy

- Một ô hỏi là một câu đánh số, hay một dòng "Cần anh gửi". Một bộ số đo là một dòng; ghi
  thêm số mục con.
- Không đếm dòng đoán, dòng tự chọn, dòng báo: KTS đọc và có thể sửa, nhưng không phải trả
  lời.
- Câu có điều kiện chỉ đếm khi đã gửi.
