"""
Chatbot giáo viên (LangGraph)
==============================
Trợ lý giúp giáo viên quản lý lớp: tìm bảng giảng, soạn đề trắc nghiệm, tạo bài tập
(có xác nhận), thống kê kết quả, so sánh hai bảng và tư vấn cách ra câu hỏi.

Modules:
- config: biến môi trường và hằng số
- graph: orchestrator LangGraph (guard_in → route → skill → guard_out)
- tools: công cụ (đọc / nháp / ghi có xác nhận)
- guardrails: chặn đầu vào, kiểm tra tham số, kiểm tra đầu ra
- quiz_rubric, board_compare, stats: hàm thuần tính toán (không cần LLM)
- prompts: prompt nền và prompt từng skill
- agent: API công khai chat_with_agent + quản lý phiên
"""
