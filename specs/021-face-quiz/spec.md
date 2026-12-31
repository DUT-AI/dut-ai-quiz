# Quiz biểu cảm — phạm vi MVP

Face Quiz là game độc lập tại `features/face-quiz/`. Khi mở pilot, người chơi vào Bài tập → Game vui, chọn Quiz biểu cảm tại `/lessons/[slug]/fun/face-quiz`, bấm Play rồi cấp quyền camera. Sau khi camera sẵn sàng, người chơi đọc câu hỏi, giữ một động tác để chốt và xem kết quả từ máy chủ. Không yêu cầu làm mẫu, tạo hồ sơ hoặc chỉnh ngưỡng cá nhân.

| Biểu cảm | Hướng dẫn | Kết quả mong đợi |
|---|---|---|
| Cười rộng | Kéo hai khóe miệng sang bên | Chấp nhận cười lộ răng nếu điểm vượt trội |
| Há miệng | Há miệng hình O | Miệng mở rõ, khóe miệng thả lỏng |
| Nháy một mắt | Nhắm và giữ một mắt | Chấp nhận mắt trái hoặc phải, bỏ qua chớp hai mắt |
| Nhướng mày | Nâng cả hai lông mày lên | Miệng thả lỏng |

Mỗi câu gán ngẫu nhiên bốn biểu cảm vào bốn vị trí A/B/C/D, mỗi biểu cảm xuất hiện một lần. Hướng dẫn cạnh từng đáp án là nguồn để người chơi lựa chọn. Bản đồ chỉ đổi khi sang lượt mới hoặc chơi lại, giữ ổn định khi pause/resume hoặc chỉnh cấu hình.

- Hiện tiến độ ngay trên lựa chọn. Thả lỏng trước khi đầy sẽ hủy. Sau khi chốt, chỉ chấp nhận lệnh mới khi chuyển câu và đã quan sát mặt thả lỏng.
- Hình không rõ, tín hiệu xung đột, thiếu dữ liệu hoặc nhiều mặt phải hủy giữ. Khi camera lỗi, cho phép chơi bằng tay với cùng câu và đồng hồ.
- Trang Game vui cho phép chọn Quiz vận động tại `/lessons/[slug]/fun/motion-quiz` hoặc Quiz biểu cảm. Khi cờ pilot tắt, `/lessons/[slug]/fun` mở trực tiếp Quiz vận động và liên kết trực tiếp Face Quiz quay về trang này.
- Dùng chung phiên bài học, điểm và lịch sử với Game vui. Chỉ nhận câu có bốn ID hợp lệ theo hợp đồng hiện tại. Chế độ vận động tiếp tục dùng động tác ngẫu nhiên.
- Camera chỉ dùng tại trình duyệt. Không lưu ảnh, vector hay gửi chúng vào log. Hai người phát triển thử nghiệm một cấu hình chung. Không cần dataset hay huấn luyện.
- Mục tiêu phát hành thử và quy trình đo nằm trong [kế hoạch](plan.md) và [hướng dẫn kiểm thử](quickstart.md).
