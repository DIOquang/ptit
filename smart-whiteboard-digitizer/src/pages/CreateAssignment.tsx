import { useEffect, useState } from 'react';
import { MathText } from '../lib/mathText';
import { BoardName } from '../components/BoardName';
import { useNavigate } from 'react-router-dom';
import { assignmentApi, studentApi } from '../services/api';
import { generateFlashcards, generateQuiz } from '../lib/gemini';
import { useBoards } from '../contexts/BoardContext';
import type { StudentInfo, QuizQuestion, Flashcard } from '../types';
import {
  ArrowLeft, ArrowRight, BookOpen, Users, ListChecks,
  Calendar, Check, Search, Sparkles, ClipboardList, ImageIcon, RotateCcw
} from 'lucide-react';

export default function CreateAssignment() {
  const navigate = useNavigate();
  const { boards, getBoardDetail, updateBoard } = useBoards();
  const [step, setStep] = useState(1);

  // Data
  const [students, setStudents] = useState<StudentInfo[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  // Form
  const [title, setTitle] = useState('');
  const [selectedBoardId, setSelectedBoardId] = useState('');
  const [selectedStudentIds, setSelectedStudentIds] = useState<string[]>([]);
  const [dueDate, setDueDate] = useState('');
  const [quizQuestions, setQuizQuestions] = useState<QuizQuestion[]>([]);
  const [flashcards, setFlashcards] = useState<Flashcard[]>([]);
  const [isGenerating, setIsGenerating] = useState(false);
  const [isBoardLoading, setIsBoardLoading] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [studentSearch, setStudentSearch] = useState('');
  const [isSuccess, setIsSuccess] = useState(false);

  useEffect(() => {
    studentApi.list(true)
      .then(setStudents)
      .catch(console.error)
      .finally(() => setIsLoading(false));
  }, []);

  const selectedBoard = boards.find((b) => b.id === selectedBoardId);

  useEffect(() => {
    if (selectedBoardId) {
      loadBoardDetails(selectedBoardId);
    } else {
      setFlashcards([]);
      setQuizQuestions([]);
    }
  }, [selectedBoardId]);

  const loadBoardDetails = async (id: string) => {
    setIsBoardLoading(true);
    try {
      const detail = await getBoardDetail(id);
      if (detail) {
        setFlashcards(detail.flashcards || []);
        setQuizQuestions(detail.quiz_questions || []);
      }
    } catch (err) {
      console.error("Failed to load board details:", err);
    } finally {
      setIsBoardLoading(false);
    }
  };

  const filteredStudents = students.filter(
    (s) =>
      s.full_name.toLowerCase().includes(studentSearch.toLowerCase()) ||
      s.email.toLowerCase().includes(studentSearch.toLowerCase()),
  );

  const handleGenerateQuiz = async () => {
    if (!selectedBoard) return;
    setIsGenerating(true);
    setError('');
    try {
      const boardText = selectedBoard.text;
      const boardMath = selectedBoard.math || [];

      if (!boardText.trim() && boardMath.length === 0) {
        setError('This board has no digitized content to create a quiz');
        return;
      }

      // Generate flashcards first
      const cards = await generateFlashcards(boardText, boardMath);
      setFlashcards(cards);

      if (cards.length > 0) {
        // Then generate quiz from flashcards
        const questions = await generateQuiz(cards, { text: boardText, math: boardMath });
        setQuizQuestions(questions);
        
        // Persist to the board for future reuse
        try {
          await updateBoard({ 
            ...selectedBoard, 
            flashcards: cards, 
            quiz_questions: questions 
          });
        } catch (e) {
          console.error("Failed to save generated quiz to board", e);
        }
      } else {
        setError('Cannot create flashcards from this content');
      }
    } catch (err: any) {
      setError(err.message || 'Quiz generation failed');
    } finally {
      setIsGenerating(false);
    }
  };

  const toggleStudent = (id: string) => {
    setSelectedStudentIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id],
    );
  };

  const selectAllStudents = () => {
    if (selectedStudentIds.length === students.length) {
      setSelectedStudentIds([]);
    } else {
      setSelectedStudentIds(students.map((s) => s.id));
    }
  };

  const handleSubmit = async () => {
    if (!title.trim() || !selectedBoardId || quizQuestions.length === 0 || selectedStudentIds.length === 0) {
      setError('Please complete all steps');
      return;
    }

    setIsSubmitting(true);
    setError('');
    try {
      await assignmentApi.create({
        title: title.trim(),
        board_id: selectedBoardId,
        quiz_questions: quizQuestions,
        flashcards: flashcards,
        assigned_to: selectedStudentIds,
        due_date: dueDate || undefined,
      });
      setIsSuccess(true);
      setTimeout(() => navigate('/teacher'), 4000);
    } catch (err: any) {
      console.error('Create assignment error:', err);
      setError(err.message || 'Assignment failed');
    } finally {
      setIsSubmitting(false);
    }
  };

  if (isSuccess) {
    return (
      <div className="container mx-auto px-4 py-32 flex flex-col items-center text-center animate-in fade-in zoom-in duration-500">
        <div className="w-24 h-24 bg-emerald-100 text-emerald-600 rounded-full flex items-center justify-center mb-8 shadow-lg shadow-emerald-100">
          <Check size={48} strokeWidth={3} className="animate-in zoom-in duration-500 delay-200" />
        </div>
        <h2 className="text-3xl font-black text-[#111827] mb-3 tracking-tight">Assignment successful!</h2>
        <p className="text-[#6B7280] text-lg max-w-md mx-auto leading-relaxed">
          Assignment <span className="font-bold text-[#111827]">"{title}"</span> has been sent to <span className="font-bold text-[#0068FF]">{selectedStudentIds.length}</span> students.
        </p>
        <div className="mt-12 flex flex-col sm:flex-row gap-4">
          <button 
            onClick={() => navigate('/teacher')}
            className="px-8 py-3.5 bg-[#111827] text-white rounded-2xl font-bold shadow-xl hover:scale-105 transition-all"
          >
            Back to Home
          </button>
          <button 
            onClick={() => navigate('/teacher/assignments/list')}
            className="px-8 py-3.5 bg-white border-2 border-[#E5E7EB] text-[#4B5563] rounded-2xl font-bold hover:bg-gray-50 transition-all"
          >
            View assigned lessons
          </button>
        </div>
        <p className="mt-8 text-xs text-[#9CA3AF] animate-pulse">Automatically redirecting in a few seconds...</p>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-32">
        <div className="w-10 h-10 border-4 border-blue-100 border-t-[#0068FF] rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 md:px-8 py-8 max-w-3xl">
      {/* Page Header */}
      <div className="flex items-center gap-3 mb-6">
        <button onClick={() => navigate('/teacher')} className="p-2 rounded-lg hover:bg-gray-100 text-[#6B7280]">
          <ArrowLeft size={18} />
        </button>
        <h1 className="text-xl font-bold text-[#111827]">Create new assignment</h1>
      </div>

      {/* Steps indicator */}
      <div className="flex items-center gap-2 mb-8">
        {[1, 2, 3, 4].map((s) => (
          <div key={s} className="flex items-center gap-2">
            <div
              className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold transition-all ${
                step === s
                  ? 'bg-[#0068FF] text-white'
                  : step > s
                    ? 'bg-emerald-500 text-white'
                    : 'bg-gray-100 text-gray-400'
              }`}
            >
              {step > s ? <Check size={14} /> : s}
            </div>
            {s < 4 && <div className={`w-12 h-0.5 ${step > s ? 'bg-emerald-500' : 'bg-gray-200'}`} />}
          </div>
        ))}
      </div>

      {error && (
        <div className="mb-6 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Step 1: Select Board */}
      {step === 1 && (
        <div className="space-y-4">
          <h2 className="text-xl font-bold text-[#111827]">
            <ImageIcon size={20} className="inline mr-2 -mt-0.5" />
            Select Lesson (Digitized Board)
          </h2>

          <div className="bg-white rounded-2xl border border-[#E5E7EB] p-6 shadow-sm">
            <label className="block text-sm font-semibold text-[#374151] mb-2">Assignment Title *</label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., Chapter 1 Review Exercises"
              className="w-full px-4 py-3 rounded-xl border border-[#E5E7EB] text-sm focus:outline-none focus:ring-2 focus:ring-[#0068FF]/30 focus:border-[#0068FF] mb-6"
            />

            <label className="block text-sm font-semibold text-[#374151] mb-2">Select content board *</label>
            {boards.length === 0 ? (
              <p className="text-sm text-[#6B7280]">No digitized boards yet. Please create a board first.</p>
            ) : (
              <div className="grid grid-cols-1 gap-3 max-h-[400px] overflow-y-auto pr-2">
                {boards.filter(b => b.status === 'completed').map((b) => (
                  <button
                    key={b.id}
                    type="button"
                    onClick={() => setSelectedBoardId(b.id)}
                    className={`flex items-center gap-4 text-left p-3 rounded-xl border-2 transition-all ${
                      selectedBoardId === b.id
                        ? 'border-[#0068FF] bg-blue-50'
                        : 'border-[#E5E7EB] hover:border-blue-200'
                    }`}
                  >
                    <div className="w-20 h-12 rounded-lg bg-gray-100 overflow-hidden shrink-0">
                      <img src={b.thumbnail || b.originalImage} alt={b.title} className="w-full h-full object-cover" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <h4 className="font-semibold text-sm text-[#111827]"><BoardName title={b.title} id={b.id} /></h4>
                      <p className="text-[10px] text-[#6B7280]">{new Date(b.timestamp).toLocaleDateString()}</p>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="flex justify-end">
            <button
              onClick={() => setStep(2)}
              disabled={!selectedBoardId || !title.trim()}
              className="flex items-center gap-2 px-5 py-2.5 bg-[#0068FF] text-white rounded-xl text-sm font-semibold disabled:opacity-50"
            >
              Next <ArrowRight size={16} />
            </button>
          </div>
        </div>
      )}

      {/* Step 2: Generate Quiz */}
      {step === 2 && (
        <div className="space-y-4">
          <h2 className="text-xl font-bold text-[#111827]">
            <ListChecks size={20} className="inline mr-2 -mt-0.5" />
            Create Questions
          </h2>

          <div className="bg-white rounded-2xl border border-[#E5E7EB] p-6 shadow-sm">
            {isBoardLoading ? (
              <div className="flex flex-col items-center justify-center py-12">
                <div className="w-8 h-8 border-3 border-blue-100 border-t-[#0068FF] rounded-full animate-spin mb-3" />
                <p className="text-sm text-[#6B7280]">Loading lesson data...</p>
              </div>
            ) : quizQuestions.length === 0 ? (
              <div className="text-center py-8">
                <div className="w-16 h-16 rounded-full bg-blue-50 flex items-center justify-center text-[#0068FF] mx-auto mb-4">
                  <ListChecks size={28} />
                </div>
                <h3 className="font-bold text-[#111827] mb-2">No quiz questions yet</h3>
                <p className="text-sm text-[#6B7280] mb-4">AI will analyze the board content and create a question set automatically</p>
                <button
                  onClick={handleGenerateQuiz}
                  disabled={isGenerating}
                  className="inline-flex items-center gap-2 px-5 py-2.5 bg-[#0068FF] text-white rounded-xl text-sm font-semibold disabled:opacity-60 shadow-md shadow-blue-100"
                >
                  {isGenerating ? (
                    <>
                      <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                      Generating questions...
                    </>
                  ) : (
                    <>
                      <Sparkles size={16} /> Create Quiz with AI
                    </>
                  )}
                </button>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="flex items-center justify-between pb-4 border-b border-gray-100">
                  <div>
                    <h3 className="font-bold text-[#111827]">{quizQuestions.length} questions already available</h3>
                    <p className="text-xs text-[#6B7280] mt-0.5">Use the question set from this lesson</p>
                  </div>
                  <button
                    onClick={handleGenerateQuiz}
                    disabled={isGenerating}
                    className="flex items-center gap-1.5 px-3 py-1.5 text-xs text-[#0068FF] font-bold bg-blue-50 rounded-lg hover:bg-blue-100 transition-colors"
                  >
                    {isGenerating ? 'Generating...' : <><RotateCcw size={12} /> Regenerate</>}
                  </button>
                </div>
                <div className="space-y-3 max-h-[350px] overflow-y-auto pr-1 custom-scrollbar">
                  {quizQuestions.map((q, i) => (
                    <div key={q.id} className="p-4 bg-gray-50 rounded-2xl border border-gray-100 group hover:border-blue-200 transition-all">
                      <div className="flex gap-3">
                        <span className="w-6 h-6 rounded-full bg-white border border-gray-200 flex items-center justify-center text-[10px] font-bold text-[#6B7280] shrink-0">
                          {i + 1}
                        </span>
                        <p className="text-sm text-[#374151] font-medium leading-relaxed min-w-0"><MathText text={q.question} /></p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="flex justify-between">
            <button onClick={() => setStep(1)} className="px-5 py-2.5 text-sm font-semibold text-[#6B7280]">
              Back
            </button>
            <button
              onClick={() => setStep(3)}
              disabled={quizQuestions.length === 0}
              className="flex items-center gap-2 px-5 py-2.5 bg-[#0068FF] text-white rounded-xl text-sm font-semibold disabled:opacity-50"
            >
              Next <ArrowRight size={16} />
            </button>
          </div>
        </div>
      )}

      {/* Step 3: Select Students */}
      {step === 3 && (
        <div className="space-y-4">
          <h2 className="text-xl font-bold text-[#111827]">
            <Users size={20} className="inline mr-2 -mt-0.5" />
            Select Students
          </h2>

          <div className="bg-white rounded-2xl border border-[#E5E7EB] p-6 shadow-sm">
            {students.length === 0 ? (
              <p className="text-sm text-[#6B7280] text-center py-8">
                No students in your classes yet. Create a class on the Students page and share its code.
              </p>
            ) : (
              <>
                <div className="flex items-center gap-3 mb-4">
                  <div className="relative flex-1">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-[#9CA3AF]" size={16} />
                    <input
                      type="text"
                      value={studentSearch}
                      onChange={(e) => setStudentSearch(e.target.value)}
                      placeholder="Search students..."
                      className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-[#E5E7EB] text-sm focus:outline-none focus:ring-2 focus:ring-[#0068FF]/30"
                    />
                  </div>
                  <button
                    onClick={selectAllStudents}
                    className="text-sm text-[#0068FF] font-semibold whitespace-nowrap hover:underline"
                  >
                    {selectedStudentIds.length === students.length ? 'Deselect all' : 'Select all'}
                  </button>
                </div>

                <div className="space-y-2 max-h-[400px] overflow-y-auto">
                  {filteredStudents.map((s) => {
                    const isSelected = selectedStudentIds.includes(s.id);
                    return (
                      <button
                        key={s.id}
                        type="button"
                        onClick={() => toggleStudent(s.id)}
                        className={`w-full flex items-center gap-3 p-3 rounded-xl border-2 transition-all text-left ${
                          isSelected
                            ? 'border-[#0068FF] bg-blue-50'
                            : 'border-transparent hover:bg-gray-50'
                        }`}
                      >
                        <div
                          className="w-9 h-9 rounded-full flex items-center justify-center text-white text-sm font-bold shrink-0"
                          style={{ backgroundColor: s.avatar_color }}
                        >
                          {s.full_name[0]?.toUpperCase()}
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className="font-semibold text-sm text-[#111827]">{s.full_name}</div>
                          <div className="text-xs text-[#6B7280] truncate">{s.email}</div>
                        </div>
                        {isSelected && (
                          <div className="w-6 h-6 bg-[#0068FF] rounded-full flex items-center justify-center text-white shrink-0">
                            <Check size={14} />
                          </div>
                        )}
                      </button>
                    );
                  })}
                </div>

                <p className="text-xs text-[#0068FF] font-semibold mt-3">
                  Selected {selectedStudentIds.length}/{students.length} students
                </p>
              </>
            )}

            {/* Due date */}
            <div className="mt-6 pt-4 border-t border-[#E5E7EB]">
              <label className="block text-sm font-semibold text-[#374151] mb-2">
                <Calendar size={14} className="inline mr-1.5 -mt-0.5" />
                Due date (optional)
              </label>
              <input
                type="datetime-local"
                value={dueDate}
                onChange={(e) => setDueDate(e.target.value)}
                className="px-4 py-2.5 rounded-xl border border-[#E5E7EB] text-sm focus:outline-none focus:ring-2 focus:ring-[#0068FF]/30"
              />
            </div>
          </div>

          <div className="flex justify-between">
            <button onClick={() => setStep(2)} className="px-5 py-2.5 text-sm font-semibold text-[#6B7280]">
              Back
            </button>
            <button
              onClick={() => setStep(4)}
              disabled={selectedStudentIds.length === 0}
              className="flex items-center gap-2 px-5 py-2.5 bg-[#0068FF] text-white rounded-xl text-sm font-semibold disabled:opacity-50"
            >
              Next <ArrowRight size={16} />
            </button>
          </div>
        </div>
      )}

      {/* Step 4: Confirm */}
      {step === 4 && (
        <div className="space-y-4">
          <h2 className="text-xl font-bold text-[#111827]">
            <ClipboardList size={20} className="inline mr-2 -mt-0.5" />
            Confirm & Assign
          </h2>

          <div className="bg-white rounded-2xl border border-[#E5E7EB] p-6 shadow-sm space-y-4">
            <div>
              <span className="text-xs uppercase font-bold tracking-wider text-[#9CA3AF]">Title</span>
              <p className="font-semibold text-[#111827] mt-1">{title}</p>
            </div>
            <div>
              <span className="text-xs uppercase font-bold tracking-wider text-[#9CA3AF]">Lesson</span>
              <p className="font-semibold text-[#111827] mt-1"><BoardName title={selectedBoard?.title} id={selectedBoard?.id} /></p>
            </div>
            <div>
              <span className="text-xs uppercase font-bold tracking-wider text-[#9CA3AF]">Questions</span>
              <p className="font-semibold text-[#111827] mt-1">{quizQuestions.length} quiz questions</p>
            </div>
            <div>
              <span className="text-xs uppercase font-bold tracking-wider text-[#9CA3AF]">Students</span>
              <p className="font-semibold text-[#111827] mt-1">{selectedStudentIds.length} students</p>
            </div>
            {dueDate && (
              <div>
                <span className="text-xs uppercase font-bold tracking-wider text-[#9CA3AF]">Due Date</span>
                <p className="font-semibold text-[#111827] mt-1">
                  {new Date(dueDate).toLocaleString()}
                </p>
              </div>
            )}
          </div>

          <div className="flex justify-between">
            <button onClick={() => setStep(3)} className="px-5 py-2.5 text-sm font-semibold text-[#6B7280]">
              Back
            </button>
            <button
              onClick={handleSubmit}
              disabled={isSubmitting}
              className="flex items-center gap-2 px-6 py-2.5 bg-[#0068FF] hover:bg-[#0056D2] text-white rounded-xl text-sm font-semibold disabled:opacity-60 shadow-lg shadow-blue-200/50"
            >
              {isSubmitting ? (
                <>
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  Assigning...
                </>
              ) : (
                <>
                  <ClipboardList size={16} /> Assign
                </>
              )}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
