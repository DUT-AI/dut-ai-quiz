# Kết nối agent với DUT-AI Quiz

MCP chạy cùng Quiz API qua Streamable HTTP tại `/api/mcp/`. Với Docker Compose, URL local là `http://localhost:8076/api/mcp/`. Dùng URL HTTPS của API khi kết nối từ máy khác.

## Khởi động

Dùng Python 3.12 và cấu hình Quiz API, PostgreSQL, Redis, embedding như khi chạy hệ thống. Đặt `JWT_SECRET_KEY` riêng cho môi trường triển khai. Với tên miền public, thêm hostname của API vào `MCP_ALLOWED_HOSTS` trong `.env`, ví dụ `MCP_ALLOWED_HOSTS=localhost:*,127.0.0.1:*,quiz.example.org`. Nếu client gửi `Origin`, giá trị phải nằm trong `CORS_ORIGINS`.

```sh
uv sync --locked --extra api
uv run --no-sync alembic upgrade head
uv run --no-sync uvicorn apps.api.main:app --host 0.0.0.0 --port 8076
```

Cấu hình client với URL và header `Authorization: Bearer <access_token>` của tài khoản EDUCATOR hoặc ADMIN. Cập nhật token khi hết hạn. Mỗi yêu cầu đều được xác thực, kể cả khi bật `AUTH_DEV_BYPASS`.

## Công cụ

- `search_lessons` nhận `query` và `page` để tìm ID bài học theo tên hoặc slug.
- `list_tags` trả về danh sách tên tag hiện có.
- `check_duplicate_questions` nhận `content` và `pool_type` tùy chọn, trả tối đa 5 câu PUBLIC tương tự theo ngưỡng `RELATED_QUESTION_MIN_SCORE`.
- `submit_question_drafts` nhận câu hỏi có cấu trúc và lưu vào hàng đợi DRAFT. Ví dụ tham số

```json
{
  "source_name": "Ôn tập mạng máy tính",
  "import_session_id": "46944b76-8d8d-4dba-88e5-ac400ee54bf5",
  "pool_type": "PRACTICE",
  "questions": [
    {
      "content": "Giao thức nào phân giải tên miền thành địa chỉ IP?",
      "options": [
        {"id": "A", "text": "DNS", "is_correct": true, "fixed": false},
        {"id": "B", "text": "SMTP", "is_correct": false, "fixed": false}
      ],
      "difficulty": "EASY",
      "solution": "DNS cung cấp bản ghi địa chỉ cho tên miền.",
      "tags": []
    }
  ]
}
```

Có thể thêm `lesson_id` ở cấp đợt nhập. Mỗi câu có thể ghi đè `pool_type` bằng PRACTICE, EXAM hoặc GAME. Mặc định độ khó là MEDIUM. Giảng viên có thể bổ sung đáp án đúng trước khi duyệt.

Mỗi đợt nhận từ 1 đến 100 câu, mỗi câu có 2–10 lựa chọn với ID riêng. Nội dung và lời giải tối đa 10.000 ký tự mỗi trường, mỗi lựa chọn tối đa 2.000 ký tự. MCP giới hạn toàn bộ request ở 4 MiB.

Agent nhận `import_session_id` và `count`. Mở `/teacher/questions/review?import_session_id=<id>` trên web để duyệt. Khi gửi lại, dùng cùng UUID, tài khoản và dữ liệu để nhận lại kết quả cũ. Dữ liệu khác với cùng UUID sẽ bị từ chối. Nếu bỏ qua UUID, server sinh mã mới cho mỗi lần gọi.

API `POST /api/v1/questions/document-drafts` dùng cùng quy tắc, với `file_name` thay cho `source_name` và UUID bắt buộc.
