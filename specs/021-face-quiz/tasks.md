# Tiến độ Face Quiz theo lần thực hiện

## Lần 1 — Camera và Playground

- [x] Cố định LF cho SDK MediaPipe, xác minh lại 62 bài kiểm thử Motion Quiz.
- [x] Đồng bộ dependencies theo package-lock để dùng đúng môi trường.
- [x] Thêm model Face Landmarker v1 cùng nguồn và SHA-256, test byte gốc.
- [x] Chạy Face Landmarker VIDEO trong Worker, dùng CPU/WASM và tối đa hai mặt.
- [x] Một frame đang xử lý, giải phóng bitmap, giới hạn 30 FPS, bỏ hệ số khi có nhiều mặt.
- [x] Một trang development /dev/face-quiz gồm Recognition và Quiz Test.
- [x] Camera dùng chung giữa hai tab, hệ số theo tên, Raw Blendshapes và đo hiệu năng.
- [x] Xử lý hủy khi quyền camera đến muộn, lỗi Worker, quá thời gian, ẩn tab và thoát.
- [x] Hai bài test trình duyệt trên Chrome với camera giả đã đạt.
- [x] TypeScript và lint phạm vi mã mới đã đạt.
- [ ] Người dùng kiểm thử khuôn mặt thật, một mặt và nhiều mặt, ánh sáng và dữ liệu 52 kênh.

Tại bước prototype, hook useFaceCamera sở hữu vòng đời video và Worker trong feature riêng. Việc tách CameraManager và kiểu camera dùng chung thực hiện khi cần kết nối hai game ở lần 5, để mỗi đợt refactor có kiểm thử tương thích. Mã nguồn engine và trang đều tại apps/web/features/face-quiz. Hướng dẫn chạy nằm trong README của feature.

## Các lần tiếp theo

- [x] Lần 2 — Bộ phân loại, EMA, hysteresis, giữ biểu cảm và chỉnh tham số.
- [x] Kiểm tra thuật toán tại 15/20/30 FPS, thả sớm, xung đột B/D, nháy hai mắt, dữ liệu lỗi, khóa sau chốt và nghỉ để thử tiếp.
- [x] Kiểm thử trình duyệt xác nhận một lần, đổi tab/cấu hình và mất tín hiệu.
- [x] Người dùng kiểm thử bốn biểu cảm trên webcam thật, điều chỉnh B/C và báo thử thành công.
- [x] Lần 3 — Đặt mặc định theo bộ thông số đã thử, lưu trên trình duyệt, nhập và xuất cấu hình JSON.
- [x] Kiểm tra schema, phiên bản, kiểu, giới hạn giá trị và kích thước tệp trước khi áp dụng.
- [x] Kiểm tra khôi phục sau reload, nhập lỗi giữ bản cũ và trình duyệt chặn lưu.
- [x] Lần 4 — Quiz Test local gồm 8 câu mẫu, chấm điểm, phản hồi 2 giây, tự chuyển câu và tổng kết.
- [x] Tạm dừng/tiếp tục/chơi lại, tạm dừng khi đổi tab hoặc camera dừng, Debug Panel.
- [x] Dùng chung cấu hình, chờ thả lỏng sau đổi lượt, từ chối xác nhận trùng và frame cũ.
- [x] Kiểm thử phiên local với thời điểm sát hạn, pause/resume, turnKey cũ và đủ bốn vị trí đáp án.
- [ ] Người dùng chơi thử Quiz Test trên webcam thật, ghi nhận chốt sai và tự kích hoạt trong lúc đọc.
- [x] Xáo biểu cảm cho mỗi câu Quiz Test, mỗi biểu cảm đúng một vị trí. Dùng chung bản đồ cho hướng dẫn và chốt đáp án, giữ ổn định khi tạm dừng.
- [x] Kiểm thử 24 hoán vị và ánh xạ biểu cảm sang ID đáp án, chặn sự kiện lượt cũ.
- [ ] Lần 5 — Tích hợp phiên thật, API và Game Hub, quyết định sau.
- [ ] Lần 6 — Giao diện chính thức, tối ưu và nghiệm thu, quyết định sau.
