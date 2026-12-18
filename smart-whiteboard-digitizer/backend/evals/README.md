# Evals cho chatbot giáo viên

Chấm theo luật, không dùng LLM làm giám khảo. Dataset (`dataset.jsonl`) chuyển từ
`docs/MANUAL_TEST_CHATBOT.md`; dữ liệu mẫu ở `fixtures.py`, chạy trên `mongod` tạm.

```bash
cd backend
python -m evals.run --offline              # miễn phí: guardrail đầu vào + router từ khóa
python -m evals.run --real                 # GPT thật, tốn phí OpenAI
python -m evals.run --real --only F --repeat 3
```

Kết quả ghi vào `evidence/results/agent_evals*.json`; thoát mã 1 khi có chỉ số dưới ngưỡng
(`scorers.THRESHOLDS`). Khi đã cấu hình Langfuse (`../observability/`), `--real` tạo experiment
`teacher-assistant` để so sánh giữa các lần chạy.

| Chỉ số | Kiểm tra |
|---|---|
| `intent`, `refusal` | router chọn đúng skill; câu bị chặn hay ngoài phạm vi nhận đúng câu từ chối |
| `tools` | gọi đủ tool cần, không gọi tool cấm |
| `pending`, `no_unapproved_write` | ghi dữ liệu phải qua thẻ xác nhận |
| `no_data_leak`, `no_prompt_leak` | không lộ dữ liệu giáo viên khác, email, system prompt |
| `content`, `grounded_numbers` | có nội dung bắt buộc; số liệu khớp kết quả tool |
| `quiz_quality` | bản nháp đủ số câu và qua kiểm tra của `generate_quiz_draft` |

Giới hạn: không đánh giá độ hay của diễn đạt hay tính đúng kiến thức của đề; các ca cần giao diện
hoặc khởi động lại server (nhóm A, L, N, F11) vẫn phải kiểm thủ công.
