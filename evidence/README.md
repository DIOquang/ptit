# Bằng chứng thực nghiệm – đồ án Smart Whiteboard Digitizer

Kho này chứa mã đo, kết quả thô và ảnh minh họa cho các số liệu trong báo cáo đồ án tốt nghiệp
"Phát triển hệ thống số hóa bảng trắng và quản lý học tập thông minh ứng dụng trí tuệ nhân tạo".

| Thư mục | Nội dung |
|---|---|
| `scripts/` | Script đo (bố cục, khôi phục bảng, OCR, sinh câu hỏi, IoU lồng nhau) |
| `scripts/simulation/` | Thực nghiệm mô phỏng khôi phục bảng và cửa sổ thời gian |
| `tests/` | Bộ kiểm thử tự động (pytest) của backend |
| `results/` | Kết quả thô dạng JSON/log mà các bảng trong báo cáo đọc trực tiếp |
| `images/` | Ảnh minh họa kết quả (khung hình video, ảnh khôi phục, ảnh tham chiếu, ca bố cục/OCR) |

## Không có trong kho
- Video bài giảng gốc và ảnh gốc của bộ dữ liệu WhiteBoard (do nhóm tự thu thập và gán nhãn, đăng tại https://universe.roboflow.com/b22dcvt415phms-workspace/whiteboard-cjjba): chỉ lưu kết quả đo và ảnh cắt/minh họa.
- Mã nguồn đầy đủ của hệ thống; các script trong `scripts/` gọi module `backend` của hệ thống nên cần mã nguồn đó để chạy lại.
- Các phép đo gọi API trả phí (OCR, sinh câu hỏi) chỉ được lưu dưới dạng kết quả đã chạy, không kèm khóa API.

## Phương pháp ghi nhận
Mỗi file trong `results/` do script tương ứng ghi ra; báo cáo đọc lại đúng các file này khi dựng bảng, nên số liệu trong báo cáo trùng với nội dung thư mục này.
