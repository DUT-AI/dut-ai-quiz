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

### 2. Gửi tài liệu cho worker

Chép PDF, DOCX, PNG hoặc JPEG (tối đa 10 MiB/file) vào `tmp/document-import/`.
Truyền tên file, kể cả phần mở rộng. Ví dụ với PDF mẫu:

```powershell
docker compose -f compose.document-import.yml exec -T document-worker python -m apps.document_import.worker "de-mau-tin-hoc-2-cau.pdf"
```

Lệnh gửi một job rồi chờ worker trả kết quả. Mỗi phần tử của `questions` có
nội dung `question`, các `options` theo thứ tự trong đề và `answer` là nhãn đáp án.
Khi đề thiếu đáp án hoặc đánh dấu nhiều lựa chọn, tool yêu cầu Gemini trả `null`.
Nếu tài liệu không có câu trắc nghiệm, kết quả là danh sách rỗng. Lỗi đọc file,
lỗi Gemini hoặc kết quả sai schema làm job thất bại.

### 3. Kiểm tra và dừng

```powershell
docker compose -f compose.document-import.yml ps
docker compose -f compose.document-import.yml logs --tail 30 document-worker quiz-mcp
docker compose -f compose.document-import.yml down
```
