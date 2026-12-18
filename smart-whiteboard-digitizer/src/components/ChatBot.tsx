import React, { useState, useRef, useEffect, useCallback } from 'react';
import {
  MessageCircle, X, Send, Bot, User, Sparkles, Trash2,
  Loader2, ChevronDown, FileQuestion, BarChart3, GitCompare, Lightbulb,
  Maximize2, Minimize2, Minus, Check, ClipboardList, Plus, History, Users
} from 'lucide-react';
import { authFetch } from '../lib/http';
import { renderInline, renderMarkdown } from '../lib/chatMarkdown';
import { ChatChart, ChartSpec } from './ChatChart';
import { ChatTable, TableSpec } from './ChatTable';

// ── Types ──────────────────────────────────────────────────────────────────

// Thao tác ghi dữ liệu đang chờ giáo viên xác nhận (do server gửi về).
interface PendingAssignment {
  type: 'confirm_assignment' | 'confirm_save_quiz';
  draft_id: string;
  board_id?: string;
  title: string;
  board_title: string;
  num_questions: number;
  students?: number;
  due_date?: string | null;
  questions: { question: string; options: { key: string; text: string }[]; correctKey: string }[];
}

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  pending?: PendingAssignment;
  resolved?: Resolution;
  charts?: (ChartSpec | TableSpec)[];
}

type Resolution = 'approved' | 'rejected' | 'expired';

interface SessionSummary {
  session_id: string;
  title: string;
  updated_at: string;
}

const RESOLUTION_LABELS: Record<Resolution, string> = {
  approved: 'Đã duyệt',
  rejected: 'Đã hủy',
  expired: 'Đã hết hạn',
};

// ── Helpers ────────────────────────────────────────────────────────────────

const API_BASE_URL = '/api';

async function sendMessage(message: string, sessionId: string, resume?: { action: 'approve' | 'reject' }) {
  const res = await authFetch(`${API_BASE_URL}/agent/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId, resume }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Lỗi kết nối' }));
    throw new Error(typeof err.detail === 'string' ? err.detail : 'Không gửi được tin nhắn');
  }
  return res.json() as Promise<{ response: string; session_id: string; pending: PendingAssignment | null; expired: boolean; charts?: (ChartSpec | TableSpec)[] }>;
}

async function fetchSessions() {
  const res = await authFetch(`${API_BASE_URL}/agent/sessions`);
  if (!res.ok) throw new Error('Không tải được lịch sử');
  return (await res.json() as { sessions: SessionSummary[] }).sessions;
}

async function fetchSessionMessages(sessionId: string): Promise<Message[]> {
  const res = await authFetch(`${API_BASE_URL}/agent/sessions/${encodeURIComponent(sessionId)}`);
  if (!res.ok) throw new Error('Không mở được cuộc trò chuyện');
  const data = await res.json() as {
    messages: (Omit<Message, 'timestamp'> & { at: string })[];
  };
  return data.messages.map(({ at, ...m }) => ({ ...m, timestamp: new Date(at) }));
}

async function deleteSession(sessionId: string) {
  const res = await authFetch(`${API_BASE_URL}/agent/clear`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId }),
  });
  if (!res.ok) throw new Error('Không xóa được cuộc trò chuyện');
}

function generateSessionId() {
  return `chat-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

// Ghi nhớ cỡ khung chat giáo viên đã chọn.
const LARGE_KEY = 'chatbot_large';

// ── Quick suggestion chips ─────────────────────────────────────────────────

const SUGGESTIONS = [
  { icon: FileQuestion, label: 'Soạn đề trắc nghiệm', message: 'Soạn 5 câu trắc nghiệm từ một bảng giảng của tôi' },
  { icon: BarChart3, label: 'Thống kê kết quả', message: 'Thống kê các bài tập gần đây và cho biết ai chưa nộp' },
  { icon: GitCompare, label: 'So sánh hai bảng', message: 'So sánh hai bảng giảng của tôi' },
  { icon: Users, label: 'Quản lý học sinh', message: 'Tôi đang quản lý bao nhiêu học sinh, mỗi lớp bao nhiêu em?' },
  { icon: Lightbulb, label: 'Tư vấn ra câu hỏi hay', message: 'Tư vấn cách ra câu trắc nghiệm hay và góp ý đề của tôi' },
];

// ── Thẻ xác nhận tạo bài tập ───────────────────────────────────────────────

function ConfirmCard({
  pending, resolved, disabled, onDecide,
}: {
  pending: PendingAssignment;
  resolved?: Resolution;
  disabled: boolean;
  onDecide: (action: 'approve' | 'reject') => void;
}) {
  // Đề đang chờ duyệt thì mở sẵn để giáo viên đọc ngay trong đoạn chat.
  const [showQuestions, setShowQuestions] = useState(!resolved);
  const saveOnly = pending.type === 'confirm_save_quiz';
  return (
    <div className="mt-3 rounded-xl border border-[#0068FF]/20 bg-white p-3 text-[12px] text-[#374151]">
      <div className="flex items-center gap-2 font-semibold text-[#111827]">
        <ClipboardList size={14} className="text-[#0068FF]" />
        {saveOnly ? 'Lưu đề vào bảng' : 'Xác nhận tạo bài tập'}
      </div>
      <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1">
        <dt className="text-[#6B7280]">Tiêu đề</dt><dd className="font-medium">{pending.title}</dd>
        <dt className="text-[#6B7280]">Từ bảng</dt><dd>{pending.board_title}</dd>
        <dt className="text-[#6B7280]">Số câu</dt><dd>{pending.num_questions}</dd>
        {!saveOnly && (
          <>
            <dt className="text-[#6B7280]">Giao cho</dt><dd>{pending.students} học sinh</dd>
            <dt className="text-[#6B7280]">Hạn nộp</dt>
            <dd>{pending.due_date ? new Date(pending.due_date).toLocaleString('vi-VN') : 'Không đặt'}</dd>
          </>
        )}
      </dl>
      <button
        type="button"
        onClick={() => setShowQuestions(v => !v)}
        className="mt-2 text-[#0068FF] hover:underline"
      >
        {showQuestions ? 'Ẩn đề' : 'Xem đề và đáp án'}
      </button>
      {showQuestions && (
        <ol className="mt-2 space-y-2 list-decimal pl-4">
          {pending.questions.map((q, i) => (
            <li key={i}>
              <div>{renderInline(q.question)}</div>
              {q.options.map(o => (
                <div key={o.key} className={o.key === q.correctKey ? 'font-semibold text-green-700' : 'text-[#6B7280]'}>
                  {o.key}. {renderInline(o.text)}{o.key === q.correctKey && ' ✓'}
                </div>
              ))}
            </li>
          ))}
        </ol>
      )}
      {!resolved && (
        <p className="mt-3 text-[11px] text-[#6B7280]">
          {saveOnly ? 'Chỉ lưu vào Quiz và Flashcard của bảng, không giao cho học sinh.' : 'Duyệt sẽ giao bài và lưu đề vào Quiz, Flashcard của bảng này.'}
        </p>
      )}
      {resolved ? (
        <div className={`mt-3 font-medium ${resolved === 'approved' ? 'text-green-700' : 'text-[#6B7280]'}`}>
          {saveOnly && resolved === 'approved' ? 'Đã lưu' : RESOLUTION_LABELS[resolved]}
        </div>
      ) : (
        <div className="mt-3 flex gap-2">
          <button
            type="button"
            disabled={disabled}
            onClick={() => onDecide('approve')}
            className="flex items-center gap-1 rounded-lg bg-[#0068FF] px-3 py-1.5 font-medium text-white hover:bg-[#0055DD] disabled:opacity-50"
          >
            <Check size={13} /> {saveOnly ? 'Lưu vào bảng' : 'Duyệt và tạo'}
          </button>
          <button
            type="button"
            disabled={disabled}
            onClick={() => onDecide('reject')}
            className="rounded-lg border border-[#E5E7EB] px-3 py-1.5 font-medium text-[#374151] hover:bg-[#F3F4F6] disabled:opacity-50"
          >
            Hủy
          </button>
        </div>
      )}
    </div>
  );
}

// ── ChatBot Component ──────────────────────────────────────────────────────

export default function ChatBot() {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState(() => generateSessionId());
  const [showScrollDown, setShowScrollDown] = useState(false);
  const [showHistory, setShowHistory] = useState(false);
  const [isLarge, setIsLarge] = useState(() => localStorage.getItem(LARGE_KEY) === '1');
  const [sessions, setSessions] = useState<SessionSummary[]>([]);
  const [historyError, setHistoryError] = useState('');

  const scrollAreaRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom on new messages
  useEffect(() => {
    if (bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, isLoading]);

  // Focus input when chat opens
  useEffect(() => {
    if (isOpen && inputRef.current) {
      setTimeout(() => inputRef.current?.focus(), 300);
    }
  }, [isOpen]);

  // Track scroll position for "scroll to bottom" button
  const toggleSize = () => {
    localStorage.setItem(LARGE_KEY, isLarge ? '0' : '1');
    setIsLarge(!isLarge);
  };

  const handleScroll = useCallback(() => {
    if (!scrollAreaRef.current) return;
    const { scrollTop, scrollHeight, clientHeight } = scrollAreaRef.current;
    setShowScrollDown(scrollHeight - scrollTop - clientHeight > 100);
  }, []);

  const scrollToBottom = () => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSend = async (messageText?: string) => {
    const text = (messageText || input).trim();
    if (!text || isLoading) return;

    const userMsg: Message = {
      id: `msg-${Date.now()}-user`,
      role: 'user',
      content: text,
      timestamp: new Date(),
    };

    setMessages(prev => [
      ...prev.map(m => (m.pending && !m.resolved ? { ...m, resolved: 'expired' as const } : m)),
      userMsg,
    ]);
    setInput('');
    setIsLoading(true);

    // Auto-resize textarea back to 1 row
    if (inputRef.current) {
      inputRef.current.style.height = '44px';
    }

    try {
      const data = await sendMessage(text, sessionId);
      setSessionId(data.session_id);

      const assistantMsg: Message = {
        id: `msg-${Date.now()}-ai`,
        role: 'assistant',
        content: data.response,
        timestamp: new Date(),
        pending: data.pending ?? undefined,
        charts: data.charts,
      };
      setMessages(prev => [...prev, assistantMsg]);
    } catch (err: any) {
      const errorMsg: Message = {
        id: `msg-${Date.now()}-err`,
        role: 'assistant',
        content: `⚠️ ${err.message || 'Đã có lỗi, vui lòng thử lại.'}`,
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, errorMsg]);
    } finally {
      setIsLoading(false);
    }
  };

  // Giáo viên duyệt hoặc hủy thao tác đang chờ; server tiếp tục graph và trả kết quả.
  const handleDecision = async (msgId: string, action: 'approve' | 'reject') => {
    if (isLoading) return;
    setIsLoading(true);
    try {
      const data = await sendMessage('', sessionId, { action });
      const resolution: Resolution = data.expired ? 'expired' : action === 'approve' ? 'approved' : 'rejected';
      const boardId = messages.find(m => m.id === msgId)?.pending?.board_id;
      if (resolution === 'approved' && boardId) {
        // Để trang bảng nạp Quiz/Flashcard mới, tránh lưu đè bằng dữ liệu cũ.
        window.dispatchEvent(new CustomEvent('board-study-set-changed', { detail: boardId }));
      }
      setMessages(prev => [
        ...prev.map(m => (m.id === msgId ? { ...m, resolved: resolution } : m)),
        {
          id: `msg-${Date.now()}-ai`,
          role: 'assistant' as const,
          content: data.response,
          timestamp: new Date(),
          pending: data.pending ?? undefined,
        },
      ]);
    } catch (err: any) {
      setMessages(prev => [...prev, {
        id: `msg-${Date.now()}-err`,
        role: 'assistant' as const,
        content: `⚠️ ${err.message || 'Đã có lỗi, vui lòng thử lại.'}`,
        timestamp: new Date(),
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  // Phiên chỉ được lưu khi có tin nhắn đầu tiên, nên tạo mới không sinh phiên rỗng.
  const handleNewChat = () => {
    setMessages([]);
    setSessionId(generateSessionId());
    setShowHistory(false);
    setHistoryError('');
  };

  const handleToggleHistory = async () => {
    if (showHistory) {
      setShowHistory(false);
      return;
    }
    setShowHistory(true);
    setHistoryError('');
    try {
      setSessions(await fetchSessions());
    } catch (err: any) {
      setHistoryError(err.message);
    }
  };

  const handleOpenSession = async (id: string) => {
    setIsLoading(true);
    setHistoryError('');
    try {
      setMessages(await fetchSessionMessages(id));
      setSessionId(id);
      setShowHistory(false);
    } catch (err: any) {
      setHistoryError(err.message);
    } finally {
      setIsLoading(false);
    }
  };

  const handleDeleteSession = async (id: string) => {
    if (!window.confirm('Xóa vĩnh viễn cuộc trò chuyện này?')) return;
    setHistoryError('');
    try {
      await deleteSession(id);
      setSessions(prev => prev.filter(s => s.session_id !== id));
      if (id === sessionId) {
        setMessages([]);
        setSessionId(generateSessionId());
      }
    } catch (err: any) {
      setHistoryError(err.message);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  // Auto-resize textarea
  const handleInputChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value);
    const el = e.target;
    el.style.height = '44px';
    el.style.height = Math.min(el.scrollHeight, 120) + 'px';
  };

  return (
    <>
      {/* ── Floating Action Button ────────────────────────────────────── */}
      <button
        id="chatbot-fab"
        onClick={() => setIsOpen(prev => !prev)}
        className={`
          fixed bottom-6 right-6 z-[9999] w-14 h-14 rounded-full
          flex items-center justify-center shadow-2xl
          transition-all duration-300 ease-out
          ${isOpen
            ? 'bg-[#111827] text-white scale-90 rotate-90'
            : 'bg-gradient-to-br from-[#0068FF] to-[#0050CC] text-white hover:scale-110 hover:shadow-blue-200/60'
          }
        `}
        style={{ boxShadow: isOpen ? undefined : '0 8px 32px rgba(0, 104, 255, 0.35)' }}
      >
        {isOpen ? <X size={22} /> : <MessageCircle size={24} />}
        {/* Pulse ring when closed */}
        {!isOpen && (
          <span className="absolute inset-0 rounded-full bg-[#0068FF] animate-ping opacity-20" />
        )}
      </button>

      {/* ── Chat Panel ────────────────────────────────────────────────── */}
      <div
        className={`
          fixed bottom-24 right-6 z-[9998]
          ${isLarge ? 'w-[900px]' : 'w-[400px]'} max-w-[calc(100vw-3rem)]
          flex flex-col
          bg-white/95 backdrop-blur-xl
          border border-[#E5E7EB] rounded-3xl
          shadow-2xl
          transition-all duration-300 ease-out origin-bottom-right
          ${isOpen
            ? 'opacity-100 scale-100 translate-y-0 pointer-events-auto'
            : 'opacity-0 scale-95 translate-y-4 pointer-events-none'
          }
        `}
        style={{
          height: isLarge ? 'calc(100vh - 120px)' : 'min(580px, calc(100vh - 140px))',
          boxShadow: '0 25px 60px -12px rgba(0, 0, 0, 0.15), 0 0 0 1px rgba(0,0,0,0.03)',
        }}
      >
        {/* ── Header ──────────────────────────────────────────────────── */}
        <div className="shrink-0 px-5 py-4 flex items-center justify-between border-b border-[#F3F4F6] bg-gradient-to-r from-[#0068FF]/5 to-transparent rounded-t-3xl">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-[#0068FF] to-[#0050CC] rounded-2xl flex items-center justify-center text-white shadow-lg shadow-blue-200/40">
              <Bot size={20} />
            </div>
            <div>
              <h3 className="text-sm font-bold text-[#111827] flex items-center gap-1.5">
                Trợ lý giảng dạy
                <Sparkles size={12} className="text-amber-400" />
              </h3>
              <p className="text-[10px] text-[#6B7280] font-medium">
                Soạn đề • Tạo bài tập • Thống kê
              </p>
            </div>
          </div>
          <div className="flex items-center gap-1">
            <button
              onClick={handleNewChat}
              disabled={isLoading}
              className="p-2 text-[#9CA3AF] hover:text-[#0068FF] hover:bg-[#0068FF]/5 rounded-xl transition-colors disabled:opacity-40"
              title="Cuộc trò chuyện mới"
            >
              <Plus size={16} />
            </button>
            <button
              onClick={handleToggleHistory}
              disabled={isLoading}
              className={`p-2 rounded-xl transition-colors disabled:opacity-40 ${showHistory ? 'text-[#0068FF] bg-[#0068FF]/10' : 'text-[#9CA3AF] hover:text-[#0068FF] hover:bg-[#0068FF]/5'}`}
              title="Lịch sử trò chuyện"
            >
              <History size={15} />
            </button>
            <button
              onClick={toggleSize}
              className="hidden sm:block p-2 text-[#9CA3AF] hover:text-[#0068FF] hover:bg-[#0068FF]/5 rounded-xl transition-colors"
              title={isLarge ? 'Thu về khung nhỏ' : 'Phóng to khung chat'}
              aria-pressed={isLarge}
            >
              {isLarge ? <Minimize2 size={15} /> : <Maximize2 size={15} />}
            </button>
            <button
              onClick={() => setIsOpen(false)}
              className="p-2 text-[#9CA3AF] hover:text-[#111827] hover:bg-[#F3F4F6] rounded-xl transition-colors"
              title="Đóng khung chat"
            >
              <Minus size={15} />
            </button>
          </div>
        </div>

        {/* ── Lịch sử các phiên ───────────────────────────────────────── */}
        {showHistory && (
          <div className="flex-1 overflow-y-auto px-3 py-3 space-y-1 custom-scrollbar">
            {historyError && <p className="px-2 text-[12px] text-red-600">{historyError}</p>}
            {sessions.length === 0 && !historyError && (
              <p className="px-2 py-6 text-center text-[12px] text-[#9CA3AF]">Chưa có cuộc trò chuyện nào được lưu.</p>
            )}
            {sessions.map(s => (
              <div
                key={s.session_id}
                className={`flex items-center gap-1 rounded-xl border ${s.session_id === sessionId ? 'border-[#0068FF]/30 bg-[#0068FF]/5' : 'border-transparent hover:bg-[#F3F4F6]'}`}
              >
                <button
                  type="button"
                  disabled={isLoading}
                  onClick={() => handleOpenSession(s.session_id)}
                  className="flex-1 min-w-0 px-3 py-2 text-left"
                >
                  <div className="truncate text-[13px] font-medium text-[#111827]">{s.title}</div>
                  <div className="text-[10px] text-[#9CA3AF]">{new Date(s.updated_at).toLocaleString('vi-VN')}</div>
                </button>
                <button
                  type="button"
                  disabled={isLoading}
                  onClick={() => handleDeleteSession(s.session_id)}
                  className="mr-1 p-2 text-[#9CA3AF] hover:text-red-500 hover:bg-red-50 rounded-lg"
                  title="Xóa cuộc trò chuyện"
                >
                  <Trash2 size={14} />
                </button>
              </div>
            ))}
          </div>
        )}

        {/* ── Messages ────────────────────────────────────────────────── */}
        <div
          ref={scrollAreaRef}
          onScroll={handleScroll}
          className={`flex-1 overflow-y-auto px-4 py-3 space-y-3 custom-scrollbar ${showHistory ? 'hidden' : ''}`}
        >
          {/* Welcome State */}
          {messages.length === 0 && !isLoading && (
            <div className="flex flex-col items-center justify-center min-h-full text-center px-4 py-6">
              <div className="w-16 h-16 bg-gradient-to-br from-blue-100 to-indigo-100 rounded-3xl flex items-center justify-center mb-4 shadow-sm">
                <Bot size={28} className="text-[#0068FF]" />
              </div>
              <h4 className="text-base font-bold text-[#111827] mb-1">
                Xin chào! 👋
              </h4>
              <p className="text-[13px] text-[#6B7280] mb-5 max-w-[300px] leading-relaxed">
                Mình giúp bạn soạn đề, tạo bài tập, xem thống kê lớp, so sánh bảng giảng và góp ý cách ra câu hỏi.
              </p>

              {/* Quick suggestion chips */}
              <div className="flex flex-col gap-2 w-full">
                {SUGGESTIONS.map((s, i) => (
                  <button
                    key={i}
                    onClick={() => handleSend(s.message)}
                    className="group flex items-center gap-3 w-full px-4 py-3 bg-[#F8F9FA] hover:bg-[#0068FF]/5 border border-[#E5E7EB] hover:border-[#0068FF]/30 rounded-2xl transition-all text-left"
                  >
                    <div className="w-8 h-8 rounded-xl bg-white flex items-center justify-center text-[#0068FF] shadow-sm group-hover:shadow-md transition-shadow shrink-0">
                      <s.icon size={16} />
                    </div>
                    <div>
                      <div className="text-[13px] font-semibold text-[#111827] group-hover:text-[#0068FF] transition-colors">
                        {s.label}
                      </div>
                      <div className="text-[11px] text-[#9CA3AF]">{s.message}</div>
                    </div>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Message Bubbles */}
          {messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex gap-2.5 ${msg.role === 'user' ? 'justify-end' : 'justify-start'} animate-in fade-in slide-in-from-bottom-2 duration-300`}
            >
              {/* Bot avatar */}
              {msg.role === 'assistant' && (
                <div className="w-7 h-7 rounded-xl bg-gradient-to-br from-[#0068FF] to-[#0050CC] flex items-center justify-center text-white shrink-0 mt-1 shadow-sm">
                  <Bot size={14} />
                </div>
              )}

              {/* Bubble */}
              <div
                className={`
                  max-w-[82%] ${msg.charts?.length ? 'flex-1' : ''} px-4 py-3 text-[13px] leading-relaxed
                  ${msg.role === 'user'
                    ? 'bg-gradient-to-br from-[#0068FF] to-[#0055DD] text-white rounded-2xl rounded-br-md shadow-md shadow-blue-100/40'
                    : 'bg-[#F3F4F6] text-[#374151] rounded-2xl rounded-bl-md border border-[#E5E7EB]/50'
                  }
                `}
              >
                {msg.role === 'assistant'
                  ? renderMarkdown(msg.content)
                  : <span className="whitespace-pre-wrap">{msg.content}</span>
                }
                {msg.charts?.map(c => c.kind === 'table'
                  ? <ChatTable key={c.title} table={c} />
                  : <ChatChart key={c.title} chart={c} />)}
                {msg.pending && (
                  <ConfirmCard
                    pending={msg.pending}
                    resolved={msg.resolved}
                    disabled={isLoading}
                    onDecide={(action) => handleDecision(msg.id, action)}
                  />
                )}
                <div className={`text-[10px] mt-2 ${msg.role === 'user' ? 'text-white/50' : 'text-[#9CA3AF]'}`}>
                  {msg.timestamp.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })}
                </div>
              </div>

              {/* User avatar */}
              {msg.role === 'user' && (
                <div className="w-7 h-7 rounded-xl bg-[#111827] flex items-center justify-center text-white shrink-0 mt-1 shadow-sm">
                  <User size={14} />
                </div>
              )}
            </div>
          ))}

          {/* Typing indicator */}
          {isLoading && (
            <div className="flex gap-2.5 justify-start animate-in fade-in slide-in-from-bottom-2 duration-300">
              <div className="w-7 h-7 rounded-xl bg-gradient-to-br from-[#0068FF] to-[#0050CC] flex items-center justify-center text-white shrink-0 mt-1 shadow-sm">
                <Bot size={14} />
              </div>
              <div className="bg-[#F3F4F6] border border-[#E5E7EB]/50 rounded-2xl rounded-bl-md px-4 py-3">
                <div className="flex items-center gap-1.5">
                  <div className="w-2 h-2 bg-[#0068FF] rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                  <div className="w-2 h-2 bg-[#0068FF] rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                  <div className="w-2 h-2 bg-[#0068FF] rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                </div>
              </div>
            </div>
          )}

          <div ref={bottomRef} />
        </div>

        {/* Scroll to bottom button */}
        {showScrollDown && !showHistory && (
          <button
            onClick={scrollToBottom}
            className="absolute bottom-[72px] left-1/2 -translate-x-1/2 w-8 h-8 bg-white border border-[#E5E7EB] rounded-full flex items-center justify-center shadow-lg hover:shadow-xl transition-all text-[#6B7280] hover:text-[#0068FF] z-10"
          >
            <ChevronDown size={16} />
          </button>
        )}

        {/* ── Input Area ──────────────────────────────────────────────── */}
        <div className={`shrink-0 px-3 py-3 border-t border-[#F3F4F6] bg-white/80 backdrop-blur-sm rounded-b-3xl ${showHistory ? 'hidden' : ''}`}>
          <div className="flex items-end gap-2 bg-[#F3F4F6] rounded-2xl px-3 py-1.5 border border-transparent focus-within:border-[#0068FF]/30 focus-within:bg-white focus-within:shadow-sm transition-all">
            <textarea
              ref={inputRef}
              value={input}
              onChange={handleInputChange}
              onKeyDown={handleKeyDown}
              placeholder="Nhờ soạn đề, tạo bài tập, xem thống kê..."
              rows={1}
              className="flex-1 bg-transparent text-[13px] text-[#111827] placeholder-[#9CA3AF] resize-none outline-none py-2 max-h-[120px] leading-relaxed"
              style={{ height: '44px' }}
              disabled={isLoading}
            />
            <button
              onClick={() => handleSend()}
              disabled={!input.trim() || isLoading}
              className={`
                shrink-0 w-9 h-9 rounded-xl flex items-center justify-center transition-all mb-0.5
                ${input.trim() && !isLoading
                  ? 'bg-[#0068FF] text-white shadow-md shadow-blue-200/40 hover:bg-[#0055DD] hover:scale-105 active:scale-95'
                  : 'bg-[#E5E7EB] text-[#9CA3AF] cursor-not-allowed'
                }
              `}
            >
              {isLoading ? (
                <Loader2 size={16} className="animate-spin" />
              ) : (
                <Send size={15} />
              )}
            </button>
          </div>
          <p className="text-[10px] text-[#9CA3AF] text-center mt-1.5 font-medium">
            AI có thể sai. Hãy kiểm tra thông tin quan trọng.
          </p>
        </div>
      </div>
    </>
  );
}
