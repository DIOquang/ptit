# Kiến trúc Hệ thống: Smart Whiteboard Digitizer & LMS

Tài liệu này mô tả kiến trúc tổng thể của hệ thống, bao gồm các thành phần chính và luồng dữ liệu tương tác giữa chúng.

---

## 1. Sơ đồ Kiến trúc Tổng thể

<p align="center">
  <img src="docs/images/flow_system_overview.png" alt="Kiến trúc Hệ thống Tổng thể" width="800"/>
</p>

```mermaid
graph TD
    %% Users
    User[Giáo viên / Học sinh] -->|Tương tác| Frontend
    
    %% Frontend
    subgraph Frontend [Frontend (React + Vite + TailwindCSS)]
        UI[Giao diện Người dùng]
        Dashboard[LMS Dashboard]
        Chat[Chatbot Interface]
        VideoUpload[Video Upload & Editor]
    end
    
    %% API / Backend
    Frontend <-->|HTTP/REST API & SSE| Backend
    
    subgraph Backend [Backend (FastAPI - Python)]
        Router[API Routers]
        VideoService[Video Processing Service\nYOLOv8-seg]
        MinerUService[MinerU & OCR Service]
        PDFGen[PDF Generator]
        Agent[AI Agent / LangChain]
        Auth[Auth & LMS Manager]
        
        Router --> VideoService
        Router --> MinerUService
        Router --> PDFGen
        Router --> Agent
        Router --> Auth
    end
    
    %% AI Models
    subgraph AI [AI Models / LLMs]
        GPT4o[GPT-4o API\nText/Agent/OCR]
        Embeddings[text-embedding-3-small]
        MinerU[MinerU Pipeline]
        YOLO[YOLOv8-seg\nPerson Masking]
        
        Agent <--> GPT4o
        MinerUService <--> GPT4o
        MinerUService <--> MinerU
        VideoService <--> YOLO
        Agent <--> Embeddings
    end
    
    %% Database
    subgraph Database [Cơ sở dữ liệu (MongoDB)]
        UsersCol[(Users)]
        BoardsCol[(Boards\nMetadata & Vector)]
        LMSCol[(Assignments / Submissions)]
        
        Backend <--> UsersCol
        Backend <--> BoardsCol
        Backend <--> LMSCol
    end
    
    %% Vector Search link
    Agent -.->|Vector Search| BoardsCol
```

---

## 2. Các Thành phần Chính

### 2.1. User (Người dùng)
Hệ thống phục vụ 2 đối tượng chính:
- **Giáo viên**: Tải lên video bảng giảng dạy, số hóa nội dung bảng, chỉnh sửa kết quả, xuất PDF và giao bài tập cho học sinh.
- **Học sinh**: Truy cập hệ thống LMS (Cổng học tập), xem bài giảng, làm bài tập (Quiz) và tương tác với AI Chatbot để hỏi đáp về bài học.

---

### 2.2. Frontend

<p align="center">
  <img src="docs/images/arch_frontend_components.png" alt="Kiến trúc Frontend" width="800"/>
</p>

- **Công nghệ**: React 19, Vite, TypeScript.
- **UI/UX**: Tailwind CSS, Shadcn UI, Framer Motion.
- **Kiến trúc 3 lớp:**

| Lớp | Thành phần | Mô tả |
|-----|-----------|-------|
| **User Interface Layer** | Teacher Dashboard | Upload video, quản lý bảng, xuất PDF, tạo bài tập |
| | Student LMS Portal | Xem bài giảng, làm quiz, bảng xếp hạng, PDF Viewer |
| | AI Chatbot Widget | Giao diện chat nổi ở góc màn hình |
| **Component Layer** | VideoUploader | Upload & xem trước frame trích xuất từ video |
| | BoardEditor | Chỉnh sửa nội dung đã OCR (human-in-the-loop) |
| | PDFViewer | Xem PDF nhúng trực tiếp trên trình duyệt |
| | QuizPlayer | Giao diện làm bài trắc nghiệm |
| | ChatInterface | Giao diện hỏi đáp AI Chatbot |
| **Service Layer** | REST API Client | Gọi HTTP requests tới Backend |
| | SSE Stream Handler | Nhận dữ liệu streaming (video processing, chatbot) |
| | State Management | Quản lý state ứng dụng bằng React Context |

---

### 2.3. Backend / API

<p align="center">
  <img src="docs/images/arch_backend_modules.png" alt="Kiến trúc Backend" width="800"/>
</p>

- **Công nghệ**: FastAPI (Python), bất đồng bộ (async).
- **Chức năng**: Cung cấp API Server làm trung tâm điều phối dữ liệu.
- **Các Module chính**:

| API Route | Service Module | Chức năng |
|-----------|---------------|-----------|
| `/api/video/*` | `video_service.py` | Xử lý video bằng AI (YOLOv8-seg) để loại bỏ người giảng, trích xuất frame bảng sạch (median filter). Hỗ trợ **SSE Streaming** tiến độ. |
| `/api/boards/*` | — | CRUD thao tác dữ liệu bảng trắng (tạo, đọc, cập nhật, xóa). |
| `/api/analyze/*` | `mineru_service.py` | Trích xuất và cấu trúc hóa nội dung từ ảnh bảng (Layout Parsing, OCR, LaTeX, Image Crop). Kết hợp MinerU + GPT-4o. |
| `/api/pdf/*` | `pdf_generator.py` | Xuất dữ liệu cấu trúc thành file PDF hoàn chỉnh (HTML → PDF Engine). |
| `/api/agent/*` | `agent/` | Logic AI Chatbot: LangChain ReAct Agent + Vector Search Tool. Hỗ trợ **SSE Streaming** câu trả lời. |
| `/api/auth/*` | `auth.py` | Xác thực người dùng (Teacher / Student). |
| `/api/lms/*` | — | Quản lý dữ liệu LMS: Lectures, Assignments, Submissions, Grading. |

**Data Layer:**
- **Motor** (Async MongoDB Driver) — Kết nối tới MongoDB Atlas.
- **OpenAI API Client** — Giao tiếp với GPT-4o và text-embedding-3-small.

---

### 2.4. Cơ sở dữ liệu (Database)

<p align="center">
  <img src="docs/images/arch_database_schema.png" alt="Database Schema" width="800"/>
</p>

- **Công nghệ**: MongoDB (MongoDB Atlas).
- **Collections chính:**

| Collection | Các trường quan trọng | Mô tả |
|-----------|----------------------|-------|
| **Users** | `_id`, `username`, `password_hash`, `role` | Tài khoản người dùng (teacher/student) |
| **Boards** | `_id`, `title`, `subject`, `summary`, `image_url`, `content[]`, `pdf_url`, **`vector_embedding`** | Dữ liệu bảng trắng đã số hóa. Trường `vector_embedding` (1536-dim float array) hỗ trợ Vector Search. |
| **Assignments** | `_id`, `title`, `board_ids[]`, `questions[]`, `due_date` | Bài tập do giáo viên tạo, liên kết với boards. |
| **Submissions** | `_id`, `student_id`, `assignment_id`, `answers[]`, `score`, `ai_feedback` | Kết quả bài làm của học sinh + phản hồi AI. |

- **Vector Database**: Lưu trữ các Vector Embeddings của các bảng trắng, hỗ trợ thuật toán **Atlas Vector Search** (ANN / Cosine Similarity) cho AI Chatbot tìm kiếm thông tin theo ngữ nghĩa.

---

### 2.5. AI Agent / LLM & Computer Vision

<p align="center">
  <img src="docs/images/arch_ai_models.png" alt="AI Models Architecture" width="800"/>
</p>

Hệ thống sử dụng 5 thành phần AI/ML chính:

| Mô hình | Loại | Vai trò | Input → Output |
|---------|------|---------|---------------|
| **YOLOv8-seg** | Computer Vision | Instance Segmentation — phát hiện và tạo mask người giảng viên | Video frames → Binary masks |
| **MinerU / PPDocLayoutV2** | Document AI | Phân tích bố cục trang tài liệu, phát hiện vùng text/formula/image/table | Ảnh bảng → Structured blocks (bounding boxes + labels) |
| **GPT-4o** | Large Language Model | Đa vai trò: OCR chữ viết tay tiếng Việt, phân tích quiz feedback, suy luận chatbot | Images + Text prompts → Structured text, LaTeX, JSON |
| **text-embedding-3-small** | Vector Embeddings | Chuyển đổi nội dung văn bản thành vector 1536 chiều | Board content text → Dense vector representations |
| **LangChain Agent (ReAct)** | AI Orchestration | Điều phối thông minh: phân tích câu hỏi → chọn tool → trả lời | User question → Tool calls → Contextual answer |

**AI Agent Architecture:**
- Xây dựng bằng **LangChain Agent** với Tool Calling (**ReAct architecture** — Reason + Act loop).
- Agent có khả năng phân tích câu hỏi người dùng và quyết định gọi các "Tools" (ví dụ: Vector Search Tool truy vấn MongoDB) để lấy ngữ cảnh trước khi trả lời.

---

## 3. Luồng dữ liệu chính (Main Data Flow)

### Luồng 1: Tải lên và Số hóa Video (Video Extraction)

<p align="center">
  <img src="docs/images/flow_video_extraction.png" alt="Luồng trích xuất Video Bảng Trắng" width="800"/>
</p>

**Quy trình chi tiết:**
1. **User** tải video quay bảng lên qua **Frontend**.
2. **Frontend** gọi API `/api/video/process` truyền file video lên **Backend**.
3. **Backend (Video Service)** lấy mẫu frame (mỗi 6 frames) và chạy mô hình `YOLOv8-seg` để tạo segmentation mask cho người giảng viên.
4. Thuật toán **Masked Median Filtering** tổng hợp nhiều frame đã mask, xây dựng lại vùng bị che khuất để tạo ảnh bảng hoàn chỉnh.
5. Quá trình xử lý trả kết quả theo dạng luồng (**SSE Streaming**) về **Frontend** để người dùng xem trực tiếp tiến độ từng frame.
6. Người dùng chọn lọc và lưu các bảng đã trích xuất thành công vào **Database**.

---

### Luồng 2: Phân tích & Cấu trúc hóa Nội dung (Digitization & OCR)

<p align="center">
  <img src="docs/images/flow_digitization_ocr.png" alt="Luồng Số hóa và OCR Nội dung" width="800"/>
</p>

**Quy trình chi tiết:**
1. Từ **Frontend**, người dùng chọn phân tích ảnh bảng.
2. **Backend** nhận ảnh và chuyển cho **MinerU** phân tích bố cục → phát hiện các vùng nội dung (text, formula, image, table).
3. Xử lý song song 3 nhánh:
   - **Nhánh A**: Chữ viết tay → **GPT-4o OCR** → Văn bản sạch (tiếng Việt).
   - **Nhánh B**: Công thức toán → **LaTeX Recognition** → Mã LaTeX chuẩn.
   - **Nhánh C**: Bảng/Biểu đồ → Cắt ảnh & phân loại → Image crop + HTML table.
4. Hệ thống trả về cấu trúc nội dung hoàn chỉnh → Người dùng **xem lại và chỉnh sửa** (Human-in-the-loop).
5. Khi dữ liệu được lưu, **Backend** tự động chạy **Background Task** tạo vector embedding (thông qua `text-embedding-3-small`) từ tiêu đề, tóm tắt và nội dung văn bản, sau đó lưu vector này vào **MongoDB**.
6. Nội dung đã chỉnh sửa được xuất thành file **PDF chất lượng cao** qua **PDF Generator**.

---

### Luồng 3: Hỏi đáp thông minh cùng AI (Semantic Search Chatbot)

<p align="center">
  <img src="docs/images/flow_ai_chatbot.png" alt="Luồng AI Chatbot Semantic Search" width="800"/>
</p>

**Quy trình chi tiết:**
1. **Học sinh** nhập câu hỏi vào giao diện Chatbot trên **Frontend**.
2. Tin nhắn được gửi tới `/api/agent/chat` tại **Backend**.
3. **LangChain Agent (ReAct)** phân tích ý định câu hỏi. Nếu câu hỏi yêu cầu kiến thức bài học, Agent kích hoạt **Vector Search Tool**.
4. Tool gọi API OpenAI (`text-embedding-3-small`) để tạo embedding cho câu hỏi, rồi truy vấn **MongoDB Atlas** tìm các "Bảng" (Boards) có **Cosine Similarity** cao nhất.
5. **Agent** dùng dữ liệu tìm được (Text, Tóm tắt bài giảng) như một ngữ cảnh (Context) để tổng hợp câu trả lời thông qua **GPT-4o**.
6. Câu trả lời được **stream** từng phần về **Frontend** qua SSE.

> 🌐 *Chatbot tự động phát hiện ngôn ngữ trên bảng và trả lời bằng cùng ngôn ngữ đó.*

---

### Luồng 4: Xử lý bài tập và tự động Feedback (LMS Flow)

<p align="center">
  <img src="docs/images/flow_lms_quiz.png" alt="Luồng LMS và Đánh giá AI" width="800"/>
</p>

**Quy trình chi tiết:**
1. **Giáo viên** tạo Assignment trên Dashboard, kèm bảng trắng đã số hóa và câu hỏi trắc nghiệm.
2. **Học sinh** đăng nhập Cổng học tập (LMS), truy cập bài giảng (PDF Viewer nhúng) và làm bài Quiz.
3. **Backend** tự động chấm điểm và lưu kết quả (Submission).
4. **Backend** gửi thông tin bài làm tới **LLM (GPT-4o)** để phân tích:
   - ✅ Điểm mạnh của học sinh.
   - ⚠️ Điểm yếu cần cải thiện.
   - 💡 Lời khuyên học tập cá nhân hóa.
5. Feedback tự động được trả về và lưu trữ, **Học sinh** có thể xem lại đánh giá chi tiết này ngay trên **Frontend**.
