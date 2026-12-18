// Danh sách ảnh giao diện của đồ án: node capture.mjs "$(node jobs.mjs)"
const w = 'const s=ms=>new Promise(r=>setTimeout(r,ms));';
const btn = t => `[...document.querySelectorAll('button')].find(b=>b.textContent.includes(${JSON.stringify(t)})).click();await s(700);`;
const run = body => `(async()=>{${w}${body}})()`;
const fab = "document.getElementById('chatbot-fab').click();await s(600);";
const big = "localStorage.setItem('chatbot_large','0');";
const d = [1280, 820], m = [390, 844, 2, true];
const j = (name, url, role, actions = '', size = d) => ({ name, url, role, actions, size, wait: 2500 });
const quizTab = btn('Quiz');
const pick = t => `[...document.querySelectorAll('button')].find(b=>b.textContent.trim().endsWith(${JSON.stringify(t)})).click();await s(300);`;
const answerAll = pick('F = m . a') + btn('Next Question') + pick('2 m/s²') + btn('Next Question') + pick('Newton') + btn('Finish') + btn('Submit');
const jobs = [
  j('ui_teacher_home', '/teacher', 'teacher'),
  j('ui_teacher_boards', '/teacher', 'teacher', run("[...document.querySelectorAll('h2,h3')].find(e=>e.textContent.includes('Digitized Boards')).scrollIntoView();window.scrollBy(0,-260);await s(800);")),
  j('ui_teacher_lessons', '/teacher/assignments/list', 'teacher'),
  j('ui_assign_new', '/teacher/assignments/new', 'teacher'),
  j('ui_leaderboard', '/teacher/assignments/a1/leaderboard', 'teacher'),
  j('ui_students', '/teacher/students?student=s1', 'teacher'),
  j('ui_student_home', '/student', 'student', run("window.scrollTo(0,340);await s(500);")),
  j('ui_flash', '/student/assignments/a1', 'student', run(btn('Flashcards'))),
  j('ui_quizq', '/student/assignments/a1', 'student', run(quizTab + pick('F = m . a'))),
  j('ui_quiz', '/student/assignments/a1', 'student', run(quizTab + answerAll + 'await s(1500);')),
  j('ui_chat', '/teacher', 'teacher', run(big + fab + "[...document.querySelectorAll('.custom-scrollbar,.overflow-y-auto')].forEach(e=>e.scrollTop=0);await s(900);")),
  j('ui_chat_confirm', '/teacher', 'teacher', run("localStorage.setItem('chatbot_large','1');location.hash='';" + fab + "document.querySelector('[title=\"Phóng to khung chat\"]')?.click();await s(500);" + btn('Soạn đề trắc nghiệm') + "await s(1500);const a=[...document.querySelectorAll('.overflow-y-auto')].find(e=>e.textContent.includes('Xác nhận tạo bài tập'));const c=[...a.querySelectorAll('div')].find(e=>e.textContent.trim()==='Xác nhận tạo bài tập');a.scrollTop+=c.getBoundingClientRect().top-a.getBoundingClientRect().top-24;await s(600);")),
  j('ui_chat_stats', '/teacher', 'teacher', run(fab + btn('Thống kê kết quả') + 'await s(1500);')),
  j('ui_chat_history', '/teacher', 'teacher', run(fab + "document.querySelector('[title=\"Lịch sử trò chuyện\"]').click();await s(900);")),
  j('ui_m_student', '/student', 'student', '', m),
  j('ui_m_quiz', '/student/assignments/a1', 'student', run(quizTab), m),
  j('ui_m_chat', '/teacher', 'teacher', run(fab + btn('Thống kê kết quả') + 'await s(1500);'), m),
];
// Ảnh trợ lý chỉ cắt đúng khung chat cho dễ đọc.
for (const x of jobs) if (x.name.startsWith('ui_chat')) x.crop = 'div[class*="bottom-24"]';
console.log(JSON.stringify(jobs));
