export interface NormalizedBBox {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface DiagramRegion {
  bbox: NormalizedBBox;
  description: string;
}

export interface DiagramImage {
  image: string;
  description: string;
}

export interface ContentBlock {
  type: 'text' | 'formula' | 'table' | 'diagram';
  content: string; // text, latex, html, or image description
  imageContent?: string; // Base64 crop for PDF
  bbox: NormalizedBBox;
}

export interface DigitizedBoard {
  id: string;
  timestamp: number;
  originalImage: string;
  thumbnail?: string;
  title: string;
  summary: string;
  text: string;
  math: string[];
  diagrams: DiagramImage[];
  contentBlocks: ContentBlock[];
  layoutText?: string;
  pdfData?: string;
  status: 'processing' | 'review_layout' | 'extracting_content' | 'completed' | 'error';
  category?: string;
  aspectRatio?: number;
  regions?: MineruRegion[];
  flashcards?: Flashcard[];
  quiz_questions?: QuizQuestion[];
}

export interface Flashcard {
  id: string;
  question: string;
  answer: string;
}

export interface GeminiAnalysis {
  title: string;
  summary: string;
  text: string;
  math: string[];
  diagramRegions: DiagramRegion[];
  contentBlocks: ContentBlock[];
  layoutText?: string;
  pdfData?: string;
  aspectRatio?: number;
}

// ── MinerU Types ─────────────────────────────────────────────────────────

export interface MineruRegion {
  label: string;
  bbox: NormalizedBBox;
  text?: string;
  latex?: string;
  html?: string;
}

export interface MineruResult {
  title: string;
  text: string;
  math: string[];
  tables: string[];
  regions: MineruRegion[];
  contentBlocks: ContentBlock[];
}

// ── Quiz Types ───────────────────────────────────────────────────────────

export interface QuizOption {
  key: 'a' | 'b' | 'c' | 'd';
  text: string;
}

export interface QuizQuestion {
  id: string;
  question: string;
  options: QuizOption[];
  correctKey: 'a' | 'b' | 'c' | 'd';
}

export interface QuizAnswer {
  questionId: string;
  selectedKey: 'a' | 'b' | 'c' | 'd';
  isCorrect: boolean;
}

export interface QuizResult {
  totalQuestions: number;
  correctCount: number;
  incorrectCount: number;
  score: number; // percentage 0-100
  strengths: string;
  improvements: string;
  answers: QuizAnswer[];
}

// ── Auth & User Types ────────────────────────────────────────────────────

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: 'teacher' | 'student';
  avatar_color: string;
}

export interface AuthResponse {
  token: string;
  user: User;
}

// ── Lecture Types ────────────────────────────────────────────────────────

export interface Lecture {
  id: string;
  teacher_id: string;
  teacher_name?: string;
  title: string;
  description: string;
  board_ids: string[];
  video_url: string;
  boards?: DigitizedBoard[];
  created_at: string;
}

// ── Assignment Types ────────────────────────────────────────────────────

export interface Assignment {
  id: string;
  teacher_id: string;
  board_id: string;
  board_title?: string;
  title: string;
  quiz_questions: QuizQuestion[];
  flashcards: Flashcard[];
  assigned_to: string[];
  due_date?: string;
  created_at: string;
  // Computed fields from API
  submission_count?: number;
  student_count?: number;
  has_submitted?: boolean;
  my_score?: number;
  board?: DigitizedBoard;
  submission?: SubmissionResult;
}

export interface SubmissionResult {
  strengths?: string;
  improvements?: string;
  score: number;
  total_questions: number;
  answers: QuizAnswer[];
  time_spent_sec: number;
  submitted_at: string;
}

/** Phản hồi sau khi nộp bài: lúc này server mới gửi đáp án đúng. */
export interface GradedSubmission extends SubmissionResult {
  id: string;
  correct_count: number;
  questions: QuizQuestion[];
}

// ── Leaderboard Types ───────────────────────────────────────────────────

export interface LeaderboardEntry {
  rank: number;
  student_id: string;
  student_name: string;
  avatar_color: string;
  score: number;
  total_questions: number;
  time_spent_sec: number;
  submitted_at: string;
}

// ── Student listing ─────────────────────────────────────────────────────

export interface StudentInfo {
  id: string;
  email: string;
  full_name: string;
  avatar_color: string;
  /** Chỉ các lớp của giáo viên đang đăng nhập. */
  classrooms: string[];
}

export interface ClassInfo {
  id: string;
  name: string;
  /** Giáo viên nhận được. */
  code?: string;
  student_ids?: string[];
  /** Học sinh nhận được. */
  teacher_name?: string;
}

export interface StudentDetail extends StudentInfo {
  created_at?: string;
  submitted: number;
  average_score: number | null;
  assignments: {
    id: string;
    title: string;
    due_date?: string | null;
    score: number | null;
    submitted_at: string | null;
    time_spent_sec: number | null;
    strengths: string | null;
    improvements: string | null;
  }[];
}
