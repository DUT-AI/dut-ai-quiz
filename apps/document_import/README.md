# Trích xuất tài liệu bằng Gemini qua MCP

Worker ARQ nhận tên file từ hàng đợi `arq:document_extract`, gọi tool
`extract_questions` qua Streamable HTTP tại `http://quiz-mcp:8010/mcp` và trả
kết quả JSON. Docker Compose chạy worker, MCP và Redis trong một project riêng.
Redis giữ kết quả trong bộ nhớ 5 phút. Chỉ container MCP nhận Gemini API key
và mount thư mục tài liệu ở chế độ chỉ đọc.

### 1. Khởi động trên Windows

Mở PowerShell tại thư mục gốc của repo. Đọc key đã lưu vào phiên PowerShell hiện tại.

```powershell
$env:GEMINI_API_KEY = [Environment]::GetEnvironmentVariable('GEMINI_API_KEY', 'User')
New-Item -ItemType Directory -Force .\tmp\document-import | Out-Null
docker compose -f compose.document-import.yml up -d --build --wait
```

Model mặc định là `gemini-3.5-flash-lite`. Có thể đặt `GEMINI_MODEL` trước khi
khởi động để chọn model khác hỗ trợ tài liệu và JSON Schema.

### 2. Tải tài liệu trong trang Quiz

Đăng nhập bằng tài khoản giáo viên hoặc quản trị viên. Mở **Bài học → Ngân hàng
câu hỏi → Nhập câu hỏi → Tải tài liệu**. Chọn **Luyện tập**, **Kiểm tra**
hoặc **Trò chơi** trong mục **Nhập vào**, chọn tệp rồi nhấn **Trích xuất**.
Quiz lưu câu hỏi vào hàng đợi dưới dạng bản nháp và gắn với bài học
và danh mục đang chọn. Nhấn **Mở hàng đợi duyệt** để xem riêng đợt nhập đó.
Sửa nội dung, lựa chọn và đáp án rồi nhấn **Lưu nháp** hoặc **Duyệt công khai**.
Nếu tài liệu thiếu đáp án, cần chọn đáp án trước khi duyệt. Tab **Nhập JSON**
dùng cho thao tác tạo câu hỏi hàng loạt. Danh mục chọn ở tab này áp dụng
cho những câu chưa có trường `pool_type` trong JSON.

Nếu chạy Next.js trên máy, web gọi dịch vụ tại `http://127.0.0.1:8087` theo mặc
định. Có thể đặt `DOCUMENT_PREVIEW_URL` trong môi trường của web để đổi địa chỉ.
Trước lần nhập đầu tiên, chạy `uv run alembic upgrade head` với cấu hình cơ sở
dữ liệu của API để bổ sung cột `import_sessions.updated_at`.
Nếu chạy web bằng Docker, khởi động dịch vụ trích xuất ở bước 1 trước, rồi
thêm file cấu hình mạng vào lệnh Compose của trang Quiz.

```powershell
docker compose -f docker-compose.yml -f compose.document-import-portal.yml up -d --build api web
docker compose -f docker-compose.yml -f compose.document-import-portal.yml exec api alembic upgrade head
```

### Trang xem trước độc lập

Mở [trang xem trước](http://localhost:8087), chọn một tài liệu rồi nhấn
**Trích xuất**. Trang hiển thị câu hỏi, lựa chọn, đáp án và lời giải có trong tài liệu.
Service web chỉ lắng nghe trên loopback, xóa bản upload tạm sau yêu cầu và dùng
cùng hàng đợi với CLI. Luồng xem trước không ghi vào PostgreSQL.

### 3. Gửi tài liệu cho worker bằng CLI

Chép PDF, DOCX, PNG hoặc JPEG (tối đa 10 MiB/file) vào `tmp/document-import/`.
Truyền tên file, kể cả phần mở rộng. Ví dụ với PDF mẫu:

```powershell
docker compose -f compose.document-import.yml exec -T document-worker python -m apps.document_import.worker "de-mau-tin-hoc-2-cau.pdf"
```

Lệnh gửi một job rồi chờ worker trả kết quả. Mỗi phần tử của `questions` có
nội dung `question` đã bỏ số thứ tự, các `options` theo thứ tự trong đề và
`answer` là nhãn đáp án.
`solution` chứa lời giải gốc của câu hỏi hoặc `null` nếu tài liệu không có lời giải.
Khi đề thiếu đáp án hoặc đánh dấu nhiều lựa chọn, tool yêu cầu Gemini trả `null`.
Nếu tài liệu không có câu trắc nghiệm, kết quả là danh sách rỗng. Lỗi đọc file,
lỗi Gemini hoặc kết quả sai schema làm job thất bại.

### 4. Kiểm tra và dừng

```powershell
docker compose -f compose.document-import.yml ps
docker compose -f compose.document-import.yml logs --tail 30 document-worker quiz-mcp
docker compose -f compose.document-import.yml down
```
