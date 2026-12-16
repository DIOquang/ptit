import json

with open('/tmp/51_files_cleaned_study.json', 'r', encoding='utf-8') as f:
    files = json.load(f)

html_content = r'''<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8">
  <title>Ứng Dụng Ôn Luyện 51 Files — Smart Whiteboard Digitizer & LMS</title>
  <script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0;
      padding: 16px;
      background: var(--background);
      color: var(--foreground);
      font-family: system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      min-height: 100vh;
    }

    .card-container {
      max-width: 840px;
      margin: 0 auto;
    }

    .study-card {
      background: var(--card);
      border: 1.5px solid var(--border);
      border-radius: 18px;
      box-shadow: 0 4px 20px rgba(0,0,0,0.06);
      transition: all 0.2s ease;
    }

    .success-pulse {
      animation: pulseGreen 0.4s ease-in-out;
    }

    .error-shake {
      animation: shakeRed 0.4s ease-in-out;
    }

    @keyframes pulseGreen {
      0% { transform: scale(1); }
      50% { transform: scale(1.02); border-color: #10b981; box-shadow: 0 0 20px rgba(16, 185, 129, 0.3); }
      100% { transform: scale(1); }
    }

    @keyframes shakeRed {
      0%, 100% { transform: translateX(0); }
      20%, 60% { transform: translateX(-8px); border-color: #ef4444; }
      40%, 80% { transform: translateX(8px); border-color: #ef4444; }
    }

    .progress-bar-fill {
      transition: width 0.35s ease;
      background: linear-gradient(90deg, #3b82f6, #10b981);
    }

    .confetti-canvas {
      position: fixed;
      top: 0;
      left: 0;
      width: 100%;
      height: 100%;
      pointer-events: none;
      z-index: 9999;
    }

    /* Auto advance progress line */
    .auto-advance-bar {
      height: 4px;
      background: var(--primary);
      width: 0%;
      transition: width linear;
      border-radius: 2px;
    }

    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: rgba(140,140,140,0.3); border-radius: 3px; }
    ::-webkit-scrollbar-thumb:hover { background: rgba(140,140,140,0.5); }
  </style>
</head>
<body class="p-3 sm:p-5">
  <canvas id="confettiCanvas" class="confetti-canvas"></canvas>

  <div class="card-container space-y-4">
    <!-- Header Card -->
    <header class="study-card p-4 sm:p-5">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <div class="flex items-center gap-2">
            <span class="text-2xl">🧠</span>
            <h1 class="text-lg sm:text-xl font-bold">Luyện Trí Nhớ: 51 Đầu Mục File Kiến Trúc</h1>
          </div>
          <p class="text-xs text-[var(--muted-foreground)] mt-1">
            Đọc chức năng ➔ Gõ đúng tên file. Thuật toán Spaced Repetition lặp lại câu sai cho đến khi thuộc toàn bộ 100%!
          </p>
        </div>

        <!-- Audio & Mode toggles -->
        <div class="flex items-center gap-2 self-start sm:self-auto flex-wrap">
          <button id="soundToggleBtn" class="p-2 rounded-lg border border-[var(--border)] hover:bg-[var(--accent)] text-xs flex items-center gap-1.5" title="Bật/Tắt Âm thanh">
            <span id="soundIcon">🔊</span>
            <span class="hidden sm:inline text-[11px] font-medium">Âm thanh</span>
          </button>
          <button id="showCheatSheetBtn" class="p-2 rounded-lg border border-[var(--border)] hover:bg-[var(--accent)] text-xs flex items-center gap-1.5" title="Xem danh sách 51 files">
            <span>📋</span>
            <span class="hidden sm:inline text-[11px] font-medium">Danh sách (51)</span>
          </button>
          <button id="resetSessionBtn" class="p-2 rounded-lg border border-[var(--border)] hover:bg-[var(--accent)] text-xs flex items-center gap-1.5 text-red-500" title="Bắt đầu lại từ đầu">
            <span>🔄</span>
            <span class="hidden sm:inline text-[11px] font-medium">Làm mới</span>
          </button>
        </div>
      </div>

      <!-- Mode Selector, Chapter Filter & Auto-Next Toggle -->
      <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 mt-4 pt-3 border-t border-[var(--border)]">
        <!-- Study Mode -->
        <div class="flex items-center gap-2 text-xs">
          <span class="font-bold text-[var(--muted-foreground)]">Chế độ:</span>
          <div class="inline-flex rounded-lg border border-[var(--border)] p-0.5 bg-[var(--background)]">
            <button id="modeTypingBtn" class="mode-btn px-2.5 py-1 rounded-md font-semibold bg-[var(--accent)] text-[var(--foreground)]">⌨️ Gõ tên</button>
            <button id="modeChoiceBtn" class="mode-btn px-2.5 py-1 rounded-md text-[var(--muted-foreground)] hover:text-[var(--foreground)]">🔘 Trắc nghiệm</button>
          </div>
        </div>

        <!-- Filter by chapter -->
        <div class="flex items-center gap-2 text-xs">
          <span class="font-bold text-[var(--muted-foreground)]">Phạm vi:</span>
          <select id="chapterFilterSelect" class="bg-[var(--background)] border border-[var(--border)] text-[var(--foreground)] rounded-lg px-2 py-1 text-xs focus:outline-none focus:ring-1 focus:ring-primary w-full max-w-[190px]">
            <option value="all">Toàn bộ 11 Chương (51)</option>
            <option value="1">Chương 1: Data Contracts (2)</option>
            <option value="2">Chương 2: Cấu hình Hệ thống (2)</option>
            <option value="3">Chương 3: Auth & RBAC (6)</option>
            <option value="4">Chương 4: Networking & API (2)</option>
            <option value="5">Chương 5: Backend Core (1)</option>
            <option value="6">Chương 6: AI Video Pipeline (3)</option>
            <option value="7">Chương 7: AI Layout & OCR (3)</option>
            <option value="8">Chương 8: LMS Core (8)</option>
            <option value="9">Chương 9: RAG Chatbot (6)</option>
            <option value="10">Chương 10: Frontend App (12)</option>
            <option value="11">Chương 11: Scripts & Proto (6)</option>
          </select>
        </div>

        <!-- Auto Advance Toggle -->
        <div class="flex items-center gap-2 text-xs sm:justify-end">
          <label class="flex items-center gap-1.5 cursor-pointer text-[var(--muted-foreground)] hover:text-[var(--foreground)] select-none">
            <input type="checkbox" id="autoAdvanceToggle" class="rounded border-[var(--border)] text-primary">
            <span>Tự động chuyển câu (3s)</span>
          </label>
        </div>
      </div>

      <!-- Progress Bar & Quick Stats -->
      <div class="mt-4 pt-3 border-t border-[var(--border)]">
        <div class="flex items-center justify-between text-xs mb-1.5">
          <div class="flex items-center gap-3">
            <span class="font-bold">Tiến độ thuộc: <span id="masteredCountText" class="text-emerald-500 font-extrabold">0</span> / <span id="totalPoolText">51</span></span>
            <span class="text-[var(--muted-foreground)]">(<span id="percentMasteredText">0%</span>)</span>
          </div>
          <div class="flex items-center gap-3">
            <span class="flex items-center gap-1 font-semibold text-amber-500" title="Chuỗi trả lời đúng liên tiếp">
              <span>🔥</span> <span id="streakCount">0</span>
            </span>
            <span class="text-[var(--muted-foreground)] text-[11px]" title="Số câu cần ôn lại sau khi làm sai">
              Cần ôn lại: <strong id="repeatQueueCount" class="text-red-500">0</strong>
            </span>
          </div>
        </div>

        <div class="w-full bg-[var(--accent)] rounded-full h-2.5 overflow-hidden border border-[var(--border)]">
          <div id="progressBarFill" class="progress-bar-fill h-full rounded-full" style="width: 0%;"></div>
        </div>
      </div>
    </header>

    <!-- Main Study Question Card -->
    <main id="quizMainCard" class="study-card p-5 sm:p-6 relative">
      <!-- Top meta tags: Question index, Chapter, Cue -->
      <div class="flex flex-wrap items-center justify-between gap-2 mb-4">
        <div class="flex items-center gap-2">
          <span id="qIndexBadge" class="text-xs px-2.5 py-0.5 rounded-full font-bold bg-[var(--accent)] text-[var(--foreground)]">Câu hỏi</span>
          <span id="qChapterBadge" class="text-xs px-2.5 py-0.5 rounded-full font-semibold border">Chương</span>
        </div>
        <div id="repeatStatusBadge" class="text-[11px] px-2 py-0.5 rounded-full font-bold hidden bg-amber-500/10 text-amber-500 border border-amber-500/20">
          🔁 Đang lặp lại câu sai
        </div>
      </div>

      <!-- Question Title -->
      <div class="text-xs font-bold uppercase tracking-wider text-[var(--muted-foreground)] mb-1">
        ❓ File nào trong dự án đảm nhận chức năng sau đây?
      </div>

      <!-- Function Description (The Question Content) -->
      <div id="questionRoleBox" class="text-sm sm:text-base font-medium leading-relaxed p-4 rounded-xl bg-[var(--background)] border border-[var(--border)] text-[var(--foreground)] mb-4">
        Đang tải câu hỏi...
      </div>

      <!-- Clue Accordion -->
      <div class="mb-4">
        <button id="toggleClueBtn" class="text-xs font-semibold text-primary hover:underline flex items-center gap-1">
          <span>💡 Xem điểm cốt lõi (Gợi ý thêm)</span>
        </button>
        <div id="clueContentBox" class="hidden mt-2 p-3 rounded-lg bg-[var(--background)] border border-[var(--border)] text-xs text-[var(--muted-foreground)] leading-relaxed">
        </div>
      </div>

      <!-- Mode 1: Typing Input Form -->
      <div id="typingFormWrap" class="space-y-3">
        <div class="flex flex-col sm:flex-row gap-2">
          <div class="relative flex-1">
            <input type="text" id="answerInput" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false"
              placeholder="Nhập tên file (VD: video_service.py hoặc types.ts)..."
              class="w-full px-4 py-3 text-sm sm:text-base font-mono rounded-xl border-2 border-[var(--border)] bg-[var(--background)] text-[var(--foreground)] focus:outline-none focus:border-primary transition-all">
          </div>
          <!-- Action Button: Switches between "Kiểm tra" and "Sang câu tiếp theo" -->
          <button id="submitAnswerBtn" class="px-6 py-3 rounded-xl bg-primary text-white font-bold text-sm hover:opacity-90 transition-all flex items-center justify-center gap-1.5 shadow-sm min-w-[140px]">
            <span id="submitBtnText">Kiểm tra</span>
            <span id="submitBtnHint" class="text-xs opacity-80">(Enter)</span>
          </button>
        </div>

        <!-- Help buttons: First letter clue, Give up -->
        <div class="flex items-center justify-between text-xs pt-1">
          <div class="flex items-center gap-2">
            <button id="hintFirstLetterBtn" class="text-[var(--muted-foreground)] hover:text-[var(--foreground)] underline">
              🔤 Gợi ý ký tự
            </button>
            <span class="text-[var(--border)]">•</span>
            <button id="hintExtBtn" class="text-[var(--muted-foreground)] hover:text-[var(--foreground)] underline">
              🏷️ Gợi ý đuôi tệp
            </button>
          </div>
          <button id="giveUpBtn" class="text-red-500 hover:text-red-600 font-semibold underline flex items-center gap-1">
            <span>🏳️ Chưa nhớ</span>
            <span class="opacity-80">(Xem đáp án &amp; Lặp lại sau)</span>
          </button>
        </div>
      </div>

      <!-- Mode 2: Multiple Choice Options Form -->
      <div id="choiceFormWrap" class="hidden grid grid-cols-1 sm:grid-cols-2 gap-3">
        <!-- 4 choice buttons generated dynamically -->
      </div>

      <!-- Result Banner (Appears after answer checked or give up clicked) -->
      <div id="resultBanner" class="hidden mt-5 p-5 rounded-2xl border leading-relaxed shadow-sm">
        <div class="flex items-start justify-between gap-2 mb-3">
          <div class="flex items-center gap-2">
            <span id="resultIcon" class="text-2xl">✅</span>
            <span id="resultTitle" class="font-bold text-base sm:text-lg"></span>
          </div>
          <span class="text-xs font-mono text-[var(--muted-foreground)] px-2 py-0.5 rounded bg-[var(--accent)]">Enter ↵</span>
        </div>

        <!-- Answer Details Card -->
        <div class="mt-3 pt-3 border-t border-[var(--border)] grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs bg-[var(--background)] p-3.5 rounded-xl border border-[var(--border)]">
          <div>
            <span class="text-[var(--muted-foreground)] font-semibold">Tên file chuẩn xác:</span>
            <div id="correctFileName" class="font-mono font-bold text-base text-[var(--foreground)] mt-0.5 text-primary"></div>
          </div>
          <div>
            <span class="text-[var(--muted-foreground)] font-semibold">Đường dẫn đầy đủ:</span>
            <div id="correctFilePath" class="font-mono text-xs text-[var(--foreground)] mt-0.5"></div>
          </div>
        </div>

        <div id="requeueNotice" class="mt-3 text-xs font-semibold text-amber-500 flex items-center gap-1.5">
          <span>🔁</span>
          <span>Thẻ này sẽ được lặp lại sau 3-5 câu nữa để bạn ôn tập lại cho đến khi thuộc!</span>
        </div>

        <!-- Auto advance countdown bar -->
        <div id="autoAdvanceContainer" class="mt-3 hidden">
          <div class="text-[11px] text-[var(--muted-foreground)] mb-1 flex items-center justify-between">
            <span>Tự động chuyển câu sau: <strong id="countdownSeconds">3</strong>s</span>
            <button id="cancelAutoAdvanceBtn" class="text-xs underline hover:text-[var(--foreground)]">Dừng tự động</button>
          </div>
          <div class="w-full bg-[var(--border)] rounded-full h-1 overflow-hidden">
            <div id="autoAdvanceBar" class="auto-advance-bar"></div>
          </div>
        </div>

        <!-- BIG, PROMINENT BUTTON TO ADVANCE -->
        <button id="bigNextCardBtn" class="w-full mt-4 py-3.5 px-6 rounded-xl bg-primary text-white font-bold text-sm sm:text-base hover:opacity-95 shadow-md flex items-center justify-center gap-2 transition-transform transform active:scale-98">
          <span>👉 ĐÃ NHỚ, SANG CÂU TIẾP THEO ➔</span>
          <span class="text-xs px-2 py-0.5 rounded bg-white/20 font-mono hidden sm:inline">Phím Enter ↵ hoặc Space</span>
        </button>
      </div>
    </main>

    <!-- Celebration Screen (When all 51 mastered!) -->
    <div id="victoryCard" class="study-card p-6 sm:p-8 text-center space-y-4 hidden">
      <div class="text-5xl sm:text-6xl animate-bounce">🏆</div>
      <h2 class="text-2xl font-black text-emerald-500">XUẤT SẮC! BẠN ĐÃ THUỘC TOÀN BỘ 51 FILES!</h2>
      <p class="text-sm text-[var(--muted-foreground)] max-w-md mx-auto leading-relaxed">
        Bạn đã hoàn thành toàn bộ kho 51 file và hiểu rõ vai trò kiến trúc từng module của đồ án Smart Whiteboard Digitizer &amp; LMS.
      </p>

      <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 max-w-lg mx-auto py-3 text-left">
        <div class="p-3 rounded-xl bg-[var(--background)] border border-[var(--border)]">
          <div class="text-[11px] text-[var(--muted-foreground)]">Tổng số câu hỏi</div>
          <div id="statTotalAnswers" class="text-lg font-bold">0</div>
        </div>
        <div class="p-3 rounded-xl bg-[var(--background)] border border-[var(--border)]">
          <div class="text-[11px] text-[var(--muted-foreground)]">Số câu đúng lần đầu</div>
          <div id="statFirstTry" class="text-lg font-bold text-emerald-500">0</div>
        </div>
        <div class="p-3 rounded-xl bg-[var(--background)] border border-[var(--border)]">
          <div class="text-[11px] text-[var(--muted-foreground)]">Chuỗi dài nhất</div>
          <div id="statBestStreak" class="text-lg font-bold text-amber-500">🔥 0</div>
        </div>
        <div class="p-3 rounded-xl bg-[var(--background)] border border-[var(--border)]">
          <div class="text-[11px] text-[var(--muted-foreground)]">Độ chính xác</div>
          <div id="statAccuracy" class="text-lg font-bold text-blue-500">100%</div>
        </div>
      </div>

      <div class="flex items-center justify-center gap-3 pt-2">
        <button id="restartVictoryBtn" class="px-6 py-2.5 rounded-xl bg-primary text-white font-bold text-sm hover:opacity-90 shadow-md">
          🔄 Ôn tập lại từ đầu
        </button>
        <button id="viewMapVictoryBtn" class="px-6 py-2.5 rounded-xl border border-[var(--border)] hover:bg-[var(--accent)] font-semibold text-sm">
          🗺️ Xem lại Sơ đồ 51 Files
        </button>
      </div>
    </div>

    <!-- Collapsible 51 Files Mastery Table Modal / Drawer -->
    <div id="cheatSheetDrawer" class="study-card p-5 hidden">
      <div class="flex items-center justify-between mb-3">
        <div class="flex items-center gap-2">
          <span class="text-lg">📋</span>
          <h3 class="font-bold text-sm">Bảng Theo Dõi Trạng Thái 51 Files</h3>
        </div>
        <button id="closeCheatSheetBtn" class="text-xs px-2 py-1 rounded border border-[var(--border)] hover:bg-[var(--accent)]">Đóng ✕</button>
      </div>

      <div class="max-h-96 overflow-y-auto border border-[var(--border)] rounded-xl divide-y divide-[var(--border)] text-xs">
        <div class="grid grid-cols-12 p-2.5 bg-[var(--accent)] font-bold text-[var(--muted-foreground)] sticky top-0">
          <span class="col-span-1">#</span>
          <span class="col-span-4">Tên File</span>
          <span class="col-span-4">Chương</span>
          <span class="col-span-3 text-right">Trạng thái</span>
        </div>
        <div id="cheatSheetTableBody">
          <!-- Dynamically populated -->
        </div>
      </div>
    </div>
  </div>

  <!-- Audio Synthesizer (Zero External Dependencies) -->
  <script>
    class SoundEffects {
      constructor() {
        this.ctx = null;
        this.enabled = true;
      }
      init() {
        if (!this.ctx) {
          const AudioContext = window.AudioContext || window.webkitAudioContext;
          if (AudioContext) this.ctx = new AudioContext();
        }
      }
      playCorrect() {
        if (!this.enabled) return;
        this.init();
        if (!this.ctx) return;
        const now = this.ctx.currentTime;
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(523.25, now); // C5
        osc.frequency.exponentialRampToValueAtTime(659.25, now + 0.12); // E5
        gain.gain.setValueAtTime(0.18, now);
        gain.gain.exponentialRampToValueAtTime(0.01, now + 0.25);
        osc.connect(gain);
        gain.connect(this.ctx.destination);
        osc.start(now);
        osc.stop(now + 0.25);
      }
      playError() {
        if (!this.enabled) return;
        this.init();
        if (!this.ctx) return;
        const now = this.ctx.currentTime;
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = 'triangle';
        osc.frequency.setValueAtTime(220, now); // A3
        osc.frequency.exponentialRampToValueAtTime(140, now + 0.2);
        gain.gain.setValueAtTime(0.2, now);
        gain.gain.exponentialRampToValueAtTime(0.01, now + 0.25);
        osc.connect(gain);
        gain.connect(this.ctx.destination);
        osc.start(now);
        osc.stop(now + 0.25);
      }
      playVictory() {
        if (!this.enabled) return;
        this.init();
        if (!this.ctx) return;
        const notes = [523.25, 659.25, 783.99, 1046.50]; // C5, E5, G5, C6
        notes.forEach((freq, idx) => {
          const now = this.ctx.currentTime + idx * 0.12;
          const osc = this.ctx.createOscillator();
          const gain = this.ctx.createGain();
          osc.type = 'sine';
          osc.frequency.setValueAtTime(freq, now);
          gain.gain.setValueAtTime(0.2, now);
          gain.gain.exponentialRampToValueAtTime(0.01, now + 0.35);
          osc.connect(gain);
          gain.connect(this.ctx.destination);
          osc.start(now);
          osc.stop(now + 0.35);
        });
      }
    }
    const sound = new SoundEffects();
  </script>

  <!-- Confetti Engine -->
  <script>
    function launchConfetti() {
      const canvas = document.getElementById('confettiCanvas');
      const ctx = canvas.getContext('2d');
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
      
      const particles = [];
      const colors = ['#3b82f6', '#10b981', '#f59e0b', '#ec4899', '#8b5cf6', '#ef4444'];
      for (let i = 0; i < 90; i++) {
        particles.push({
          x: canvas.width / 2,
          y: canvas.height / 2,
          vx: (Math.random() - 0.5) * 14,
          vy: (Math.random() - 0.7) * 16,
          size: Math.random() * 8 + 4,
          color: colors[Math.floor(Math.random() * colors.length)],
          rotation: Math.random() * 360,
          vRot: (Math.random() - 0.5) * 10,
          opacity: 1
        });
      }

      let frame = 0;
      function render() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        particles.forEach(p => {
          p.x += p.vx;
          p.y += p.vy;
          p.vy += 0.35; // gravity
          p.rotation += p.vRot;
          p.opacity -= 0.012;
          if (p.opacity > 0) {
            ctx.save();
            ctx.translate(p.x, p.y);
            ctx.rotate(p.rotation * Math.PI / 180);
            ctx.fillStyle = p.color;
            ctx.globalAlpha = Math.max(0, p.opacity);
            ctx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size);
            ctx.restore();
          }
        });
        frame++;
        if (frame < 100) requestAnimationFrame(render);
        else ctx.clearRect(0, 0, canvas.width, canvas.height);
      }
      render();
    }
  </script>

  <!-- Main Application Logic -->
  <script>
    const FILES = __FILES_JSON__;

    const filesById = {};
    FILES.forEach(f => { filesById[f.num] = f; });

    // App State
    let currentMode = 'typing';
    let currentChapterFilter = 'all';
    let autoAdvanceEnabled = false;
    let autoAdvanceTimer = null;
    let autoAdvanceCountdown = 3;
    let countdownInterval = null;
    
    // Spaced Repetition queues
    let pool = [];
    let deck = [];
    let currentCard = null;
    let answeredCorrectCards = new Set();
    let everFailedCards = new Set();
    
    let currentStreak = 0;
    let maxStreak = 0;
    let totalAnswersCount = 0;
    let firstTryCorrectCount = 0;
    let isCheckingAnswer = false;

    // DOM References
    const quizMainCard = document.getElementById('quizMainCard');
    const victoryCard = document.getElementById('victoryCard');
    const qIndexBadge = document.getElementById('qIndexBadge');
    const qChapterBadge = document.getElementById('qChapterBadge');
    const repeatStatusBadge = document.getElementById('repeatStatusBadge');
    const questionRoleBox = document.getElementById('questionRoleBox');
    const toggleClueBtn = document.getElementById('toggleClueBtn');
    const clueContentBox = document.getElementById('clueContentBox');

    const typingFormWrap = document.getElementById('typingFormWrap');
    const answerInput = document.getElementById('answerInput');
    const submitAnswerBtn = document.getElementById('submitAnswerBtn');
    const submitBtnText = document.getElementById('submitBtnText');
    const submitBtnHint = document.getElementById('submitBtnHint');
    const hintFirstLetterBtn = document.getElementById('hintFirstLetterBtn');
    const hintExtBtn = document.getElementById('hintExtBtn');
    const giveUpBtn = document.getElementById('giveUpBtn');

    const choiceFormWrap = document.getElementById('choiceFormWrap');

    const resultBanner = document.getElementById('resultBanner');
    const resultIcon = document.getElementById('resultIcon');
    const resultTitle = document.getElementById('resultTitle');
    const correctFileName = document.getElementById('correctFileName');
    const correctFilePath = document.getElementById('correctFilePath');
    const requeueNotice = document.getElementById('requeueNotice');
    const bigNextCardBtn = document.getElementById('bigNextCardBtn');

    const autoAdvanceToggle = document.getElementById('autoAdvanceToggle');
    const autoAdvanceContainer = document.getElementById('autoAdvanceContainer');
    const autoAdvanceBar = document.getElementById('autoAdvanceBar');
    const countdownSeconds = document.getElementById('countdownSeconds');
    const cancelAutoAdvanceBtn = document.getElementById('cancelAutoAdvanceBtn');

    const masteredCountText = document.getElementById('masteredCountText');
    const totalPoolText = document.getElementById('totalPoolText');
    const percentMasteredText = document.getElementById('percentMasteredText');
    const streakCount = document.getElementById('streakCount');
    const repeatQueueCount = document.getElementById('repeatQueueCount');
    const progressBarFill = document.getElementById('progressBarFill');

    const modeTypingBtn = document.getElementById('modeTypingBtn');
    const modeChoiceBtn = document.getElementById('modeChoiceBtn');
    const chapterFilterSelect = document.getElementById('chapterFilterSelect');
    const soundToggleBtn = document.getElementById('soundToggleBtn');
    const soundIcon = document.getElementById('soundIcon');
    const showCheatSheetBtn = document.getElementById('showCheatSheetBtn');
    const cheatSheetDrawer = document.getElementById('cheatSheetDrawer');
    const closeCheatSheetBtn = document.getElementById('closeCheatSheetBtn');
    const cheatSheetTableBody = document.getElementById('cheatSheetTableBody');
    const resetSessionBtn = document.getElementById('resetSessionBtn');

    function shuffle(arr) {
      for (let i = arr.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [arr[i], arr[j]] = [arr[j], arr[i]];
      }
      return arr;
    }

    function clearAutoAdvance() {
      if (autoAdvanceTimer) {
        clearTimeout(autoAdvanceTimer);
        autoAdvanceTimer = null;
      }
      if (countdownInterval) {
        clearInterval(countdownInterval);
        countdownInterval = null;
      }
      if (autoAdvanceContainer) {
        autoAdvanceContainer.classList.add('hidden');
      }
      if (autoAdvanceBar) {
        autoAdvanceBar.style.width = '0%';
        autoAdvanceBar.style.transition = 'none';
      }
    }

    // Initialize Session
    function initSession() {
      clearAutoAdvance();
      answeredCorrectCards.clear();
      everFailedCards.clear();
      currentStreak = 0;
      totalAnswersCount = 0;
      firstTryCorrectCount = 0;

      if (currentChapterFilter === 'all') {
        pool = [...FILES];
      } else {
        const chNum = parseInt(currentChapterFilter);
        pool = FILES.filter(f => f.chapter.includes(`Chương ${chNum}:`));
      }

      deck = shuffle([...pool]);
      totalPoolText.textContent = pool.length;
      updateStats();
      buildCheatSheet();

      victoryCard.classList.add('hidden');
      quizMainCard.classList.remove('hidden');

      loadNextCard();
    }

    function updateStats() {
      const mastered = answeredCorrectCards.size;
      const total = pool.length || 1;
      const pct = Math.round((mastered / total) * 100);

      masteredCountText.textContent = mastered;
      totalPoolText.textContent = total;
      percentMasteredText.textContent = `${pct}%`;
      progressBarFill.style.width = `${pct}%`;

      streakCount.textContent = currentStreak;
      repeatQueueCount.textContent = deck.filter(f => everFailedCards.has(f.num) && !answeredCorrectCards.has(f.num)).length;
      
      buildCheatSheet();
    }

    // Load next card
    function loadNextCard() {
      clearAutoAdvance();
      isCheckingAnswer = false;
      resultBanner.classList.add('hidden');
      quizMainCard.classList.remove('success-pulse', 'error-shake');

      // Reset submit button state
      submitBtnText.textContent = 'Kiểm tra';
      submitBtnHint.textContent = '(Enter)';
      submitAnswerBtn.className = 'px-6 py-3 rounded-xl bg-primary text-white font-bold text-sm hover:opacity-90 transition-all flex items-center justify-center gap-1.5 shadow-sm min-w-[140px]';

      // Check if finished
      if (answeredCorrectCards.size >= pool.length || deck.length === 0) {
        showVictoryScreen();
        return;
      }

      currentCard = deck.shift();
      const isRepeated = everFailedCards.has(currentCard.num);

      qIndexBadge.textContent = `#${currentCard.num} (${pool.length - deck.length}/${pool.length})`;
      qChapterBadge.textContent = currentCard.chapter;
      qChapterBadge.style.borderColor = currentCard.color;
      qChapterBadge.style.color = currentCard.color;

      repeatStatusBadge.classList.toggle('hidden', !isRepeated);

      questionRoleBox.innerHTML = `"${currentCard.role}"`;

      if (currentCard.core) {
        toggleClueBtn.classList.remove('hidden');
        clueContentBox.textContent = currentCard.core;
      } else {
        toggleClueBtn.classList.add('hidden');
      }
      clueContentBox.classList.add('hidden');

      if (currentMode === 'typing') {
        typingFormWrap.classList.remove('hidden');
        choiceFormWrap.classList.add('hidden');
        answerInput.value = '';
        answerInput.disabled = false;
        submitAnswerBtn.disabled = false;
        setTimeout(() => answerInput.focus(), 60);
      } else {
        typingFormWrap.classList.add('hidden');
        choiceFormWrap.classList.remove('hidden');
        buildChoices();
      }
    }

    function buildChoices() {
      choiceFormWrap.innerHTML = '';
      const correctFname = currentCard.clean_name;
      
      const distractors = FILES
        .filter(f => f.num !== currentCard.num)
        .map(f => f.clean_name);
      shuffle(distractors);
      
      const options = shuffle([correctFname, distractors[0], distractors[1], distractors[2]]);

      options.forEach(opt => {
        const btn = document.createElement('button');
        btn.className = 'p-3 rounded-xl border-2 border-[var(--border)] bg-[var(--background)] hover:border-primary font-mono text-xs sm:text-sm font-bold text-[var(--foreground)] text-left transition-all';
        btn.textContent = opt;
        btn.onclick = () => checkChoice(opt, btn);
        choiceFormWrap.appendChild(btn);
      });
    }

    function checkChoice(selected, btnElement) {
      if (isCheckingAnswer) return;
      handleAnswerEvaluation(selected, btnElement);
    }

    function checkAnswer() {
      if (isCheckingAnswer) {
        loadNextCard();
        return;
      }
      const val = answerInput.value.trim();
      if (!val) return;
      handleAnswerEvaluation(val);
    }

    function isAnswerCorrect(inputVal, card) {
      const normInput = inputVal.toLowerCase().replace(/^[./\\]+/, '').replace(/\s+/g, ' ').trim();
      
      if (card.accepted_answers && card.accepted_answers.includes(normInput)) return true;

      const normClean = card.clean_name.toLowerCase().trim();
      if (normInput === normClean) return true;

      const baseClean = normClean.split('.')[0];
      if (normInput === baseClean) return true;

      const normPath = card.clean_path.toLowerCase().trim();
      if (normInput === normPath || normPath.endsWith(normInput)) return true;

      return false;
    }

    function handleAnswerEvaluation(userInput, choiceBtn = null) {
      if (isCheckingAnswer) return;
      isCheckingAnswer = true;
      totalAnswersCount++;

      const isCorrect = isAnswerCorrect(userInput, currentCard);

      if (isCorrect) {
        sound.playCorrect();
        quizMainCard.classList.add('success-pulse');
        currentStreak++;
        if (currentStreak > maxStreak) maxStreak = currentStreak;

        if (!everFailedCards.has(currentCard.num)) {
          firstTryCorrectCount++;
        }
        answeredCorrectCards.add(currentCard.num);

        resultBanner.className = 'mt-5 p-5 rounded-2xl border border-emerald-500/40 bg-emerald-500/10 leading-relaxed shadow-sm';
        resultIcon.textContent = '🎉';
        resultTitle.textContent = 'Chính xác 100%! Tuyệt vời!';
        resultTitle.className = 'font-bold text-base sm:text-lg text-emerald-500';
        requeueNotice.classList.add('hidden');
      } else {
        sound.playError();
        quizMainCard.classList.add('error-shake');
        currentStreak = 0;
        everFailedCards.add(currentCard.num);

        // SPATIAL REPETITION: Re-insert into deck 3-5 cards ahead!
        const reinsertIndex = Math.min(deck.length, Math.floor(Math.random() * 3) + 3);
        deck.splice(reinsertIndex, 0, currentCard);

        resultBanner.className = 'mt-5 p-5 rounded-2xl border border-red-500/40 bg-red-500/10 leading-relaxed shadow-sm';
        resultIcon.textContent = '❌';
        resultTitle.textContent = 'Chưa đúng! Đáp án đúng là: ' + currentCard.clean_name;
        resultTitle.className = 'font-bold text-base sm:text-lg text-red-500';
        requeueNotice.classList.remove('hidden');
      }

      correctFileName.textContent = currentCard.clean_name;
      correctFilePath.textContent = currentCard.clean_path;
      resultBanner.classList.remove('hidden');

      // Transform submit button into "Tiếp tục" so pressing Enter or clicking advances
      if (currentMode === 'typing') {
        answerInput.disabled = true;
        submitBtnText.textContent = 'Sang câu tiếp ➔';
        submitBtnHint.textContent = '(Enter)';
        submitAnswerBtn.disabled = false;
        submitAnswerBtn.className = 'px-6 py-3 rounded-xl bg-emerald-600 text-white font-bold text-sm hover:opacity-90 transition-all flex items-center justify-center gap-1.5 shadow-md min-w-[170px] animate-pulse';
      }

      updateStats();

      // Smooth scroll to make result banner and button visible
      setTimeout(() => {
        resultBanner.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        bigNextCardBtn.focus();
      }, 80);

      // Setup auto-advance countdown if enabled
      if (autoAdvanceEnabled) {
        startAutoAdvanceCountdown();
      }
    }

    function startAutoAdvanceCountdown() {
      clearAutoAdvance();
      autoAdvanceContainer.classList.remove('hidden');
      autoAdvanceCountdown = 3;
      countdownSeconds.textContent = autoAdvanceCountdown;
      
      autoAdvanceBar.style.transition = 'none';
      autoAdvanceBar.style.width = '0%';
      setTimeout(() => {
        autoAdvanceBar.style.transition = 'width 3s linear';
        autoAdvanceBar.style.width = '100%';
      }, 50);

      countdownInterval = setInterval(() => {
        autoAdvanceCountdown--;
        if (autoAdvanceCountdown >= 0) {
          countdownSeconds.textContent = autoAdvanceCountdown;
        }
      }, 1000);

      autoAdvanceTimer = setTimeout(() => {
        loadNextCard();
      }, 3000);
    }

    cancelAutoAdvanceBtn.addEventListener('click', () => {
      clearAutoAdvance();
    });

    autoAdvanceToggle.addEventListener('change', (e) => {
      autoAdvanceEnabled = e.target.checked;
      if (!autoAdvanceEnabled) {
        clearAutoAdvance();
      } else if (isCheckingAnswer) {
        startAutoAdvanceCountdown();
      }
    });

    function giveUp() {
      if (isCheckingAnswer) return;
      handleAnswerEvaluation('__GIVE_UP_UNKNOWN__');
    }

    function showVictoryScreen() {
      sound.playVictory();
      launchConfetti();
      quizMainCard.classList.add('hidden');
      victoryCard.classList.remove('hidden');

      document.getElementById('statTotalAnswers').textContent = totalAnswersCount;
      document.getElementById('statFirstTry').textContent = `${firstTryCorrectCount} / ${pool.length}`;
      document.getElementById('statBestStreak').textContent = `🔥 ${maxStreak}`;
      
      const acc = totalAnswersCount ? Math.round((firstTryCorrectCount / totalAnswersCount) * 100) : 100;
      document.getElementById('statAccuracy').textContent = `${acc}%`;
    }

    function buildCheatSheet() {
      cheatSheetTableBody.innerHTML = '';
      FILES.forEach(f => {
        const isMastered = answeredCorrectCards.has(f.num);
        const isReview = everFailedCards.has(f.num) && !isMastered;

        let statusBadge = '<span class="px-2 py-0.5 rounded text-[10px] bg-slate-500/10 text-slate-500 font-semibold">Chưa học</span>';
        if (isMastered) {
          statusBadge = '<span class="px-2 py-0.5 rounded text-[10px] bg-emerald-500/15 text-emerald-600 font-bold">🟢 Đã thuộc</span>';
        } else if (isReview) {
          statusBadge = '<span class="px-2 py-0.5 rounded text-[10px] bg-amber-500/15 text-amber-600 font-bold">🟡 Cần ôn lại</span>';
        }

        const row = document.createElement('div');
        row.className = 'grid grid-cols-12 p-2.5 items-center hover:bg-[var(--accent)]';
        row.innerHTML = `
          <span class="col-span-1 font-bold text-[var(--muted-foreground)]">#${f.num}</span>
          <div class="col-span-4 pr-1">
            <div class="font-mono font-bold">${f.clean_name}</div>
            <div class="text-[10.5px] text-[var(--muted-foreground)] truncate">${f.clean_path}</div>
          </div>
          <span class="col-span-4 text-[11px] text-[var(--muted-foreground)] truncate">${f.chapter}</span>
          <div class="col-span-3 text-right">${statusBadge}</div>
        `;
        cheatSheetTableBody.appendChild(row);
      });
    }

    toggleClueBtn.addEventListener('click', () => {
      clueContentBox.classList.toggle('hidden');
    });

    hintFirstLetterBtn.addEventListener('click', () => {
      if (!currentCard || isCheckingAnswer) return;
      const name = currentCard.clean_name;
      const masked = name.split('').map((c, i) => (i === 0 || c === '.' || c === '_' || c === '-' || i === name.length - 1 ? c : '_')).join(' ');
      alert(`🔤 Gợi ý ký tự: ${masked}`);
    });

    hintExtBtn.addEventListener('click', () => {
      if (!currentCard || isCheckingAnswer) return;
      const parts = currentCard.clean_name.split('.');
      const ext = parts.length > 1 ? '.' + parts.pop() : 'không có đuôi';
      alert(`🏷️ Đuôi mở rộng của tệp này là: ${ext}`);
    });

    giveUpBtn.addEventListener('click', giveUp);
    submitAnswerBtn.addEventListener('click', checkAnswer);
    bigNextCardBtn.addEventListener('click', loadNextCard);

    // Global keyboard listener: Enter OR Space advances to next card when reviewing
    window.addEventListener('keydown', (e) => {
      if (isCheckingAnswer) {
        if (e.key === 'Enter' || e.key === ' ' || e.code === 'Space') {
          e.preventDefault();
          loadNextCard();
        }
      } else {
        if (e.key === 'Enter') {
          if (currentMode === 'typing') {
            e.preventDefault();
            checkAnswer();
          }
        }
      }
    });

    modeTypingBtn.addEventListener('click', () => {
      currentMode = 'typing';
      modeTypingBtn.classList.add('bg-[var(--accent)]', 'text-[var(--foreground)]');
      modeChoiceBtn.classList.remove('bg-[var(--accent)]', 'text-[var(--foreground)]');
      loadNextCard();
    });

    modeChoiceBtn.addEventListener('click', () => {
      currentMode = 'choice';
      modeChoiceBtn.classList.add('bg-[var(--accent)]', 'text-[var(--foreground)]');
      modeTypingBtn.classList.remove('bg-[var(--accent)]', 'text-[var(--foreground)]');
      loadNextCard();
    });

    chapterFilterSelect.addEventListener('change', (e) => {
      currentChapterFilter = e.target.value;
      initSession();
    });

    soundToggleBtn.addEventListener('click', () => {
      sound.enabled = !sound.enabled;
      soundIcon.textContent = sound.enabled ? '🔊' : '🔇';
    });

    showCheatSheetBtn.addEventListener('click', () => {
      cheatSheetDrawer.classList.toggle('hidden');
      if (!cheatSheetDrawer.classList.contains('hidden')) {
        cheatSheetDrawer.scrollIntoView({ behavior: 'smooth' });
      }
    });
    closeCheatSheetBtn.addEventListener('click', () => {
      cheatSheetDrawer.classList.add('hidden');
    });

    resetSessionBtn.addEventListener('click', () => {
      if (confirm('Bạn có chắc muốn bắt đầu lại phiên học từ đầu không?')) {
        initSession();
      }
    });
    document.getElementById('restartVictoryBtn').addEventListener('click', initSession);
    document.getElementById('viewMapVictoryBtn').addEventListener('click', () => {
      window.location.href = 'repo_diagram.html';
    });

    window.addEventListener('load', initSession);
  </script>
</body>
</html>
'''

final_html = html_content.replace('__FILES_JSON__', json.dumps(files, ensure_ascii=False))

# Write to artifact dir and workspace dir
artifact_path = '/Users/quang/.gemini/antigravity/brain/38428834-9c1f-4248-bd07-cd4bb154efd4/study_51_files.html'
workspace_path = '/Users/quang/Downloads/do_an_ptit/study_51_files.html'

with open(artifact_path, 'w', encoding='utf-8') as out1:
    out1.write(final_html)

with open(workspace_path, 'w', encoding='utf-8') as out2:
    out2.write(final_html)

print("Updated both files successfully!")
print("Artifact:", artifact_path)
print("Workspace:", workspace_path)
