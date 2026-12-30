# MOTOOPEN AUTO MAINTENANCE & SELF-HEALING SEO V1.0

**Trạng thái bàn giao · AUDIT ONLY.** Tắt Issue, tắt Auto Fix, bật kill switch. Mọi URL xuất phát từ bản Jekyll render của commit được kiểm tra, kể cả bài mới. Không có thao tác deploy. Xem [ma trận](matrix.md) và [baseline](baseline.md).

## Sau khi theme hoàn tất

1. Đồng bộ `main` vào nhánh maintenance bằng merge thông thường nếu base đã đổi. Rà diff theo bốn thư mục được phép. Chạy lại cổng QA bên dưới và chờ cả Jekyll Build Check lẫn Maintenance Audit xanh. Khi theme thay đổi, tạo baseline mới. Chỉ chủ repo quyết định merge.
2. Sau khi file workflow có trên nhánh mặc định, vào **Actions → Motoopen Maintenance Audit → Run workflow → main → all**. Kiểm tra Job Summary, tải artifact và giải nén để mở `index.html`. So sánh với baseline. Xem `audit.json` để tra từng URL, cạnh graph, độ sâu, schema, HTTP, viewport, điểm và metrics. `issues.csv` dùng cho bảng tính. `summary.md` dùng cho biên bản. Artifact lưu 14 ngày. Không đăng dashboard lên Pages.
3. Quan sát ít nhất một chu kỳ phù hợp trước khi cân nhắc quyền ghi. Đề xuất đặt hai check PR làm bắt buộc trong ruleset của main. Công cụ không thay đổi settings. Lịch chạy phụ thuộc GitHub Actions và có thể trễ. Repo public không hoạt động lâu ngày có thể bị GitHub tạm dừng lịch.

| Kích hoạt | Giờ Việt Nam UTC+7 | Nội dung |
|---|---|---|
| 17 */6 * * * UTC | 01:17, 07:17, 13:17, 19:17 | health, kiểm tra URL quan trọng và robots gốc |
| 37 18 * * * UTC | 01:37 hằng ngày hôm sau | seo, kiểm tra tĩnh toàn bộ |
| 07 20 * * 6 UTC | 03:07 Chủ nhật | deep, thêm nội dung trùng/gần trùng, graph, mạng, Playwright và LHCI |
| PR và push main | theo sự kiện | regression giữa bản render base/before và commit nhận sự kiện |
| Thủ công | chọn module | health, seo, images, links, schema, graph, browser, lighthouse, deep hoặc all |

### Chạy cục bộ

Dùng Python 3.12, Ruby 3.3, Node 22 và Chrome. Thực hiện trong checkout sạch, output bên ngoài repo. Lệnh tạo matrix sẽ ghi ba CSV nên chạy trong bản sao tạm.

```bash
set -euo pipefail
work=$(mktemp -d)
git archive HEAD | tar -C "$work" -xf -
cd "$work"
gem install jekyll:3.10.0 kramdown-parser-gfm:1.1.0 --no-document
python -m pip install -r scripts/maintenance/requirements.txt playwright==1.55.0
python -m playwright install chromium
npm install --prefix "$work/_lh" @lhci/cli@0.15.1
export PATH="$work/_lh/node_modules/.bin:$PATH"
bash scripts/run_qa.sh "$work/_site"
python scripts/build_master_matrix.py "$work/_site"
python -B -m unittest discover -v -s scripts/maintenance
python -B scripts/maintenance/run.py all --site "$work/_site" --out "$work/_results" --seed 0
```

Dùng `seo` để chạy offline. Chế độ `regression` cần `--before /path/to/previous-build`. Dùng `--history /tmp/seo/issues.json` riêng cho từng chế độ cố định. Qua CLI, biến `CHROME_PATH` tùy chọn trỏ tới Chromium cục bộ. Để có cùng tập mẫu, đặt lại seed. Thay đổi phiên bản trình duyệt hoặc tải CPU có thể làm điểm thay đổi.

## Xử lý sự cố

- P0 khi probe trang chủ nhận lỗi HTTP xác định hoặc nội dung rỗng. Xác nhận ở mạng khác và kiểm tra trạng thái Pages. P1 ưu tiên SEO hoặc chuyển đổi. P2 cần rà kỹ thuật. P3 là khuyến nghị, tín hiệu heuristic hoặc cần kiểm tra lại. Không cộng số lỗi thành số trang hỏng.
- Mỗi dòng có ID, URL, loại, mức, bằng chứng, nguyên nhân dự kiến, đề xuất và thời gian UTC. Phân biệt `new`, `existing`, `resolved`, `recurring` qua cache từng lịch health/seo. ID dựa trên URL, loại và khóa bằng chứng. Bằng chứng thay đổi có thể tạo ID mới. Cache bị dọn thì mất mốc lịch sử. Mẫu xoay vòng và PR không đóng sự cố. Không xem HTTP 403, 429, timeout là link chết đã xác nhận.
- **Issue tùy chọn**. Đặt Actions repository variable `MAINTENANCE_ISSUES=approved` để đồng bộ P0/P1 sau lịch health/seo thành công trên main. Xóa biến để tắt. Chỉ đồng bộ ticket bot đúng tiêu đề ID, tra cả ticket đã đóng, tối đa 10 thay đổi/lượt. Không đổi tiêu đề thủ công. Khi artifact hết hạn tra theo ID trong lần mới. Không chạy code trong artifact hoặc lấy artifact từ PR.
- **Khẩn cấp**. Đặt `MAINTENANCE_KILL=on`, xóa `MAINTENANCE_FIX`, hủy ngay mọi run Safe Fix đang chạy, đóng Draft PR chưa duyệt. Tắt cả workflow Safe Fix trong Actions nếu cần. Biến GitHub có thể được chụp tại thời điểm xếp hàng.

## Auto Fix chỉ sau khi duyệt

1. Quy tắc nằm trong [policy](../../config/maintenance/_policy.json). Tên bắt đầu bằng dấu gạch dưới để Jekyll bỏ qua. Không chứa bí mật. Qua một PR cấu hình riêng, duyệt từng mục, đặt `fix.enabled=true`, `fix.kill=false`. Giữ mảng trống nếu không có đích đã kiểm chứng.
2. `assets` nhận các object ví dụ `{"page":"sample.html","src":"/chothuexemayhanoi/assets/images/EXAMPLE.jpg"}`. Chỉ sửa một src literal trong một thẻ img trên trang tĩnh gốc được chỉ định, trừ homepage/404. Đường dẫn cũ phải thiếu, đích cùng path khác hoa thường hoặc basename duy nhất, có trong source và build. Không đoán đích khi mơ hồ. Không chạm ảnh hay template chung. `landing` nhận đường dẫn như `"/sample.html"` đã tồn tại, canonical khớp, được phép index, thiếu khỏi sitemap. Tái tạo bằng template Jekyll hiện hữu sau khi bổ sung danh sách tĩnh. Giữ nguyên vòng lặp bài viết và taxonomy. XML hỏng hay cần xóa URL phải duyệt thủ công.
3. Đặt repository variables `MAINTENANCE_FIX=approved`, `MAINTENANCE_KILL=off`. Quyền tạo PR của GitHub Actions phải được repo cho phép. Chạy **Safe Fix** thủ công từ main, nhập `PROPOSE`. Không có cron sửa. Giới hạn cứng 3 file và 5 thay đổi. Job đọc ghi nhận SHA, build hai lần, kiểm tra lỗi biến mất đúng số lượng, chặn mọi phát hiện mới, chạy QA và schema lock, kiểm tra diff. Job ghi chỉ áp dụng patch đúng SHA-256 đã xác minh trên cùng base, dừng khi main đã đổi. Không chạy code đề xuất với quyền ghi.
4. Kiểm tra Draft PR, hash, artifact, diff và QA trên main mới nhất. PR do GITHUB_TOKEN tạo có thể cần phê duyệt chạy kiểm tra hoặc chạy lại thủ công. Không merge khi chưa kiểm tra hoặc có regression. Tắt lại công tắc, bỏ allowlist sau đợt duyệt.
5. **Rollback**. Nếu chưa merge chỉ đóng PR. Sau merge, lấy SHA thật trên main, xác minh bằng `git show --stat SHA`, `git show SHA` và đối chiếu bản sao SHA/patch trong artifact. Kiểm tra các commit tiếp theo động đến cùng dòng. Tạo nhánh mới từ main mới nhất, dùng `git revert SHA` cho commit thường hoặc squash chỉ chứa bản sửa. Với merge commit xác nhận parent 1 là main và chỉ có đúng thay đổi đã duyệt trước khi dùng `git revert -m 1 SHA`. Nếu xung đột dùng `git revert --abort` và rà riêng. Chạy QA/lock và mở PR rollback. Không reset main, không force push, không hoàn tác cả commit chứa công việc khác.
