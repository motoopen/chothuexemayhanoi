---
layout: guide
lang: vi
guide_id: M059
title: Kết thúc dự án, đối chiếu nhiều xe thuê theo mã ra sao?
description: Mẫu bảng thu hồi xe máy thuê khi kết thúc dự án. Theo dõi từng biển số, người bàn giao, khoản hoàn cọc và chứng từ còn thiếu trong một bảng chung.
date: '2026-12-30'
permalink: /blog/bang-doi-chieu-tra-xe-may-du-an/
author: Motoopen
primary_keyword: bảng đối chiếu trả xe máy dự án
seo_hub: thu-tuc-hop-dong
topic: MO06
topic_url: /thue-xe-doanh-nghiep.html
quick_answer: Dùng một mã cho mỗi chiếc trong từng kỳ thuê. Chỉ đánh dấu hoàn tất khi có xác nhận trả xe, tiền đã đối chiếu và chứng từ cần thiết đã được người phụ trách tiếp nhận.
qa:
- q: Một xe có hai lần hoàn tiền thì ghi thế nào?
  a: Lưu từng giao dịch trong bảng chi tiết với cùng mã xe. Cột đã hoàn ở bảng tổng chỉ lấy tổng hai khoản thực nhận, tránh cộng thêm lần nữa vào dòng chung.
- q: Nếu nhân viên đã nghỉ việc trước khi trả xe thì sao?
  a: Tìm biên bản giao gần nhất, xác nhận người đang giữ xe và báo bên cho thuê về người dự kiến bàn giao. Cập nhật sau khi có sự thống nhất.
- q: Khi nào có thể đóng hồ sơ cả dự án?
  a: Khi từng xe có xác nhận kết thúc hoặc được chuyển sang kỳ mới, tiền đã khớp và chứng từ đã đủ theo yêu cầu của đơn vị. Mục còn vướng cần có người tiếp tục xử lý.
---
Năm giờ chiều thứ Sáu, trưởng dự án báo đã trả đủ tám xe. Sáng thứ Hai, phòng hành chính vẫn thiếu hai biên nhận, còn kế toán chỉ nhìn thấy một giao dịch hoàn tiền cho cả nhóm. Nếu ghi duy nhất một ô “đã xong”, rất khó tìm ra ai cần trả lời câu hỏi tiếp theo.

Bảng thu hồi xe giúp gom các sự kiện khác thời điểm vào cùng một chỗ. Người giữ xe xác nhận phần bàn giao. Người theo dõi tiền kiểm giao dịch. Người lưu hồ sơ kiểm xem chứng từ nào còn thiếu. Mỗi người có thể hoàn thành phần của mình mà không cần đợi cả đoàn cùng có mặt.

## Đặt mã trước ngày thu hồi

Hãy lấy danh sách xe từ lần nhận đầu tiên, kể cả những xe đã đổi giữa kỳ. Có thể dùng mã DA01, DA02 và DA03, kèm tên dự án ở đầu tệp. Dùng một mã xuyên suốt các bảng để người kiểm tiền không phải dò theo tên nhân viên.

Nếu DA02 đã được trả giữa kỳ và thay bằng một chiếc khác, giữ dòng cũ rồi tạo DA02B. Ghi ngày đổi và mã liên quan ở cả hai dòng. Ghi đè biển số mới lên dòng cũ sẽ khiến ảnh bàn giao lần đầu bị gắn nhầm với xe thay thế.

Một nhân viên có thể nhận hai chiếc ở hai giai đoạn. Ngược lại, một chiếc có thể từng được bàn giao giữa những người sử dụng đã được chấp thuận. Trong cả hai trường hợp hãy giữ lịch sử người nhận và ghi riêng người chịu trách nhiệm trả cuối cùng.

## Bảng theo dõi việc bàn giao

Sao chép bảng này vào trang tính đầu tiên. Mỗi lần nhóm trả thêm xe, người phụ trách điền thời gian thực tế và tên tệp dẫn tới xác nhận đã nhận lại xe. Dùng cùng định dạng ngày giờ cho tất cả các dòng.

| Mã xe | Biển số | Người trả | Hạn trả | Đã giao lúc | Người nhận và mã phiếu |
| --- | --- | --- | --- | --- | --- |
| DA01 | … | … | … | … | … |
| DA02 | … | … | … | … | … |
| DA02B | … | … | … | … | … |

Bảng này là mục lục của cả đội xe. Tình trạng vỏ xe, nhiên liệu, chìa và phụ kiện vẫn cần ghi ở [phiếu bàn giao từng chiếc]({{ '/bien-ban-giao-nhan.html' | relative_url }}). Nếu có tám xe, người kiểm tra có thể mở riêng phiếu của chiếc đang vướng mà không phải đọc toàn bộ hồ sơ.

Khi nhân viên báo đã để xe ở bãi, hãy hỏi bên cho thuê đã nhận xe và chìa chưa. Nếu mới chỉ gửi vào bãi theo thỏa thuận chờ người tới, ghi rõ “chờ nhận” và đầu mối đang giữ vé. Không tự điền giờ hoàn tất bằng giờ nhân viên rời hiện trường.

## Bảng tiền và chứng từ

Ở trang tính thứ hai, dùng lại mã xe. Ghi tiền bằng đồng và giữ mã giao dịch ở dạng văn bản để tránh mất các số không ở đầu. Thêm một dòng tổng cho các khoản thu chung mà bên cung cấp chưa tách theo xe.

| Mã | Cọc đã nộp | Trừ đã chốt | Đã hoàn | Còn chờ | Chứng từ hoặc việc tiếp theo |
| --- | ---: | ---: | ---: | ---: | --- |
| DA01 | … | … | … | … | … |
| DA02 | … | … | … | … | … |
| DA02B | … | … | … | … | … |

Nếu chưa có chuyển cọc giữa các xe, số còn chờ bằng tiền đã nộp trừ khoản khấu trừ đã thống nhất rồi trừ số thực nhận. Khoản đang tranh luận cần ghi ở cột việc tiếp theo. Chưa đưa khoản đó vào số đã chốt.

Nếu tiền cọc từ DA02 được chuyển sang DA02B, hãy ghi khoản chuyển đi ở xe cũ và chuyển đến ở xe mới. Khoản chuyển nội bộ không phải tiền công ty nhận lại. Đối chiếu số dư với [hướng dẫn kiểm tra hoàn cọc]({{ '/coc-va-hoan-coc.html' | relative_url }}) trước khi khóa bảng.

## Ví dụ một giao dịch hoàn tiền cho ba xe

Giả sử ba chiếc có tổng cọc đã nộp là 6.000.000 đồng. Hai bên đã xác nhận trừ 150.000 đồng cho một khoản cụ thể. Tài khoản công ty nhận một giao dịch 5.850.000 đồng. Xét tổng, số dư cần hoàn bằng không.

Nếu chưa biết khoản trừ thuộc xe nào, hãy đánh dấu tổng tiền đã khớp nhưng còn chờ phân bổ. Xin bảng kê hoặc tin xác nhận có mã xe liên quan. Không chia đều khoản trừ cho ba nhân viên vì việc đó có thể tạo ra ba dòng sai.

Sau khi có bảng kê, ghi cùng mã giao dịch ở các dòng liên quan và nhập phần tiền tương ứng của từng dòng. Kiểm tra tổng các phần bằng đúng 5.850.000 đồng. Đây là ví dụ đối chiếu số học, mức cọc thực tế phải lấy từ hồ sơ của dự án.

## Lập danh sách việc chưa xong

Cuối ngày, lọc các dòng chưa có giờ trả, số dư chưa bằng không hoặc thiếu tài liệu. Mỗi dòng cần một người theo dõi và một thời điểm liên hệ lại. Ví dụ “DA03 đã trả, chờ ảnh phiếu từ người nhận, Hà gọi lại sáng thứ Hai”.

Nếu dự án đã kết thúc nhưng một tổ vẫn cần xe, tách dòng đó sang phần gia hạn có ngày mới được xác nhận. Khi gửi [yêu cầu cho bộ phận phụ trách thuê xe doanh nghiệp]({{ '/thue-xe-doanh-nghiep.html' | relative_url }}), dùng đúng mã ở bảng và ghi rõ xe nào vẫn hoạt động.

Trước khi chuyển hồ sơ cho kế toán, kiểm tra quyền truy cập thư mục. Người nhận cần mở được phiếu, còn danh sách thông tin cá nhân chỉ nên chia sẻ cho người có nhiệm vụ xử lý.
