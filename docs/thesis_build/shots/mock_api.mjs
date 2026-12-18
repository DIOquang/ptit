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
const students = [{ ...S, classrooms: ['12A1'] }, { id: 's2', email: 'chau@ptit.edu.vn', full_name: 'Lê Minh Châu', role: 'student', avatar_color: '#F59E0B', classrooms: ['12A1'] }, { id: 's3', email: 'dung@ptit.edu.vn', full_name: 'Phạm Quốc Dũng', role: 'student', avatar_color: '#8B5CF6', classrooms: ['12A2'] }];
const classes = [{ id: 'c1', name: '12A1', code: 'K7MPQ2XA', student_ids: ['s1', 's2'] }, { id: 'c2', name: '12A2', code: 'R4TWN9HC', student_ids: ['s3'] }];
const studentDetail = { ...students[0], created_at: '2026-09-05T00:00:00Z', submitted: 1, average_score: 67, assignments: [
  { id: 'a2', title: 'Bài tập về nhà: Phương trình bậc hai', due_date: '2026-12-20T00:00:00Z', score: 67, submitted_at: '2026-11-10T09:00:00Z', time_spent_sec: 75, strengths: 'Nắm được công thức và đơn vị của lực.', improvements: 'Cần ôn lại cách tính gia tốc.' },
  { id: 'a1', title: 'Kiểm tra 15 phút: Động lực học', due_date: '2026-12-20T00:00:00Z', score: null, submitted_at: null, time_spent_sec: null, strengths: null, improvements: null } ] };
const draftQuiz = quiz.map(q => ({ question: q.question, options: q.options, correctKey: q.correctKey }));
const sessions = [
  { session_id: 'h1', title: 'Giao bài 3 câu từ bảng Định luật II Newton cho lớp A', updated_at: '2026-12-17T08:30:00Z' },
  { session_id: 'h2', title: 'Thống kê các bài tập gần đây và cho biết ai chưa nộp', updated_at: '2026-12-16T02:10:00Z' },
  { session_id: 'h3', title: 'So sánh hai bảng giảng của tôi', updated_at: '2026-12-15T09:00:00Z' },
];
function agentReply(message) {
  const base = { session_id: 'demo', expired: false, pending: null, charts: [] };
  if (message.startsWith('Thống kê')) return { ...base,
    response: '**Kiểm tra 15 phút: Động lực học** — được giao 3, đã nộp 2, chưa nộp 1.\n\nĐiểm: trung bình 83.5, thấp nhất 67, cao nhất 100.\n\nChưa nộp: Phạm Quốc Dũng.',
    charts: [{ kind: 'column', unit: '', max: 0, title: 'Phân bố điểm: Kiểm tra 15 phút: Động lực học', subtitle: 'Số học sinh theo khoảng điểm · đã nộp 2/3 · trung bình 83.5', items: [{ label: '0-49', value: 0 }, { label: '50-64', value: 0 }, { label: '65-79', value: 1 }, { label: '80-100', value: 1 }] }] };
  return { ...base, response: 'Mình đã chuẩn bị xong bản nháp. Vui lòng xem lại và xác nhận để tạo bài tập.',
    pending: { type: 'confirm_assignment', draft_id: 'd1', board_id: 'b1', title: 'Luyện tập Định luật II Newton', board_title: 'Định luật II Newton #b1', num_questions: 3, students: 2, due_date: '2026-12-24T16:59:00Z', questions: draftQuiz } };
}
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
  if (url === '/api/classes') return send(res, user.role === 'teacher' ? classes : [{ id: 'c1', name: '12A1', teacher_name: T.full_name }]);
  if (url === '/api/students') return send(res, students);
  if (url.startsWith('/api/students/')) return send(res, studentDetail);
  if (url.endsWith('/start')) return send(res, { status: 'ok' });
  if (url === '/api/submissions' && req.method === 'POST') return send(res, { id: 'x', status: 'success', score: 67, correct_count: 2, total_questions: 3, answers: [{ questionId: 'q1', selectedKey: 'a', isCorrect: true }, { questionId: 'q2', selectedKey: 'a', isCorrect: false }, { questionId: 'q3', selectedKey: 'c', isCorrect: true }], questions: quiz, time_spent_sec: 42, strengths: 'Nắm được công thức và đơn vị của lực.', improvements: 'Cần ôn lại cách tính gia tốc.' });
  if (url === '/api/agent/sessions') return send(res, { sessions });
  if (url === '/api/agent/chat') {
    let body = ''; req.on('data', d => body += d); req.on('end', () => send(res, agentReply(JSON.parse(body || '{}').message || '')));
    return;
  }
  send(res, {});
}).listen(Number(process.env.MOCK_PORT || 8000), '127.0.0.1', () => console.log('mock api ready'));
