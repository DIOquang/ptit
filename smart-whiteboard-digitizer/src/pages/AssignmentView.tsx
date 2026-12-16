import { useEffect, useState, useRef } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { assignmentApi, submissionApi } from '../services/api';
import type { Assignment, QuizQuestion, QuizAnswer } from '../types';
import { BlockMath, InlineMath } from 'react-katex';
import { motion, AnimatePresence, useMotionValue, useTransform, animate } from 'motion/react';
import Confetti from 'react-confetti';
import {
  ArrowLeft, ArrowRight, BookOpen, Video, FileText,
  ListChecks, CheckCircle2, XCircle, Trophy, Clock,
  Send, Sparkles, BarChart3, RotateCcw
} from 'lucide-react';

function MathText({ text, className }: { text: string, className?: string }) {
  if (!text) return null;
  const parts = text.split(/(\$\$.*?\$\$|\$.*?\$)/g);
  return (
    <span key={text} className={className}>
      {parts.map((part, index) => {
        if (part.startsWith('$$') && part.endsWith('$$')) return <BlockMath key={`bm-${index}`}>{part.slice(2, -2)}</BlockMath>;
        if (part.startsWith('$') && part.endsWith('$')) return <InlineMath key={`im-${index}`}>{part.slice(1, -1)}</InlineMath>;
        return <span key={`txt-${index}`}>{part}</span>;
      })}
    </span>
  );
}

export default function AssignmentView() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const navigate = useNavigate();

  const [assignment, setAssignment] = useState<Assignment | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'lecture' | 'flashcards' | 'quiz'>('lecture');

  // Quiz state
  const [quizIndex, setQuizIndex] = useState(0);
  const [answers, setAnswers] = useState<QuizAnswer[]>([]);
  const [selectedKey, setSelectedKey] = useState<string | null>(null);
  const [quizFinished, setQuizFinished] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [analysis, setAnalysis] = useState<{ strengths: string; improvements: string } | null>(null);
  const [pdfBlobUrl, setPdfBlobUrl] = useState<string | null>(null);

  // Flashcard state
  const [flashcardQueue, setFlashcardQueue] = useState<any[]>([]);
  const [flashcardKnownIds, setFlashcardKnownIds] = useState<Set<string>>(new Set());
  const [showFlashcardAnswer, setShowFlashcardAnswer] = useState(false);
  const [isThrowingCard, setIsThrowingCard] = useState(false);
  const dragX = useMotionValue(0);
  const dragRotate = useTransform(dragX, [-200, 200], [-8, 8]);
  const dragLeftOpacity = useTransform(dragX, [-220, -60], [0.45, 0]);
  const dragRightOpacity = useTransform(dragX, [60, 220], [0, 0.45]);
  const dragCardOpacity = useTransform(dragX, [-220, 0, 220], [0.45, 1, 0.45]);
  const flashcardWasDraggedRef = useRef(false);

  useEffect(() => {
    if (!id) return;
    assignmentApi
      .get(id)
      .then((data) => {
        setAssignment(data);
        if (data.flashcards) {
          setFlashcardQueue(data.flashcards);
        }
        if (data.has_submitted) {
          setSubmitted(true);
          setQuizFinished(true);
          if (data.submission?.answers) {
            setAnswers(data.submission.answers);
          }
          if (data.submission?.strengths || data.submission?.improvements) {
            setAnalysis({
              strengths: data.submission.strengths || "",
              improvements: data.submission.improvements || ""
            });
          }
        }
      })
      .catch((err) => {
        console.error(err);
        alert('Assignment not found');
        navigate(-1);
      })
      .finally(() => setIsLoading(false));
  }, [id]);

  // Clean up Blob URL
  useEffect(() => {
    return () => {
      if (pdfBlobUrl) {
        URL.revokeObjectURL(pdfBlobUrl);
      }
    };
  }, [pdfBlobUrl]);

  // Update Blob URL when assignment.board.pdfData changes
  useEffect(() => {
    const pdfData = assignment?.board?.pdfData;
    if (pdfData) {
      // Extract base64 content
      const base64Content = pdfData.includes(',') ? pdfData.split(',')[1] : pdfData;
      if (base64Content) {
        try {
          const byteCharacters = atob(base64Content);
          const byteNumbers = new Array(byteCharacters.length);
          for (let i = 0; i < byteCharacters.length; i++) {
            byteNumbers[i] = byteCharacters.charCodeAt(i);
          }
          const byteArray = new Uint8Array(byteNumbers);
          const blob = new Blob([byteArray], { type: 'application/pdf' });
          const url = URL.createObjectURL(blob);
          
          if (pdfBlobUrl) URL.revokeObjectURL(pdfBlobUrl);
          setPdfBlobUrl(url);
        } catch (e) {
          console.error("Failed to create PDF blob URL", e);
        }
      }
    } else {
      setPdfBlobUrl(null);
    }
  }, [assignment?.board?.pdfData]);

  const handleFlashcardThrow = (direction: "left" | "right") => {
    if (!currentFlashcard || isThrowingCard) return;
    setIsThrowingCard(true);

    const targetX = direction === "right" ? 520 : -520;
    animate(dragX, targetX, {
      type: "spring", stiffness: 280, damping: 24,
      onComplete: () => {
        setFlashcardQueue(prev => {
          const [curr, ...rest] = prev;
          if (direction === "right") {
            setFlashcardKnownIds(prev => {
              const next = new Set(prev);
              next.add(curr.id);
              return next;
            });
            return rest;
          }
          return [...rest, curr];
        });
        dragX.set(0);
        setShowFlashcardAnswer(false);
        setIsThrowingCard(false);
      }
    });
  };

  const handleFlashcardDragEnd = (_: any, info: any) => {
    flashcardWasDraggedRef.current = Math.abs(info.offset.x) > 6;
    if (info.offset.x > 140) {
      handleFlashcardThrow("right");
      return;
    }
    if (info.offset.x < -140) {
      handleFlashcardThrow("left");
      return;
    }
    animate(dragX, 0, { type: "spring", stiffness: 240, damping: 22 });
  };

  const handleFlashcardClick = () => {
    if (flashcardWasDraggedRef.current) {
      flashcardWasDraggedRef.current = false;
      return;
    }
    setShowFlashcardAnswer(prev => !prev);
  };

  const handleRestartStudy = () => {
    if (!assignment?.flashcards?.length) return;
    setFlashcardQueue(assignment.flashcards);
    setFlashcardKnownIds(new Set());
    setShowFlashcardAnswer(false);
    dragX.set(0);
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-32">
        <div className="w-10 h-10 border-4 border-blue-100 border-t-[#0068FF] rounded-full animate-spin" />
      </div>
    );
  }

  if (!assignment) return null;

  const questions = assignment.quiz_questions || [];
  const currentQ = questions[quizIndex];
  const score = assignment.submission?.score ?? 0;

  // Server ghi mốc bắt đầu để tự tính thời gian làm bài.
  const openQuiz = () => {
    setActiveTab('quiz');
    if (id && !submitted) {
      submissionApi.start(id).catch((err) => console.error(err));
    }
  };

  const handleSelect = (key: string) => {
    if (submitted) return;
    setSelectedKey(key);
  };

  const handleNext = () => {
    if (!selectedKey || !currentQ) return;
    const next = [
      ...answers,
      { questionId: currentQ.id, selectedKey: selectedKey as QuizAnswer['selectedKey'], isCorrect: false },
    ];
    setAnswers(next);
    setSelectedKey(null);
    if (quizIndex < questions.length - 1) {
      setQuizIndex((prev) => prev + 1);
    } else {
      setQuizFinished(true);
    }
  };

  const handleSubmit = async () => {
    if (!id || submitted) return;
    setIsSubmitting(true);
    try {
      const result = await submissionApi.submit({
        assignment_id: id,
        answers: answers.map(({ questionId, selectedKey }) => ({ questionId, selectedKey })),
      });
      // Thay đề công khai bằng đề có đáp án do server trả về.
      setAssignment((prev) => prev && { ...prev, quiz_questions: result.questions, submission: result });
      setAnswers(result.answers);
      if (result.strengths || result.improvements) {
        setAnalysis({ strengths: result.strengths || "", improvements: result.improvements || "" });
      }
      setSubmitted(true);
    } catch (err: any) {
      alert(err.message || 'Submission failed');
    } finally {
      setIsSubmitting(false);
    }
  };

  // Extract YouTube embed URL
  const getYouTubeEmbedUrl = (url: string) => {
    if (!url) return null;
    const match = url.match(
      /(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([\w-]+)/,
    );
    return match ? `https://www.youtube.com/embed/${match[1]}` : null;
  };

  const board = assignment.board;
  const currentFlashcard = flashcardQueue[0];
  const nextFlashcard = flashcardQueue[1];

  return (
    <div className="container mx-auto px-4 md:px-10 lg:px-20 py-6">
      {/* Page Header */}
      <div className="flex items-center gap-3 mb-6">
        <button onClick={() => navigate('/student')} className="p-2 rounded-lg hover:bg-gray-100 text-[#6B7280]">
          <ArrowLeft size={18} />
        </button>
        <h1 className="text-xl font-bold text-[#111827] truncate">{assignment.title}</h1>
      </div>
        {/* Tab Switcher */}
        <div className="flex items-center gap-1 bg-white rounded-xl border border-[#E5E7EB] p-1 mb-6 shadow-sm">
          <button
            onClick={() => setActiveTab('lecture')}
            className={`flex-1 flex items-center justify-center gap-2 py-2.5 rounded-lg text-sm font-semibold transition-all ${
              activeTab === 'lecture'
                ? 'bg-[#0068FF] text-white shadow-sm'
                : 'text-[#6B7280] hover:bg-gray-50'
            }`}
          >
            <BookOpen size={16} /> Lesson
          </button>
          <button
            onClick={() => setActiveTab('flashcards')}
            className={`flex-1 flex items-center justify-center gap-2 py-2.5 rounded-lg text-sm font-semibold transition-all ${
              activeTab === 'flashcards'
                ? 'bg-[#0068FF] text-white shadow-sm'
                : 'text-[#6B7280] hover:bg-gray-50'
            }`}
          >
            <Sparkles size={16} /> Flashcards
          </button>
          <button
            onClick={openQuiz}
            className={`flex-1 flex items-center justify-center gap-2 py-2.5 rounded-lg text-sm font-semibold transition-all ${
              activeTab === 'quiz'
                ? 'bg-[#0068FF] text-white shadow-sm'
                : 'text-[#6B7280] hover:bg-gray-50'
            }`}
          >
            <ListChecks size={16} /> Quiz
          </button>
        </div>

        {/* Lecture Tab */}
        {activeTab === 'lecture' && (
          <div className="space-y-6">
            {board ? (
              <div className="bg-white rounded-2xl border border-[#E5E7EB] p-6 shadow-sm">
                <h2 className="text-2xl font-bold text-[#111827] mb-4">{board.title}</h2>
                
                {board.summary && (
                  <div className="mb-6">
                    <h3 className="text-sm font-bold uppercase tracking-wider text-[#6B7280] mb-2 flex items-center gap-2">
                      <Sparkles size={14} className="text-blue-500" /> Lesson Summary
                    </h3>
                    <p className="text-[#374151] leading-relaxed">{board.summary}</p>
                  </div>
                )}

                {board.pdfData && (
                  <div className="mb-8">
                    <h3 className="text-sm font-bold uppercase tracking-wider text-[#6B7280] mb-3 flex items-center gap-2">
                      <FileText size={14} className="text-[#0068FF]" /> Lesson Material (PDF)
                    </h3>
                    <div className="rounded-2xl overflow-hidden border border-[#E5E7EB] h-[600px] shadow-sm bg-gray-50 group relative">
                      {pdfBlobUrl ? (
                        <iframe 
                          src={`${pdfBlobUrl}#toolbar=0&navpanes=0&scrollbar=0`}
                          className="w-full h-full border-none"
                          title="Lesson PDF"
                        />
                      ) : (
                        <div className="flex flex-col items-center justify-center h-full text-gray-400">
                          <FileText size={48} className="mb-2 opacity-20" />
                          <p className="text-sm font-medium">Loading material...</p>
                        </div>
                      )}
                      <div className="absolute top-4 right-4 opacity-0 group-hover:opacity-100 transition-opacity">
                        <a 
                          href={board.pdfData}
                          download={`${board.title}.pdf`}
                          className="bg-white/90 backdrop-blur-sm p-2 rounded-lg shadow-md text-[#0068FF] hover:bg-[#0068FF] hover:text-white transition-all flex items-center gap-2 text-xs font-bold"
                        >
                          <Send size={14} className="rotate-90" /> Download PDF
                        </a>
                      </div>
                    </div>
                  </div>
                )}

                {board.originalImage && (
                  <div className="mb-8 rounded-2xl overflow-hidden border border-[#E5E7EB] shadow-inner bg-gray-50">
                    <img
                      src={board.originalImage}
                      alt={board.title}
                      className="w-full h-auto"
                      referrerPolicy="no-referrer"
                    />
                  </div>
                )}

                {board.text && (
                  <div className="space-y-4">
                    <h3 className="text-sm font-bold uppercase tracking-wider text-[#6B7280] flex items-center gap-2">
                      <FileText size={14} className="text-blue-500" /> Digitization Details
                    </h3>
                    <div className="bg-gray-50 rounded-2xl p-6 text-[#1A1A1A] leading-relaxed whitespace-pre-wrap text-sm border border-gray-100">
                      <MathText text={board.text} />
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="text-center py-16">
                <p className="text-[#6B7280]">No lesson content found</p>
              </div>
            )}
          </div>
        )}

        {/* Flashcards Tab */}
        {activeTab === 'flashcards' && (
          <div className="space-y-6">
            {currentFlashcard ? (
              <div className="relative mx-auto w-full max-w-[50rem]" style={{ perspective: "1400px" }}>
                {/* Next card preview (behind current) */}
                {nextFlashcard && (
                  <div className="absolute inset-0 translate-y-5 scale-[0.98] rounded-3xl border border-[#E5E7EB] bg-white p-8 shadow-sm overflow-hidden">
                    <div className="flex min-h-[380px] flex-col gap-6">
                      <div>
                        <div className="text-xs uppercase tracking-[0.3em] text-[#94A3B8] font-semibold">
                          Next
                        </div>
                        <h4 className="mt-3 text-lg font-semibold text-[#111827] line-clamp-3">
                          <MathText text={nextFlashcard.question} />
                        </h4>
                      </div>
                      <div className="mt-auto flex items-center justify-between gap-3">
                        <button
                          disabled
                          className="rounded-full border border-[#FCA5A5] text-red-600 opacity-70 px-4 py-1.5 text-sm font-medium"
                        >
                          Need review
                        </button>
                        <button
                          disabled
                          className="rounded-full bg-emerald-500 text-white opacity-70 px-4 py-1.5 text-sm font-medium"
                        >
                          Mastered
                        </button>
                      </div>
                    </div>
                  </div>
                )}

                {/* Active card */}
                <motion.div
                  key={currentFlashcard.id}
                  drag={isThrowingCard ? false : "x"}
                  dragConstraints={{ left: 0, right: 0 }}
                  dragElastic={0.2}
                  onDragStart={() => { flashcardWasDraggedRef.current = false; }}
                  onDragEnd={handleFlashcardDragEnd}
                  style={{ x: dragX, rotate: dragRotate, opacity: dragCardOpacity }}
                  animate={{ rotateY: showFlashcardAnswer ? 180 : 0 }}
                  transition={{ duration: 0.45 }}
                  className="relative min-h-[380px] rounded-3xl border border-[#E5E7EB] bg-white p-8 shadow-xl cursor-grab active:cursor-grabbing preserve-3d"
                  whileDrag={{ scale: 1.02 }}
                  onClick={handleFlashcardClick}
                >
                  {/* Drag overlays */}
                  <motion.div
                    style={{ opacity: dragLeftOpacity }}
                    className="pointer-events-none absolute inset-0 rounded-3xl bg-red-200"
                  />
                  <motion.div
                    style={{ opacity: dragRightOpacity }}
                    className="pointer-events-none absolute inset-0 rounded-3xl bg-emerald-200"
                  />

                  {/* Front Side */}
                  <div className="absolute inset-0 flex min-h-[380px] flex-col p-8 backface-hidden">
                    <div>
                      <div className="text-xs uppercase tracking-[0.3em] text-[#94A3B8] font-semibold">
                        Question
                      </div>
                      <h4 className="mt-3 text-lg font-semibold text-[#111827]">
                        <MathText text={currentFlashcard.question} />
                      </h4>
                      <p className="mt-6 text-sm text-[#94A3B8]">
                        Tap to see the answer.
                      </p>
                    </div>
                    <div className="mt-auto flex items-center justify-between">
                      <button
                        className="rounded-full border border-[#FCA5A5] text-red-600 hover:bg-red-50 px-5 py-2 text-sm font-medium transition-colors"
                        onClick={(e) => { e.stopPropagation(); handleFlashcardThrow("left"); }}
                      >
                        Need review
                      </button>
                      <button
                        className="rounded-full bg-emerald-500 hover:bg-emerald-600 text-white px-5 py-2 text-sm font-medium transition-colors"
                        onClick={(e) => { e.stopPropagation(); handleFlashcardThrow("right"); }}
                      >
                        Mastered
                      </button>
                    </div>
                  </div>

                  {/* Back Side */}
                  <div className="absolute inset-0 flex min-h-[380px] flex-col p-8 backface-hidden [transform:rotateY(180deg)]">
                    <div>
                      <div className="text-xs uppercase tracking-[0.3em] text-[#94A3B8] font-semibold">
                        Answer
                      </div>
                      <p className="mt-3 text-base font-semibold text-[#1F2937] leading-relaxed">
                        <MathText text={currentFlashcard.answer} />
                      </p>
                      <p className="mt-6 text-sm text-[#94A3B8]">
                        Tap to flip back.
                      </p>
                    </div>
                    <div className="mt-auto flex items-center justify-between">
                      <button
                        className="rounded-full border border-[#FCA5A5] text-red-600 hover:bg-red-50 px-5 py-2 text-sm font-medium transition-colors"
                        onClick={(e) => { e.stopPropagation(); handleFlashcardThrow("left"); }}
                      >
                        Need review
                      </button>
                      <button
                        className="rounded-full bg-emerald-500 hover:bg-emerald-600 text-white px-5 py-2 text-sm font-medium transition-colors"
                        onClick={(e) => { e.stopPropagation(); handleFlashcardThrow("right"); }}
                      >
                        Mastered
                      </button>
                    </div>
                  </div>
                </motion.div>
              </div>
            ) : assignment.flashcards?.length ? (
              /* Completion state with confetti */
              <div className="flex flex-col items-center justify-center py-16 text-center relative">
                <Confetti
                  width={typeof window !== 'undefined' ? window.innerWidth : 800}
                  height={typeof window !== 'undefined' ? window.innerHeight : 600}
                  numberOfPieces={250}
                  recycle={false}
                />
                <div className="w-16 h-16 rounded-full bg-emerald-50 flex items-center justify-center text-emerald-600 mb-4 z-10">
                  <Sparkles size={28} />
                </div>
                <h4 className="text-xl font-bold z-10">Great job! You've completed the deck!</h4>
                <p className="text-[#6B7280] mt-2 z-10">All knowledge has been remembered.</p>
                <button
                  onClick={handleRestartStudy}
                  className="mt-6 flex items-center gap-2 px-6 py-2.5 bg-[#0068FF] text-white rounded-full font-semibold hover:bg-[#0056D2] transition-colors z-10"
                >
                  <RotateCcw size={18} /> Start over
                </button>
              </div>
            ) : (
              <div className="text-center py-16">
                <div className="w-16 h-16 rounded-full bg-gray-50 flex items-center justify-center text-gray-400 mx-auto mb-4">
                  <Sparkles size={28} />
                </div>
                <p className="text-[#6B7280]">No flashcards for this lesson</p>
              </div>
            )}
          </div>
        )}

        {/* Quiz Tab */}
        {activeTab === 'quiz' && (
          <div>
            {questions.length === 0 ? (
              <div className="text-center py-16">
                <p className="text-[#6B7280]">Assignment has no questions</p>
              </div>
            ) : quizFinished ? (
              /* Results */
              <div className="space-y-6">
                <div className="text-center">
                  <div className="w-20 h-20 rounded-full bg-gradient-to-br from-blue-400 to-[#0068FF] flex items-center justify-center text-white mx-auto mb-4 shadow-lg">
                    <Trophy size={36} />
                  </div>
                  <h3 className="text-2xl font-bold text-[#111827]">
                    {submitted ? 'Submitted Results' : 'Ready to submit'}
                  </h3>
                </div>

                {submitted && (
                  <>
                {/* Score */}
                <div className="grid grid-cols-3 gap-4 max-w-md mx-auto">
                  <div className="bg-emerald-50 rounded-2xl p-4 text-center">
                    <div className="text-3xl font-bold text-emerald-600">
                      {answers.filter((a) => a.isCorrect).length}
                    </div>
                    <div className="text-xs text-emerald-700 font-semibold mt-1">Correct</div>
                  </div>
                  <div className="bg-red-50 rounded-2xl p-4 text-center">
                    <div className="text-3xl font-bold text-red-600">
                      {answers.filter((a) => !a.isCorrect).length}
                    </div>
                    <div className="text-xs text-red-700 font-semibold mt-1">Incorrect</div>
                  </div>
                  <div className="bg-blue-50 rounded-2xl p-4 text-center">
                    <div className="text-3xl font-bold text-[#0068FF]">{score}%</div>
                    <div className="text-xs text-blue-700 font-semibold mt-1">Score</div>
                  </div>
                </div>

                {/* Progress bar */}
                <div className="max-w-md mx-auto">
                  <div className="h-3 bg-gray-100 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-blue-400 to-[#0068FF] rounded-full"
                      style={{ width: `${score}%` }}
                    />
                  </div>
                </div>

                {/* Answer review */}
                <div className="max-w-2xl mx-auto space-y-2">
                  <h4 className="font-bold text-sm uppercase tracking-wider text-[#6B7280] mb-3">
                    Answer Details
                  </h4>
                  {questions.map((q, i) => {
                    const ans = answers[i];
                    return (
                      <div
                        key={q.id}
                        className={`flex items-start gap-3 p-3 rounded-xl text-sm ${
                          ans?.isCorrect ? 'bg-emerald-50' : 'bg-red-50'
                        }`}
                      >
                        {ans?.isCorrect ? (
                          <CheckCircle2 size={18} className="text-emerald-600 shrink-0 mt-0.5" />
                        ) : (
                          <XCircle size={18} className="text-red-600 shrink-0 mt-0.5" />
                        )}
                        <div>
                          <span className="font-semibold">{q.question}</span>
                          {!ans?.isCorrect && (
                            <p className="text-xs text-red-600 mt-1">
                              Correct answer: {q.options.find((o) => o.key === q.correctKey)?.text}
                            </p>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>

                {/* AI Analysis */}
                {analysis && (
                  <div className="max-w-2xl mx-auto mt-8 animate-in fade-in slide-in-from-bottom duration-700">
                    <div className="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-[2rem] p-8 border border-blue-100/50 shadow-xl shadow-blue-500/5 relative overflow-hidden">
                      <div className="absolute top-0 right-0 p-6 opacity-10">
                        <Sparkles size={120} className="text-blue-600" />
                      </div>
                      
                      <div className="relative">
                        <div className="flex items-center gap-3 mb-6">
                          <div className="w-10 h-10 bg-[#0068FF] rounded-xl flex items-center justify-center text-white shadow-lg shadow-blue-200">
                            <Sparkles size={20} />
                          </div>
                          <div>
                            <h4 className="text-xl font-black text-[#111827] tracking-tight">AI Mentorship Analysis</h4>
                            <p className="text-xs text-[#6B7280] font-medium uppercase tracking-widest mt-0.5">Personal performance review</p>
                          </div>
                        </div>

                          <div className="grid gap-6">
                            <div className="bg-white/60 backdrop-blur-sm rounded-2xl p-5 border border-white">
                              <h5 className="text-emerald-600 font-bold text-sm mb-2 flex items-center gap-2">
                                <CheckCircle2 size={16} /> STRENGTHS
                              </h5>
                              <p className="text-gray-700 text-sm leading-relaxed font-medium">
                                {analysis?.strengths}
                              </p>
                            </div>
                            <div className="bg-white/60 backdrop-blur-sm rounded-2xl p-5 border border-white">
                              <h5 className="text-amber-600 font-bold text-sm mb-2 flex items-center gap-2">
                                <BarChart3 size={16} /> AREAS FOR IMPROVEMENT
                              </h5>
                              <p className="text-gray-700 text-sm leading-relaxed font-medium">
                                {analysis?.improvements}
                              </p>
                            </div>
                          </div>
                      </div>
                    </div>
                  </div>
                )}
                  </>
                )}

                {!submitted && (
                  <p className="text-center text-sm text-[#6B7280]">
                    You answered {answers.length}/{questions.length} questions. Submit to see your score and the correct answers.
                  </p>
                )}

                {/* Submit button */}
                {!submitted && (
                  <div className="flex justify-center">
                    <button
                      onClick={handleSubmit}
                      disabled={isSubmitting}
                      className="flex items-center gap-2 px-8 py-3 bg-[#0068FF] hover:bg-[#0056D2] text-white rounded-xl font-semibold shadow-lg shadow-blue-200/50 disabled:opacity-60"
                    >
                      {isSubmitting ? (
                        <>
                          <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                          Submitting...
                        </>
                      ) : (
                        <>
                          <Send size={18} /> Submit
                        </>
                      )}
                    </button>
                  </div>
                )}

                {submitted && (
                  <div className="text-center">
                    <p className="text-emerald-600 font-semibold flex items-center justify-center gap-2">
                      <CheckCircle2 size={18} /> Submitted successfully!
                    </p>
                    <Link
                      to={`/student/assignments/${id}/leaderboard`}
                      className="inline-flex items-center gap-2 mt-3 text-[#0068FF] font-semibold hover:underline"
                    >
                      <Trophy size={16} /> View Leaderboard
                    </Link>
                  </div>
                )}
              </div>
            ) : (
              /* Active Question */
              <div className="space-y-6 max-w-2xl mx-auto">
                {/* Progress */}
                <div className="flex items-center gap-3">
                  <span className="text-sm font-semibold text-[#6B7280]">
                    Question {quizIndex + 1}/{questions.length}
                  </span>
                  <div className="flex-1 h-2 bg-gray-100 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-blue-400 to-[#0068FF] rounded-full transition-all duration-500"
                      style={{
                        width: `${(quizIndex / questions.length) * 100}%`,
                      }}
                    />
                  </div>
                </div>

                {/* Question */}
                {currentQ ? (
                  <>
                    <div className="bg-gradient-to-br from-blue-50 to-blue-50 rounded-2xl p-6 border border-blue-100">
                      <h4 className="text-lg font-bold text-[#111827]">
                        <MathText text={currentQ.question} />
                      </h4>
                    </div>

                    {/* Options: không hiện đúng/sai trước khi nộp */}
                    <div className="grid gap-3">
                      {currentQ.options?.map((option) => {
                        const isSelected = selectedKey === option.key;
                        const style = isSelected
                          ? 'border-[#0068FF] bg-blue-50 ring-2 ring-blue-200'
                          : 'border-[#E5E7EB] hover:border-blue-300 hover:bg-blue-50/50';

                        return (
                          <button
                            key={option.key}
                            onClick={() => handleSelect(option.key)}
                            className={`flex items-center gap-4 p-4 rounded-xl border-2 text-left transition-all ${style}`}
                          >
                            <span
                              className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold shrink-0 ${
                                isSelected ? 'bg-[#0068FF] text-white' : 'bg-gray-100 text-gray-600'
                              }`}
                            >
                              {option.key.toUpperCase()}
                            </span>
                            <span className="font-medium text-[#374151]">
                              <MathText text={option.text} />
                            </span>
                          </button>
                        );
                      })}
                    </div>
                  </>
                ) : (
                  <div className="text-center py-12 bg-gray-50 rounded-2xl border border-dashed border-gray-200">
                    <p className="text-gray-500">Question data is missing or corrupted.</p>
                  </div>
                )}

                {/* Actions */}
                <div className="flex justify-end gap-3">
                  <button
                    onClick={handleNext}
                    disabled={!selectedKey}
                    className="flex items-center gap-2 px-6 py-2.5 bg-[#0068FF] hover:bg-[#0056D2] text-white rounded-xl font-semibold disabled:opacity-50"
                  >
                    {quizIndex < questions.length - 1 ? (
                      <>
                        Next Question <ArrowRight size={16} />
                      </>
                    ) : (
                      <>
                        Finish <Trophy size={16} />
                      </>
                    )}
                  </button>
                </div>
              </div>
            )}
          </div>
        )}
    </div>
  );
}
