# Baseline V1.0 · audit only

Website `06f4b1b0ff4a61ce3cbca23425ee890e2dd19f4b` · bắt đầu 2026-12-30T15:17:16+00:00 · seed 0. Dữ liệu từ build Jekyll 3.10 và các probe mạng thực. Tải [baseline.zip](baseline.zip), giải nén và mở index.html để lọc theo ID, URL, mức độ, loại hoặc trạng thái. Kèm audit.json, issues.csv và summary.md. SHA-256 của ZIP là `deccadf67c31b3f249f53e6b20c7cd5d2660d469742aa1f5f33922a4fd429e04`.

## Phạm vi

- 368 HTML, 367 URL đủ điều kiện theo quy tắc tĩnh, 21473 cạnh nội bộ phân biệt theo nguồn và đích.
- 60 URL đầu vào HTTP, gồm 40 bên ngoài dự án từ liên kết được phát hiện. Hợp hai tập HTML và HTTP có 423 URL riêng biệt. Không tính thêm hop chuyển hướng hoặc lần retry.
- 40 mẫu Playwright, 0 mẫu có phát hiện. 5 mẫu Lighthouse CI. Số lỗi đếm theo ID, một trang có thể có nhiều cảnh báo.
- **P0 0 · P1 0 · P2 13 · P3 709**. Xem bảng phân loại bên dưới.

## Lighthouse CI cục bộ

| Trang | Perf | A11y | BP | SEO | LCP ms | CLS | TBT ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| / | 82 | 100 | 100 | 100 | 4134 | 0.0434 | 9 |
| /anh-xe-thuc-te.html | 92 | 100 | 100 | 100 | 2781 | 0.0000 | 158 |
| /blog/ | 82 | 96 | 100 | 100 | 3757 | 0.0053 | 0 |
| /blog/air-blade-va-vision-khi-thue/ | 95 | 100 | 100 | 100 | 2405 | 0.0000 | 0 |
| /blog/danh-muc/ | 97 | 100 | 100 | 100 | 2256 | 0.0000 | 0 |

Một lần chạy mỗi URL. Mục tiêu lần lượt 90, 90, 90 và 95. Không suy ra kết quả thực địa hoặc trạng thái Rich Results.

## HTTP cần xem xét

| URL | Kết quả | Lần thử ở hop cuối |
|---|---|---|
| https://motoopen.github.io/robots.txt | http-error | [404, 404, 404] |
| https://maps.app.goo.gl/2icTBTxAToyvKTE78 | inconclusive | [429, 429, 429] |
| https://vanban.chinhphu.vn/?pageid=27160&docid=211194 | inconclusive | ['gaierror', 'gaierror', 'gaierror'] |
| https://www.vinfast.vn | inconclusive | [403, 403, 403] |

Robots.txt ở gốc host khác file trong thư mục dự án. 404 tại gốc không đồng nghĩa website ngừng chạy. 403/429 hoặc lỗi mạng cần kiểm tra lại độc lập.

## Thống kê

| Loại | Số phát hiện |
|---|---:|
| social | 355 |
| title-length | 243 |
| schema-absent | 38 |
| hub | 20 |
| responsive | 19 |
| headings | 13 |
| format | 12 |
| breadcrumb | 4 |
| inconclusive | 3 |
| keyword-overlap | 3 |
| schema-repeat | 3 |
| dimensions | 2 |
| lh-performance | 2 |
| near-duplicate | 2 |
| root-robots | 1 |
| schema-field | 1 |
| transient | 1 |

## Nghiệm thu hệ thống

**Tự đánh giá 9/10** theo mười nhóm, mỗi nhóm một điểm. Đây là điểm kiểm thử hệ thống bảo trì, tách biệt với điểm Lighthouse của website.

| Nhóm | Bằng chứng | Điểm |
|---|---|---:|
| Giữ nguyên site | So sánh output render với main, 0 file khác, 0 regression | 1 |
| Cổng QA dự án | [Log QA](qa.txt), 56.660 tham chiếu, 301 bài, 631 khối schema khớp baseline | 1 |
| Test giả lập | 35 đạt, 0 lỗi, 0 bỏ qua khi cài đủ Chromium và Jekyll | 1 |
| Static audit | Mọi HTML kể cả 404, graph và đối chiếu sitemap | 1 |
| Network | 60 probe thực, tách trạng thái chưa xác minh khỏi liên kết lỗi | 1 |
| Browser | 40 mẫu thực và test giả lập phát hiện overflow có ảnh chứng minh | 1 |
| Lighthouse | 5 bộ điểm và LCP/CLS/TBT thực, phát hiện 2 trang dưới ngưỡng | 1 |
| Báo cáo và lịch sử | Đối chiếu ID duy nhất, số dòng CSV, JSON, HTML, Markdown và ZIP. Lặp SEO lần hai giữ 713 phát hiện existing | 1 |
| CI | [Jekyll](https://github.com/motoopen/chothuexemayhanoi/actions/runs/52779051670) và [audit PR](https://github.com/motoopen/chothuexemayhanoi/actions/runs/52779051719) trên commit mã nguồn đầu tiên thành công, có artifact. actionlint đạt | 1 |
| Vận hành dài hạn | Chưa chạy lịch thực, tạo/đóng Issue thật, push đề xuất sửa thật hoặc rollback thật. Chỉ xác minh bằng test cô lập | 0 |

Đo bổ sung bộ quét tĩnh trên 10.000 trang tổng hợp rất nhỏ, mỗi trang một cạnh, mất khoảng 6,7 giây và đỉnh RSS khoảng 132 MiB trên máy test. Chưa bao gồm Jekyll, xuất báo cáo, browser hay HTTP. Không dùng phép đo này để dự đoán tốc độ 10.000 trang thật.

Lượt all dùng bản render từ main, không thay đổi website. Sau khi bắt đầu lượt này chỉ bổ sung test tích hợp và chuẩn hóa thông báo OSError khi thiếu sitemap. Sitemap của bản build có mặt. Playwright và Lighthouse dùng Chromium cục bộ. Lượt Playwright trên workflow PR không cài browser, test đó chỉ chạy khi có Playwright. Không xác minh Google Rich Results hoặc hành động gọi điện/chat thực tế.
