# Kịch bản xác minh sau khi triển khai

## Chuẩn bị

Lần 4 thêm Quiz Test local trong cùng trang. Bật camera, chuyển Quiz Test rồi bấm Bắt đầu Quiz Test. Có 8 câu, mỗi vị trí A–D đúng hai lần, 30 giây/câu và phản hồi 2 giây trước câu mới. Chơi hết để xem điểm và từng câu. Thử cố ý chọn sai, hết giờ, giữ qua câu mới, tạm dừng, đổi tab, tắt camera rồi bật lại. Tiếp tục phải giữ nguyên thời gian còn lại và yêu cầu thả lỏng. Hiện Debug Panel để xem điểm khi chơi. Kết quả được chấm local trong bộ nhớ, tải lại trang sẽ bắt đầu bài thử mới.

Sau lần 3, trên /dev/face-quiz kiểm tra mặc định A=0,60/0,50/1000, B=0,45/0,30/1000, C=0,25/0,20/1000, D=0,60/0,50/1000. Đổi một ngưỡng hợp lệ rồi tải lại trang, cấu hình được khôi phục. Xuất JSON, khôi phục mặc định, nhập lại JSON và đối chiếu cả ngưỡng lẫn trọng số. Nhập tệp sai hoặc version khác phải báo lỗi và giữ bản đang dùng. Mọi lần đổi/nhập/reset cấu hình phải hủy tiến độ giữ và chờ thả lỏng.

Dùng localhost hoặc HTTPS, Chrome và Edge trên hai máy có webcam. Khởi động môi trường thông thường của repo, dùng tài khoản thử và bài học có câu GAME bốn lựa chọn. Kiểm tra trước khả năng ghi đáp án trong DB dev bằng một trận thử. [Hướng dẫn Motion Quiz](../../apps/web/features/motion-quiz/README.md)

Từ `apps/web` với dependencies đã cài, chạy `npm run dev`. Đường dẫn playground dự kiến là `/dev/face-quiz` chỉ cho môi trường phát triển. Bật cờ pilot ở môi trường thử, vào Bài tập → Game vui → Quiz biểu cảm. Các tính năng mới dưới đây là ca nghiệm thu dự kiến.

## Kiểm tra môi trường trước ngày 1

Lần rà soát 31/12/2026 ghi nhận hai lỗi kiểm tra byte của SDK trên Windows (xem [kế hoạch](plan.md)). TypeScript cũng báo kiểu sinh cũ tại `.next-dev/types/app/motion-lab/page.ts`, thiếu module Vitest, Testing Library và lỗi suy luận kiểu trong test. Các gói đã khai báo ở package.json. Trước khi triển khai, đồng bộ dependency bằng `npm ci` trong apps/web ở môi trường dev sạch, sinh lại kiểu Next từ các route hiện hành và kiểm tra lại các lỗi còn tồn tại. Ghi riêng lỗi nền trước thay đổi.

## Kiểm thử tự động

Hai cấu hình Playwright hiện tại chỉ quét motion-quiz. Khi tách module, bổ sung script `test:face` cho `features/face-quiz/**/*.spec.ts` trừ browser, `test:face:browser` cho `features/face-quiz/tests/*.browser.spec.ts` và `test:quiz-shared` cho các test đã chuyển vào lib/camera, lib/mediapipe, features/game/application và features/game/engine. Tái sử dụng cấu hình camera giả và base URL hiện có. Kiểm tra danh sách bằng `--list`, đối chiếu 62 ca gốc theo tên giữa các suite, tránh bỏ sót hoặc chạy trùng.

Các lệnh mới dưới đây áp dụng sau khi thêm script. Chạy từ `apps/web`. Chạy type-check khi Next đã sinh kiểu. Suite browser cần dev server đang chạy ở terminal khác trên cổng 3000 hoặc chỉ định MOTION_TEST_BASE_URL. Dừng dev server trước khi kiểm tra bản build.

```sh
npm run test:motion
npm run test:quiz-shared
npm run test:face
npm run test:motion:browser
npm run test:face:browser
npm run test:react
npm run type-check
npm run lint
npm run build
```

- Hàm thuần dùng frame giả lập tại 15/20/30 FPS, ngay dưới và đúng ngưỡng, hòa điểm, nhiễu, NaN, thiếu kênh, chớp cả hai mắt, khoảng ngắt 149/151 ms và timestamp lặp. Đúng nhãn, đúng thời lượng và phát sự kiện một lần.
- Playwright giả lập camera/Worker để kiểm thử từ chối quyền, trả stream muộn, nhiều mặt, kết quả cũ sau chuyển câu, mất mạng, retry, resume và hết giờ sát chốt. Kiểm tra số request và payload, tùy chọn nhập tay và chuyển câu.
- Kiểm tra bản build bằng `npm run start` khi cổng 3000 trống. Playground không truy cập được ở production. Xác nhận model và Worker tải thành công khi bật chế độ trên môi trường thử.
- Trước commit chạy `make check`, `make type-check`, `uv run pyright core modules apps`, `uv run pytest tests/test_architecture_boundaries.py` và `uv run pytest tests/` từ gốc theo constitution.

## Ca biên bắt buộc trước khi dùng webcam thật

| Thao tác | Kết quả |
|---|---|
| Cờ tắt, vào /fun và truy cập URL face trực tiếp | Cả hai đến Motion Quiz, không tải model face |
| Cờ bật, vào /fun rồi mở từng route con | Trang chọn game không xin quyền hay tạo phiên. Đúng bài học, tab Game vui và chỉ một engine trên mỗi trang |
| Chuyển từ face về /fun rồi vào motion cùng bài, thử cả Back và /motion-preview | Camera cũ tắt, đọc lại đúng phiên active, giữ điểm và tiến độ, motion vẫn gán ngẫu nhiên và giữ 1.500 ms |
| Kiểm tra import và chạy test chung sau khi di chuyển | Hai feature không import nhau. lib/camera và lib/mediapipe không phụ thuộc features. Không mất ca kiểm thử cũ |
| Mở rồi hủy lúc đang xin quyền, cấp quyền muộn | Không POST phiên, không PATCH, track muộn bị đóng |
| Liên tiếp 3 frame sẵn sàng khi chưa có phiên | Chỉ gọi play một lần và POST đúng một lần khi active trả 404 |
| Tắt camera đúng lúc đủ giữ rồi chuyển sang dùng tay | Kết quả Worker đến sau khi tắt bị bỏ qua, không tự gửi lựa chọn cũ |
| Đồng hồ giả lập tại hạn trừ 1 ms, đúng hạn và sau hạn 1 ms, mỗi mốc một lượt | Trước hạn gửi ID hợp lệ, hai mốc còn lại gửi ID rỗng. Tick timer kế tiếp không ghi thêm |
| Server lưu thành công nhưng mất phản hồi | Retry đọc phiên, nhận ra đã tiến câu hoặc kết thúc, không PATCH lần hai |
| Bấm Next sát lúc lịch 2 giây chạy hoặc ẩn tab ở màn kết quả | Không nhảy qua hai câu, khi ẩn tab dừng camera và hủy lịch |
| Có hai mặt, chỉ còn một mặt nhưng vẫn giữ lệnh | Không tự chốt tới khi thả lỏng đủ 300 ms và thực hiện lại |

## Thử nghiệm với hai người

Động tác D là nâng cả hai lông mày, miệng thả lỏng. Quan sát browInnerUp, browOuterUpLeft và browOuterUpRight trong Recognition. Sau khi có bộ phân loại, thử nhướng một bên, nhướng mày kèm há miệng và phản ứng ngạc nhiên khi đọc để đánh giá xung đột B/D và tự kích hoạt.

1. Dùng playground để tinh chỉnh, sau đó khóa phiên bản cấu hình. Chạy đợt đo mới độc lập. Từng người thực hiện 30 lần mỗi động tác A, B, C trái, C phải, D theo thứ tự xáo trộn, chia 3 đợt 10 lần với ánh sáng và khoảng cách khác nhau. Tổng 300 lượt. Chỉ dẫn động tác là nhãn kỳ vọng. Nếu một người không thực hiện được một bên mắt, ghi rõ phần thiếu kiểm chứng.
2. Mỗi lượt chỉ tính lần đầu. Đúng nếu chốt đúng trong cửa sổ 2 giây kể từ khi bắt đầu thực hiện. Ghi riêng sai đáp án, không chốt và chốt muộn. Đo thời gian bằng mốc người quan sát đánh dấu lúc bắt đầu động tác và timestamp chốt, tách khỏi thời gian suy luận. Ghi rõ sai số quan sát.
3. Mỗi người dành thêm 30 phút không chủ động ra lệnh, chia đều cho đọc thầm bài khó, đọc thành tiếng và hành động tự nhiên gồm chớp mắt, cười nhẹ, chỉnh kính, quay đầu. Ghi từng lần tự chốt và số phút camera thực sự theo dõi. Playground tự trở về chờ nghỉ sau sự kiện.
4. Chơi trọn một bài thật ở môi trường thử. Kiểm tra chốt A–D đúng ID sau khi xáo đáp án, giữ xuyên câu, tự chuyển, thoát vào lại, hết giờ, điểm và lịch sử. Dùng Network kiểm tra chỉ gửi dữ liệu game. Thử lại chế độ vận động 1,5 giây và thao tác tay.
5. Lưu bảng tổng hợp theo phiên bản cấu hình, người thử ẩn danh, thiết bị, trình duyệt, điều kiện sáng, nhãn kỳ vọng, số đúng/sai/bỏ qua, P95 chốt, FPS, P95 xử lý, số tự chốt/phút theo dõi. Đối chiếu [ngưỡng nghiệm thu](plan.md). Tính P95 bằng mẫu thứ ceil(0,95 × N) sau khi sắp tăng dần. Báo P95 chốt trên lượt đúng kèm mẫu số, lỗi và lượt bỏ qua vẫn tính vào 30 lượt. Đo FPS và P95 xử lý từ lúc lấy frame đến khi UI nhận quyết định, dùng cùng đồng hồ main thread. Ghi riêng thời gian chờ tải ban đầu. Thiếu lượt, thiếu thời gian hoặc thiếu một bên mắt thì ghi chưa đủ bằng chứng.
