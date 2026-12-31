# Face Quiz Playground

Lần 4 hoàn thiện tab Quiz Test với bộ nhận diện và cấu hình dùng chung với Recognition.

Chạy `npm run dev` từ apps/web, mở http://localhost:3000/dev/face-quiz rồi bấm Bật camera. Dùng localhost hoặc HTTPS. Trang chỉ mở trong development.

Thả lỏng tối thiểu 300 ms trước khi thực hiện động tác. Cả bốn biểu cảm đều cần giữ 1000 ms (1 giây) từ lúc bắt đầu nhận diện hợp lệ. Có cười rộng, há miệng với khóe miệng thả lỏng, nhắm một mắt và nâng cả hai lông mày. Mỗi câu Quiz Test xáo bốn biểu cảm vào A/B/C/D, hãy đọc hướng dẫn ngay cạnh đáp án.

| Biểu cảm | Ngưỡng vào | Ngưỡng ra | Giữ |
|---|---|---|---|
| Cười rộng | 0,60 | 0,50 | 1000 ms |
| Há miệng | 0,45 | 0,30 | 1000 ms |
| Nháy một mắt | 0,25 | 0,20 | 1000 ms |
| Nhướng mày | 0,60 | 0,50 | 1000 ms |

EMA 0,4, chênh lệch 0,15, thả lỏng 300 ms và gián đoạn tối đa 150 ms. Người dùng đã báo thử thành công trên webcam của mình với các ngưỡng này. Trọng số dùng công thức hiện có, cần đo thêm trên người và điều kiện khác để đánh giá khả năng tổng quát hóa.

Theo dõi điểm bốn lệnh, tiến độ và lý do hủy. Sau xác nhận, phải thả lỏng trước lần thử tiếp. Lịch sử giữ 20 lần xác nhận gần nhất trong bộ nhớ. Điểm quy tắc nằm trong [0,1], không phải xác suất.

Mở Cấu hình nhận diện để chỉnh ngưỡng vào/ra, thời gian giữ, EMA, chênh lệch và trọng số. Ngưỡng ra phải thấp hơn ngưỡng vào. Cấu hình lỗi bị từ chối và có thông báo. Mọi thay đổi hủy tiến độ, yêu cầu thả lỏng. Khôi phục mặc định trả về bảng trên và lưu lại. Lịch sử xác nhận chỉ giữ trong bộ nhớ.

Cấu hình hợp lệ tự lưu vào localStorage với khóa face-quiz.recognition.v1 và được khôi phục khi tải lại trang trên cùng trình duyệt, cùng origin. Trình duyệt bị chặn lưu sẽ có thông báo, cấu hình vẫn áp dụng trong lần mở trang. Dữ liệu lưu chỉ gồm thông số nhận diện. Tệp đã lưu sai định dạng sẽ được bỏ qua và dùng mặc định.

Mặc định D đã tăng lên 0,60/0,50. Bản lưu cũ trước cập nhật ngưỡng D có đúng cặp 0,45/0,35 sẽ được nâng cấp một lần khi mở trang. Các bản lưu trước revision 3 được cập nhật thời gian giữ của cả bốn động tác thành 1000 ms một lần. Những chỉnh sửa sau đó được lưu theo lựa chọn mới. Tệp JSON được nhập thủ công áp dụng đúng giá trị trong tệp. Metadata defaultRevision=3 đánh dấu cấu hình đã xử lý cập nhật này.

Bấm **Xuất cấu hình JSON** để tải face-quiz-recognition-v1.json chứa format, version=1 và config. Bấm **Nhập cấu hình JSON** rồi chọn tệp đó để khôi phục. Kiểm tra toàn bộ trường, phiên bản và giới hạn trước khi áp dụng. Tệp tối đa 64 KB. Nhập lỗi giữ nguyên cấu hình đang dùng và bản lưu. Cấu hình nhập thành công được tự lưu, hủy tiến độ và yêu cầu thả lỏng. Xuất JSON cũng là cách mang cấu hình sang trình duyệt hoặc máy khác.

EMA được tính theo khoảng thời gian frame. Các kênh bắt buộc phải hợp lệ. Frame cũ không cộng tiến độ, dữ liệu trễ hoặc gián đoạn quá maxGapMs xóa tiến độ và yêu cầu nghỉ lại. Khi nhả động tác, điểm thô dưới ngưỡng ra hủy giữ ngay để tránh chốt do dư EMA. Khi hai lệnh có điểm gần nhau, không bắt đầu giữ. Cần kiểm thử kỹ B/D khi nhướng mày kèm há miệng.

Một Worker chạy Face Landmarker CPU/WASM với numFaces=2. Khi có nhiều mặt, xóa hệ số để tránh trộn dữ liệu. Chỉ chuyển frame mới, tối đa một frame đang xử lý và 30 frame/giây. FPS đo kết quả xử lý, độ trễ frame gồm truyền qua Worker. Bộ nhận diện nhận mỗi kết quả Worker trước khi bảng Raw Blendshapes cập nhật theo giới hạn 10 lần/giây.

Hai tab dùng chung camera và cấu hình. Chuyển tab xóa tiến độ và tạm dừng bài Quiz Test. Khi trở lại Quiz Test, bấm Tiếp tục, thả lỏng rồi chọn. Recognition vẫn hoạt động để chỉnh cấu hình trong khi bài thử đang tạm dừng. Khi ẩn tab trình duyệt, rời trang, hủy hoặc tắt camera, stream và Worker được giải phóng. Dữ liệu khuôn mặt chỉ nằm trong bộ nhớ tab. Model và WASM tải từ public/mediapipe cùng origin.

## Chơi thử bằng biểu cảm

1. Bật camera, chuyển sang Quiz Test và bấm Bắt đầu Quiz Test.
2. Thả lỏng đến thông báo sẵn sàng. Thực hiện đúng emoji cạnh đáp án muốn chọn, gồm 😄 cười rộng, 😮 há miệng, 😉 nháy một mắt và 🤨 nhướng mày. Di chuột lên emoji để xem tên động tác, trình đọc màn hình cũng đọc được tên. Mỗi câu xáo một lần, mỗi biểu cảm xuất hiện đúng một lần. Việc gán giữ nguyên khi tạm dừng, đổi tab, chỉnh cấu hình hoặc trong màn kết quả. Sang câu hoặc chơi lại sẽ xáo cho lượt mới.
3. Đáp án đang chọn có viền và tiến độ riêng. Chốt đủ thời gian sẽ khóa câu, hiện lựa chọn và đáp án đúng, sau 2 giây chuyển tiếp. Có thể bấm Câu tiếp theo hoặc Xem tổng kết để chuyển ngay. Giữ xuyên câu phải thả lỏng trước khi chọn lại.
4. Có 8 câu mẫu, mỗi vị trí A/B/C/D đúng hai lần, mỗi câu 30 giây. Đúng được 1 điểm. Sai hoặc hết giờ được 0 điểm. Đồng hồ bao gồm lúc đọc và giữ biểu cảm.
5. Tạm dừng giữ nguyên thời gian còn lại. Tiếp tục yêu cầu camera đang chạy và phải thả lỏng. Chuyển tab, tắt camera, ẩn tab trình duyệt hoặc lỗi camera sẽ tạm dừng bài thử và hủy lịch chuyển câu. Lúc đang phản hồi, tiếp tục sẽ đợi lại đủ 2 giây trước khi chuyển.
6. Khi vẫn bật camera nhưng mặt rời khung hình hoặc nhiều mặt xuất hiện, chỉ tiến độ giữ bị hủy, đồng hồ tiếp tục. Bấm Tạm dừng nếu muốn dừng thời gian.
7. Kết thúc có tổng điểm, lựa chọn và đáp án từng câu, cùng thời gian trả lời đã trừ khoảng tạm dừng. Chơi lại xóa kết quả lượt thử và bắt đầu câu 1. Tải lại trang xóa bài thử và lịch sử, cấu hình vẫn được lưu.

Hiện Debug Panel để xem điểm và lịch sử khi chơi. Có thể trở lại Recognition để chỉnh tham số rồi sang Quiz Test tiếp tục câu hiện tại. Kết quả chỉ lưu trong bộ nhớ trang. Bài thử dùng dữ liệu local, các yêu cầu lưu game và điểm chính thức thuộc bước tích hợp sau.

## Ranh giới để tích hợp sau

useFaceRecognition phát xác nhận gồm expression và capturedAt. QuizTestSession xáo Fisher–Yates một lần trong begin và giữ expressionOrder theo lượt. Giao diện lấy cùng expressionOrder để hiển thị, highlight và tiến độ. useQuizTest gọi answerExpression, phiên tra vị trí biểu cảm để lấy option.id tương ứng. Mỗi kết quả lưu biểu cảm đã dùng để xem lại trong tổng kết. QuizTestSession kiểm tra turnKey, thời điểm bắt đầu/tiếp tục và khóa chốt theo trạng thái. Khi hết hạn, câu được ghi timeout một lần dù callback biểu cảm và tick đến cùng lúc. Frame được chụp trước reset hoặc trước lượt mới bị bỏ qua.

Chạy `npm run test:face` để kiểm tra thuật toán và phiên local bằng đồng hồ giả lập. Với dev server đang chạy, chạy `npm run test:face:browser`. Cấu hình dùng Chrome cài trên máy và camera giả. Test trình duyệt nhận diện và quiz dùng đầu ra Worker giả lập, các test camera vẫn tải model thật. Chất lượng nhận diện trên người thật cần người dùng đánh giá bằng webcam.

Recognition và Quiz Test thuộc một trang. Sau lần 4, người dùng kiểm thử trải nghiệm trả lời rồi quyết định việc tích hợp phiên game và giao diện chính thức.
