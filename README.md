# Smart Whiteboard Digitizer

## 📖 Mô tả (Description)
Smart Whiteboard Digitizer là một hệ thống AI tiên tiến giúp số hóa tự động nội dung trên bảng trắng từ các video bài giảng và chuyển đổi chúng thành tài liệu học tập (PDF, Flashcard, Quiz) một cách chuyên nghiệp. Hệ thống còn tích hợp một nền tảng Learning Management System (LMS) thông minh với Trợ lý AI dành cho giáo viên (soạn đề, tạo bài tập, thống kê kết quả).

## 🎯 Mục tiêu (Goals)
- **Tự động hóa số hóa:** Giúp giáo viên dễ dàng chuyển đổi video quay bảng trắng thành tài liệu văn bản rõ nét mà không bị che khuất bởi người giảng.
- **Tối ưu hóa học tập:** Cung cấp cho học sinh một cổng học tập (LMS) tập trung, có khả năng tra cứu thông minh và được AI hỗ trợ giải đáp câu hỏi trực tiếp.
- **Tiết kiệm thời gian:** Rút ngắn thời gian biên soạn tài liệu thông qua trích xuất OCR, LaTeX và tạo PDF tự động.

---

## 🏗️ Kiến trúc Hệ thống Tổng thể (System Architecture)

Hệ thống được thiết kế theo kiến trúc Client-Server, gồm 4 module chính: **Video Processing**, **Document Digitization**, **LMS Platform** và **AI Chatbot**, tất cả được kết nối thông qua **FastAPI Backend** và lưu trữ dữ liệu trên **MongoDB**.

<p align="center">
  <img src="docs/images/flow_system_overview.png" alt="Kiến trúc Hệ thống Tổng thể" width="800"/>
</p>

---

## ✨ Tính năng & Luồng hoạt động chi tiết (Features & Detailed Workflows)

### 🔹 Luồng 1: Trích xuất Video Bảng Trắng (Video Extraction)

Quy trình trích xuất bảng sạch từ video bài giảng, loại bỏ hoàn toàn vật cản (người giảng viên) bằng AI:

<p align="center">
  <img src="docs/images/flow_video_extraction.png" alt="Luồng trích xuất Video Bảng Trắng" width="800"/>
</p>

**Chi tiết các bước:**
1. **Upload Video** — Giáo viên tải video quay bảng giảng lên hệ thống qua giao diện Frontend.
2. **Trích xuất Frame** — Hệ thống lấy mẫu frame từ video (mỗi 6 frames) để tối ưu hiệu suất xử lý.
3. **YOLOv8-seg Person Masking** — Mô hình AI `YOLOv8-seg` phát hiện và tạo segmentation mask cho người giảng viên trong mỗi frame.
4. **Masked Median Filtering** — Thuật toán tổng hợp nhiều frame đã mask lại, dùng median filter (cửa sổ 60 giây, cứ 2 giây lấy một mẫu nên mỗi cửa sổ có 30 mẫu; YOLOv8-seg chạy trên đúng 30 mẫu này và cả 30 đều vào phép trung vị) để xây dựng lại vùng bị che khuất, tạo ra ảnh bảng hoàn chỉnh.
5. **Kết quả** — Xuất ra các ảnh bảng trắng sạch, sẵn sàng cho bước số hóa tiếp theo.

> 📡 *Quá trình xử lý được truyền tải theo dạng Streaming (SSE) về Frontend, cho phép người dùng theo dõi tiến độ từng frame theo thời gian thực.*

---

### 🔹 Luồng 2: Số hóa & OCR Nội dung (Content Digitization & OCR)

Pipeline phân tích ảnh bảng trắng, bóc tách nội dung viết tay thành dữ liệu cấu trúc và xuất PDF:

<p align="center">
  <img src="docs/images/flow_digitization_ocr.png" alt="Luồng Số hóa và OCR Nội dung" width="800"/>
</p>

**Chi tiết các bước:**
1. **Ảnh bảng trắng đầu vào** — Sử dụng ảnh từ bước Video Extraction hoặc ảnh chụp trực tiếp.
2. **MinerU Layout Analysis** — Engine phân tích bố cục trang, phát hiện và phân loại các vùng nội dung:
   - 🔵 **Văn bản viết tay** (Text blocks)
   - 🟢 **Công thức toán học** (Math formulas)
   - 🔴 **Bảng biểu / Biểu đồ** (Tables / Diagrams)
3. **Xử lý song song 3 nhánh:**
   - **Nhánh A** — Chữ viết tay → **GPT-4o OCR** → Văn bản sạch (hỗ trợ tiếng Việt).
   - **Nhánh B** — Công thức → **LaTeX Recognition** → Mã LaTeX chuẩn.
   - **Nhánh C** — Bảng/Biểu đồ → **Cắt & phân loại** → Ảnh crop + HTML table.
4. **Structured Document Preview** — Tổng hợp tất cả kết quả thành dữ liệu cấu trúc để hiển thị.
5. **Human-in-the-loop Review** — Người dùng xem lại, chỉnh sửa nội dung, thay đổi label (text/image/formula), sắp xếp lại bố cục trước khi xuất bản.
6. **Xuất PDF** — Tạo file PDF chất lượng cao với đầy đủ nội dung đã được chỉnh sửa.

---

### 🔹 Luồng 3: Hệ thống Quản lý Học tập (LMS) & Đánh giá AI

Nền tảng học tập thông minh dành cho học sinh, tích hợp chấm điểm tự động và phản hồi AI:

<p align="center">
  <img src="docs/images/flow_lms_quiz.png" alt="Luồng LMS và Đánh giá AI" width="800"/>
</p>

**Chi tiết các bước:**
1. **Giáo viên tạo bài tập** — Từ Dashboard Giáo viên, tạo Assignment kèm bảng trắng đã số hóa, câu hỏi trắc nghiệm (Quiz) và tài liệu PDF.
2. **Hệ thống LMS** — Học sinh đăng nhập vào Cổng học tập (Student Dashboard) gồm 3 tab chính:
   - 📚 **Bài giảng** — Xem nội dung bài học với PDF nhúng trực tiếp.
   - ✏️ **Bài tập** — Danh sách Assignment cần hoàn thành.
   - 🏆 **Bảng xếp hạng** — Xếp hạng điểm số giữa các học sinh.
3. **Học sinh học bài** — Truy cập PDF Viewer nhúng để nghiên cứu tài liệu.
4. **Làm bài kiểm tra** — Hoàn thành bài Quiz trắc nghiệm theo thời gian quy định.
5. **Chấm điểm tự động** — Backend tự động chấm điểm và tính % đúng/sai.
6. **GPT-4o AI Analysis** — Hệ thống gửi kết quả bài làm tới GPT-4o để phân tích:
   - Điểm mạnh của học sinh.
   - Điểm yếu cần cải thiện.
   - Lời khuyên học tập cá nhân hóa.
7. **Phản hồi AI tự động** — Học sinh nhận được đánh giá chi tiết ngay sau khi nộp bài, giúp định hướng học tập hiệu quả.

---

### 🔹 Luồng 4: Trợ lý Giảng dạy cho Giáo viên (LangGraph)

Chatbot chỉ dành cho **giáo viên**, giúp quản lý lớp thay vì trả lời học sinh. Học sinh không thấy chatbot và gọi API sẽ nhận 403.

**Chức năng:**
- **Tìm bảng giảng** của mình theo từ khóa (có/không dấu).
- **Soạn đề trắc nghiệm** từ một bảng; đề được tự kiểm tra (đủ 4 phương án, không "tất cả các đáp án trên", không trùng câu) và tự sinh lại tối đa 2 lần nếu lỗi.
- **Tạo bài tập** và giao cho học sinh; luôn dừng lại cho giáo viên xác nhận trước khi ghi vào hệ thống.
- **Thống kê kết quả**: điểm trung bình/trung vị, phân bố điểm, tỷ lệ đúng từng câu, ai chưa nộp, báo cáo từng học sinh. Mọi con số do code tính.
- **So sánh hai bảng giảng**: từ khóa và công thức chung/riêng, gợi ý thứ tự dạy.
- **Tư vấn ra câu hỏi hay** và chấm chất lượng đề hiện có theo rubric.
- **Nhiều phiên trò chuyện:** tạo mới, mở lại, xóa; lịch sử lưu ở MongoDB (`agent_sessions`), riêng cho từng giáo viên.

**Kiến trúc:** `guard_in → route → skill → guard_out`, cài đặt bằng LangGraph (`backend/agent/graph.py`).
1. **guard_in** — chặn prompt injection, tin nhắn rỗng hoặc quá dài.
2. **route** — chọn skill bằng từ khóa; mơ hồ thì nhờ LLM phân loại.
3. **Skill** — mỗi skill là một agent con chỉ có prompt và tool của riêng nó (`compose_quiz`, `create_assignment`, `class_stats`, `compare_boards`, `quiz_advisor`, `library`).
4. **Tool** — kiểm tra tham số bằng Pydantic và kiểm tra quyền sở hữu bằng code; tool ghi dùng `interrupt()` để chờ giáo viên duyệt.
5. **guard_out** — số liệu trong câu trả lời phải có trong kết quả tool (sai thì sinh lại 1 lần), không để lộ system prompt.

> ℹ️ Chatbot không dùng embedding hay Vector Search. Lịch sử hội thoại lưu ở collection `agent_sessions`, bản nháp đề/bài tập ở `agent_drafts`; chỉ thao tác đang chờ xác nhận là mất khi khởi động lại server.

---

## 🛠 Công nghệ (Technology)
- **Frontend:** React 19, Vite, TypeScript, Tailwind CSS, Shadcn UI, Framer Motion.
- **Backend:** FastAPI (Python), Motor (Async MongoDB).
- **AI & Machine Learning:** 
  - Mô hình Vision: YOLOv8-seg (Person Masking), MinerU (Layout & OCR).
  - LLM & Agents: OpenAI GPT-4o, LangGraph + LangChain.
- **Cơ sở dữ liệu:** MongoDB.

## ⚙️ Cài đặt (Installation)

### Yêu cầu hệ thống
- Python 3.10+
- Node.js 18+
- MongoDB đang chạy (local hoặc Atlas)

### 1. Clone repository
```bash
git clone <repo-url>
cd <repo>
```

### 2. Cài đặt Backend
```bash
cd smart-whiteboard-digitizer/backend
python -m venv venv
source venv/bin/activate       # Linux/Mac
# venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

### 3. Cài đặt Frontend
```bash
# Trở lại thư mục smart-whiteboard-digitizer
cd ..
npm install
```

### 4. Cấu hình biến môi trường
Tạo file `.env` ở thư mục `smart-whiteboard-digitizer/backend` và `smart-whiteboard-digitizer` dựa trên các file `.env.example`:
```env
OPENAI_API_KEY=your_openai_api_key_here
MONGODB_URI=mongodb://localhost:27017
DATABASE_NAME=whiteboard_digitizer
JWT_SECRET=chuoi_ngau_nhien_it_nhat_32_ky_tu
```
Khóa OpenAI chỉ đặt ở backend; không dùng biến `VITE_*` cho bí mật.

Tài khoản giáo viên không tự đăng ký được, nhà phát triển cấp bằng lệnh (chạy trong `smart-whiteboard-digitizer`):
```bash
python backend/scripts/create_teacher.py gv@truong.vn "Nguyễn Văn A"
```

### 5. Nâng cấp dữ liệu cũ (chạy một lần)
Bảng tạo trước khi có phân quyền chưa có chủ sở hữu nên sẽ bị ẩn cho tới khi chạy:
```bash
python backend/scripts/migrate_security.py                               # xem trước
python backend/scripts/migrate_security.py --apply --owner gv@truong.vn  # thực hiện
```

## 🚀 Chạy (Running)

Bạn có thể chạy đồng thời cả Frontend và Backend từ thư mục `smart-whiteboard-digitizer`:
```bash
npm run dev
```

Hoặc chạy độc lập từng hệ thống:
- **Frontend**: `npm run dev:frontend` (Chạy trên port 3000)
- **Backend**: `npm run dev:backend` (Chạy trên port 8000)

## 🔐 Bảo mật
- Mọi API nghiệp vụ kiểm tra JWT, vai trò và quyền sở hữu ở backend.
- Trắc nghiệm được chấm ở server; đáp án chỉ gửi sau khi nộp; mỗi học sinh nộp một lần (chỉ mục duy nhất).
- Giới hạn tần suất cho đăng nhập, đăng ký và các lời gọi AI.
- Khi triển khai: đặt `JWT_SECRET`, `TRUST_PROXY_HEADERS=1`.

## 🧪 Kiểm thử và đánh giá
Các lệnh dưới đây (và lệnh nâng cấp dữ liệu ở mục 5) chạy trong thư mục `smart-whiteboard-digitizer`.
```bash
pip install -r backend/requirements-dev.txt
pytest backend/tests                                  # cần lệnh mongod; không gọi OpenAI
TEST_REPORT=$PWD/../docs/thesis_build/assets/func_tests.json pytest backend/tests   # cập nhật bảng kiểm thử trong báo cáo
python backend/scripts/eval_videos_longref.py <thư mục video> --cache <thư mục cache> --change 0.012 [--phase 1]  # video thật, ảnh tham chiếu giả
export EVAL_EMAIL=... EVAL_PASSWORD=...                 # tài khoản giáo viên trên máy chủ đang chạy
python backend/scripts/eval_ai.py ../docs/thesis_build/assets/ai_cases/cases.json --base http://127.0.0.1:8000  # OCR, công thức, quiz (gọi mô hình thật, tốn phí)
python ../docs/thesis_build/build.py                   # dựng lại báo cáo từ kết quả đo
```

> **Lưu ý phiên bản MinerU:** mã nguồn đọc kết quả bố cục theo khóa `label`/`bbox`/`index` và import `mineru.backend.pipeline`. Phép đo trong báo cáo dùng `mineru[pipeline]==3.0.9`; các bản 2.x trả khóa khác (`category_id`/`poly`) còn các bản 4.x không còn module này, nên `requirements.txt` hiện chưa ghim phiên bản có thể cài ra bản không tương thích.

## 💡 Sử dụng (Usage)
1. **Đăng nhập:** Giáo viên và Học sinh sẽ có giao diện Dashboard khác nhau.
2. **Xử lý Video (Dành cho Giáo viên):** Vào mục Upload Video, chọn video bài giảng để hệ thống tự động trích xuất ảnh bảng trắng.
3. **Số hóa ảnh bảng:** Chọn khung hình cần xử lý, hệ thống sẽ OCR và trả về cấu trúc nội dung. Người dùng có thể xem lại (human-in-the-loop), chỉnh sửa và xuất file PDF.
4. **Học tập (Dành cho Học sinh):** Truy cập Cổng học tập (LMS), học bài, làm bài tập trắc nghiệm và sử dụng khung Chat AI ở góc màn hình để hỏi đáp các kiến thức liên quan tới bài học.

---
*Ghi chú: Update `JOURNAL.md` và `WORKLOG.md` thường xuyên trong quá trình phát triển dự án.*
