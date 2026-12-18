# Observability cho chatbot giáo viên (Langfuse tự host)

Cần Docker Desktop và backend chạy bằng Python 3.11 trở lên (ảnh Docker của ứng dụng dùng 3.10 nên
không gửi trace). Langfuse chạy 6 dịch vụ; tài liệu chính thức khuyến nghị 4 CPU, 16 GB RAM
cho máy chủ, lần tải đầu khoảng 1 GB.

```bash
cd observability
./setup_env.sh ban@vidu.com   # sinh .env; in ra các biến cần thêm vào backend/.env
docker compose up -d          # lần đầu đợi vài phút
open http://localhost:3100    # đăng nhập bằng email và mật khẩu trong .env
```

Khởi động lại backend sau khi thêm biến. Dừng: `docker compose down`. Xóa cả dữ liệu trace:
`docker compose down -v`.

## Mỗi trace chứa gì

Một lượt chat là một trace `teacher_assistant`: các node của graph, lời gọi LLM (token, chi phí,
độ trễ), lời gọi tool. Kèm các điểm: `intent`, `route_by` (rule, sticky, llm), `guardrail`,
`retries`, `confirm_decision`, `latency_ms`. Phiên gom theo `user_id:session_id`.

## Lưu ý

- Trace chứa nguyên văn hội thoại, gồm tên và điểm học sinh. Dữ liệu ở trên máy chạy Langfuse.
- Không đặt `LANGFUSE_*` thì chatbot chạy bình thường và không ghi gì.
- Cổng chỉ mở trên `127.0.0.1`, nên bản triển khai trên máy chủ khác không gửi trace về được.
- `ADMIN_EMAILS` chỉ quyết định ai thấy liên kết "Observability" trong ứng dụng; quyền xem dữ liệu
  do tài khoản Langfuse kiểm soát.
