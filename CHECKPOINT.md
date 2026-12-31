# CHECKPOINT — SEO Master Autopilot 2026

| # | Date | Checkpoint | Git ref | QA |
|---|------|-----------|---------|----|
| 0 | 2026-11-25 | Pre-campaign backup (no changes) | tag `checkpoint-pre-seo-autopilot-2026-11-25` (`baafc1b`) | baseline build 332 pages, links PASS, blog QA PASS, 631 JSON-LD blocks snapshotted |
| 1 | 2026-11-25 | Batch 1 — design system (apple.css), self-hosted icon subset, post layout (quick answer, TOC, FAQ accordion, monthly CTA, SEO hub box), 12 SEO hubs (`seo_hub` on 301 posts), robots/llms/llms-full/business JSON, CI schema lock | branch `claude/dreamy-fermi-5dc8r6` | local QA PASS · schema lock OK (631/631) |
| 2 | 2026-11-25 | Static pages: "Cẩm nang" box (≤3 links) on 9 pages, contact page local service-area block | branch | QA PASS |
| 3 | 2026-11-25 | Performance/a11y: WebP vehicles, CSS in head, CLS 0, AA contrast, page-fade removed | branch | QA PASS · Lighthouse a11y 100 (home, pricing) |
| 4 | 2026-11-25 | Content batches B01–B07 (165 posts): quick answer + 3–6 visible FAQ + 1 contextual link; homepage pillar now linked from 83 post bodies (was 6) | branch | QA PASS · schema lock OK |
| 5 | 2026-11-25 | PR #22 merged into main (`1ea03c0`); Pages deploy #1265 success | main | CI #75 PASS |
| 6 | 2026-11-25 | Batches B08–B13 → 301/301 posts optimized (1,418 FAQ items); legal/safety notices (16 posts); factual body fixes; silo→pillar box on categories; QA-REPORT | PR #23 merged into main (`daa1314`) | CI #76 (PR) + #77 (main) PASS · Pages deploy #1266 success · schema lock 631/631 |

| 7 | 2026-12-11 | Tách intent thuê chung (/dichvu.html) và thuê tháng (/), liên kết hub thuê ngắn ngày, làm rõ chi phí và nhận xe, bổ sung ba liên kết Google Sites, cập nhật sitemap và chỉ tải dữ liệu MotoAI khi mở chat | SEO campaign December 2026 | QA Jekyll, schema và crawl trước khi phát hành |

| 8 | 2026-12-11 | Đối chiếu hai trang đích với kết quả tìm kiếm, thống nhất cọc và giá hiển thị, bổ sung ví dụ tính chi phí, kết nối cụm thuê theo tuần với trang dịch vụ và kiểm tra menu trên thiết bị di động | Nhánh `seo/verify-hanoi-rental-campaign` | Jekyll, 301 bài, 631 khối JSON-LD, 56 lượt kiểm tra trình duyệt PASS |
| 9 | 2026-12-30 | MO01–MO16. Thêm 15 trang tiếng Việt và 1 trang tiếng Anh, công cụ dự toán, chọn xe, tra điểm giao, soạn tin và in phiếu A4. Ảnh là mẫu tham khảo. Giá 14 ngày cần xác nhận riêng. | seo/16-rental-guides-20261230 | 347 URL trong sitemap, 301 bài, 47.873 tham chiếu, 631 khối JSON-LD giữ nguyên. Kiểm tra 16 trang ở 375 và 1280 px. |
| 10 | 2026-12-30 | Đặt xe và tính chi phí. 12 bài giữ URL. M001, M002, M003, M004, M005, M009, M010, M011, M012, M013, M014, M015 | seo/moto-12-3012 | Kiểm tra nguồn, tối đa một link mỗi đoạn và tám link mỗi bài. Xem Jekyll Build Check trên PR. |
| 11 | 2026-12-30 | Điểm hẹn giao trả và hành lý. 18 bài giữ URL. M019, M020, M021, M022, M023, M024, M025, M026, M027, M028, M029, M030, M031, M032, M066, M067, M068, M069 | seo/moto-30-3012 | Kiểm tra nguồn, tối đa một link mỗi đoạn và tám link mỗi bài. Xem Jekyll Build Check trên PR. |
| 12 | 2026-12-30 | Khách sạn, tiền cọc và đổi lịch. 12 bài giữ URL. M070, M071, M072, M081, M082, M083, M084, M085, M087, M088, M089, M090 | seo/moto-42-3012 | Kiểm tra nguồn, tối đa một link mỗi đoạn và tám link mỗi bài. Xem Jekyll Build Check trên PR. |
| 13 | 2026-12-30 | Chọn xe, thuê nhóm, công tác, kỳ thuê và điểm nhận. 18 bài giữ URL. M034, M035, M036, M037, M038, M039, M040, M044, M045, M046, M052, M053, M060, M061, M062, M063, M076, M077 | seo/moto-60-3012 | Kiểm tra nguồn, tối đa một link mỗi đoạn và tám link mỗi bài. Xem Jekyll Build Check trên PR. |
| 14 | 2026-12-30 | Chỉ đường, hỗ trợ, bàn giao, bảo dưỡng và khách quốc tế. 20 bài giữ URL. M078, M079, M092, M093, M094, M095, M097, M098, M099, M100, M101, M102, M103, M105, M106, M107, M108, M111, M112, M113 | seo/moto-80-3012 | Kiểm tra nguồn, tối đa một link mỗi đoạn và tám link mỗi bài. Xem Jekyll Build Check trên PR. |
| 15 | 2026-12-30 | 5 cẩm nang trong /blog/ • M006, M007, M008, M033, M043 | seo/moto-85-3012 | Đã kiểm tra nội dung, FAQ, đường dẫn, sitemap nguồn. Collection guides giữ nguyên schema cũ. |
| 16 | 2026-12-30 | 5 cẩm nang trong /blog/ • M047, M048, M049, M050, M051 | seo/moto-90-3012 | Đã kiểm tra nội dung, FAQ, đường dẫn, sitemap nguồn. Collection guides giữ nguyên schema cũ. |
| 17 | 2026-12-30 | Lô 4 • M055, M056, M058, M059, M064 | seo/moto-95-3012 | 5 cẩm nang, giữ schema. Kiểm tra URL, độ dài, FAQ và liên kết. |
| 18 | 2026-12-30 | Lô 4 • M073, M074, M114, M119, M120 | seo/moto-100-3012 | 5 cẩm nang, giữ schema. Kiểm tra URL, độ dài, FAQ và liên kết. |
| 19 | 2026-12-30 | M075 → M032, M086 → M081, M091 → M004 | seo/moto-103-3012 | Bổ sung 3 tình huống trên URL cũ, giữ nguyên schema và đường dẫn. Còn 17 mục HOLD. |
| 20 | 2026-12-30 | M042, M054, M057, M109, M110 | seo/moto-108-3012 | Bổ sung 5 hướng dẫn trên bài cũ, giữ nguyên chính sách. Còn 12 mục HOLD. |
| 21 | 2026-12-30 | M016, M041, M104 | seo/moto-111-3012 | Dự trù phí qua đêm, thử khoảng đầu gối, xin video xe. 111/120, còn 9 mục HOLD. |
| 22 | 2026-12-30 | 20 cẩm nang • 8 Hub | seo/hub-20-3012 | 20 liên kết về Hub có sẵn. Thêm 17 đường dẫn trực tiếp và 3 qua bài cùng nhóm. Giữ 111/120. |
| 23 | 2026-12-30 | Lô 03 • 30 bài cũ | seo/30-bai-lo-03 | 24 liên kết mới, thay hai liên kết trùng ở bài vali. 30/30 bài về Hub. 111/120. |
| 24 | 2026-12-30 | Lô 04 • 30 bài cũ | seo/30-bai-lo-04 | 22 liên kết mới, thay 3 ở M045, M087 và M076. 30/30 bài về Hub. 111/120. |
| 25 | 2026-12-30 | Lô 05 • 21 bài cũ | seo/21-bai-lo-05 | 12 liên kết mới, thay 5 liên kết. Đã rà 81/81 bài cũ. 111/120. |
| 26 | 2026-12-30 | Lô 06 • 9 mục HOLD | seo/lot-06-117 | Bổ sung M017, M018, M096, M115, M116, M117 trên 3 Hub. 117/120. M065 chờ giá, M080 chờ khảo sát, M118 chờ thống nhất cọc. |

## Restore
```bash
git checkout checkpoint-pre-seo-autopilot-2026-11-25 -- .   # restore all files to the pre-campaign state
```

## Blog images — 2026-12-31

- 301 bài và 20 cẩm nang có infographic WebP 1440×1160 và 720×580. Các thẻ bài dùng lại ảnh bìa 480×240, có thêm lựa chọn 768×384 cho màn hình mật độ cao. Trang tổng hợp danh mục dùng bìa bài đầu mỗi nhóm.
- [Matrix ảnh theo URL](qa/blog-images.csv) ghi dung lượng theo byte, ALT, số ảnh được kiểm tra, số lỗi và độ tràn ngang. Các cột tốc độ đo bằng Chromium trên localhost, chặn nguồn ngoài, 4 tab đồng thời. Trung vị ở 375 px là 529 ms và ở 1440 px là 515,5 ms. Đây là kết quả thử cục bộ.
- 338 URL × 2 kích thước. Ghi nhận số ảnh tải ban đầu trước khi bắt buộc giải mã toàn bộ. Không lỗi ảnh hoặc tràn ngang. Đối chiếu với bản dựng trước thay đổi về tiêu đề, mô tả, H1, liên kết và nội dung bài. Jekyll 3.10, 367 URL đạt QA, 631 khối schema giữ nguyên.
- Đánh giá mẫu 8/10. Nội dung bám theo đề mục từng bài, chữ tương phản cao, không bị cắt. Điểm hạn chế là bố cục 3 mục dùng chung và dòng nhận diện nhỏ trên điện thoại. Đã kiểm tra tính duy nhất của cả 321 tệp ở mỗi độ phân giải và 321 bộ ý chính. Biểu tượng Lucide có giấy phép trong assets/images/minh-hoa/LICENSE.txt.
