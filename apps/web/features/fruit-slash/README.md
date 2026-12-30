# Quiz chém hoa quả

Trò chơi trả lời câu hỏi bằng cách chém hoa quả có màu tương ứng với đáp án.
Người chơi có thể dùng **ngón trỏ qua camera**, **chuột** hoặc **màn hình cảm ứng**.
Game được xây dựng bằng Next.js, React, TypeScript, Phaser và MediaPipe Hand Landmarker.

## 1. Mở trò chơi

| Chế độ | Đường dẫn | Nguồn câu hỏi và kết quả |
| --- | --- | --- |
| Demo | [localhost:3000/fruit-slash-preview](http://localhost:3000/fruit-slash-preview) | Có sẵn 3 câu hỏi mẫu; chấm điểm trong bộ nhớ, không cần backend hoặc database để chơi. |
| Chơi với bài học thật | [localhost:3000/fruit-slash-play](http://localhost:3000/fruit-slash-play) | Chọn bài học; câu hỏi, chấm điểm và lưu kết quả thông qua API hiện có. |
| Chơi trong bài học | **Bài tập → Game vui → Chém hoa quả** | Dùng cùng luồng API và phiên chơi với chế độ bài học thật. |

Bản demo có thông báo **“Demo không cần backend”**. Điểm demo không được gửi vào
tài khoản hoặc bảng xếp hạng. Khi chế độ dữ liệu thật gặp lỗi, game hiển thị lỗi
và nút thử lại; không tự chuyển sang câu hỏi demo.

## 2. Cách chơi

### Chơi bằng camera

1. Mở trò chơi và bấm **Bắt đầu**. Với phiên bài học đang có, bấm **Tiếp tục**.
2. Đợi sân chơi tải xong. Đồng hồ chỉ bắt đầu khi sân và ảnh hoa quả đã sẵn sàng.
3. Bấm **Bật camera**, rồi cho phép trình duyệt truy cập camera.
4. Giơ **một bàn tay** trước camera, trong điều kiện đủ sáng. Con trỏ sáng bám theo
   **đầu ngón trỏ**; không bắt buộc phải co các ngón còn lại.
5. Đọc câu hỏi, xác định đáp án và nhìn màu của ô đáp án đó.
6. Quét ngón trỏ đủ nhanh qua một quả thuộc nhóm màu đã chọn để trả lời.

Di chuyển tay chậm vẫn có vệt sáng để dễ quan sát, nhưng chưa chốt đáp án. Giữ tay
đứng yên trên quả cũng không tự chọn. Khi mất dấu tay hoặc đổi tay, vệt cũ được
ngắt để tránh tạo một nhát chém nối ngang màn hình.

Camera xuất hiện làm nền ngay trong sân chơi. Hoa quả, con trỏ, vệt chém và hiệu
ứng được vẽ phía trên hình camera đã lật gương.

### Chơi bằng chuột hoặc cảm ứng

- **Chuột:** để camera ở trạng thái tắt, giữ chuột trái rồi kéo qua quả muốn chém.
- **Cảm ứng:** để camera ở trạng thái tắt, chạm và kéo ngón tay qua quả.
- Có thể **bấm trực tiếp ô đáp án phía trên sân chơi** để chọn thay cho thao tác chém.

Khi camera đang bật, thao tác kéo chuột/cảm ứng trong sân chơi được nhường cho
điều khiển bằng bàn tay. Các nút đáp án phía trên vẫn là lựa chọn thay thế.

### Sau khi chọn đáp án

- Mỗi câu chỉ nhận **một lựa chọn**. Các lựa chọn khác bị khóa ngay khi chém trúng.
- Game hiển thị đúng/sai, điểm nhận được và đáp án đúng khi có thông tin này.
- Sau khoảng **1,5 giây**, game tự chuyển câu; câu cuối tự chuyển sang tổng kết.
- Bấm **Chơi lại** để bắt đầu lượt mới. Với chế độ thật, nếu đang có một phiên
  khác của cùng bài học thì hệ thống tiếp tục phiên đó.

## 3. Cơ chế chọn đáp án theo màu

Mỗi câu có bốn đáp án tương ứng với bốn nhóm màu:

| Màu ô đáp án | Các loại quả tương ứng |
| --- | --- |
| Cam | Cam, quýt |
| Xanh lá | Bưởi, chanh xanh |
| Vàng | Chuối, chanh vàng |
| Tím | Nho, măng cụt |

Ví dụ: nếu đáp án đúng nằm ở **ô màu vàng**, người chơi có thể chém **chuối hoặc
chanh vàng**. Cả hai đều chọn cùng một đáp án. Không cần chém hết các quả cùng màu.

Hoa quả và ô đáp án không gắn chữ A/B/C/D. Ô đáp án có màu nền, hình minh họa và
tên loại quả để người chơi đối chiếu. Màu gắn với từng đáp án giữ nguyên trong
suốt câu hỏi.

Vị trí và loại quả không quyết định đáp án. Mỗi quả có một mã riêng để xử lý va
chạm, đồng thời mang `optionId` của nhóm màu tương ứng để chốt câu trả lời.

## 4. Cơ chế hoa quả và vệt chém

### Hoa quả bay

- Mỗi đợt có **8 loại quả**, chia thành bốn nhóm màu, mỗi nhóm hai loại.
- Vị trí xuất phát được xáo trộn. Mỗi quả có vận tốc ngang, lực tung lên, độ xoay
  và thời điểm xuất hiện riêng.
- Các quả được tung rải khắp sân, không có điểm đích chung để chụm vào giữa.
- Quả bay lên rồi rơi xuống theo trọng lực; chạm biên ngang thì đổi hướng để tiếp
  tục nằm trong sân. Khi cả đợt đã rơi hết, game tung đợt mới nếu câu chưa kết thúc.
- Tốc độ mô phỏng hiện ở mức **80%** để người chơi dễ theo dõi và chém hơn.

### Xác định chém trúng

Game nối vị trí điều khiển ở lần cập nhật trước với vị trí hiện tại thành một
**đoạn chém**, rồi kiểm tra đoạn đó có cắt vùng tròn của quả không. Cách này giúp
nhận ra nhát chém nhanh ngay cả khi hai đầu đoạn đều nằm ngoài quả.

Nếu một đoạn chém đi qua nhiều quả, game chọn **quả bị cắt đầu tiên theo hướng
chém**, khóa câu hỏi và chỉ gửi một đáp án.

### Hiệu ứng hiển thị

Vệt chém là một dải cong có đuôi thu nhỏ, viền xanh sáng, lõi trắng và lớp viền
tối để nổi trên hình camera sáng. Vệt lưu tối đa khoảng **450 ms**, dài tối đa
**340 đơn vị tọa độ game**, rồi tan dần.

Đường cong chỉ phục vụ hiển thị. Kiểm tra chém trúng vẫn dùng đoạn chuyển động
gốc, nên phần làm đẹp vệt không mở rộng phạm vi chọn đáp án. Khi chém trúng, ảnh
quả tách thành hai mảnh kèm các giọt nước theo màu nhóm.

## 5. Cơ chế nhận diện bàn tay

Luồng xử lý chính:

```text
Camera → MediaPipe Hand Landmarker → Đầu ngón trỏ (điểm số 8)
       → Quy đổi tọa độ và làm mượt
       ├── Chuyển động chậm: cập nhật con trỏ và vệt sáng
       └── Quét đủ nhanh: kiểm tra chém trúng và chốt đáp án
```

- Dùng `@mediapipe/tasks-vision@1.2.2` và model Hand Landmarker float16 v1 có sẵn,
  không huấn luyện model riêng.
- Theo dõi tối đa **một bàn tay**, xử lý tối đa **20 khung hình video mới/giây**.
- Model nhận hình camera gốc. Tọa độ được lật gương một lần khi đưa lên sân chơi
  có hệ tọa độ **960 × 540**.
- Camera phủ kín sân bằng `object-fit: cover`. Phần quy đổi tọa độ tính cả phần
  hình bị cắt để con trỏ khớp ngón tay; ngón tay ra ngoài vùng hiển thị thì ngắt vệt.
- Tọa độ được làm mượt để giảm rung. Một lần theo dõi mới cần ổn định ít nhất
  **200 ms**; mỗi sân của câu mới cũng có khoảng ổn định ban đầu **220 ms**.
- Để chọn đáp án, vận tốc tay trước và sau làm mượt phải đạt tối thiểu khoảng
  **420 đơn vị game/giây**. Các bước nhảy bất thường, khoảng ngắt khung hình quá
  dài hoặc thay đổi tay sẽ đặt lại theo dõi thay vì nối vào nhát chém cũ.

Model và bộ chạy WebAssembly (WASM) được phục vụ từ `public/mediapipe`, chỉ tải
khi người chơi bật camera. Video được xử lý trong trình duyệt; chức năng không
ghi hình hoặc tải khung hình lên server.

Camera cần **HTTPS hoặc localhost**. Tắt camera, hủy lúc khởi động, ẩn tab, rời
trang, kết thúc lượt chơi, lỗi nhận diện hoặc ngắt thiết bị đều giải phóng camera
và model. Tài nguyên hoàn tất tải sau khi đã hủy cũng được dọn, không tự bật lại
camera. Camera không tự bật lại khi quay về tab.

Hiện việc chạy model là đồng bộ trên luồng giao diện chính, được giới hạn tần
suất như trên. Độ mượt và độ chính xác cần được thử trên thiết bị thực tế của CLB.

## 6. Điểm, thời gian và kết quả

| Nội dung | Demo | Bài học thật |
| --- | --- | --- |
| Câu hỏi | 3 câu mẫu trong mã nguồn | Nhận từ backend |
| Thời gian | 30 giây/câu | Theo `time_limit` của câu hỏi |
| Chấm đúng/sai | Chấm trong bộ nhớ của lượt demo | Backend chấm |
| Điểm | Đúng được +10, sai/hết giờ được 0 | Theo kết quả backend trả về |
| Mạng | Bắt đầu với 3 mạng; sai hoặc hết giờ mất 1 mạng | Theo trạng thái backend |
| Lưu kết quả | Chỉ trong lượt hiện tại; tải lại trang sẽ đặt lại | Lưu qua API vào phiên game của bài học |
| Bảng xếp hạng | Không gửi điểm | Dùng chung kết quả bài học theo hệ thống hiện có |

Đồng hồ bắt đầu khi sân chơi đã tải xong và lượt chơi đang mở. Hết giờ sẽ chốt
một đáp án rỗng theo quy ước hiện tại; thao tác chọn đúng lúc đã hết hạn cũng
được xử lý như hết giờ.

**Thoát màn hình chơi không phải tạm dừng đồng hồ.** Game tắt camera và ngừng nhận
thao tác; khi bấm **Tiếp tục**, thời gian câu đang làm vẫn được tính từ lúc bắt
đầu, miễn là thành phần người chơi chưa bị gỡ khỏi trang.

API hiện chưa có thời điểm bắt đầu riêng của từng câu để khôi phục chính xác thời
gian đã trôi qua sau khi tải lại toàn bộ trang hoặc tạo lại thành phần người chơi.
Phần khôi phục thời gian xuyên các lần tải trang cần bổ sung ở hợp đồng backend.

## 7. Kết nối API trong chế độ bài học thật

| API | Mục đích |
| --- | --- |
| `GET /api/v1/game/sessions/active?lesson_slug=…` | Đọc phiên đang có của bài học |
| `POST /api/v1/game/sessions` | Tạo phiên khi chưa có phiên đang chơi |
| `PATCH /api/v1/game/sessions/{id}/answers` | Nộp ID câu hỏi, ID đáp án và thời gian trả lời |
| `GET /api/v1/game/sessions/{id}` | Đọc lại phiên để đối soát sau lỗi gửi đáp án |

Mở trang chỉ đọc trạng thái. Khi bấm bắt đầu, hệ thống kiểm tra lại phiên đang có;
chỉ khi API trả `404` cho phiên hiện tại mới tạo phiên mới.

Sau nhát chém, giao diện chờ backend xác nhận rồi mới báo đúng/sai, cập nhật điểm,
mạng và chuyển câu. Chế độ thật không dùng công thức +10 của demo, và không kích
hoạt vật phẩm khi nộp đáp án.

Nếu gửi đáp án gặp lỗi, hệ thống giữ nguyên nội dung đã gửi. Khi người chơi bấm
thử lại, game đọc trạng thái phiên trước: nếu câu đã được ghi nhận thì tiếp tục
theo server; nếu chưa thì gửi lại đúng đáp án và thời gian ban đầu. Điều này tránh
cộng điểm hai lần khi server đã lưu nhưng phản hồi bị mất.

Arena, quiz chuyển động và chém hoa quả hiện dùng chung phiên theo **người dùng +
bài học**. Chưa có tiến độ hoặc bảng xếp hạng riêng cho từng chế độ. Mỗi câu cần
đúng bốn đáp án với ID khác nhau và không rỗng.

## 8. Cấu trúc mã nguồn

Các đường dẫn dưới đây tính từ `apps/web`:

```text
features/fruit-slash/
├── components/
│   ├── fruit-slash-game.tsx    # Player dùng chung và điểm vào chế độ API
│   ├── fruit-slash-demo.tsx    # Điểm vào bản demo độc lập
│   └── fruit-lesson-picker.tsx # Chọn bài học thật
├── hooks/
│   ├── use-fruit-quiz.ts       # Điều phối lượt chơi, thời gian và tự chuyển câu
│   ├── use-fruit-demo.ts       # Phiên demo dùng dữ liệu trong bộ nhớ
│   └── use-hand-camera.ts      # Nối vòng đời camera với React
├── cv/
│   ├── hand-model.ts          # Tải Hand Landmarker từ tài nguyên cục bộ
│   ├── hand-camera-session.ts # Quản lý camera và vòng lặp nhận diện
│   └── hand-pointer.ts        # Tọa độ ngón trỏ, làm mượt, phân biệt di chuyển/chém
├── engine/
│   ├── fruit-scene.ts         # Phaser: tung quả, nhận thao tác và hiệu ứng
│   ├── slash-collision.ts     # Tìm quả đầu tiên bị đoạn chém cắt qua
│   └── slash-trail.ts         # Dựng vệt sáng; độc lập với kiểm tra chém trúng
├── demo/demo-gateway.ts       # Câu hỏi và chấm điểm chỉ dành cho demo
└── fruit-catalog.ts           # Ảnh hoa quả và bốn nhóm màu
```

Phần quản lý phiên dùng chung nằm tại `features/game/application/quiz-game-session.ts`,
với hợp đồng trong `features/game/contracts/quiz-game-gateway.ts` và adapter
`features/game/hooks/use-quiz-game-session.ts`. Các đường dẫn cũ của motion quiz
được giữ làm lớp xuất lại để tương thích; chỉ chế độ hoa quả chọn chờ sân sẵn
sàng mới bắt đầu đồng hồ.

Ảnh PNG nền trong suốt nằm tại `public/assets/fruit-slash/`. Tệp `ASSETS.md` trong
thư mục đó ghi các prompt tạo ảnh bằng imagegen; `manifest.json` ghi kích thước
tệp và mã kiểm tra SHA-256. Nguồn model/WASM được ghi trong
`public/mediapipe/ASSETS.md`.

## 9. Chạy tại máy cá nhân

### Demo không cần backend

Từ thư mục gốc repo:

```bash
cd apps/web
npm ci
npm run dev
```

Mở [http://localhost:3000/fruit-slash-preview](http://localhost:3000/fruit-slash-preview),
bấm **Bắt đầu**, rồi bật camera nếu muốn chơi bằng tay. Nếu frontend đã chạy,
chỉ cần mở hoặc tải lại trang.

### Chế độ bài học thật

Cần backend đã cấu hình kết nối database, dữ liệu bài học/câu hỏi `GAME` và đăng
nhập theo cơ chế hiện có của dự án. Từ thư mục gốc repo, khi đã chuẩn bị môi trường
Python và `.env`, có thể chạy backend ở cổng proxy mặc định:

```bash
uv run --all-extras uvicorn apps.api.main:app --reload --host 127.0.0.1 --port 8076
```

Giữ frontend ở terminal khác, rồi mở `/fruit-slash-play` hoặc chọn chế độ trong
trang bài học. Nếu backend dùng cổng khác, đặt `INTERNAL_API_URL` tương ứng khi
khởi động lại Next.js; ví dụ từ `apps/web`:

```bash
INTERNAL_API_URL=http://localhost:8000 npm run dev
```

Cấu hình và quyền database do backend quản lý. Tính năng này không thêm migration
hoặc đưa thông tin kết nối database vào trình duyệt.

## 10. Kiểm tra chức năng

Chạy từ `apps/web`:

```bash
npm run type-check
npm run test:unit -- fruit-slash quiz-game-session
npm run test:react -- tests/react/fruit-slash
npm run test:motion
npx eslint features/fruit-slash tests/unit/fruit-slash* tests/unit/quiz-game-session.spec.ts tests/react/fruit-slash
```

Kiểm thử tự động bao gồm ghép nhóm màu với đáp án, va chạm, demo độc lập không
gọi API, quy đổi tọa độ camera, điều kiện chém, dọn tài nguyên, đếm giờ, chờ chấm
điểm, tiếp tục phiên và đối soát sau lỗi mạng. Các kiểm thử dùng dữ liệu, camera
hoặc bộ dựng hình giả lập khi cần; không ghi dữ liệu vào database thật.

Khi thử thực tế, cần kiểm tra thêm: ánh sáng yếu, tay ra/vào khung hình, quét
nhanh/chậm, bật/tắt camera, ẩn tab, thiết bị yếu và việc lưu kết quả với backend
đã cấu hình.
