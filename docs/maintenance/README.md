# MOTOOPEN AUTO MAINTENANCE & SELF-HEALING SEO V2.0

**Auto Issue, Auto Fix và tự hợp nhất Level 1 đã bật.** Audit chỉ đọc. Chỉ PR do chính run Safe Fix tạo và kiểm thử mới có thể tự hợp nhất. Tắt riêng bước hợp nhất bằng biến Actions MAINTENANCE_AUTO_MERGE=off. Mọi URL xuất phát từ bản Jekyll render của commit được kiểm tra, kể cả bài mới. Không chỉnh sửa workflow deployment hiện có. Xem [ma trận](matrix.md) và [baseline V1](baseline.md) và [nghiệm thu V2](v2.md).

## Quy trình vận hành

1. Đồng bộ `main` vào nhánh maintenance bằng merge thông thường nếu base đã đổi. Rà diff theo bốn thư mục được phép. Chạy lại cổng QA bên dưới và chờ cả Jekyll Build Check lẫn Maintenance Audit xanh. Khi theme thay đổi, tạo baseline mới. Các PR ngoài luồng tự sửa vẫn do chủ repo quyết định merge.
2. Sau khi file workflow có trên nhánh mặc định, vào **Actions → Motoopen Maintenance Audit → Run workflow → main → all**. Kiểm tra Job Summary, tải artifact và giải nén để mở `index.html`. So sánh với baseline. Xem `audit.json` để tra từng URL, cạnh graph, độ sâu, schema, HTTP, viewport, điểm và metrics. `issues.csv` dùng cho bảng tính. `summary.md` dùng cho biên bản. Artifact lưu 14 ngày. Không đăng dashboard lên Pages.
3. Theo dõi các lượt chạy Incidents và Safe Fix sau audit. Đề xuất đặt hai check PR làm bắt buộc trong ruleset của main. Công cụ không thay đổi settings. Lịch chạy phụ thuộc GitHub Actions và có thể trễ. Repo public không hoạt động lâu ngày có thể bị GitHub tạm dừng lịch.

| Kích hoạt | Giờ Việt Nam UTC+7 | Nội dung |
|---|---|---|
| 8,38 * * * * UTC | phút 08 và 38 mỗi giờ | Watchdog kiểm tra trang chủ, audit trễ hoặc dừng |
| 27 21 * * 0 UTC | 04:27 thứ Hai | Search Console tùy chọn |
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
- **Auto Issue**. `issues.enabled=true` đồng bộ P0/P1 sau health, seo và regression thành công trên main. Regression dùng chung ID với SEO. Tắt bằng `MAINTENANCE_ISSUES=off` hoặc `issues.enabled=false`. Gom sự cố cùng loại và mức độ, dùng lại ticket bot có cùng ID, tra cả ticket đã đóng, tối đa 10 thay đổi/lượt. Không đổi tiêu đề thủ công. Khi artifact hết hạn tra theo ID trong lần mới. Không chạy code trong artifact hoặc lấy artifact từ PR.
- **Khẩn cấp**. Đặt `MAINTENANCE_KILL=on`, đặt `MAINTENANCE_FIX=off`, hủy ngay mọi run Safe Fix đang chạy, đóng PR sửa đang chờ. Tắt cả workflow Safe Fix trong Actions nếu cần. Biến GitHub có thể được chụp tại thời điểm xếp hàng.

## Auto Fix Level 1

Hai workflow nhận sự kiện sau khi audit theo lịch hoặc push main thành công, cùng repo và SHA hiện tại. Bỏ qua PR, báo cáo cũ và mẫu deep luân phiên. Lỗi regression làm audit thất bại cần xem ngay trong Actions. Lượt seo theo lịch sẽ đánh giá lại. Lịch health chỉ đồng bộ Issue. Sau seo hoặc regression, Safe Fix đọc artifact để chọn ứng viên, rồi build lại độc lập từ main. Khi không có ứng viên, verify và propose được bỏ qua. Chỉ tải dữ liệu, không chạy mã trong artifact.

Biến Actions để trống sẽ dùng policy đã duyệt trong repo. Xóa biến sẽ khôi phục mặc định đang bật. Để bật lại sau khi dừng, đặt `MAINTENANCE_FIX=approved`, `MAINTENANCE_KILL=off`, `MAINTENANCE_ISSUES=approved` hoặc xóa các biến ghi đè, đồng thời kiểm tra policy. Không cần thêm token.

1. Quy tắc nằm trong [policy](../../config/maintenance/_policy.json). Tên bắt đầu bằng dấu gạch dưới để Jekyll bỏ qua. Không chứa bí mật. `fix.enabled=true`, `fix.kill=false`. Ba quy tắc trong `fix.discover` cho phép tìm tự động lỗi hoa/thường ảnh, đường dẫn ảnh hỏng có duy nhất một file trùng tên, và trang tĩnh thiếu trong sitemap. Đặt `discover=[]` để chỉ xử lý danh sách thủ công. Tắt toàn bộ bằng `fix.kill=true`.
2. `assets` nhận các object ví dụ `{"page":"sample.html","src":"/chothuexemayhanoi/assets/images/EXAMPLE.jpg"}`. Chỉ sửa một src literal trong một thẻ img trên trang tĩnh gốc được chỉ định, trừ homepage/404. Đường dẫn cũ phải thiếu, đích cùng path khác hoa thường hoặc basename duy nhất, có trong source và build. Không đoán đích khi mơ hồ. Không chạm ảnh hay template chung. `landing` nhận đường dẫn như `"/sample.html"` đã tồn tại, canonical khớp, được phép index, thiếu khỏi sitemap. Tái tạo bằng template Jekyll hiện hữu sau khi bổ sung danh sách tĩnh. Giữ nguyên vòng lặp bài viết và taxonomy. XML hỏng hay cần xóa URL phải duyệt thủ công.
3. Repo phải cho phép GitHub Actions tạo PR. Nếu bị GitHub từ chối, xem link so sánh nhánh trong Job Summary. Mỗi patch có tên nhánh theo digest. Không mở thêm đề xuất khi còn PR maintenance đang chờ. Có thể chạy **Safe Fix** thủ công từ main, nhập `PROPOSE`. Giới hạn cứng 3 file và 5 thay đổi. Job đọc ghi nhận SHA, build hai lần, kiểm tra lỗi biến mất đúng số lượng, chặn mọi phát hiện mới, chạy QA và schema lock, kiểm tra diff. Job ghi chỉ áp dụng patch đúng SHA-256 đã xác minh trên cùng base, dừng khi main đã đổi. Không chạy code đề xuất với quyền ghi.
4. Tự hợp nhất chỉ khi `fix.auto_merge=true` và biến `MAINTENANCE_AUTO_MERGE` trống hoặc bằng `on`. Chế độ thủ công PROPOSE cũng tuân theo cấu hình này. Muốn chỉ nhận Draft PR, đặt biến bằng `off` trước khi chạy. Bot đối chiếu repo, chủ PR, SHA hai nhánh, số commit và file, trạng thái clean rồi yêu cầu GitHub merge đúng SHA đầu nhánh. Không admin bypass. Nếu main đã tiến hoặc bị chặn bởi quyền hay ruleset, xem run và duyệt lại thủ công. PR do GITHUB_TOKEN tạo có thể không kích hoạt CI như PR người dùng. Vì vậy verify kiểm thử ngay trên bản sửa trước khi push. Không có merge hàng loạt PR khác.
5. Sau merge của bot, job độc lập kiểm tra hai parent và cây file, chạy lại QA, khóa schema, tiêu đề và mô tả trang chủ. Nếu có lỗi QA và main chưa thay đổi, chỉ tạo Draft PR revert đúng merge đó. Không tự hợp nhất bản rollback. Với Pages dạng legacy, yêu cầu GitHub build lại khi postcheck đạt, không sửa deployment workflow. Theo dõi kết quả riêng trong Pages.
6. **Rollback**. Nếu chưa merge chỉ đóng PR. Sau merge, lấy SHA thật trên main, xác minh bằng `git show --stat SHA`, `git show SHA` và đối chiếu bản sao SHA/patch trong artifact. Kiểm tra các commit tiếp theo động đến cùng dòng. Tạo nhánh mới từ main mới nhất, dùng `git revert SHA` cho commit thường hoặc squash chỉ chứa bản sửa. Với merge commit xác nhận parent 1 là main và chỉ có đúng thay đổi đã duyệt trước khi dùng `git revert -m 1 SHA`. Nếu xung đột dùng `git revert --abort` và rà riêng. Chạy QA/lock và mở PR rollback. Không reset main, không force push, không hoàn tác cả commit chứa công việc khác.
