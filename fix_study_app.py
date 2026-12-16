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
      animation: pulseGreen 0.35s ease-in-out;
    }

    .error-shake {
      animation: shakeRed 0.35s ease-in-out;
    }

    @keyframes pulseGreen {
      0% { transform: scale(1); }
      50% { transform: scale(1.015); border-color: #10b981; box-shadow: 0 0 20px rgba(16, 185, 129, 0.25); }
      100% { transform: scale(1); }
    }

    @keyframes shakeRed {
      0%, 100% { transform: translateX(0); }
      20%, 60% { transform: translateX(-6px); border-color: #ef4444; }
      40%, 80% { transform: translateX(6px); border-color: #ef4444; }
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
            Đọc chức năng ➔ Nhập tên file ➔ Xem đối chiếu kết quả ➔ Tự bấm chuyển câu khi đã nhớ.
          </p>
        </div>

        <!-- Controls -->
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

      <!-- Mode Selector & Chapter Filter -->
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-4 pt-3 border-t border-[var(--border)]">
        <!-- Study Mode -->
        <div class="flex items-center gap-2 text-xs">
          <span class="font-bold text-[var(--muted-foreground)]">Chế độ:</span>
          <div class="inline-flex rounded-lg border border-[var(--border)] p-0.5 bg-[var(--background)]">
            <button id="modeTypingBtn" class="mode-btn px-2.5 py-1 rounded-md font-semibold bg-[var(--accent)] text-[var(--foreground)]">⌨️ Gõ tên file</button>
            <button id="modeChoiceBtn" class="mode-btn px-2.5 py-1 rounded-md text-[var(--muted-foreground)] hover:text-[var(--foreground)]">🔘 Trắc nghiệm</button>
          </div>
        </div>

        <!-- Filter by chapter -->
        <div class="flex items-center gap-2 text-xs sm:justify-end">
          <span class="font-bold text-[var(--muted-foreground)]">Phạm vi:</span>
          <select id="chapterFilterSelect" class="bg-[var(--background)] border border-[var(--border)] text-[var(--foreground)] rounded-lg px-2.5 py-1 text-xs focus:outline-none focus:ring-1 focus:ring-primary">
            <option value="all">Toàn bộ 11 Chương (51 files)</option>
            <option value="1">Chương 1: Data Contracts (2 files)</option>
            <option value="2">Chương 2: Cấu hình Hệ thống (2 files)</option>
            <option value="3">Chương 3: Auth & RBAC (6 files)</option>
            <option value="4">Chương 4: Networking & API (2 files)</option>
            <option value="5">Chương 5: Backend Core (1 file)</option>
            <option value="6">Chương 6: AI Video Pipeline (3 files)</option>
            <option value="7">Chương 7: AI Layout & OCR (3 files)</option>
            <option value="8">Chương 8: LMS Core (8 files)</option>
            <option value="9">Chương 9: RAG Chatbot (6 files)</option>
            <option value="10">Chương 10: Frontend Main App (12 files)</option>
            <option value="11">Chương 11: Scripts & Proto (6 files)</option>
          </select>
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
            <span class="text-[var(--muted-foreground)] text-[11px]" title="Số câu làm sai cần lặp lại ôn tập">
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
        <div id="repeatStatusBadge" class="text-[11px] px-2.5 py-0.5 rounded-full font-bold hidden bg-amber-500/10 text-amber-500 border border-amber-500/20">
          🔁 Đang lặp lại câu bạn từng làm sai
        </div>
      </div>

      <!-- Question Title -->
      <div class="text-xs font-bold uppercase tracking-wider text-[var(--muted-foreground)] mb-1">
        ❓ File nào trong dự án đảm nhận chức năng sau đây?
      </div>

      <!-- Function Description (The Question Content) -->
      <div id="questionRoleBox" class="text-sm sm:text-base font-medium leading-relaxed p-4 rounded-xl bg-[var(--background)] border border-[var(--border)] text-[var(--foreground)] mb-4 shadow-inner">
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
          <!-- Submit Button: Only for checking answer -->
          <button id="submitAnswerBtn" type="button" class="px-6 py-3 rounded-xl bg-primary text-white font-bold text-sm hover:opacity-90 transition-all flex items-center justify-center gap-1.5 shadow-sm min-w-[140px]">
            <span>Kiểm tra</span>
            <span class="text-xs opacity-80">(Enter)</span>
          </button>
        </div>

        <!-- Help buttons: First letter clue, Give up -->
        <div class="flex items-center justify-between text-xs pt-1">
          <div class="flex items-center gap-2">
            <button id="hintFirstLetterBtn" type="button" class="text-[var(--muted-foreground)] hover:text-[var(--foreground)] underline">
              🔤 Gợi ý ký tự
            </button>
            <span class="text-[var(--border)]">•</span>
            <button id="hintExtBtn" type="button" class="text-[var(--muted-foreground)] hover:text-[var(--foreground)] underline">
              🏷️ Gợi ý đuôi tệp
            </button>
          </div>
          <button id="giveUpBtn" type="button" class="text-red-500 hover:text-red-600 font-semibold underline flex items-center gap-1">
            <span>🏳️ Chưa nhớ</span>
            <span class="opacity-80">(Xem đáp án đối chiếu)</span>
          </button>
        </div>
      </div>

      <!-- Mode 2: Multiple Choice Options Form -->
      <div id="choiceFormWrap" class="hidden grid grid-cols-1 sm:grid-cols-2 gap-3">
        <!-- 4 choice buttons generated dynamically -->
      </div>

      <!-- Result Banner: SIDE-BY-SIDE COMPARISON & MANUAL NEXT BUTTON -->
      <div id="resultBanner" class="hidden mt-6 p-5 rounded-2xl border leading-relaxed shadow-sm">
        <!-- Header: Correct or Wrong -->
        <div class="flex items-center gap-2.5 pb-3 border-b border-[var(--border)]">
          <span id="resultIcon" class="text-2xl"></span>
          <div>
            <div id="resultTitle" class="font-bold text-base sm:text-lg"></div>
            <div id="resultSub" class="text-xs text-[var(--muted-foreground)] mt-0.5"></div>
          </div>
        </div>

        <!-- Side-by-Side Comparison Grid -->
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-4">
          <!-- Column 1: User's typed answer -->
          <div id="userAnswerCol" class="p-3.5 rounded-xl border">
            <div class="text-[11px] font-bold uppercase tracking-wider mb-1 flex items-center gap-1.5" id="userAnswerLabel">
              <span id="userAnswerIcon"></span>
              <span>Đáp án của bạn:</span>
            </div>
            <div id="userAnswerText" class="font-mono font-bold text-base break-all"></div>
          </div>

          <!-- Column 2: Correct answer -->
          <div class="p-3.5 rounded-xl border bg-emerald-500/10 border-emerald-500/30">
            <div class="text-[11px] font-bold uppercase tracking-wider text-emerald-600 mb-1 flex items-center gap-1.5">
              <span>✅</span>
              <span>Đáp án đúng chuẩn xác:</span>
            </div>
            <div id="correctFileName" class="font-mono font-bold text-base text-emerald-600 break-all"></div>
            <div class="text-xs font-mono text-[var(--muted-foreground)] mt-1.5">
              Đường dẫn: <strong id="correctFilePath" class="text-[var(--foreground)]"></strong>
            </div>
          </div>
        </div>

        <!-- Requeue notice if wrong -->
        <div id="requeueNotice" class="mt-3.5 p-2.5 rounded-lg bg-amber-500/10 border border-amber-500/25 text-xs text-amber-600 font-medium flex items-center gap-2 hidden">
          <span>🔁</span>
          <span>Thẻ này sẽ được lặp lại sau 3-5 câu nữa trong hàng đợi để bạn ôn tập lại đến khi thuộc!</span>
        </div>

        <!-- BIG MANUAL ADVANCE BUTTON (User must deliberately click or press Enter) -->
        <button id="bigNextCardBtn" type="button" class="w-full mt-4 py-3.5 px-6 rounded-xl bg-primary text-white font-bold text-base hover:opacity-95 shadow-md flex items-center justify-center gap-2 transition-transform transform active:scale-98">
          <span>👉 Tiếp tục sang câu hỏi tiếp theo ➔</span>
          <span class="text-xs px-2 py-0.5 rounded bg-white/20 font-mono hidden sm:inline">Phím Enter ↵</span>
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

  <!-- Audio Synthesizer -->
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
        osc.frequency.setValueAtTime(523.25, now);
        osc.frequency.exponentialRampToValueAtTime(659.25, now + 0.12);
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
        osc.frequency.setValueAtTime(220, now);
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
        const notes = [523.25, 659.25, 783.99, 1046.50];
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
          p.vy += 0.35;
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

    // App State Machine
    let currentMode = 'typing';
    let currentChapterFilter = 'all';
    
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
    
    // Explicit state variables to prevent double-fire bugs
    let isReviewingResult = false;
    let justCheckedCooldown = false;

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
    const hintFirstLetterBtn = document.getElementById('hintFirstLetterBtn');
    const hintExtBtn = document.getElementById('hintExtBtn');
    const giveUpBtn = document.getElementById('giveUpBtn');

    const choiceFormWrap = document.getElementById('choiceFormWrap');

    const resultBanner = document.getElementById('resultBanner');
    const resultIcon = document.getElementById('resultIcon');
    const resultTitle = document.getElementById('resultTitle');
    const resultSub = document.getElementById('resultSub');
    const userAnswerCol = document.getElementById('userAnswerCol');
    const userAnswerLabel = document.getElementById('userAnswerLabel');
    const userAnswerIcon = document.getElementById('userAnswerIcon');
    const userAnswerText = document.getElementById('userAnswerText');
    const correctFileName = document.getElementById('correctFileName');
    const correctFilePath = document.getElementById('correctFilePath');
    const requeueNotice = document.getElementById('requeueNotice');
    const bigNextCardBtn = document.getElementById('bigNextCardBtn');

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

    // Initialize Session
    function initSession() {
      isReviewingResult = false;
      justCheckedCooldown = false;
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
      isReviewingResult = false;
      justCheckedCooldown = false;
      resultBanner.classList.add('hidden');
      quizMainCard.classList.remove('success-pulse', 'error-shake');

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
        answerInput.readOnly = false;
        answerInput.classList.remove('opacity-60', 'bg-slate-100');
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
        btn.type = 'button';
        btn.className = 'p-3 rounded-xl border-2 border-[var(--border)] bg-[var(--background)] hover:border-primary font-mono text-xs sm:text-sm font-bold text-[var(--foreground)] text-left transition-all';
        btn.textContent = opt;
        btn.onclick = () => {
          if (isReviewingResult) return;
          handleAnswerEvaluation(opt, btn);
        };
        choiceFormWrap.appendChild(btn);
      });
    }

    // Checking answers
    function checkAnswer() {
      if (isReviewingResult) {
        // If already reviewing, DO NOT check again, ignore!
        return;
      }
      const val = answerInput.value.trim();
      if (!val) {
        answerInput.focus();
        return;
      }
      handleAnswerEvaluation(val);
    }

    function isAnswerCorrect(inputVal, card) {
      if (!inputVal) return false;
      let normInput = inputVal.toLowerCase().trim().replace(/\s+/g, ' ');
      while (normInput && (normInput[0] === '.' || normInput[0] === '/' || normInput[0] === '\\')) {
        normInput = normInput.slice(1);
      }
      
      if (card.accepted_answers && card.accepted_answers.map(a => a.toLowerCase()).includes(normInput)) return true;

      const normClean = card.clean_name.toLowerCase().trim();
      if (normInput === normClean) return true;

      const baseClean = normClean.split('.')[0];
      if (normInput === baseClean) return true;

      const normPath = card.clean_path.toLowerCase().trim();
      if (normInput === normPath || normPath.endsWith(normInput) || normPath.endsWith('/' + normInput)) return true;

      return false;
    }

    function escapeHtml(str) {
      return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }

    function handleAnswerEvaluation(userInput, choiceBtn = null) {
      if (isReviewingResult) return;
      
      // Lock state to REVIEW mode
      isReviewingResult = true;
      justCheckedCooldown = true;
      // Prevent any Enter keypress from advancing for at least 450ms
      setTimeout(() => {
        justCheckedCooldown = false;
      }, 450);

      totalAnswersCount++;

      const isGiveUp = (userInput === '__GIVE_UP_UNKNOWN__');
      const isCorrect = !isGiveUp && isAnswerCorrect(userInput, currentCard);
      const displayUserText = isGiveUp ? '(Bạn bấm Chưa nhớ)' : (userInput ? escapeHtml(userInput) : '(Để trống)');

      if (isCorrect) {
        sound.playCorrect();
        quizMainCard.classList.add('success-pulse');
        currentStreak++;
        if (currentStreak > maxStreak) maxStreak = currentStreak;

        if (!everFailedCards.has(currentCard.num)) {
          firstTryCorrectCount++;
        }
        answeredCorrectCards.add(currentCard.num);

        resultBanner.className = 'mt-6 p-5 rounded-2xl border border-emerald-500/40 bg-emerald-500/10 leading-relaxed shadow-sm';
        resultIcon.textContent = '🎉';
        resultTitle.textContent = 'CHÍNH XÁC!';
        resultTitle.className = 'font-bold text-base sm:text-lg text-emerald-500';
        resultSub.textContent = 'Bạn đã nhập đúng tên file của chức năng này!';

        // User answer box (Green)
        userAnswerCol.className = 'p-3.5 rounded-xl border bg-emerald-500/10 border-emerald-500/30';
        userAnswerLabel.className = 'text-[11px] font-bold uppercase tracking-wider mb-1 flex items-center gap-1.5 text-emerald-600';
        userAnswerIcon.textContent = '✅';
        userAnswerText.textContent = displayUserText;
        userAnswerText.className = 'font-mono font-bold text-base text-emerald-600 break-all';

        requeueNotice.classList.add('hidden');

        bigNextCardBtn.className = 'w-full mt-4 py-3.5 px-6 rounded-xl bg-emerald-600 text-white font-bold text-base hover:bg-emerald-700 shadow-md flex items-center justify-center gap-2 transition-transform transform active:scale-98';
        bigNextCardBtn.innerHTML = '<span>👉 Tiếp tục sang câu tiếp theo ➔</span><span class="text-xs px-2 py-0.5 rounded bg-white/20 font-mono hidden sm:inline">Phím Enter ↵</span>';
      } else {
        sound.playError();
        quizMainCard.classList.add('error-shake');
        currentStreak = 0;
        everFailedCards.add(currentCard.num);

        // SPATIAL REPETITION: Re-insert into deck 3-5 cards ahead!
        const reinsertIndex = Math.min(deck.length, Math.floor(Math.random() * 3) + 3);
        deck.splice(reinsertIndex, 0, currentCard);

        resultBanner.className = 'mt-6 p-5 rounded-2xl border border-red-500/40 bg-red-500/10 leading-relaxed shadow-sm';
        resultIcon.textContent = '❌';
        resultTitle.textContent = isGiveUp ? 'ĐÃ HIỂN THỊ ĐÁP ÁN ĐỂ BẠN HỌC' : 'CHƯA CHÍNH XÁC!';
        resultTitle.className = 'font-bold text-base sm:text-lg text-red-500';
        resultSub.textContent = 'Hãy so sánh đối chiếu đáp án bạn vừa nhập với đáp án chuẩn:';

        // User answer box (Red)
        userAnswerCol.className = 'p-3.5 rounded-xl border bg-red-500/10 border-red-500/30';
        userAnswerLabel.className = 'text-[11px] font-bold uppercase tracking-wider mb-1 flex items-center gap-1.5 text-red-500';
        userAnswerIcon.textContent = '❌';
        userAnswerText.textContent = displayUserText;
        userAnswerText.className = 'font-mono font-bold text-base text-red-600 break-all';

        requeueNotice.classList.remove('hidden');

        bigNextCardBtn.className = 'w-full mt-4 py-3.5 px-6 rounded-xl bg-primary text-white font-bold text-base hover:opacity-95 shadow-md flex items-center justify-center gap-2 transition-transform transform active:scale-98';
        bigNextCardBtn.innerHTML = '<span>👉 Đã ghi nhớ, sang câu tiếp theo ➔</span><span class="text-xs px-2 py-0.5 rounded bg-white/20 font-mono hidden sm:inline">Phím Enter ↵</span>';
      }

      // Populate correct answer
      correctFileName.textContent = currentCard.clean_name;
      correctFilePath.textContent = currentCard.clean_path;

      // Lock input to readonly (do not disable so it doesn't trigger synthetic click)
      if (currentMode === 'typing') {
        answerInput.readOnly = true;
        answerInput.classList.add('opacity-60', 'bg-slate-100');
        submitAnswerBtn.disabled = true;
      }

      resultBanner.classList.remove('hidden');
      updateStats();

      // Smooth scroll so user clearly sees the side-by-side comparison
      setTimeout(() => {
        resultBanner.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }, 60);
    }

    function giveUp() {
      if (isReviewingResult) return;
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
      if (!currentCard || isReviewingResult) return;
      const name = currentCard.clean_name;
      const masked = name.split('').map((c, i) => (i === 0 || c === '.' || c === '_' || c === '-' || i === name.length - 1 ? c : '_')).join(' ');
      alert(`🔤 Gợi ý ký tự: ${masked}`);
    });

    hintExtBtn.addEventListener('click', () => {
      if (!currentCard || isReviewingResult) return;
      const parts = currentCard.clean_name.split('.');
      const ext = parts.length > 1 ? '.' + parts.pop() : 'không có đuôi';
      alert(`🏷️ Đuôi mở rộng của tệp này là: ${ext}`);
    });

    giveUpBtn.addEventListener('click', giveUp);
    submitAnswerBtn.addEventListener('click', checkAnswer);
    
    // Only the bigNextCardBtn or a subsequent manual Enter moves to the next card!
    bigNextCardBtn.addEventListener('click', () => {
      loadNextCard();
    });

    // ROBUST KEYBOARD DISPATCHER: Never double-fires!
    window.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        e.preventDefault();
        if (isReviewingResult) {
          // If in review mode, only advance if cooldown has expired!
          if (!justCheckedCooldown) {
            loadNextCard();
          }
        } else {
          // In answering mode
          if (currentMode === 'typing') {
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

artifact_path = '/Users/quang/.gemini/antigravity/brain/38428834-9c1f-4248-bd07-cd4bb154efd4/study_51_files.html'
workspace_path = '/Users/quang/Downloads/do_an_ptit/study_51_files.html'

with open(artifact_path, 'w', encoding='utf-8') as out1:
    out1.write(final_html)

with open(workspace_path, 'w', encoding='utf-8') as out2:
    out2.write(final_html)

print("Fixed Enter skipping bug and perfected comparison!")
