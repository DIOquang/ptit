import json
import html

# Load extracted 51 files and 64 edges
with open('/tmp/51_files_extracted.json', 'r', encoding='utf-8') as f:
    files = json.load(f)

with open('/tmp/51_edges.json', 'r', encoding='utf-8') as f:
    edges = json.load(f)

files_by_id = {f['num']: f for f in files}

# Calculate in/out degrees for each file
in_degree = {f['num']: 0 for f in files}
out_degree = {f['num']: 0 for f in files}
for e in edges:
    if e['from'] in out_degree:
        out_degree[e['from']] += 1
    if e['to'] in in_degree:
        in_degree[e['to']] += 1

# Chapter definitions with column placement
chapter_defs = [
    # --- COLUMN 1: Foundation & Security ---
    {
        'id': 'ch1',
        'col': 1,
        'num': 1,
        'title': 'Chương 1: Data Contracts & Type Definitions',
        'category': 'frontend',
        'color': '#3b82f6',
        'bg_tint': 'rgba(59, 130, 246, 0.05)',
        'border_color': '#3b82f6',
        'icon': '📐',
        'desc': 'Hợp đồng kiểu dữ liệu TypeScript toàn hệ thống: Bảng số hóa, Khối nội dung OCR, Bài giảng, Bài tập.',
        'file_ids': [1, 2],
        'cols_grid': 'grid-cols-2'
    },
    {
        'id': 'ch2',
        'col': 1,
        'num': 2,
        'title': 'Chương 2: Cấu hình Hệ thống & Biến Môi trường',
        'category': 'config',
        'color': '#06b6d4',
        'bg_tint': 'rgba(6, 182, 212, 0.05)',
        'border_color': '#06b6d4',
        'icon': '⚙️',
        'desc': 'Cấu hình trung tâm AI Agent & MongoDB Atlas (backend) và Vite build/proxy (frontend).',
        'file_ids': [3, 4],
        'cols_grid': 'grid-cols-2'
    },
    {
        'id': 'ch3',
        'col': 1,
        'num': 3,
        'title': 'Chương 3: Tầng Xác thực & Phân quyền (Auth & RBAC)',
        'category': 'auth',
        'color': '#10b981',
        'bg_tint': 'rgba(16, 185, 129, 0.05)',
        'border_color': '#10b981',
        'icon': '🔒',
        'desc': 'Bảo mật mật khẩu Bcrypt, JWT token 24h, phân quyền vai trò Teacher/Student và Route Guards.',
        'file_ids': [5, 6, 7, 8, 9, 10],
        'cols_grid': 'grid-cols-2'
    },

    # --- COLUMN 2: Backend Core & AI Engines ---
    {
        'id': 'ch5',
        'col': 2,
        'num': 5,
        'title': 'Chương 5: Backend Core Server & Database Lifecycle',
        'category': 'backend',
        'color': '#ef4444',
        'bg_tint': 'rgba(239, 68, 68, 0.05)',
        'border_color': '#ef4444',
        'icon': '🚀',
        'desc': 'FastAPI app, MongoDB Atlas connection pool qua Motor async, tối ưu RAM PyTorch, Board CRUD, SPA hosting.',
        'file_ids': [13],
        'cols_grid': 'grid-cols-1'
    },
    {
        'id': 'ch6',
        'col': 2,
        'num': 6,
        'title': 'Chương 6: Pipeline AI Xử lý Video Bảng trắng',
        'category': 'ai',
        'color': '#f97316',
        'bg_tint': 'rgba(249, 115, 22, 0.05)',
        'border_color': '#f97316',
        'icon': '🎥',
        'desc': 'Phân vùng YOLOv8-seg xóa người giảng viên, thuật toán Masked Median Filter và SSE streaming.',
        'file_ids': [14, 15, 16],
        'cols_grid': 'grid-cols-3'
    },
    {
        'id': 'ch7',
        'col': 2,
        'num': 7,
        'title': 'Chương 7: Pipeline AI Nhận diện Layout & OCR Đa thể thức',
        'category': 'ai',
        'color': '#ec4899',
        'bg_tint': 'rgba(236, 72, 153, 0.05)',
        'border_color': '#ec4899',
        'icon': '📑',
        'desc': 'MinerU PPDocLayoutV2, UnimerNet LaTeX, song song hóa OCR Vision tiếng Việt và xuất ReportLab PDF.',
        'file_ids': [17, 18, 19],
        'cols_grid': 'grid-cols-3'
    },
    {
        'id': 'ch9',
        'col': 2,
        'num': 9,
        'title': 'Chương 9: Trợ lý Học tập AI Thông minh (RAG Chatbot)',
        'category': 'ai',
        'color': '#6366f1',
        'bg_tint': 'rgba(99, 102, 241, 0.05)',
        'border_color': '#6366f1',
        'icon': '🤖',
        'desc': 'LangChain ReAct Agent điều phối Tool Calling (Vector Search MongoDB, Quiz Generator) và Chat UI.',
        'file_ids': [28, 29, 30, 31, 32, 33],
        'cols_grid': 'grid-cols-3'
    },

    # --- COLUMN 3: Networking, LMS & Frontend UI ---
    {
        'id': 'ch4',
        'col': 3,
        'num': 4,
        'title': 'Chương 4: Tầng Giao tiếp Mạng & Client API (Networking)',
        'category': 'frontend',
        'color': '#8b5cf6',
        'bg_tint': 'rgba(139, 92, 246, 0.05)',
        'border_color': '#8b5cf6',
        'icon': '🌐',
        'desc': 'Tầng Client API duy nhất đóng gói 5 API groups kèm In-Memory Cache 5 phút và CSS utilities.',
        'file_ids': [11, 12],
        'cols_grid': 'grid-cols-2'
    },
    {
        'id': 'ch8',
        'col': 3,
        'num': 8,
        'title': 'Chương 8: LMS - Quản lý Bài giảng, Bài tập & Học tập',
        'category': 'lms',
        'color': '#14b8a6',
        'bg_tint': 'rgba(20, 184, 166, 0.05)',
        'border_color': '#14b8a6',
        'icon': '🎓',
        'desc': 'Quản lý Bài giảng ghép nhiều bảng, Đề thi trắc nghiệm, Nộp bài thi, Chấm điểm AI và Bảng xếp hạng.',
        'file_ids': [20, 21, 22, 23, 24, 25, 26, 27],
        'cols_grid': 'grid-cols-4'
    },
    {
        'id': 'ch10',
        'col': 3,
        'num': 10,
        'title': 'Chương 10: Frontend Main Application & UI Components',
        'category': 'frontend',
        'color': '#eab308',
        'bg_tint': 'rgba(234, 179, 8, 0.05)',
        'border_color': '#eab308',
        'icon': '💻',
        'desc': 'Giao diện chính Workspace số hóa bảng, Teacher/Student Dashboard, BoardContext & IndexedDB.',
        'file_ids': [34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45],
        'cols_grid': 'grid-cols-4'
    },

    # --- ROW 4: Scripts & Prototypes across bottom ---
    {
        'id': 'ch11',
        'col': 'bottom',
        'num': 11,
        'title': 'Chương 11: Scripts Tiện ích, Dữ liệu Khởi tạo & Nguyên mẫu',
        'category': 'scripts',
        'color': '#64748b',
        'bg_tint': 'rgba(100, 116, 139, 0.05)',
        'border_color': '#64748b',
        'icon': '🛠️',
        'desc': 'Seed database, download weights mô hình AI, sinh vector hàng loạt, git hook logging & prototype CLI.',
        'file_ids': [46, 47, 48, 49, 50, 51],
        'cols_grid': 'grid-cols-6'
    }
]

# Color map for edge types
edge_types = {
    'contract': {'color': '#3b82f6', 'badge': 'Type Contract', 'bg': 'rgba(59,130,246,0.15)', 'text': '#2563eb'},
    'env':      {'color': '#06b6d4', 'badge': 'Environment', 'bg': 'rgba(6,182,212,0.15)', 'text': '#0891b2'},
    'config':   {'color': '#0284c7', 'badge': 'Config & Secret', 'bg': 'rgba(2,132,199,0.15)', 'text': '#0369a1'},
    'proxy':    {'color': '#64748b', 'badge': 'Vite Proxy', 'bg': 'rgba(100,116,139,0.15)', 'text': '#475569'},
    'auth':     {'color': '#10b981', 'badge': 'Auth & RBAC', 'bg': 'rgba(16,185,129,0.15)', 'text': '#059669'},
    'api':      {'color': '#8b5cf6', 'badge': 'REST API Call', 'bg': 'rgba(139,92,246,0.15)', 'text': '#7c3aed'},
    'state':    {'color': '#10b981', 'badge': 'React Context', 'bg': 'rgba(16,185,129,0.15)', 'text': '#047857'},
    'route':    {'color': '#059669', 'badge': 'Route Guard', 'bg': 'rgba(5,150,105,0.15)', 'text': '#065f46'},
    'router':   {'color': '#ef4444', 'badge': 'Router Mount', 'bg': 'rgba(239,68,68,0.15)', 'text': '#dc2626'},
    'service':  {'color': '#f97316', 'badge': 'Service Call', 'bg': 'rgba(249,115,22,0.15)', 'text': '#ea580c'},
    'stream':   {'color': '#ea580c', 'badge': 'SSE Stream', 'bg': 'rgba(234,88,12,0.15)', 'text': '#c2410c'},
    'client':   {'color': '#f97316', 'badge': 'Client Service', 'bg': 'rgba(249,115,22,0.15)', 'text': '#ea580c'},
    'ui':       {'color': '#eab308', 'badge': 'UI Component', 'bg': 'rgba(234,179,8,0.15)', 'text': '#ca8a04'},
    'ai':       {'color': '#ec4899', 'badge': 'AI Pipeline', 'bg': 'rgba(236,72,153,0.15)', 'text': '#db2777'},
    'pdf':      {'color': '#be185d', 'badge': 'PDF Output', 'bg': 'rgba(190,24,93,0.15)', 'text': '#9d174d'},
    'lms':      {'color': '#14b8a6', 'badge': 'LMS Workflow', 'bg': 'rgba(20,184,166,0.15)', 'text': '#0d9488'},
    'rag':      {'color': '#6366f1', 'badge': 'ReAct / RAG Tool', 'bg': 'rgba(99,102,241,0.15)', 'text': '#4f46e5'},
    'script':   {'color': '#64748b', 'badge': 'Offline Script', 'bg': 'rgba(100,116,139,0.15)', 'text': '#475569'},
}

def render_chapter_block(ch):
    files_in_ch = [files_by_id[fid] for fid in ch['file_ids'] if fid in files_by_id]
    cards = []
    for f in files_in_ch:
        fid = f['num']
        fname = html.escape(f['filename'])
        fpath = html.escape(f['path'])
        frole = html.escape(f['role'][:130] + ('...' if len(f['role']) > 130 else ''))
        card = f'''
        <div class="file-node" id="node-{fid}" data-fid="{fid}" data-category="{ch['category']}">
          <div class="flex items-center justify-between mb-1">
            <span class="file-id-badge" style="background:{ch['color']};">#{fid}</span>
            <div class="flex items-center gap-1.5 text-[11px] font-mono text-[var(--muted-foreground)]">
              <span class="hover:text-[var(--foreground)]" title="Liên kết đến: {in_degree[fid]}">↙ {in_degree[fid]}</span>
              <span class="hover:text-[var(--foreground)]" title="Gọi đến file khác: {out_degree[fid]}">↗ {out_degree[fid]}</span>
            </div>
          </div>
          <div class="node-title" title="{fname}">{fname}</div>
          <div class="node-path" title="{fpath}">{fpath}</div>
          <div class="node-desc">{frole}</div>
        </div>
        '''
        cards.append(card)

    return f'''
    <div class="chapter-cluster" id="{ch['id']}" data-category="{ch['category']}" style="border-color:{ch['border_color']}; background:{ch['bg_tint']};">
      <div class="cluster-header">
        <div class="flex items-center gap-2">
          <span class="text-base">{ch['icon']}</span>
          <span class="cluster-title" style="color:{ch['color']}">{ch['title']}</span>
        </div>
        <span class="cluster-count" style="background:{ch['color']}; color:white;">{len(files_in_ch)} files</span>
      </div>
      <div class="cluster-desc">{ch['desc']}</div>
      <div class="grid {ch['cols_grid']} gap-3 mt-3">
        {''.join(cards)}
      </div>
    </div>
    '''

# Partition chapters into 3 columns and bottom row
col1_html = ''.join(render_chapter_block(ch) for ch in chapter_defs if ch['col'] == 1)
col2_html = ''.join(render_chapter_block(ch) for ch in chapter_defs if ch['col'] == 2)
col3_html = ''.join(render_chapter_block(ch) for ch in chapter_defs if ch['col'] == 3)
bottom_html = ''.join(render_chapter_block(ch) for ch in chapter_defs if ch['col'] == 'bottom')

full_html = f'''<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8">
  <title>Bản đồ Kiến trúc 51 Đầu mục File — Smart Whiteboard Digitizer & LMS</title>
  <script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
  <style>
    * {{ box-sizing: border-box; }}
    html, body {{
      margin: 0;
      padding: 0;
      width: 100%;
      height: 100%;
      overflow: hidden;
      background: var(--background);
      color: var(--foreground);
      font-family: system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      user-select: none;
    }}

    /* Fixed Top Control Bar */
    .top-toolbar {{
      position: fixed;
      top: 12px;
      left: 16px;
      right: 16px;
      z-index: 1000;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 10px 16px;
      box-shadow: 0 4px 20px rgba(0,0,0,0.12);
      backdrop-filter: blur(12px);
    }}

    /* Main Viewport that pans and zooms */
    .canvas-viewport {{
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      bottom: 0;
      overflow: hidden;
      cursor: grab;
      background-image: 
        radial-gradient(circle, var(--border) 1px, transparent 1px);
      background-size: 28px 28px;
    }}

    .canvas-viewport.is-dragging {{
      cursor: grabbing;
    }}

    /* 2D Canvas Board */
    .canvas-board {{
      position: absolute;
      top: 0;
      left: 0;
      transform-origin: 0 0;
      will-change: transform;
      padding: 95px 60px 80px 60px;
      width: 3200px;
    }}

    /* Global SVG overlay inside the canvas */
    svg#connectionsOverlay {{
      position: absolute;
      top: 0;
      left: 0;
      width: 100%;
      height: 100%;
      pointer-events: none;
      z-index: 20;
      overflow: visible;
    }}

    .edge-hit {{
      pointer-events: stroke;
      cursor: pointer;
    }}

    /* 3 Columns Layout */
    .architecture-grid {{
      display: grid;
      grid-template-columns: 660px 960px 1360px;
      gap: 32px;
      margin-bottom: 32px;
      align-items: start;
    }}

    .column-header {{
      font-size: 13px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      padding: 8px 12px;
      margin-bottom: 12px;
      border-radius: 8px;
      background: var(--accent);
      color: var(--muted-foreground);
      display: flex;
      align-items: center;
      gap: 8px;
    }}

    /* Chapter Cluster Box */
    .chapter-cluster {{
      position: relative;
      border-radius: 14px;
      border: 1.5px dashed;
      padding: 16px;
      margin-bottom: 24px;
      transition: all 0.2s ease;
      z-index: 10;
    }}

    .chapter-cluster.dimmed {{
      opacity: 0.2;
      filter: grayscale(0.7);
    }}

    .cluster-header {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 4px;
    }}

    .cluster-title {{
      font-size: 14px;
      font-weight: 700;
      letter-spacing: 0.02em;
    }}

    .cluster-count {{
      font-size: 11px;
      font-weight: 600;
      padding: 2px 8px;
      border-radius: 12px;
    }}

    .cluster-desc {{
      font-size: 12px;
      color: var(--muted-foreground);
      line-height: 1.4;
    }}

    /* File Node Card */
    .file-node {{
      background: var(--card);
      border: 1.5px solid var(--border);
      border-radius: 12px;
      padding: 12px 14px;
      cursor: pointer;
      position: relative;
      box-shadow: 0 1px 4px rgba(0,0,0,0.06);
      transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease, opacity 0.2s ease;
      z-index: 15;
    }}

    .file-node:hover {{
      transform: translateY(-3px) scale(1.02);
      box-shadow: 0 8px 20px rgba(0,0,0,0.14);
      border-color: var(--primary);
      z-index: 35;
    }}

    .file-node.active-selected {{
      border: 2px solid var(--primary) !important;
      box-shadow: 0 0 0 4px rgba(99, 102, 241, 0.25), 0 8px 24px rgba(0,0,0,0.18);
      z-index: 40;
    }}

    .file-node.dimmed {{
      opacity: 0.18;
      filter: grayscale(0.8);
    }}

    .file-id-badge {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      font-size: 11.5px;
      font-weight: 800;
      color: white;
      padding: 2px 8px;
      border-radius: 6px;
      letter-spacing: 0.04em;
    }}

    .node-title {{
      font-size: 13.5px;
      font-weight: 700;
      color: var(--foreground);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      margin-top: 3px;
    }}

    .node-path {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 11px;
      color: var(--muted-foreground);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      margin-bottom: 6px;
    }}

    .node-desc {{
      font-size: 11.5px;
      color: var(--muted-foreground);
      line-height: 1.45;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
      text-overflow: ellipsis;
    }}

    /* Edge classes */
    .edge-line {{
      transition: stroke-width 0.15s ease, opacity 0.15s ease;
    }}
    .edge-line.dimmed {{
      opacity: 0.05 !important;
    }}
    .edge-line.highlighted {{
      stroke-width: 3.5 !important;
      opacity: 1 !important;
    }}

    /* Floating Navigation Controls */
    .floating-nav {{
      position: fixed;
      bottom: 24px;
      left: 24px;
      z-index: 1000;
      display: flex;
      flex-direction: column;
      gap: 6px;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 6px;
      box-shadow: 0 4px 16px rgba(0,0,0,0.12);
      backdrop-filter: blur(10px);
    }}

    .nav-btn {{
      display: flex;
      align-items: center;
      justify-content: center;
      width: 36px;
      height: 36px;
      border-radius: 8px;
      font-size: 14px;
      font-weight: 700;
      color: var(--foreground);
      background: transparent;
      border: 1px solid transparent;
      cursor: pointer;
      transition: all 0.15s ease;
    }}

    .nav-btn:hover {{
      background: var(--accent);
      border-color: var(--border);
    }}

    /* Smart Tooltip */
    .smart-tooltip {{
      position: fixed;
      background: var(--card);
      border: 1.5px solid var(--border);
      border-radius: 12px;
      padding: 12px 16px;
      max-width: 400px;
      font-size: 12.5px;
      color: var(--foreground);
      box-shadow: 0 10px 28px rgba(0,0,0,0.25);
      z-index: 9999;
      pointer-events: none;
      display: none;
      backdrop-filter: blur(10px);
    }}

    /* Sticky Details Panel */
    .pinned-panel {{
      position: fixed;
      bottom: 24px;
      right: 24px;
      width: 440px;
      max-height: 520px;
      background: var(--card);
      border: 2px solid var(--primary);
      border-radius: 16px;
      padding: 18px;
      box-shadow: 0 14px 36px rgba(0,0,0,0.25);
      z-index: 9990;
      display: none;
      backdrop-filter: blur(12px);
    }}

    /* Legend Bar at Bottom */
    .bottom-legend {{
      position: fixed;
      bottom: 24px;
      left: 80px;
      right: 480px;
      z-index: 990;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 8px 16px;
      box-shadow: 0 4px 16px rgba(0,0,0,0.08);
      font-size: 11.5px;
      display: flex;
      align-items: center;
      gap: 16px;
      overflow-x: auto;
      white-space: nowrap;
      backdrop-filter: blur(8px);
    }}
  </style>
</head>
<body>
  <!-- Top Fixed Toolbar -->
  <div class="top-toolbar">
    <div class="flex flex-col md:flex-row md:items-center justify-between gap-3">
      <div class="flex items-center gap-3">
        <span class="text-xl">🗺️</span>
        <div>
          <div class="font-bold text-sm text-[var(--foreground)] flex items-center gap-2">
            <span>Kiến trúc Hệ thống 51 Files</span>
            <span class="px-2 py-0.5 rounded-full bg-blue-500/10 text-blue-500 text-[11px] font-semibold border border-blue-500/20">PTIT LMS</span>
          </div>
          <div class="text-[11px] text-[var(--muted-foreground)]">Kéo chuột để di chuyển canvas • Cuộn chuột để Phóng to / Thu nhỏ</div>
        </div>
      </div>

      <!-- Search & Filters -->
      <div class="flex items-center gap-2 flex-1 max-w-xl mx-2">
        <div class="relative w-full">
          <span class="absolute inset-y-0 left-0 flex items-center pl-3 text-[var(--muted-foreground)] text-xs">🔍</span>
          <input type="text" id="searchInput" placeholder="Tìm file (#1..#51, types.ts, main.py, video)..."
            class="w-full pl-8 pr-3 py-1.5 text-xs rounded-lg border border-[var(--border)] bg-[var(--background)] text-[var(--foreground)] focus:outline-none focus:ring-2 focus:ring-primary">
        </div>
      </div>

      <!-- Quick Toggles -->
      <div class="flex items-center gap-2 text-xs">
        <label class="flex items-center gap-1.5 cursor-pointer text-[var(--muted-foreground)] select-none">
          <input type="checkbox" id="toggleAllEdges" checked class="rounded border-[var(--border)] text-primary">
          <span>Hiện đường nối</span>
        </label>
        <button id="fitViewBtn" class="px-2.5 py-1 rounded-lg border border-[var(--border)] hover:bg-[var(--accent)] font-medium text-[var(--foreground)]">Toàn cảnh ⛶</button>
        <button id="resetViewBtn" class="px-2.5 py-1 rounded-lg border border-[var(--border)] hover:bg-[var(--accent)] text-[var(--muted-foreground)]">100%</button>
      </div>
    </div>
  </div>

  <!-- Interactive 2D Viewport -->
  <div class="canvas-viewport" id="viewport">
    <div class="canvas-board" id="canvasBoard">
      <!-- SVG Connection Layer inside the board -->
      <svg id="connectionsOverlay"></svg>

      <!-- 3 COLUMNS ARCHITECTURE -->
      <div class="architecture-grid">
        <!-- COLUMN 1 -->
        <div class="space-y-4">
          <div class="column-header">
            <span>🛡️</span> Cột 1: Nền tảng Dữ liệu &amp; Bảo mật
          </div>
          {col1_html}
        </div>

        <!-- COLUMN 2 -->
        <div class="space-y-4">
          <div class="column-header">
            <span>🧠</span> Cột 2: Backend Core &amp; 3 Pipeline AI
          </div>
          {col2_html}
        </div>

        <!-- COLUMN 3 -->
        <div class="space-y-4">
          <div class="column-header">
            <span>🌐</span> Cột 3: Client API, LMS Portal &amp; Giao diện
          </div>
          {col3_html}
        </div>
      </div>

      <!-- BOTTOM ROW SPAN: Scripts & Prototypes -->
      <div>
        <div class="column-header mb-3">
          <span>🛠️</span> Cột 4: Scripts Tiện ích, Dữ liệu Khởi tạo &amp; CLI Prototypes
        </div>
        {bottom_html}
      </div>
    </div>
  </div>

  <!-- Floating Navigation Controls -->
  <div class="floating-nav">
    <button class="nav-btn" id="zoomInBtn" title="Phóng to (+)">+</button>
    <button class="nav-btn" id="zoomOutBtn" title="Thu nhỏ (-)">−</button>
    <button class="nav-btn" id="zoomFitBtn" title="Xem toàn cảnh">⛶</button>
    <button class="nav-btn" id="zoomResetBtn" title="Kích thước gốc (100%)" style="font-size:11px;">1:1</button>
  </div>

  <!-- Legend Bar -->
  <div class="bottom-legend">
    <span class="font-bold text-[var(--foreground)]">Chú giải:</span>
    <span class="flex items-center gap-1.5"><span class="w-3.5 h-1 rounded" style="background:#3b82f6"></span> Type Contract</span>
    <span class="flex items-center gap-1.5"><span class="w-3.5 h-1 rounded" style="background:#8b5cf6"></span> REST API</span>
    <span class="flex items-center gap-1.5"><span class="w-3.5 h-1 rounded" style="background:#10b981"></span> Auth &amp; Context</span>
    <span class="flex items-center gap-1.5"><span class="w-3.5 h-1 rounded" style="background:#ef4444"></span> Router Mount</span>
    <span class="flex items-center gap-1.5"><span class="w-3.5 h-1 rounded" style="background:#f97316"></span> Video Stream</span>
    <span class="flex items-center gap-1.5"><span class="w-3.5 h-1 rounded" style="background:#ec4899"></span> Layout &amp; OCR</span>
    <span class="flex items-center gap-1.5"><span class="w-3.5 h-1 rounded" style="background:#6366f1"></span> ReAct AI Tool</span>
    <span class="flex items-center gap-1.5"><span class="w-3.5 h-1 rounded" style="background:#14b8a6"></span> LMS Flow</span>
  </div>

  <!-- Hover Tooltip -->
  <div class="smart-tooltip" id="tooltip">
    <div id="ttHeader" class="font-bold text-sm mb-1"></div>
    <div id="ttBadge" class="mb-2"></div>
    <div id="ttContent" class="text-xs text-[var(--muted-foreground)] leading-relaxed"></div>
    <div id="ttRels" class="mt-2 pt-2 border-t border-[var(--border)] text-xs text-[var(--muted-foreground)]"></div>
  </div>

  <!-- Pinned Panel -->
  <div class="pinned-panel" id="pinnedPanel">
    <div class="flex items-start justify-between gap-2 mb-2">
      <div>
        <div id="pinTitle" class="font-bold text-sm text-[var(--foreground)]"></div>
        <div id="pinPath" class="text-xs font-mono text-[var(--muted-foreground)]"></div>
      </div>
      <button id="closePinBtn" class="text-[var(--muted-foreground)] hover:text-[var(--foreground)] text-sm px-2 py-0.5 rounded border border-[var(--border)]">✕</button>
    </div>
    <div id="pinChapter" class="mb-2"></div>
    <div id="pinBody" class="text-xs text-[var(--muted-foreground)] max-h-72 overflow-y-auto pr-1 space-y-2 leading-relaxed"></div>
  </div>

  <!-- Scripts -->
  <script>
    const FILES_DATA = {json.dumps(files, ensure_ascii=False)};
    const EDGES_DATA = {json.dumps(edges, ensure_ascii=False)};
    const EDGE_TYPES = {json.dumps(edge_types, ensure_ascii=False)};

    const filesMap = {{}};
    FILES_DATA.forEach(f => {{ filesMap[f.num] = f; }});

    // Inbound & Outbound map
    const inEdges = {{}};
    const outEdges = {{}};
    FILES_DATA.forEach(f => {{
      inEdges[f.num] = [];
      outEdges[f.num] = [];
    }});
    EDGES_DATA.forEach(e => {{
      if (outEdges[e.from]) outEdges[e.from].push(e);
      if (inEdges[e.to]) inEdges[e.to].push(e);
    }});

    // DOM Elements
    const viewport = document.getElementById('viewport');
    const board = document.getElementById('canvasBoard');
    const svgOverlay = document.getElementById('connectionsOverlay');

    const tooltip = document.getElementById('tooltip');
    const ttHeader = document.getElementById('ttHeader');
    const ttBadge = document.getElementById('ttBadge');
    const ttContent = document.getElementById('ttContent');
    const ttRels = document.getElementById('ttRels');

    const pinnedPanel = document.getElementById('pinnedPanel');
    const pinTitle = document.getElementById('pinTitle');
    const pinPath = document.getElementById('pinPath');
    const pinChapter = document.getElementById('pinChapter');
    const pinBody = document.getElementById('pinBody');
    const closePinBtn = document.getElementById('closePinBtn');

    const searchInput = document.getElementById('searchInput');
    const toggleAllEdges = document.getElementById('toggleAllEdges');
    const fitViewBtn = document.getElementById('fitViewBtn');
    const resetViewBtn = document.getElementById('resetViewBtn');
    const zoomInBtn = document.getElementById('zoomInBtn');
    const zoomOutBtn = document.getElementById('zoomOutBtn');
    const zoomFitBtn = document.getElementById('zoomFitBtn');
    const zoomResetBtn = document.getElementById('zoomResetBtn');

    // Pan & Zoom Engine State
    let zoom = 0.55;
    let panX = 40;
    let panY = 20;
    let isDragging = false;
    let startX = 0, startY = 0;

    let selectedNodeId = null;
    let hoveredNodeId = null;
    let hoveredEdgeIdx = null;
    let showAllLines = true;

    function applyTransform() {{
      board.style.transform = `translate(${{panX}}px, ${{panY}}px) scale(${{zoom}})`;
    }}

    // Fit view to screen
    function fitToScreen() {{
      const vpW = window.innerWidth;
      const vpH = window.innerHeight;
      const boardW = 3200;
      const boardH = 2100;

      const scaleX = vpW / boardW;
      const scaleY = (vpH - 80) / boardH;
      zoom = Math.max(0.25, Math.min(scaleX, scaleY) * 0.92);
      panX = Math.max(20, (vpW - boardW * zoom) / 2);
      panY = 70;
      applyTransform();
    }}

    function resetZoom() {{
      zoom = 0.85;
      panX = 60;
      panY = 80;
      applyTransform();
    }}

    // Mouse Pan & Zoom listeners
    viewport.addEventListener('mousedown', (e) => {{
      // Only drag if clicking background, not inside a card or button
      if (e.target.closest('.file-node') || e.target.closest('button') || e.target.closest('input')) return;
      isDragging = true;
      startX = e.clientX - panX;
      startY = e.clientY - panY;
      viewport.classList.add('is-dragging');
    }});

    window.addEventListener('mousemove', (e) => {{
      if (!isDragging) return;
      panX = e.clientX - startX;
      panY = e.clientY - startY;
      applyTransform();
    }});

    window.addEventListener('mouseup', () => {{
      if (isDragging) {{
        isDragging = false;
        viewport.classList.remove('is-dragging');
      }}
    }});

    // Wheel Zoom
    viewport.addEventListener('wheel', (e) => {{
      e.preventDefault();
      const rect = viewport.getBoundingClientRect();
      const mouseX = e.clientX - rect.left;
      const mouseY = e.clientY - rect.top;

      const oldZoom = zoom;
      const delta = e.deltaY < 0 ? 1.12 : 0.89;
      zoom = Math.min(Math.max(0.2, zoom * delta), 1.8);

      // Zoom towards mouse pointer
      panX = mouseX - (mouseX - panX) * (zoom / oldZoom);
      panY = mouseY - (mouseY - panY) * (zoom / oldZoom);
      applyTransform();
    }}, {{ passive: false }});

    // Zoom Buttons
    zoomInBtn.addEventListener('click', () => {{
      zoom = Math.min(1.8, zoom * 1.2);
      applyTransform();
    }});
    zoomOutBtn.addEventListener('click', () => {{
      zoom = Math.max(0.2, zoom * 0.83);
      applyTransform();
    }});
    zoomFitBtn.addEventListener('click', fitToScreen);
    fitViewBtn.addEventListener('click', fitToScreen);
    zoomResetBtn.addEventListener('click', resetZoom);
    resetViewBtn.addEventListener('click', resetZoom);

    // Calculate node coordinates relative to canvas-board (local space)
    function getNodeAnchor(fid) {{
      const el = document.getElementById('node-' + fid);
      if (!el || el.offsetParent === null) return null;
      
      const bRect = board.getBoundingClientRect();
      const nRect = el.getBoundingClientRect();

      // Convert from screen viewport coordinates to untransformed board coordinates!
      const left = (nRect.left - bRect.left) / zoom;
      const top = (nRect.top - bRect.top) / zoom;
      const width = nRect.width / zoom;
      const height = nRect.height / zoom;

      return {{
        x: left + width / 2,
        y: top + height / 2,
        top: top,
        bottom: top + height,
        left: left,
        right: left + width,
        w: width,
        h: height
      }};
    }}

    // Path calculation
    function calcPath(p1, p2) {{
      const dx = p2.x - p1.x;
      const dy = p2.y - p1.y;
      
      let startX = p1.x, startY = p1.y;
      let endX = p2.x, endY = p2.y;

      if (Math.abs(dy) > Math.abs(dx)) {{
        if (dy > 0) {{
          startY = p1.bottom;
          endY = p2.top;
        }} else {{
          startY = p1.top;
          endY = p2.bottom;
        }}
        const cpOffset = Math.min(Math.abs(dy) * 0.45, 140);
        const cp1y = startY + (dy > 0 ? cpOffset : -cpOffset);
        const cp2y = endY - (dy > 0 ? cpOffset : -cpOffset);
        return `M ${{startX}} ${{startY}} C ${{startX}} ${{cp1y}}, ${{endX}} ${{cp2y}}, ${{endX}} ${{endY}}`;
      }} else {{
        if (dx > 0) {{
          startX = p1.right;
          endX = p2.left;
        }} else {{
          startX = p1.left;
          endX = p2.right;
        }}
        const cpOffset = Math.min(Math.abs(dx) * 0.45, 140);
        const cp1x = startX + (dx > 0 ? cpOffset : -cpOffset);
        const cp2x = endX - (dx > 0 ? cpOffset : -cpOffset);
        return `M ${{startX}} ${{startY}} C ${{cp1x}} ${{startY}}, ${{cp2x}} ${{endY}}, ${{endX}} ${{endY}}`;
      }}
    }}

    // Render SVG Edges
    function renderEdges() {{
      svgOverlay.innerHTML = '';

      const defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs');
      Object.entries(EDGE_TYPES).forEach(([typeKey, typeInfo]) => {{
        ['', '_hot'].forEach(suffix => {{
          const marker = document.createElementNS('http://www.w3.org/2000/svg', 'marker');
          marker.setAttribute('id', `marker-${{typeKey}}${{suffix}}`);
          marker.setAttribute('markerWidth', '9');
          marker.setAttribute('markerHeight', '9');
          marker.setAttribute('refX', '8');
          marker.setAttribute('refY', '3.5');
          marker.setAttribute('orient', 'auto');
          const poly = document.createElementNS('http://www.w3.org/2000/svg', 'polygon');
          poly.setAttribute('points', '0 0, 9 3.5, 0 7');
          poly.setAttribute('fill', typeInfo.color);
          poly.setAttribute('opacity', suffix ? '1' : '0.8');
          marker.appendChild(poly);
          defs.appendChild(marker);
        }});
      }});
      svgOverlay.appendChild(defs);

      EDGES_DATA.forEach((edge, idx) => {{
        const p1 = getNodeAnchor(edge.from);
        const p2 = getNodeAnchor(edge.to);
        if (!p1 || !p2) return;

        const typeInfo = EDGE_TYPES[edge.type] || {{ color: '#94a3b8' }};
        const d = calcPath(p1, p2);

        const isFromFocused = (selectedNodeId === edge.from) || (hoveredNodeId === edge.from);
        const isToFocused = (selectedNodeId === edge.to) || (hoveredNodeId === edge.to);
        const isFocused = isFromFocused || isToFocused;
        const isHovered = (hoveredEdgeIdx === idx);

        let isVisible = showAllLines || isFocused || isHovered;
        let isDimmed = !isFocused && !isHovered && (selectedNodeId !== null || hoveredNodeId !== null);

        if (!isVisible && !isFocused) return;

        const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');

        const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        path.setAttribute('d', d);
        path.setAttribute('fill', 'none');
        path.setAttribute('stroke', typeInfo.color);
        path.setAttribute('stroke-width', (isFocused || isHovered) ? '3.5' : '1.8');
        path.setAttribute('opacity', isDimmed ? '0.08' : ((isFocused || isHovered) ? '1' : '0.45'));
        path.setAttribute('marker-end', `url(#marker-${{edge.type}}${{(isFocused || isHovered) ? '_hot' : ''}})`);
        path.classList.add('edge-line');
        if (isDimmed) path.classList.add('dimmed');
        if (isFocused || isHovered) path.classList.add('highlighted');
        g.appendChild(path);

        // Hover Hit Area
        const hit = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        hit.setAttribute('d', d);
        hit.setAttribute('fill', 'none');
        hit.setAttribute('stroke', 'transparent');
        hit.setAttribute('stroke-width', '24');
        hit.classList.add('edge-hit');

        hit.addEventListener('mouseenter', (e) => {{
          hoveredEdgeIdx = idx;
          path.setAttribute('stroke-width', '3.8');
          path.setAttribute('opacity', '1');
          path.setAttribute('marker-end', `url(#marker-${{edge.type}}_hot)`);

          const fromF = filesMap[edge.from];
          const toF = filesMap[edge.to];
          showTooltip(e, {{
            header: `Mối quan hệ Kiến trúc`,
            badge: `<span class="px-2 py-0.5 rounded text-[11px] font-semibold" style="background:${{typeInfo.bg}}; color:${{typeInfo.text}};">${{typeInfo.badge}}</span>`,
            content: `
              <div class="flex items-center gap-2 mb-2 font-mono text-xs">
                <span class="px-2 py-1 rounded bg-[var(--accent)] font-bold text-[var(--foreground)]">#${{edge.from}} ${{fromF.filename}}</span>
                <span class="text-[var(--muted-foreground)]">➔</span>
                <span class="px-2 py-1 rounded bg-[var(--accent)] font-bold text-[var(--foreground)]">#${{edge.to}} ${{toF.filename}}</span>
              </div>
              <div class="mt-2 text-xs leading-relaxed text-[var(--foreground)]">${{edge.desc}}</div>
            `,
            rels: `Nhãn: <strong>${{edge.label}}</strong>`
          }});
        }});

        hit.addEventListener('mousemove', moveTooltip);

        hit.addEventListener('mouseleave', () => {{
          hoveredEdgeIdx = null;
          hideTooltip();
          renderEdges();
        }});

        g.appendChild(hit);
        svgOverlay.appendChild(g);
      }});
    }}

    // Tooltip handling
    function showTooltip(e, data) {{
      ttHeader.innerHTML = data.header || '';
      ttBadge.innerHTML = data.badge || '';
      ttContent.innerHTML = data.content || '';
      ttRels.innerHTML = data.rels || '';
      ttRels.style.display = data.rels ? 'block' : 'none';
      tooltip.style.display = 'block';
      moveTooltip(e);
    }}

    function moveTooltip(e) {{
      const tw = tooltip.offsetWidth;
      const th = tooltip.offsetHeight;
      const x = e.clientX + 16;
      const y = e.clientY - 10;
      tooltip.style.left = (x + tw > window.innerWidth - 12 ? e.clientX - tw - 16 : x) + 'px';
      tooltip.style.top = (y + th > window.innerHeight - 12 ? e.clientY - th - 12 : y) + 'px';
    }}

    function hideTooltip() {{
      tooltip.style.display = 'none';
    }}

    // Node Interaction
    function setupNodeInteractions() {{
      document.querySelectorAll('.file-node').forEach(node => {{
        const fid = parseInt(node.dataset.fid);
        const f = filesMap[fid];

        node.addEventListener('mouseenter', (e) => {{
          hoveredNodeId = fid;
          applyFocusState();

          const outs = outEdges[fid] || [];
          const ins = inEdges[fid] || [];
          
          let relsHtml = '';
          if (outs.length > 0) {{
            relsHtml += `<div class="mb-1"><strong>Gọi / Xuất tới (${{outs.length}}):</strong> ` + 
              outs.map(o => `<span class="underline decoration-indigo-400">#${{o.to}} ${{filesMap[o.to].filename}}</span>`).join(', ') + 
              `</div>`;
          }}
          if (ins.length > 0) {{
            relsHtml += `<div><strong>Được gọi bởi (${{ins.length}}):</strong> ` + 
              ins.map(i => `<span class="underline decoration-teal-400">#${{i.from}} ${{filesMap[i.from].filename}}</span>`).join(', ') + 
              `</div>`;
          }}

          showTooltip(e, {{
            header: `<div class="flex items-center gap-2">
                       <span class="file-id-badge" style="background:${{f.color}}">#${{fid}}</span>
                       <span>${{f.filename}}</span>
                     </div>`,
            badge: `<div class="text-[11px] font-mono text-[var(--muted-foreground)] mt-0.5">${{f.path}}</div>
                    <div class="inline-block mt-1 text-[11px] font-semibold px-2 py-0.5 rounded" style="background:${{f.color}}20; color:${{f.color}}">${{f.chapter}}</div>`,
            content: `
              <div class="mb-2"><strong>Vai trò:</strong> ${{f.role}}</div>
              ${{f.core ? `<div class="mt-1 pt-1 border-t border-[var(--border)] text-[11.5px]"><strong>Điểm cốt lõi:</strong> ${{f.core.slice(0, 220)}}...</div>` : ''}}
            `,
            rels: relsHtml || 'File độc lập hoặc chưa có phụ thuộc trực tiếp.'
          }});
        }});

        node.addEventListener('mousemove', moveTooltip);

        node.addEventListener('mouseleave', () => {{
          hoveredNodeId = null;
          hideTooltip();
          applyFocusState();
        }});

        node.addEventListener('click', () => {{
          if (selectedNodeId === fid) {{
            selectedNodeId = null;
            pinnedPanel.style.display = 'none';
          }} else {{
            selectedNodeId = fid;
            showPinnedPanel(f);
          }}
          applyFocusState();
        }});
      }});
    }}

    function showPinnedPanel(f) {{
      pinTitle.innerHTML = `<span class="px-2 py-0.5 rounded text-white text-xs font-bold mr-1.5" style="background:${{f.color}}">#${{f.num}}</span> ${{f.filename}}`;
      pinPath.textContent = f.path;
      pinChapter.innerHTML = `<span class="text-xs font-semibold px-2.5 py-0.5 rounded-full" style="background:${{f.color}}22; color:${{f.color}}">${{f.chapter}}</span>`;

      const outs = outEdges[f.num] || [];
      const ins = inEdges[f.num] || [];

      let outsHtml = outs.length ? outs.map(o => `
        <div class="p-2 rounded bg-[var(--background)] border border-[var(--border)] text-xs mb-1">
          <div class="font-semibold text-primary">➔ #${{o.to}} ${{filesMap[o.to].filename}} <span class="text-[11px] text-[var(--muted-foreground)]">(${{o.label}})</span></div>
          <div class="text-[11.5px] mt-0.5">${{o.desc}}</div>
        </div>
      `).join('') : '<div class="text-xs text-[var(--muted-foreground)] italic">Không có</div>';

      let insHtml = ins.length ? ins.map(i => `
        <div class="p-2 rounded bg-[var(--background)] border border-[var(--border)] text-xs mb-1">
          <div class="font-semibold text-teal-500">⬅ #${{i.from}} ${{filesMap[i.from].filename}} <span class="text-[11px] text-[var(--muted-foreground)]">(${{i.label}})</span></div>
          <div class="text-[11.5px] mt-0.5">${{i.desc}}</div>
        </div>
      `).join('') : '<div class="text-xs text-[var(--muted-foreground)] italic">Không có</div>';

      pinBody.innerHTML = `
        <div>
          <div class="font-bold text-xs text-[var(--foreground)] mb-1">🏛️ Vai trò & Ý nghĩa Kiến trúc:</div>
          <div>${{f.role}}</div>
        </div>
        ${{f.core ? `
          <div class="pt-2 border-t border-[var(--border)]">
            <div class="font-bold text-xs text-[var(--foreground)] mb-1">⭐ Điểm Cốt Lõi Cần Nắm:</div>
            <div>${{f.core}}</div>
          </div>
        ` : ''}}
        <div class="pt-2 border-t border-[var(--border)]">
          <div class="font-bold text-xs text-[var(--foreground)] mb-1.5">🔗 Các luồng tương tác (${{outs.length + ins.length}}):</div>
          <div class="font-semibold text-[11.5px] text-[var(--muted-foreground)] mb-1">Gọi đến file khác:</div>
          ${{outsHtml}}
          <div class="font-semibold text-[11.5px] text-[var(--muted-foreground)] mt-2 mb-1">Được gọi từ file khác:</div>
          ${{insHtml}}
        </div>
      `;

      pinnedPanel.style.display = 'block';
    }}

    closePinBtn.addEventListener('click', () => {{
      selectedNodeId = null;
      pinnedPanel.style.display = 'none';
      applyFocusState();
    }});

    function applyFocusState() {{
      const activeId = selectedNodeId !== null ? selectedNodeId : hoveredNodeId;

      document.querySelectorAll('.file-node').forEach(node => {{
        const fid = parseInt(node.dataset.fid);
        if (activeId === null) {{
          node.classList.remove('dimmed', 'active-selected');
        }} else if (fid === activeId) {{
          node.classList.remove('dimmed');
          if (selectedNodeId === fid) node.classList.add('active-selected');
        }} else {{
          const isConnected = outEdges[activeId]?.some(e => e.to === fid) || inEdges[activeId]?.some(e => e.from === fid);
          if (isConnected) {{
            node.classList.remove('dimmed');
          }} else {{
            node.classList.add('dimmed');
          }}
          node.classList.remove('active-selected');
        }}
      }});

      renderEdges();
    }}

    // Search filter & Pan to match
    searchInput.addEventListener('input', (e) => {{
      const q = e.target.value.toLowerCase().trim();
      let firstMatchAnchor = null;

      document.querySelectorAll('.file-node').forEach(node => {{
        const fid = parseInt(node.dataset.fid);
        const f = filesMap[fid];
        const match = !q || 
                      f.filename.toLowerCase().includes(q) || 
                      f.path.toLowerCase().includes(q) || 
                      f.role.toLowerCase().includes(q) ||
                      ('#' + fid) === q ||
                      fid.toString() === q;
        
        node.style.display = match ? 'block' : 'none';
        if (match && q && !firstMatchAnchor) {{
          firstMatchAnchor = getNodeAnchor(fid);
        }}
      }});

      // Auto pan to first matching file
      if (firstMatchAnchor && q.length >= 2) {{
        panX = window.innerWidth / 2 - firstMatchAnchor.x * zoom;
        panY = window.innerHeight / 2 - firstMatchAnchor.y * zoom;
        applyTransform();
      }}

      renderEdges();
    }});

    toggleAllEdges.addEventListener('change', (e) => {{
      showAllLines = e.target.checked;
      renderEdges();
    }});

    // Initialize
    window.addEventListener('load', () => {{
      setupNodeInteractions();
      fitToScreen();
      renderEdges();
    }});

    setTimeout(() => {{
      setupNodeInteractions();
      fitToScreen();
      renderEdges();
    }}, 150);
  </script>
</body>
</html>
'''

output_path = '/Users/quang/.gemini/antigravity/brain/38428834-9c1f-4248-bd07-cd4bb154efd4/repo_diagram.html'
with open(output_path, 'w', encoding='utf-8') as f:
    f.write(full_html)

print("Generated 2D spatial diagram successfully to:", output_path)
print("File size:", len(full_html), "bytes")
