# Dữ liệu và thuật toán nhận diện

## Quyền sở hữu dữ liệu

- `features/face-quiz/infrastructure` chuyển kết quả SDK thành FaceFrame theo `contracts/`. Domain nhận dữ liệu số thuần và cấu hình, độc lập với SDK, React và DOM.
- `features/face-quiz/application` giữ trạng thái nhận diện theo lượt. Bộ đếm chung trong `features/game/engine` chỉ nhận ID, timestamp và thời lượng. Cùng một bản đồ A–D cấp dữ liệu cho giao diện và controller.
- `features/game/application` sở hữu phiên, mốc bắt đầu câu và đáp án đang gửi. Face Quiz và Motion Quiz cùng dùng phiên người chơi theo bài học. Dữ liệu nhận diện được giải phóng khi chuyển trang.

## Trạng thái tạm trong tab

QuizTestState có expressionOrder chứa một hoán vị bốn biểu cảm theo vị trí đáp án. Mỗi câu mới hoặc chơi lại xáo một lần. Giữ bản đồ trong suốt lượt để hiển thị, tiến độ và chốt cùng option.id. Kết quả mỗi câu ghi expression để đối chiếu trong tổng kết.

Quiz Test local ở lần 4 có phase idle/answering/feedback/complete, paused, questionIndex, turnKey, remainingMs và danh sách answers. Mỗi answer chứa questionId, optionId hoặc null khi timeout, correct và elapsedMs. Đồng hồ dùng performance.now, tạm dừng giữ remainingMs và tiếp tục tạo deadline mới. turnKey gồm run và vị trí câu, đổi khi chơi lại hoặc chuyển câu. Điểm được tính từ số answer đúng, không lưu riêng để tránh lệch tổng. Câu mẫu và correctOptionId chỉ phục vụ bài thử local.

- Frame gồm mã lần mở camera, mã lượt, số thứ tự, thời điểm lấy frame, số mặt và các hệ số theo tên. Bỏ frame cũ hoặc trùng. Nếu thiếu hệ số cần thiết, giá trị không hữu hạn, số mặt khác 1 hoặc khoảng cách frame vượt 150 ms thì xóa EMA, tiến độ và chờ nghỉ lại.
- Một cấu hình chung gồm trọng số, ngưỡng vào/ra, thời gian giữ, độ chênh, khoảng nghỉ và phiên bản. Công cụ phát triển cho phép chỉnh, lưu trên trình duyệt và trao đổi qua JSON có phiên bản.
- Quyết định gồm bốn điểm từ 0 đến 1, ứng viên hoặc rỗng, lý do bỏ qua, tiến độ và sự kiện chốt một lần. Điểm thể hiện độ khớp, không phải xác suất.

## Công thức xuất phát để kiểm thử

Ánh xạ theo categoryName. Khởi tạo EMA bằng mẫu hợp lệ đầu tiên. Với dt tính bằng ms, dùng `alpha = 1 - 0.6^(dt / 33.33)` rồi cập nhật `ema += alpha × (x - ema)`. Lấy trung bình hai bên cho S = mouthSmile và Q = cheekSquint. Với D nhướng mày, I = browInnerUp và U = min(browOuterUpLeft, browOuterUpRight) để ưu tiên nâng cả hai bên. Giới hạn điểm dưới đây vào [0,1].

| Lệnh | Điểm | Vào / ra | Giữ |
|---|---|---|---|
| A | 0.85 S + 0.15 Q − 0.20 mouthPucker | 0.60 / 0.50 | 1000 ms |
| B | 0.90 jawOpen + 0.10 mouthFunnel − 0.55 S | 0.45 / 0.30 | 1000 ms |
| C | abs(eyeBlinkLeft − eyeBlinkRight) | 0.25 / 0.20 | 1000 ms |
| D — Nhướng mày | 0.50 I + 0.50 U | 0.60 / 0.50 | 1000 ms |

Công thức D là giả thuyết cho lần 2. Theo yêu cầu người dùng, ngưỡng D tăng lên 0,60/0,50, giữ 1000 ms. Khi nhướng mày đồng thời há miệng, áp dụng điều kiện xung đột B/D. Kiểm tra trường hợp nhướng một bên và nhướng mày tự nhiên khi ngạc nhiên để tinh chỉnh.

Lần 3 đặt ngưỡng A/B/C theo cấu hình người dùng đã thử thành công. Các trọng số tiếp tục theo công thức trên. Cấu hình lưu và tệp JSON có format face-quiz-recognition, version=1 và config đầy đủ. Khóa localStorage là face-quiz.recognition.v1. Đọc dữ liệu kiểu unknown, kiểm tra schema và giá trị trước khi thay controller. Nhập sai không thay đổi cấu hình hoặc bản lưu. Khi trình duyệt chặn ghi, áp dụng cấu hình trong bộ nhớ và hiện thông báo xuất JSON.

1. So sánh theo độ vượt ngưỡng vào `(điểm − ngưỡng vào) / (1 − ngưỡng vào)`, giữ cả phần âm. Bắt đầu khi điểm cao nhất đạt ngưỡng vào và dẫn ít nhất 0,15. Nếu hòa hoặc mơ hồ thì bỏ qua.
2. Khi giữ, tính riêng độ vượt của ứng viên theo ngưỡng ra, các đối thủ theo ngưỡng vào. Duy trì nếu đạt ngưỡng ra, vẫn dẫn ít nhất 0,15 và không có đối thủ đạt ngưỡng vào. Nếu có đối thủ đạt ngưỡng vào, chỉ tiếp tục khi cùng ứng viên vẫn thắng theo bước 1. Hủy khi không đạt các điều kiện trên. Chuyển động tác phải tính lại từ đầu. Ví dụ A ở 0,55 khi B/C/D bằng 0 có thể duy trì A nhưng không khởi tạo A.
3. Trạng thái chờ nghỉ → sẵn sàng → đang giữ → đã chốt. Nghỉ là cả bốn điểm dưới ngưỡng ra liên tục 300 ms với một mặt hợp lệ. Mơ hồ và mất mặt không được tính là nghỉ.
4. Tiến độ bằng thời gian từ frame bắt đầu đến frame hợp lệ mới nhất chia thời gian giữ, tối đa 1. Chỉ frame mới mới có thể chốt. Watchdog xóa UI sau 150 ms mất dữ liệu. Khóa sau chốt tới khi sang lượt mới. Bất kỳ lần tái kích hoạt camera nào cũng phải chờ nghỉ.

Ca kiểm tra bắt buộc cho EMA và ngưỡng giữ gồm A đang ở 0,55 rồi giảm dưới 0,50, B vượt ngưỡng khi A đang giữ, nháy mắt đồng thời cười và nhả động tác ngay trước lúc chốt. Nếu EMA còn dư làm chốt sau khi nhả, chặn sự kiện chốt bằng cách đối chiếu điểm thô của frame cuối với ngưỡng ra và đo lại tỷ lệ bỏ sót. Tất cả thông số đều là giả thuyết.
