# Quyết định kỹ thuật

| Quyết định | Cơ sở và phương án đã cân nhắc |
|---|---|
| Tách `features/face-quiz` và `features/motion-quiz` | Hướng dẫn, ánh xạ, model và vòng đời khác nhau. Tách route giúp mỗi game điều phối Play và tải đúng engine. Trang Game vui chỉ chọn game khi pilot bật. |
| Dùng chung hạ tầng theo chức năng | `lib/camera` và `lib/mediapipe` phục vụ hai engine. Tách kiểu CameraStatus cùng CameraManager để tránh phụ thuộc ngược. Bộ đếm giữ và phiên có ngữ nghĩa quiz thuộc `features/game`. |
| Cùng phiên bài học | Truy vấn active theo slug và API tạo phiên hiện có dùng lesson_slug. Tách giao diện vẫn dùng chung tiến độ. Đọc lại phiên khi mở game khác, chỉ tạo khi Play và active trả 404. Việc lưu đồng hồ xuyên lần tải trang cần thiết kế riêng. |
| Face Landmarker chạy trong Worker | Dự án đã có `@mediapipe/tasks-vision` 1.2.2 và `public/mediapipe/wasm`. Cần thêm model khuôn mặt và chứng minh Worker chạy với bản build Next thực. Nếu lỗi, thử CPU/WASM trong Worker rồi cho phép chơi tay. |
| Điểm có trọng số + EMA + hai ngưỡng | Bốn động tác có đặc trưng sẵn. Thứ tự if dễ thiên vị A/B, mô hình học thêm cần dữ liệu từ nhiều người. Đánh giá từng lớp và mức bỏ qua để tránh giảm chốt nhầm bằng cách từ chối mọi lệnh. |
| Cấu hình đã kiểm thử và khả năng tái lập | Lần 3 đặt ngưỡng A/B/C theo ảnh thông số người dùng đã thử thành công. Tự lưu cấu hình trên trình duyệt và xuất/nhập JSON có phiên bản để tái lập thử nghiệm. Kiểm tra schema đầy đủ và giới hạn giá trị trước khi thay controller. Cấu hình lỗi bị bỏ qua, trạng thái mặc định có thông báo rõ. |
| Phát hiện tối đa hai mặt | Khi chỉ lấy một mặt, ứng dụng không biết có người thứ hai. Với hai mặt phải đo lại chi phí và tự làm mượt khi có đúng một mặt. |
| Biểu cảm D là nhướng mày | Dùng browInnerUp, browOuterUpLeft và browOuterUpRight để đánh giá động tác nâng cả hai lông mày. Thử riêng nhướng một bên và nhướng mày kèm há miệng để kiểm tra xung đột B/D. |
| Trạng thái nghỉ dùng chung | Chỉ quan sát khoảng thả lỏng, không học baseline. Nhướng mày tự nhiên khi ngạc nhiên có thể giống lệnh D. Đo khi đọc câu hỏi trước khi cho phép gửi thật. |

Các liên kết mã nguồn dưới đây chỉ vị trí trước khi tách. Tham chiếu [Face Landmarker Web](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker?tab=Web), [camera hiện có](../../apps/web/features/motion-quiz/application/motion-camera-session.ts), [hợp đồng phiên](../../apps/web/features/motion-quiz/application/motion-game-session.ts) và [bộ đếm giữ](../../apps/web/features/motion-quiz/engine/hold-detector.ts).
