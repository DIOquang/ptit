import json
import html

# Load extracted 51 files and 64 edges
with open('/tmp/51_files_extracted.json', 'r', encoding='utf-8') as f:
    files = json.load(f)

with open('/tmp/51_edges.json', 'r', encoding='utf-8') as f:
    edges = json.load(f)

# Chapter definitions
chapter_defs = [
    {
        'id': 'ch1',
        'num': 1,
        'title': 'Chương 1: Data Contracts & Type Definitions',
        'category': 'frontend',
        'color': '#3b82f6',
        'bg_tint': 'rgba(59, 130, 246, 0.05)',
        'border_color': '#3b82f6',
        'icon': '📐',
        'desc': 'Hợp đồng kiểu dữ liệu TypeScript toàn hệ thống: Bảng số hóa, Khối nội dung OCR, Bài giảng, Bài tập.',
        'file_ids': [1, 2]
    },
    {
        'id': 'ch2',
        'num': 2,
        'title': 'Chương 2: Cấu hình Hệ thống & Biến Môi trường',
        'category': 'config',
        'color': '#06b6d4',
        'bg_tint': 'rgba(6, 182, 212, 0.05)',
        'border_color': '#06b6d4',
        'icon': '⚙️',
        'desc': 'Cấu hình trung tâm AI Agent & MongoDB Atlas (backend) và Vite build/proxy (frontend).',
        'file_ids': [3, 4]
    },
    {
        'id': 'ch5',
        'num': 5,
        'title': 'Chương 5: Backend Core Server & Database Lifecycle',
        'category': 'backend',
        'color': '#ef4444',
        'bg_tint': 'rgba(239, 68, 68, 0.05)',
        'border_color': '#ef4444',
        'icon': '🚀',
        'desc': 'FastAPI app, MongoDB Atlas connection pool qua Motor async, tối ưu RAM PyTorch, Board CRUD, SPA hosting.',
        'file_ids': [13]
    },
    {
        'id': 'ch4',
        'num': 4,
        'title': 'Chương 4: Tầng Giao tiếp Mạng & Client API (Networking)',
        'category': 'frontend',
        'color': '#8b5cf6',
        'bg_tint': 'rgba(139, 92, 246, 0.05)',
        'border_color': '#8b5cf6',
        'icon': '🌐',
        'desc': 'Tầng Client API duy nhất đóng gói 5 API groups kèm In-Memory Cache 5 phút và CSS utilities.',
        'file_ids': [11, 12]
    },
    {
        'id': 'ch3',
        'num': 3,
        'title': 'Chương 3: Tầng Xác thực & Phân quyền (Auth & RBAC)',
        'category': 'auth',
        'color': '#10b981',
        'bg_tint': 'rgba(16, 185, 129, 0.05)',
        'border_color': '#10b981',
        'icon': '🔒',
        'desc': 'Bảo mật mật khẩu Bcrypt, JWT token 24h, phân quyền vai trò Teacher/Student và Route Guards.',
        'file_ids': [5, 6, 7, 8, 9, 10]
    },
    {
        'id': 'ch6',
        'num': 6,
        'title': 'Chương 6: Pipeline AI Xử lý Video Bảng trắng',
        'category': 'ai',
        'color': '#f97316',
        'bg_tint': 'rgba(249, 115, 22, 0.05)',
        'border_color': '#f97316',
        'icon': '🎥',
        'desc': 'Phân vùng YOLOv8-seg xóa người giảng viên, thuật toán Masked Median Filter và SSE streaming.',
        'file_ids': [14, 15, 16]
    },
    {
        'id': 'ch7',
        'num': 7,
        'title': 'Chương 7: Pipeline AI Nhận diện Layout & OCR Đa thể thức',
        'category': 'ai',
        'color': '#ec4899',
        'bg_tint': 'rgba(236, 72, 153, 0.05)',
        'border_color': '#ec4899',
        'icon': '📑',
        'desc': 'MinerU PPDocLayoutV2, UnimerNet LaTeX, song song hóa OCR Vision tiếng Việt và xuất ReportLab PDF.',
        'file_ids': [17, 18, 19]
    },
    {
        'id': 'ch9',
        'num': 9,
        'title': 'Chương 9: Trợ lý Học tập AI Thông minh (RAG Chatbot)',
        'category': 'ai',
        'color': '#6366f1',
        'bg_tint': 'rgba(99, 102, 241, 0.05)',
        'border_color': '#6366f1',
        'icon': '🤖',
        'desc': 'LangChain ReAct Agent điều phối Tool Calling (Vector Search MongoDB, Quiz Generator) và Chat UI.',
        'file_ids': [28, 29, 30, 31, 32, 33]
    },
    {
        'id': 'ch8',
        'num': 8,
        'title': 'Chương 8: LMS - Quản lý Bài giảng, Bài tập & Học tập',
        'category': 'lms',
        'color': '#14b8a6',
        'bg_tint': 'rgba(20, 184, 166, 0.05)',
        'border_color': '#14b8a6',
        'icon': '🎓',
        'desc': 'Quản lý Bài giảng ghép nhiều bảng, Đề thi trắc nghiệm, Nộp bài thi, Chấm điểm AI và Bảng xếp hạng.',
        'file_ids': [20, 21, 22, 23, 24, 25, 26, 27]
    },
    {
        'id': 'ch10',
        'num': 10,
        'title': 'Chương 10: Frontend Main Application & UI Components',
        'category': 'frontend',
        'color': '#eab308',
        'bg_tint': 'rgba(234, 179, 8, 0.05)',
        'border_color': '#eab308',
        'icon': '💻',
        'desc': 'Giao diện chính Workspace số hóa bảng, Teacher/Student Dashboard, BoardContext & IndexedDB.',
        'file_ids': [34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45]
    },
    {
        'id': 'ch11',
        'num': 11,
        'title': 'Chương 11: Scripts Tiện ích, Dữ liệu Khởi tạo & Nguyên mẫu',
        'category': 'scripts',
        'color': '#64748b',
        'bg_tint': 'rgba(100, 116, 139, 0.05)',
        'border_color': '#64748b',
        'icon': '🛠️',
        'desc': 'Seed database, download weights mô hình AI, sinh vector hàng loạt, git hook logging & prototype CLI.',
        'file_ids': [46, 47, 48, 49, 50, 51]
    }
]

print("Ready to assemble HTML.")
