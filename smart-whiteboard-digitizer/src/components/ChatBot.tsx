import React, { useState, useRef, useEffect, useCallback } from 'react';
import {
  MessageCircle, X, Send, Bot, User, Sparkles, Trash2,
  Loader2, ChevronDown, BookOpen, FlaskConical, HelpCircle,
  Minimize2
} from 'lucide-react';
import { authFetch } from '../lib/http';

// ── Types ──────────────────────────────────────────────────────────────────

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
}

// ── Helpers ────────────────────────────────────────────────────────────────

const API_BASE_URL = '/api';

async function sendMessage(message: string, sessionId: string) {
  const res = await authFetch(`${API_BASE_URL}/agent/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Connection error' }));
    throw new Error(err.detail || 'Error sending message');
  }
  return res.json() as Promise<{ response: string; session_id: string }>;
}

async function clearSession(sessionId: string) {
  await authFetch(`${API_BASE_URL}/agent/clear`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId }),
  });
}

function generateSessionId() {
  return `chat-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

// Simple markdown-like rendering (bold, italic, code, math, lists)
function renderMarkdown(text: string) {
  // Split into lines for list processing
  const lines = text.split('\n');
  const elements: (string | React.ReactElement)[] = [];
  let key = 0;

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];

    // Heading-like bold lines (## or **)
    if (line.startsWith('## ')) {
      elements.push(
        <h3 key={key++} className="font-bold text-[15px] text-[#111827] mt-3 mb-1">
          {processInline(line.slice(3))}
        </h3>
      );
      continue;
    }

    // Numbered list items
    const numberedMatch = line.match(/^(\d+)\.\s+(.+)/);
    if (numberedMatch) {
      elements.push(
        <div key={key++} className="flex gap-2 ml-1 my-0.5">
          <span className="text-[#0068FF] font-bold text-xs mt-0.5 shrink-0">{numberedMatch[1]}.</span>
          <span className="text-[13px]">{processInline(numberedMatch[2])}</span>
        </div>
      );
      continue;
    }

    // Bullet items
    if (line.match(/^\s*[-•]\s+/)) {
      const content = line.replace(/^\s*[-•]\s+/, '');
      elements.push(
        <div key={key++} className="flex gap-2 ml-1 my-0.5">
          <span className="text-[#0068FF] mt-1 shrink-0">•</span>
          <span className="text-[13px]">{processInline(content)}</span>
        </div>
      );
      continue;
    }

    // Empty line = spacing
    if (line.trim() === '') {
      elements.push(<div key={key++} className="h-1.5" />);
      continue;
    }

    // Regular paragraph
    elements.push(
      <p key={key++} className="text-[13px] leading-relaxed">
        {processInline(line)}
      </p>
    );
  }

  return elements;
}

function processInline(text: string) {
  const parts: (string | React.ReactElement)[] = [];
  let remaining = text;
  let key = 0;

  while (remaining.length > 0) {
    // Block LaTeX $$...$$
    const blockMath = remaining.match(/\$\$(.+?)\$\$/);
    // Inline LaTeX $...$
    const inlineMath = remaining.match(/\$(.+?)\$/);
    // Bold **...**
    const bold = remaining.match(/\*\*(.+?)\*\*/);
    // Inline code `...`
    const code = remaining.match(/`([^`]+)`/);
    // Italic *...*
    const italic = remaining.match(/(?<!\*)\*(?!\*)(.+?)\*(?!\*)/);

    // Find earliest match
    type Match = { type: string; match: RegExpMatchArray; index: number };
    const matches: Match[] = [];
    if (blockMath?.index !== undefined) matches.push({ type: 'blockMath', match: blockMath, index: blockMath.index });
    if (bold?.index !== undefined) matches.push({ type: 'bold', match: bold, index: bold.index });
    if (code?.index !== undefined) matches.push({ type: 'code', match: code, index: code.index });
    if (inlineMath?.index !== undefined && !blockMath) matches.push({ type: 'inlineMath', match: inlineMath, index: inlineMath.index });
    if (italic?.index !== undefined) matches.push({ type: 'italic', match: italic, index: italic.index });

    if (matches.length === 0) {
      parts.push(remaining);
      break;
    }

    // Sort by earliest
    matches.sort((a, b) => a.index - b.index);
    const earliest = matches[0];

    // Text before the match
    if (earliest.index > 0) {
      parts.push(remaining.slice(0, earliest.index));
    }

    switch (earliest.type) {
      case 'blockMath':
      case 'inlineMath':
        parts.push(
          <code key={key++} className="inline-block bg-blue-50 text-[#0068FF] px-1.5 py-0.5 rounded text-xs font-mono border border-blue-100">
            {earliest.match[1]}
          </code>
        );
        break;
      case 'bold':
        parts.push(
          <strong key={key++} className="font-semibold text-[#111827]">
            {earliest.match[1]}
          </strong>
        );
        break;
      case 'code':
        parts.push(
          <code key={key++} className="bg-[#F3F4F6] text-[#D946EF] px-1.5 py-0.5 rounded text-xs font-mono">
            {earliest.match[1]}
          </code>
        );
        break;
      case 'italic':
        parts.push(
          <em key={key++} className="italic text-[#6B7280]">{earliest.match[1]}</em>
        );
        break;
    }

    remaining = remaining.slice(earliest.index + earliest.match[0].length);
  }

  return <>{parts}</>;
}

// ── Quick suggestion chips ─────────────────────────────────────────────────

const SUGGESTIONS = [
  { icon: BookOpen, label: 'Find lesson', message: 'Find a physics lesson' },
  { icon: FlaskConical, label: 'Create quiz', message: 'Give me 5 multiple choice questions about physics' },
  { icon: HelpCircle, label: 'Explain', message: 'Explain the wave interference formula' },
];

// ── ChatBot Component ──────────────────────────────────────────────────────

export default function ChatBot() {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState(() => generateSessionId());
  const [showScrollDown, setShowScrollDown] = useState(false);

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

    setMessages(prev => [...prev, userMsg]);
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
      };
      setMessages(prev => [...prev, assistantMsg]);
    } catch (err: any) {
      const errorMsg: Message = {
        id: `msg-${Date.now()}-err`,
        role: 'assistant',
        content: `⚠️ ${err.message || 'An error occurred. Please try again.'}`,
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, errorMsg]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleClearChat = async () => {
    try {
      await clearSession(sessionId);
    } catch { /* ignore */ }
    setMessages([]);
    setSessionId(generateSessionId());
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
          w-[400px] max-w-[calc(100vw-2rem)]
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
          height: 'min(580px, calc(100vh - 140px))',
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
                Learning Assistant
                <Sparkles size={12} className="text-amber-400" />
              </h3>
              <p className="text-[10px] text-[#6B7280] font-medium">
                Powered by AI • Search, Explain, Review
              </p>
            </div>
          </div>
          <div className="flex items-center gap-1">
            {messages.length > 0 && (
              <button
                onClick={handleClearChat}
                className="p-2 text-[#9CA3AF] hover:text-red-500 hover:bg-red-50 rounded-xl transition-colors"
                title="Clear conversation"
              >
                <Trash2 size={15} />
              </button>
            )}
            <button
              onClick={() => setIsOpen(false)}
              className="p-2 text-[#9CA3AF] hover:text-[#111827] hover:bg-[#F3F4F6] rounded-xl transition-colors"
              title="Minimize"
            >
              <Minimize2 size={15} />
            </button>
          </div>
        </div>

        {/* ── Messages ────────────────────────────────────────────────── */}
        <div
          ref={scrollAreaRef}
          onScroll={handleScroll}
          className="flex-1 overflow-y-auto px-4 py-3 space-y-3 custom-scrollbar"
        >
          {/* Welcome State */}
          {messages.length === 0 && !isLoading && (
            <div className="flex flex-col items-center justify-center h-full text-center px-4 py-6">
              <div className="w-16 h-16 bg-gradient-to-br from-blue-100 to-indigo-100 rounded-3xl flex items-center justify-center mb-4 shadow-sm">
                <Bot size={28} className="text-[#0068FF]" />
              </div>
              <h4 className="text-base font-bold text-[#111827] mb-1">
                Hello! 👋
              </h4>
              <p className="text-[13px] text-[#6B7280] mb-5 max-w-[280px] leading-relaxed">
                I am your AI learning assistant. I can help you find lessons, explain formulas, and create quizzes.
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
                  max-w-[82%] px-4 py-3 text-[13px] leading-relaxed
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
                <div className={`text-[10px] mt-2 ${msg.role === 'user' ? 'text-white/50' : 'text-[#9CA3AF]'}`}>
                  {msg.timestamp.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })}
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
        {showScrollDown && (
          <button
            onClick={scrollToBottom}
            className="absolute bottom-[72px] left-1/2 -translate-x-1/2 w-8 h-8 bg-white border border-[#E5E7EB] rounded-full flex items-center justify-center shadow-lg hover:shadow-xl transition-all text-[#6B7280] hover:text-[#0068FF] z-10"
          >
            <ChevronDown size={16} />
          </button>
        )}

        {/* ── Input Area ──────────────────────────────────────────────── */}
        <div className="shrink-0 px-3 py-3 border-t border-[#F3F4F6] bg-white/80 backdrop-blur-sm rounded-b-3xl">
          <div className="flex items-end gap-2 bg-[#F3F4F6] rounded-2xl px-3 py-1.5 border border-transparent focus-within:border-[#0068FF]/30 focus-within:bg-white focus-within:shadow-sm transition-all">
            <textarea
              ref={inputRef}
              value={input}
              onChange={handleInputChange}
              onKeyDown={handleKeyDown}
              placeholder="Ask about lessons, formulas, quiz..."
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
            AI can make mistakes. Check important info.
          </p>
        </div>
      </div>
    </>
  );
}
