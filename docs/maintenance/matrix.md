# Ma trận bảo trì V2.0

Mười lăm module Python tại [scripts/maintenance](../../scripts/maintenance). Bộ test nằm riêng. Mức L1, L2, L3 xác định quyền sửa. P0–P3 xác định ưu tiên xử lý.

| Module | Phạm vi và bằng chứng | Xử lý |
|---|---|---|
| run | Điều phối theo sự kiện, so sánh tập URL, bytes bản render, ID mới, URL biến mất. Khi output giống nhau chỉ cần quét một bản. | PR/push thất bại nếu phát sinh P0–P2 hoặc hỏng test/lock. Luôn đọc. |
| health | GET tuần tự, TLS mặc định, đọc tối đa một đoạn 32 KiB, ghi status từng hop và từng lần thử. Theo dõi 200/301/302/303/307/308, 403/404/408/429, 5xx, vòng lặp và redirect dài. | L2 xác nhận lại ngoài mạng runner. L3 đối với redirect, điện thoại và thông tin kinh doanh. |
| scan | Kiểm tra mọi HTML, CSS url/import, src, srcset, poster, preload, font, ảnh, đường dẫn tương đối/tuyệt đối, baseurl, fragment, hoa thường, mixed content, CTA tel/Zalo/WhatsApp/Maps, số link từng đoạn. | L1 chỉ với src ảnh đủ điều kiện. L2 với liên kết mơ hồ, ALT, kích thước, lazy, hero, WebP/AVIF, ảnh >300 KiB hay trùng bytes. Không sửa file ảnh. |
| seo | Title/description, H1–H6, canonical, robots, sitemap, indexability dự kiến, OG/Twitter, breadcrumb, JSON-LD. Đếm inbound, BFS từ home, hub-box, trùng nội dung, tương tự, ma trận keyword. | L1 tái render sitemap sau bổ sung URL xác minh. L2 xem xét cảnh báo SEO. L3 homepage title/description, nội dung, permalink, robots, noindex và tất cả schema. |
| browser | Playwright, trang chủ và blog index cố định, luân phiên trang tĩnh, danh mục và bài. Tám chiều rộng 320–1920, cao 844. Kiểm tra menu mở/Escape, CTA, header cuộn, footer, tràn, chồng lấn, lỗi JS/tài nguyên. LHCI một lần mỗi URL. | L2 xem screenshot nếu có lỗi, tệp LHCI và JSON. L3 bảo vệ theme/branding. Không tự sửa CSS/JS hoặc gửi form. |
| report | HTML có lọc, CSV chống công thức, JSON, Markdown, Job Summary, artifact. | Chỉ ghi vào output/cache riêng. |
| incidents | Ghép ID với ticket bot trên GitHub, mở/đóng/mở lại. | Bật sau health, seo và regression thành công trên main. |
| triage | Đối chiếu SHA, loại audit và danh sách lỗi còn mở. | Chỉ đọc, tránh build khi không có ứng viên. |
| fix | Kế hoạch allowlist giới hạn, SHA gốc, hai bản build, diff, test và patch. | L1 chuyển patch đã kiểm tra sang publish. Không có cơ chế ghi cho L2/L3. |
| guardrails | Bảo vệ tiêu đề và mô tả trang chủ, JSON-LD, dữ liệu có cấu trúc, kiểm tra mất tín hiệu SEO, đề xuất liên kết theo seo_hub. | Chặn regression, không tự sửa L3. |
| visual | Đối chiếu pixel ở 390px và 1366px giữa base và head. | L2, lưu ảnh và diff khi khác. |
| timeline | Lịch sử 90 ngày theo chế độ, cảnh báo điểm lab giảm. | Artifact và cache, không ghi lên Pages. |
| publish | Tạo PR và chỉ hợp nhất patch của chính run đã xác minh. | L1, không xử lý PR có sẵn. |
| watchdog | Kiểm tra uptime, tuổi lần audit thành công, workflow thất bại. | Issue bot theo nhóm, tách khỏi audit. |
| search_console | Hiệu quả tìm kiếm, xung đột từ khóa và kiểm tra index mẫu khi đã cấp quyền. | Chỉ đọc, mặc định tắt. |

## Cách đọc kết quả

- **Schema**. Phân tích cú pháp JSON-LD, đi qua node lồng nhau và @graph. Kiểm tra trường cơ bản cho LocalBusiness, Organization, Article, BlogPosting, Service, FAQPage, BreadcrumbList. Báo entity lặp trong trang, so sánh một số trường cùng @id. Tham chiếu lặp có thể hợp lệ. Lock của repo so sánh riêng với snapshot. Không mô phỏng trình xác nhận Google, không khẳng định Rich Results.
- **SEO**. Title ngoài 15–70 ký tự là tín hiệu xem xét. Chính sách robot đọc theo file dự án, crawler dùng file gốc host. Không có Search Console nên không biết trạng thái index thực. Cannibalization dựa trên KEYWORD-MATRIX.csv hiện hành, có thể chậm hơn bài mới. Mọi bài mới đã build được quét metadata và graph. Nội dung gần giống dùng 96 hash nhỏ nhất của cụm 5 từ, so sánh Jaccard ≥0,8, 6 khóa, giới hạn 20 ứng viên mỗi khóa. Không bảo đảm tìm hết mọi cặp. Hero, lazy, breadcrumb và hub-box dùng dấu hiệu markup. Kiểm tra đoạn văn gồm cả phần dùng chung.
- **HTTP**. Lịch health gồm 8 URL quan trọng và robots host. Deep/all tối đa 60 URL đầu vào, ưu tiên tới 42 URL ngoài và luân phiên phần còn lại. Cách mỗi request ít nhất 1 giây, timeout 8 giây, tối đa 3 lần với backoff 2/4 giây, giới hạn 7 hop, dừng nhận URL sau 540 giây. Xem http_planned và số đã chạy. Từ chối IP không public và port khác 80/443. HTTP 200 không chứng minh dịch vụ đích, cuộc gọi hoặc tin nhắn thành công. WhatsApp chỉ kiểm tra khi có liên kết, không yêu cầu thêm CTA. Kiểm tra status, dung lượng khai báo và sự hiện diện, không giải mã toàn bộ ảnh ngoài.
- **Trình duyệt**. Build local theo đúng base path. Mỗi kích thước có ngữ cảnh riêng. Chặn tài nguyên bên ngoài trong Playwright và HTTPS ngoài trong LHCI để giảm tải. Điều này ảnh hưởng ảnh, thời gian tải và điểm. Kết quả lab không tương đương dữ liệu người dùng thực. Không kiểm tra mọi cặp phần tử, thiết bị vật lý hoặc tương tác thanh toán. Áp dụng mục tiêu Performance/Accessibility/Best Practices ≥90 và SEO ≥95. LCP, CLS, TBT là số đo, không phải cam kết.
- **Chi phí**. Dùng runner Linux chuẩn của repo public, không dịch vụ trả phí hay GPU. Ước lượng cho 30 ngày, health 120 lượt × 0,5–1,5 phút, SEO 30 × 1–3 phút, deep 4–5 × 6–15 phút. Tổng khoảng 114–345 phút, cộng 1–4 phút mỗi PR update/push, chưa tính workflow hiện hữu hoặc lượt thủ công. Hai job kiểm tra sau audit có thể thêm khoảng 30–100 phút/tháng nếu mỗi job mất 6–18 giây, cộng thời gian build khi có ứng viên. Ước tính 0 USD tiền compute theo điều kiện miễn phí repo public. Theo dõi hạn mức lưu trữ và cache. Artifacts 14 ngày, patch 1 ngày. Không chạy browser trên mọi PR. Job audit tối đa 45 phút, tránh song song trùng ref/module. Khi lên 10.000 URL, đo lại thời gian render Liquid và kích thước artifact. Quét tĩnh vẫn toàn bộ, graph dùng danh sách kề, mạng và browser giới hạn mẫu.

Từ V2 có khoảng 1.440 lượt watchdog 30 phút mỗi tháng, cộng lượt theo sự kiện. Với 10–20 giây mỗi lượt, riêng lịch này thêm 240–480 phút/tháng. Dự toán thay đổi theo tải GitHub. Theo dõi quota storage cho artifact lịch sử 90 ngày.
