// API giả lập chỉ để chụp giao diện cho đồ án (dữ liệu mẫu, không dùng AI thật)
import http from 'http';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
const img = 'data:image/png;base64,' + fs.readFileSync(path.join(here, '..', 'assets', 'exp_truth.png')).toString('base64');
const T = { id: 't1', email: 'giaovien@ptit.edu.vn', full_name: 'Nguyễn Văn An', role: 'teacher', avatar_color: '#0068FF' };
const S = { id: 's1', email: 'hocsinh@ptit.edu.vn', full_name: 'Trần Thị Bình', role: 'student', avatar_color: '#10B981' };
const blocks = [
  { type: 'text', content: 'Định luật II Newton', bbox: { x: 0.04, y: 0.04, width: 0.4, height: 0.12 } },
  { type: 'formula', content: 'F = m \\cdot a', bbox: { x: 0.04, y: 0.2, width: 0.25, height: 0.12 } },
  { type: 'text', content: 'Gia tốc a = (v - v0) / t', bbox: { x: 0.04, y: 0.36, width: 0.45, height: 0.1 } },
  { type: 'diagram', content: 'Đồ thị v - t', bbox: { x: 0.5, y: 0.28, width: 0.45, height: 0.6 } },
];
const quiz = [
  { id: 'q1', question: 'Công thức của Định luật II Newton là gì?', options: [{ key: 'a', text: 'F = m . a' }, { key: 'b', text: 'F = m / a' }, { key: 'c', text: 'F = a / m' }, { key: 'd', text: 'F = m + a' }], correctKey: 'a' },
  { id: 'q2', question: 'Một vật khối lượng 2 kg chịu lực 10 N thì gia tốc là bao nhiêu?', options: [{ key: 'a', text: '2 m/s²' }, { key: 'b', text: '5 m/s²' }, { key: 'c', text: '10 m/s²' }, { key: 'd', text: '20 m/s²' }], correctKey: 'b' },
  { id: 'q3', question: 'Đơn vị của lực trong hệ SI là gì?', options: [{ key: 'a', text: 'Joule' }, { key: 'b', text: 'Watt' }, { key: 'c', text: 'Newton' }, { key: 'd', text: 'Pascal' }], correctKey: 'c' },
];
const cards = [{ id: 'f1', question: 'Phát biểu Định luật II Newton?', answer: 'Gia tốc của vật tỉ lệ thuận với lực tác dụng và tỉ lệ nghịch với khối lượng.' }];
const mkBoard = (id, title, cat) => ({ id, timestamp: Date.now() - Number(id.slice(1)) * 86400000, originalImage: img, thumbnail: img, title, summary: 'Nội dung bảng đã được số hóa: ' + title, text: 'Định luật II Newton: F = m.a', math: ['F = m \\cdot a'], diagrams: [], contentBlocks: blocks, status: 'completed', category: cat, aspectRatio: 1.78, flashcards: cards, quiz_questions: quiz });
const boards = [mkBoard('b1', 'Định luật II Newton', 'physics'), mkBoard('b2', 'Phương trình bậc hai', 'math'), mkBoard('b3', 'Cân bằng phương trình hóa học', 'chemistry')];
const asg = (id, title, bi, sub) => ({ id, teacher_id: 't1', board_id: boards[bi].id, board_title: boards[bi].title, title, quiz_questions: quiz, flashcards: cards, assigned_to: ['s1', 's2', 's3'], due_date: '2026-12-20T00:00:00Z', created_at: '2026-11-01T00:00:00Z', submission_count: 2, student_count: 3, has_submitted: sub, my_score: sub ? 67 : undefined, board: boards[bi] });
const assignments = [asg('a1', 'Kiểm tra 15 phút: Động lực học', 0, false), asg('a2', 'Bài tập về nhà: Phương trình bậc hai', 1, true)];
const lectures = [{ id: 'l1', teacher_id: 't1', teacher_name: 'Nguyễn Văn An', title: 'Chương 2: Động lực học chất điểm', description: 'Các định luật Newton và ứng dụng', board_ids: ['b1'], video_url: '', created_at: '2026-10-20T00:00:00Z', boards: [boards[0]] }];
const board = [
  { rank: 1, student_id: 's2', student_name: 'Lê Minh Châu', avatar_color: '#F59E0B', score: 100, total_questions: 3, time_spent_sec: 48, submitted_at: '2026-11-10T08:00:00Z' },
  { rank: 2, student_id: 's1', student_name: 'Trần Thị Bình', avatar_color: '#10B981', score: 67, total_questions: 3, time_spent_sec: 75, submitted_at: '2026-11-10T09:00:00Z' },
  { rank: 3, student_id: 's3', student_name: 'Phạm Quốc Dũng', avatar_color: '#8B5CF6', score: 33, total_questions: 3, time_spent_sec: 90, submitted_at: '2026-11-11T09:00:00Z' },
];
const students = [S, { id: 's2', email: 'chau@ptit.edu.vn', full_name: 'Lê Minh Châu', role: 'student', avatar_color: '#F59E0B' }, { id: 's3', email: 'dung@ptit.edu.vn', full_name: 'Phạm Quốc Dũng', role: 'student', avatar_color: '#8B5CF6' }];
const send = (res, obj, code = 200) => { res.writeHead(code, { 'Content-Type': 'application/json' }); res.end(JSON.stringify(obj)); };
http.createServer((req, res) => {
  const url = req.url.split('?')[0];
  const auth = req.headers['authorization'] || '';
  const user = auth.includes('student') ? S : T;
  let m;
  if (url === '/api/auth/me') return send(res, user);
  if (url === '/api/boards') return send(res, boards);
  if ((m = url.match(/^\/api\/boards\/([^/]+)(\/summary)?$/))) return send(res, boards.find(b => b.id === m[1]) || boards[0]);
  if (url === '/api/lectures') return send(res, lectures);
  if ((m = url.match(/^\/api\/lectures\/(.+)$/))) return send(res, lectures[0]);
  if (url === '/api/assignments') return send(res, assignments);
  if ((m = url.match(/^\/api\/assignments\/([^/]+)\/leaderboard$/))) return send(res, board);
  if ((m = url.match(/^\/api\/assignments\/([^/]+)\/submissions$/))) return send(res, []);
  if ((m = url.match(/^\/api\/assignments\/([^/]+)$/))) return send(res, assignments.find(a => a.id === m[1]) || assignments[0]);
  if (url === '/api/students') return send(res, students);
  if (url === '/api/agent/chat') {
    let body = ''; req.on('data', d => body += d); req.on('end', () => send(res, { session_id: 'demo', response: 'Mình tìm thấy bài **Định luật II Newton**. Công thức: $F = m \\cdot a$. Gia tốc của vật tỉ lệ thuận với lực tác dụng và tỉ lệ nghịch với khối lượng. Bạn muốn mình tạo vài câu trắc nghiệm luyện tập không?' }));
    return;
  }
  send(res, {});
}).listen(8000, '127.0.0.1', () => console.log('mock api on 8000'));
