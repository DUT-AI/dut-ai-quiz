# Hợp đồng giữa camera, UI và phiên chơi

## Quiz Test local đã triển khai ở lần 4

Playground có useQuizTest với QuizTestSession local. Recognition phát expression và capturedAt. Adapter ánh xạ vị trí A–D sang option.id rồi gọi answer(turnKey, optionId, capturedAt). Phiên local chặn thao tác khi chưa bắt đầu, đang tạm dừng hoặc đã chốt. capturedAt phải từ lúc bắt đầu câu/tiếp tục trở đi. Callback ở đúng hạn hoặc sau hạn quy về timeout. Mỗi lượt có run và questionIndex trong turnKey. Khi start/restart/next/resume, bộ nhận diện reset và yêu cầu thả lỏng, bỏ frame chụp trước reset.

Mỗi lần begin tạo một expressionOrder bằng Fisher–Yates, chứa đủ bốn biểu cảm duy nhất. Giao diện và answerExpression cùng dùng bản đồ này. Vị trí của biểu cảm trong expressionOrder tương ứng vị trí option trong options của câu hỏi. Tick, pause/resume, cấu hình mới và màn feedback giữ cùng bản đồ. Turn mới có turnKey mới và xáo một lần. Nhãn biểu cảm trong bảng điểm, cấu hình và lịch sử chỉ dùng tên, các chữ A/B/C/D thuộc vị trí đáp án. Mỗi answer lưu biểu cảm đã dùng, hoặc null khi timeout.

Tám câu local có thời gian 30 giây/câu, đúng +1, sai hoặc timeout +0. Phản hồi 2 giây rồi chuyển bằng next(turnKey), cùng một cổng với nút chuyển tay. Khi đổi tab hoặc camera dừng, phiên tạm dừng và hủy lịch chuyển, thời gian còn lại được giữ. Trở lại phải bấm Tiếp tục. Kết quả thử chỉ lưu trong bộ nhớ. Phần tích hợp API và route bên dưới thuộc lần 5–6.

Trang `/lessons/[slug]/fun/face-quiz` dùng giao diện từ `features/face-quiz`. Hook useFaceQuiz nhận phiên qua useQuizGameSession của `features/game`. Camera và Worker thuộc vòng đời của trang này.

## Camera và Worker

- Trang chọn game chỉ điều hướng. Route face lấy slug, lessonId và tên bài từ useLessonContext, gắn FaceQuizContainer theo lessonId. Khi cờ tắt, chuyển về trang Game vui trước khi mount. Khi người chơi bấm Play, useFaceQuiz mở bước chuẩn bị, xin quyền, tải model và chờ frame hợp lệ có đúng một mặt. Bỏ các frame chuẩn bị khi tính thời gian giữ.
- Khi chuẩn bị xong chỉ gọi quiz.play() một lần cho lượt mở đó, kể cả khi nhiều frame về liên tiếp. Chỉ đọc phiên active trước thời điểm này. Nếu đang ở result thì tiếp tục màn kết quả, complete chỉ chơi lại khi bấm restart, error đi qua retry. Chơi lại bằng mặt cũng chuẩn bị camera trước restart. Hủy chuẩn bị giải phóng camera, không khởi tạo phiên. Chọn chơi tay gọi play nếu cần. Nếu câu đã chạy, thời gian chuẩn bị vẫn tính vào câu đó theo startedAt.
- Main thread gửi init, frame hoặc dispose. Frame chuyển quyền sở hữu ImageBitmap kèm generation, turnKey, seq, capturedAtMs. Worker trả ready, result hoặc error cùng các mã tương ứng. Dùng cùng trục thời gian main thread để tính tuổi frame. Bỏ qua kết quả sai mã, hết hạn hoặc đến ngược thứ tự.
- Chỉ một frame đang xử lý. Đóng bitmap cả khi lỗi. Khi hủy, đổi chế độ hoặc thoát, tăng generation, dừng scheduler, đóng model, Worker, track và gỡ srcObject. Giải phóng cả stream trả về sau khi đã hủy.
- Ẩn tab, pagehide hoặc mất camera hủy giữ, hủy lịch chuyển câu và giải phóng tài nguyên như khi thoát. Khi trở lại kiểm tra thời hạn câu trước khi nhận lệnh, cho phép bật lại camera hoặc chơi tay. Lỗi quyền, thiếu thiết bị, lỗi tải model hoặc Worker phải hiển thị cách thử lại và chơi tay. Khi chưa thấy đúng một mặt, luôn có nút hủy.

## Chuyển game

Khi đổi route, hủy lịch Next, khóa nguồn nhập cũ, dispose camera và phiên cục bộ. Mở game đích đọc lại active theo slug. Nếu đang gửi, chờ hoàn tất trước khi điều hướng từ nút trong game. Nếu rời bằng Back hoặc tải lại, đối chiếu server khi mở lại, bỏ qua phản hồi cũ và không tự gửi lại. Chỉ 404 từ truy vấn active cho phép tạo phiên khi Play. Lỗi mạng hoặc xác thực cần hiển thị cách thử lại.

## UI và phiên

- Face Quiz dùng một bảng ánh xạ vị trí A/B/C/D tới option.id dùng cho hiển thị và nhận diện. Preview phản chiếu không đổi ID. Hướng dẫn pose, bộ chọn ngẫu nhiên và skeleton thuộc riêng Motion Quiz.
- turnKey ghép session.id, question.id, questionIndex và phiên bản ánh xạ. Vô hiệu hóa mọi tín hiệu cũ khi đổi câu, restart, đổi chế độ hoặc unmount.
- Chỉ chốt khi đang Play, camera chạy, phase ready, startedAt có giá trị, đúng lượt và còn thời gian. Tại QuizGameSession.submit dùng cùng một giá trị now để tính elapsed và kiểm tra hạn cho mọi nguồn nhập. Khi elapsed ≥ time_limit, quy về option_id rỗng trước khi lưu pending vì timer UI chỉ tick mỗi 250 ms. Retry giữ thời gian và lựa chọn gốc. Backend kiểm tra time_response do client gửi. Cam kết giữ mốc startedAt chỉ trong cùng instance, tải lại toàn trang tạo instance mới.
- Dùng instance.submit(optionId), khóa busy của QuizGameSession và PATCH /api/v1/game/sessions/{id}/answers hiện có. Khi camera chạy khóa nút chọn tay. Khi tắt camera xóa ứng viên, cho chọn tay. Câu sai cấu trúc dùng lỗi hiện có.
- Nếu mất phản hồi, giữ payload và retry qua phiên hiện có để đối chiếu với server trước khi gửi lại. Không kích hoạt nhận diện trong submitting, result, error hay complete.
- Khi phase result và camera face còn hoạt động, hiển thị phản hồi rồi gọi quiz.next() đúng một lần sau 2 giây. Hủy hẹn giờ nếu rời Play, tab ẩn, bấm Next, đổi lượt hoặc chuyển chế độ. Nếu game over, next dẫn đến complete và đóng camera. Không bỏ qua câu hỏi khi chưa có kết quả.
