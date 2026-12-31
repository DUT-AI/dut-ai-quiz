# Kế hoạch triển khai Quiz biểu cảm

Nhánh `feat/face-quiz` · [Phạm vi](spec.md) · [Quyết định kỹ thuật](research.md) · [Thuật toán](data-model.md) · [Hợp đồng](contracts/face-input.md) · [Kiểm thử](quickstart.md)

## Phạm vi và nhân lực

### Thứ tự thực hiện đã thống nhất

Thực hiện theo từng lần do người dùng yêu cầu. Trang `/dev/face-quiz` có hai tab Recognition và Quiz Test dùng chung camera và cấu hình.

| Lần | Sản phẩm kiểm tra được |
|---|---|
| 1 | Camera, Face Landmarker Worker, Raw Blendshapes và FPS. Quiz Test hiển thị chờ triển khai. |
| 2 | Phân loại bốn biểu cảm, EMA, hysteresis, giữ và cấu hình trực tiếp trong Recognition. |
| 3 | Tinh chỉnh theo phản hồi, nhập và xuất cấu hình. |
| 4 | Quiz Test với câu hỏi mẫu local, chấm điểm, tạm dừng, chuyển câu và tổng kết. |
| 5 | Tích hợp hệ thống Quiz thật, phiên, API và điều hướng. Quyết định sau. |
| 6 | Giao diện game chính thức và nghiệm thu phát hành. Quyết định sau. |

Hai tab giữ camera khi chuyển qua lại, xóa tiến độ giữ và yêu cầu thả lỏng trước khi tiếp tục. Quiz local tạm dừng khi sang Recognition. Các bước tách phiên dùng chung và Game Hub ở lịch ngày bên dưới được thực hiện từ lần 5. Lịch dưới đây là ước lượng tổng thể, các lần thực hiện có điểm dừng để người dùng kiểm tra.

Xây dựng **Face Quiz** tại `apps/web/features/face-quiz/`, song song với `motion-quiz/`. Trang Game vui là nơi chọn game. Đích đầu tiên là Chrome/Edge desktop, webcam 640×480, thiết bị thực của hai người. Dự kiến 9–11 ngày làm việc nếu hai người cùng lập trình và thử nghiệm. Đã cộng một ngày cho việc tách phiên dùng chung, routing và kiểm thử hồi quy. Đây là ước lượng cho pilot, có thể kéo dài khi D hoặc A/B chưa đạt. Nếu chỉ một người lập trình, dự trù 13–16 ngày công và hai buổi kiểm thử chung.

Luồng chính đi từ camera tới Face Landmarker trong Worker, sau đó tới EMA, bốn điểm động tác, chọn ứng viên, bộ đếm giữ và `QuizGameSession.submit`. Dữ liệu khuôn mặt tồn tại trong bộ nhớ của tab. Máy chủ quản lý phiên, thời gian hợp lệ, kết quả và điểm. MVP dùng chung bảng điểm với phiên bài học.

## Kết quả rà soát trước triển khai · 31/12/2026

**Có thể bắt đầu kiểm chứng kỹ thuật. Chưa đủ căn cứ để bật trả lời tự động trong trận thật.** Ước lượng 9–11 ngày giả định các mốc dưới đây đạt ngay lần đầu.

1. **Mốc ban đầu.** Trên Windows, `npm run test:motion` đạt 60/62. Hai tệp JS của MediaPipe bị đổi LF thành CRLF khi checkout. Đã đối chiếu trong bộ nhớ, sau khi trả về LF cả kích thước và SHA-256 đều khớp [ASSETS.md](../../apps/web/public/mediapipe/ASSETS.md). Ngày 1 cần cố định LF riêng cho `apps/web/public/mediapipe/wasm/*.js`, khôi phục đúng byte gốc và chạy lại 62 ca. Giữ nguyên giá trị checksum chuẩn.
2. **Mốc kỹ thuật.** SDK cài sẵn có FaceLandmarker, kho hiện chỉ chứa model pose. Bổ sung model face có phiên bản, cập nhật ASSETS.md và danh mục kiểm tra tài nguyên. Thử Worker bằng trang thử tạm trong build kiểm chứng cục bộ trước khi làm UI. Đo với `runningMode: VIDEO`, `numFaces: 2`, `outputFaceBlendshapes: true`. Kiểm tra 0/1/2 mặt, thao tác đóng lúc đang tải và đo cả chi phí chuyển frame. Nếu Worker lỗi trên build, xử lý tương thích trước khi tích hợp.
3. **Mốc tích hợp.** Áp dụng [trình tự chuẩn bị camera](contracts/face-input.md) và qua thử nghiệm ngày 5. Chạy bài có đúng bốn lựa chọn trên môi trường thử. README từng ghi nhận thiếu quyền ghi đáp án ở DB dev, cần xác minh lại bằng tài khoản thử. Lỗi môi trường không cản kiểm thử playground.
4. **Mốc phát hành.** Dùng build có cờ bật trong môi trường thử để chạy trọn phiên, sau đó kiểm tra bản mặc định tắt. Chỉ mở pilot khi có bảng đo đủ cả hai người, đạt các ngưỡng và không có lỗi hồi quy.

## Kế hoạch theo ngày

| Ngày | Người 1 — camera và nhận diện | Người 2 — trải nghiệm và kiểm thử | Điều kiện hoàn thành |
|---|---|---|---|
| 1 | Kiểm tra WASM, nguồn, phiên bản, checksum và điều khoản model. Chạy thử Face Landmarker VIDEO trong Worker trên dev và production build. | Chạy bộ test Motion Quiz làm mốc. Kiểm tra đăng nhập, bài học bốn lựa chọn, lưu đáp án ở môi trường dev, chuẩn bị tình huống lỗi. | Đọc được đúng tên hệ số, ghi FPS và độ trễ ban đầu trên hai máy. Xác nhận luồng game hiện tại hoạt động. |
| 2 | Chuyển CameraManager, kiểu camera và waitForCameraVideo sang lib/camera kèm test. Chờ video sẵn sàng. Chuyển frame có timestamp, tối đa một frame đang xử lý, giải phóng khi dừng. | Tạo playground chỉ ở dev, camera xem trước, trạng thái mặt, danh sách 52 hệ số có thể thu gọn, FPS, độ trễ và reset. | Vào/ra 10 lần, kể cả lúc đang xin quyền. Không còn track hoặc Worker thừa, playground không tạo phiên. |
| 3 | Viết test trước cho A/B, C hai bên, D, neutral và dữ liệu lỗi. Cài scoring, EMA, chuẩn hóa điểm, loại xung đột. | Hiện bốn thanh điểm, lý do bỏ qua, chỉnh cấu hình tạm, khôi phục mặc định. Kiểm tra ảnh gương chỉ ảnh hưởng preview. | Các mẫu số cố định cho đúng quyết định và có thể giải thích lý do bỏ qua. |
| 4 | Tách hold-detector dùng chung kèm test. Tích hợp hysteresis, nghỉ, mất tracking và khóa một lần. | Mô phỏng câu hỏi, vòng giữ, phản hồi hủy, chuyển câu. Test nhiều FPS và frame cũ. | Một lần giữ tạo tối đa một sự kiện. Giữ qua hai câu không tạo lần thứ hai. |
| 5 | Cùng chạy thử 10 lần mỗi động tác mỗi người, chú trọng cười mở miệng, chớp mắt, nhướng mày khi ngạc nhiên và nhướng mày kèm há miệng. | Mỗi người đọc 10 phút, ghi nhầm lẫn và thời gian. Chỉnh từng nhóm tham số rồi đóng băng cấu hình dùng chung. | Chỉ sang tích hợp khi mỗi bên thực hiện được các lệnh, tối thiểu 9/10 đúng từng động tác mỗi người và không tự chốt trong phần đọc thử. Nếu trượt, lặp ngày 3–5 cho lỗi cụ thể. |
| 6 | Tách phiên, gateway, hook, truy vấn và đồng hồ sang features/game. Chuyển Motion Quiz sang dùng chúng trước. | Tạo trang chọn game và hai route con, kiểm tra cờ phát hành, tab bài học và truy cập trực tiếp. | Motion Quiz qua test với API cũ. Trang chọn game không xin camera hoặc tạo phiên. |
| 7 | Nối engine khuôn mặt vào vòng đời camera. Xóa trạng thái cũ khi đổi chế độ, ẩn tab, mất camera hoặc đổi câu. | Xây dựng FaceQuizContainer, bước chuẩn bị camera, hướng dẫn A–D, tiến độ trên đáp án và thao tác chuyển sang chơi tay. | Chỉ một engine chạy. Thứ tự hiển thị và ID được gửi khớp cả sau khi đổi thứ tự đáp án. |
| 8 | Kiểm tra đồng thời giữa giữ, timeout, phản hồi muộn và retry. | Gắn luồng kết quả, tự chuyển sau 2 giây khi còn chơi bằng mặt, hủy lịch khi bấm Next, lỗi hoặc thoát. | Hoàn thành một trận bằng mặt sau Play, kiểm tra số lần PATCH, điểm và lịch sử. |
| 9 | Đo hiệu năng và dọn tài nguyên trên bản build. | Chạy hồi quy camera, vận động, thủ công, mất mạng, tiếp tục phiên và đếm giờ. | Không có lỗi gửi trùng, reset thời gian, camera treo hay mất lượt do đổi chế độ. |
| 10–11 | Hai người chạy nghiệm thu độc lập với cấu hình đã khóa. | Tổng hợp kết quả theo người, máy, ánh sáng và từng lệnh. Quyết định mở pilot hoặc quay lại playground. | Đạt tất cả ngưỡng dưới đây trước khi mở cho nhóm dùng thử. |

## Cấu trúc đích trong apps/web

```text
features/
├── face-quiz/
│   ├── domain/
│   │   ├── classification/     # Điểm A–D và lựa chọn ứng viên
│   │   ├── processing/         # EMA, xung đột, hysteresis
│   │   └── gesture/            # Trạng thái và ánh xạ lựa chọn
│   ├── application/            # face-controller, face-camera-session
│   ├── infrastructure/
│   │   ├── mediapipe/          # Face Landmarker, đọc blendshape theo tên
│   │   └── workers/            # face-tracking.worker, face-worker-client
│   ├── contracts/              # FaceEngine, FaceFrame, WorkerMessage
│   ├── config/                 # recognition, gesture, mediapipe
│   ├── hooks/                  # use-face-camera, use-face-controller, use-face-quiz
│   ├── components/             # FaceQuizContainer, video, hướng dẫn, tiến độ
│   ├── playground/             # Công cụ đo và tinh chỉnh ở dev
│   ├── tests/                  # Kiểm thử trình duyệt
│   └── index.ts                # Điểm vào giao diện game
├── motion-quiz/                # Pose, skeleton, ánh xạ ngẫu nhiên, giao diện vận động
└── game/                       # API, DTO và nghiệp vụ phiên dùng chung
lib/
├── camera/                     # CameraManager, CameraStatus, waitForCameraVideo
└── mediapipe/                  # Danh mục tài nguyên và nạp WASM dùng chung
public/mediapipe/               # models/, wasm/, ASSETS.md
```

### Ranh giới và thứ tự chuyển đổi

1. Viết test bảo toàn hành vi trước mỗi lần di chuyển. Chỉ tách phần có hai nơi sử dụng. Chuyển import và test trong cùng thay đổi. Hai game không import nhau, kể cả kiểu dữ liệu. Thư viện trong lib không phụ thuộc features.
2. CameraManager nhận constraints tùy chọn. Face yêu cầu 640×480, pose mặc định 1280×720. Ghi kích thước thực tế và tải riêng model theo game. Giữ vòng đời FaceCameraSession tách khỏi PoseEngine. Playground dùng cùng controller với Face Quiz và không gọi API phiên.
3. Đưa bộ đếm giữ thuần TypeScript vào `features/game/engine/hold-detector.ts`. Giữ mặc định 1.500 ms cho vận động, cho phép Face Quiz chọn thời lượng theo ứng viên. Chỉ face sở hữu thời gian nghỉ và điểm A–D.
4. Sau Gate 2, chuyển logic từ `motion-quiz/application/motion-game-session.ts` sang `features/game/application/quiz-game-session.ts`, cùng kiểu gateway, hook `useQuizGameSession`, truy vấn active/by-id và đồng hồ. Tái dùng mutation, DTO và cache key của game. Một instance cho game đang mở. Arena tiếp tục dùng luồng lượt hiện có. Không nhân đôi xử lý submit, timeout hay retry.
5. Route chỉ lấy lesson context và gắn giao diện qua điểm vào của từng feature. Dùng `useFaceQuiz` điều phối face. Đặt test đơn vị cạnh module và chuyển test của mã dùng chung cùng mã nguồn. Chi tiết phạm vi chạy test ở [quickstart](quickstart.md).

## Điều hướng và tương thích

| Đường dẫn | Hành vi |
|---|---|
| `/lessons/[slug]/fun` | Cờ bật hiển thị hai lựa chọn. Cờ tắt mở trực tiếp Motion Quiz như hiện tại. |
| `/lessons/[slug]/fun/motion-quiz` | Gắn MotionQuizPreview với bài học hiện tại. Giữ cả điểm vào /motion-preview. |
| `/lessons/[slug]/fun/face-quiz` | Gắn FaceQuizContainer khi được bật. Khi tắt chuyển về /fun trước khi khởi tạo camera hay phiên. |
| `/dev/face-quiz` | Chỉ phục vụ development. Tải trực tiếp playground từ module riêng. |

Đặt các trang bài học dưới `app/(root)/lessons/[slug]/(tabs)/fun/`. Giữ tab Game vui được chọn trên cả hai route con. Dùng lessonId làm key khi đổi bài. Khi rời game hủy tài nguyên cục bộ, giữ phiên phía máy chủ theo người dùng và bài học. Đổi URL không tạo phiên chơi riêng cho mỗi game.

## Tiêu chí mở pilot

| Chỉ số | Mục tiêu | Nếu chưa đạt |
|---|---|---|
| Chọn đúng ngay lần đầu | Mỗi người ≥29/30 cho A, B, C trái, C phải và D | Xem ma trận nhầm, xử lý riêng A/B hoặc C. Tính cả lần bị bỏ qua. |
| Tự chốt khi chưa chủ động | Tối đa 1 lần trên 60 phút cộng dồn và không quá 1 lần mỗi người trong 30 phút | Xác định tình huống. Nếu D lặp lại, thử kéo dài giữ hoặc thử nhả để chốt trong playground, đánh giá lại trước khi đổi trải nghiệm. |
| Tốc độ trên từng máy | ≥20 kết quả/giây trung bình, P95 từ lúc nhận frame đến quyết định ≤50 ms, P95 từ bắt đầu động tác đến chốt ≤1,2 giây | Đo tách chuyển frame, inference và UI. Giảm độ phân giải hoặc tần suất vẽ trước khi giảm điều kiện xác nhận. |
| Tính đúng của phiên | 0 gửi trùng trong thử nghiệm tranh chấp, 0 chốt từ frame cũ, 0 lần camera còn bật sau thoát | Chặn phát hành, thêm ca tái hiện và sửa vòng đời. |

Hai người đủ cho quyết định thử nội bộ. Báo cáo riêng độ tin cậy trên nhóm rộng hơn khi có thêm người thử. Mọi thay đổi cấu hình sau nghiệm thu yêu cầu chạy lại các ca bị ảnh hưởng và phần đọc tự nhiên.

## Kiểm tra kiến trúc và phát hành

Đối chiếu trước và sau thiết kế với constitution I–V. Phạm vi nằm trong frontend Next.js 14, React 18, TypeScript, dùng lại DTO và gateway, không thêm schema hay endpoint. Tách xử lý tín hiệu khỏi React, giữ khóa gửi và retry ở tầng phiên. Test tự động và kiểm tra trước commit theo [quickstart](quickstart.md). Thiết kế phù hợp, các kiểm tra thực thi thuộc giai đoạn triển khai.

Phát hành theo hai bước. Đầu tiên chỉ mở playground cho đội phát triển. Sau nghiệm thu, bật tùy chọn Biểu cảm cho pilot qua một cờ UI mặc định tắt. Nếu phát sinh chốt nhầm hoặc lỗi camera, tắt cờ để các lượt mở mới quay về Motion Quiz. Trong trận đang chạy, cho tắt camera và tiếp tục bằng tay trên cùng câu. Không cần di chuyển dữ liệu.
