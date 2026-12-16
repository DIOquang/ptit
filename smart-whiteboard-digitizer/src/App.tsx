import React, { useEffect, useRef, useState } from "react";
import { get, set, del } from 'idb-keyval';
import Confetti from "react-confetti";
import { motion, AnimatePresence, animate, useMotionValue, useTransform } from "motion/react";
import { BlockMath, InlineMath } from "react-katex";
import 'katex/dist/katex.min.css';
import {
  Plus, History, LayoutDashboard, Search, Settings, LogOut, ChevronRight,
  Sparkles, BookOpen, Image as ImageIcon, FileText, Calculator, Share2,
  Download, Trash2, ZoomIn, ZoomOut, RotateCcw, X, Video, ListChecks,
  Trophy, BarChart3, CheckCircle2, XCircle, ArrowRight, Tag
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { DiagramImage, DiagramRegion, DigitizedBoard, Flashcard, QuizQuestion, QuizAnswer, QuizResult } from "./types";
import { analyzeWhiteboard, generateFlashcards, generateQuiz, analyzeQuizResults, generateLayoutText } from "./lib/gemini";
import { authFetch } from "./lib/http";
import { boardApi } from "./services/api";
import { cn } from "@/lib/utils";
import { useBoards } from "./contexts/BoardContext";
import { Balloons } from "./components/Balloons";
import { VideoUploader } from "./components/VideoUploader";
import { HeroHeader } from "./components/HeroHeader";
import { SubjectCategories, subjects } from "./components/SubjectCategories";

const MAX_OCR_IMAGE_DIMENSION = 4096;
const BOARDS_STORAGE_KEY = "smart-whiteboard-digitizer.boards.v1";
const FLASHCARDS_STORAGE_KEY = "smart-whiteboard-digitizer.flashcards.v1";
const QUIZ_STORAGE_KEY = "smart-whiteboard-digitizer.quiz.v1";

// Helper functions for storage...
async function loadBoardsFromStorage(): Promise<DigitizedBoard[]> {
  try {
    const raw = await get(BOARDS_STORAGE_KEY);
    if (!raw) return [];
    return JSON.parse(raw as string);
  } catch { return []; }
}

async function loadFlashcardsFromStorage(boardId: string): Promise<Flashcard[]> {
  try {
    const raw = await get(`${FLASHCARDS_STORAGE_KEY}.${boardId}`);
    return raw ? JSON.parse(raw as string) : [];
  } catch { return []; }
}

async function saveFlashcardsToStorage(boardId: string, cards: Flashcard[]) {
  await set(`${FLASHCARDS_STORAGE_KEY}.${boardId}`, JSON.stringify(cards));
}

async function loadQuizFromStorage(boardId: string): Promise<QuizQuestion[]> {
  try {
    const raw = await get(`${QUIZ_STORAGE_KEY}.${boardId}`);
    return raw ? JSON.parse(raw as string) : [];
  } catch { return []; }
}

async function saveQuizToStorage(boardId: string, questions: QuizQuestion[]) {
  await set(`${QUIZ_STORAGE_KEY}.${boardId}`, JSON.stringify(questions));
}

function MathText({ text, className }: { text: string; className?: string }) {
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

export default function App({ beforeBoards, afterBoards }: { beforeBoards?: React.ReactNode; afterBoards?: React.ReactNode }) {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const { boards, isLoading: boardsLoading, loadingProgress, skipLoading, getBoardDetail, addBoard, updateBoard, deleteBoard, activeBoardId, setActiveBoardId } = useBoards();
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [digitizationProgress, setDigitizationProgress] = useState(0);
  const [contentDisplayTab, setContentDisplayTab] = useState<'layout' | 'digitized' | 'pdf'>('layout');
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const [editingBoardCategoryId, setEditingBoardCategoryId] = useState<string | null>(null);
  const [deletingBoardId, setDeletingBoardId] = useState<string | null>(null);
  const [isZoomViewerOpen, setIsZoomViewerOpen] = useState(false);
  const [isUploadingVideo, setIsUploadingVideo] = useState(false);
  const [zoomScale, setZoomScale] = useState(1);
  const [zoomImageSize, setZoomImageSize] = useState<{ width: number; height: number } | null>(null);
  const [flashcards, setFlashcards] = useState<Flashcard[]>([]);
  const [flashcardQueue, setFlashcardQueue] = useState<Flashcard[]>([]);
  const [flashcardKnownIds, setFlashcardKnownIds] = useState<Set<string>>(new Set());
  const [isGeneratingFlashcards, setIsGeneratingFlashcards] = useState(false);
  const [flashcardError, setFlashcardError] = useState("");
  const [showFlashcardAnswer, setShowFlashcardAnswer] = useState(false);
  const [isThrowingCard, setIsThrowingCard] = useState(false);
  const flashcardWasDraggedRef = useRef(false);

  const [quizQuestions, setQuizQuestions] = useState<QuizQuestion[]>([]);
  const [quizCurrentIndex, setQuizCurrentIndex] = useState(0);
  const [quizAnswers, setQuizAnswers] = useState<QuizAnswer[]>([]);
  const [quizSelectedKey, setQuizSelectedKey] = useState<string | null>(null);
  const [quizShowResult, setQuizShowResult] = useState(false);
  const [quizFinished, setQuizFinished] = useState(false);
  const [quizAnalysis, setQuizAnalysis] = useState<{ strengths: string; improvements: string } | null>(null);
  const [isGeneratingQuiz, setIsGeneratingQuiz] = useState(false);
  const [isAnalyzingQuiz, setIsAnalyzingQuiz] = useState(false);
  const [studyTab, setStudyTab] = useState<"flashcards" | "quiz">("flashcards");

  const dragX = useMotionValue(0);
  const dragRotate = useTransform(dragX, [-200, 200], [-8, 8]);
  const dragLeftOpacity = useTransform(dragX, [-220, -60], [0.45, 0]);
  const dragRightOpacity = useTransform(dragX, [60, 220], [0, 0.45]);
  const dragCardOpacity = useTransform(dragX, [-220, 0, 220], [0.45, 1, 0.45]);

  const [editingRegionIdx, setEditingRegionIdx] = useState<number | null>(null);
  const [editingBlockIdx, setEditingBlockIdx] = useState<number | null>(null);
  const [editingBlockContent, setEditingBlockContent] = useState<string>("");

  const [isGeneratingPdf, setIsGeneratingPdf] = useState(false);
  const [pdfBlobUrl, setPdfBlobUrl] = useState<string | null>(null);

  const activeBoard = boards.find(b => b.id === activeBoardId);

  // Clean up Blob URL to prevent memory leaks
  useEffect(() => {
    return () => {
      if (pdfBlobUrl) {
        URL.revokeObjectURL(pdfBlobUrl);
      }
    };
  }, [pdfBlobUrl]);

  // Update Blob URL when activeBoard.pdfData changes
  useEffect(() => {
    if (activeBoard?.pdfData) {
      // Extract base64 content
      const base64Content = activeBoard.pdfData.split(',')[1];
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
          
          // Cleanup old URL
          if (pdfBlobUrl) URL.revokeObjectURL(pdfBlobUrl);
          setPdfBlobUrl(url);
        } catch (e) {
          console.error("Failed to create PDF blob URL", e);
        }
      }
    } else {
      setPdfBlobUrl(null);
    }
  }, [activeBoard?.pdfData]);

  const handleGeneratePdf = async () => {
    if (!activeBoard || !activeBoard.contentBlocks?.length) return;
    setIsGeneratingPdf(true);
    try {
      const res = await authFetch('/api/generate-pdf', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          contentBlocks: activeBoard.contentBlocks,
          originalImage: activeBoard.originalImage || '',
          aspectRatio: activeBoard.aspectRatio || 4/3,
          title: activeBoard.title || 'Digitized Board',
        }),
      });
      if (!res.ok) throw new Error(`Server error: ${res.status}`);
      const data = await res.json();
      if (data.pdfBase64) {
        updateBoard({ ...activeBoard, pdfData: data.pdfBase64 });
        setContentDisplayTab('pdf');
      }
    } catch (err: any) {
      console.error("PDF generation failed", err);
      alert(`Cannot create PDF: ${err.message || 'Unknown error'}`);
    } finally {
      setIsGeneratingPdf(false);
    }
  };

  useEffect(() => {
    if (!activeBoardId) return;
    // Fetch detail if it's just a summary
    if (activeBoard && (activeBoard as any).isSummary) {
      getBoardDetail(activeBoardId);
    }

    // Update local state when board data changes (e.g. after extraction or quiz generation)
    if (activeBoard?.flashcards && activeBoard.flashcards.length > 0) {
      setFlashcards(activeBoard.flashcards);
      setFlashcardQueue(activeBoard.flashcards);
    } else {
      setFlashcards([]);
      setFlashcardQueue([]);
      setFlashcardKnownIds(new Set());
      setShowFlashcardAnswer(false);
    }
    if (activeBoard?.quiz_questions && activeBoard.quiz_questions.length > 0) {
      setQuizQuestions(activeBoard.quiz_questions);
    } else {
      setQuizQuestions([]);
      setQuizCurrentIndex(0);
      setQuizAnswers([]);
      setQuizSelectedKey(null);
      setQuizShowResult(false);
      setQuizFinished(false);
      setQuizAnalysis(null);
    }
  }, [activeBoardId, activeBoard?.flashcards, activeBoard?.quiz_questions, (activeBoard as any)?.isSummary]);

  // Only reset tab when switching to a different board
  useEffect(() => {
    if (activeBoardId) {
      setContentDisplayTab('layout');
    }
  }, [activeBoardId]);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = async (event) => {
      const base64 = event.target?.result as string;
      const newBoard: DigitizedBoard = {
        id: Math.random().toString(36).substr(2, 9),
        timestamp: Date.now(),
        originalImage: base64,
        title: "Analyzing structure...",
        summary: "",
        text: "",
        math: [],
        diagrams: [],
        contentBlocks: [],
        regions: [],
        status: 'processing',
        category: 'other'
      };
      await addBoard(newBoard);
      setActiveBoardId(newBoard.id);
      setIsAnalyzing(true);
      try {
        const analysis = await analyzeWhiteboard([base64], 'layout');
        const updated = { ...newBoard, ...analysis, status: 'review_layout' as const };
        updateBoard(updated);
      } catch (err) {
        console.error("Layout analysis failed:", err);
        updateBoard({ ...newBoard, title: "Structure analysis error", status: 'error' as const });
      } finally {
        setIsAnalyzing(false);
      }
    };
    reader.readAsDataURL(file);
  };

  const handleAnalyzeVideoFrames = async (keyframes: string[]) => {
    setIsUploadingVideo(false);
    const thumbnail = keyframes[keyframes.length - 1];
    const newBoard: DigitizedBoard = {
      id: Math.random().toString(36).substr(2, 9),
      timestamp: Date.now(),
      originalImage: thumbnail,
      title: "Extracting Video Keyframes...",
      summary: "",
      text: "",
      math: [],
      diagrams: [],
      contentBlocks: [],
      regions: [],
      status: 'processing',
      category: 'other'
    };
    await addBoard(newBoard);
    setActiveBoardId(newBoard.id);
    setIsAnalyzing(true);
    setDigitizationProgress(0);

    const progressInterval = setInterval(() => {
      setDigitizationProgress(prev => {
        if (prev >= 98) return prev;
        const inc = prev < 30 ? 3 : (prev < 70 ? 1 : 0.5);
        return prev + inc;
      });
    }, 400);

    try {
      // For video, we can also do step-by-step or full. Let's do step-by-step.
      const analysis = await analyzeWhiteboard(keyframes, 'layout');
      
      const updated = { 
        ...newBoard, 
        ...analysis,
        status: 'review_layout' as const 
      };
      setDigitizationProgress(100);
      updateBoard(updated);
    } catch (error) {
      console.error("Analysis failed", error);
      updateBoard({ ...newBoard, title: "Video analysis error", status: 'error' as const });
    } finally {
      clearInterval(progressInterval);
      setTimeout(() => {
        setIsAnalyzing(false);
        setDigitizationProgress(0);
      }, 500);
    }
  };

  const handleExtractContent = async () => {
    if (!activeBoard || !activeBoard.originalImage) return;
    
    updateBoard({ ...activeBoard, status: 'extracting_content', title: "Reading text & formulas..." });
    setIsGeneratingPdf(true);
    setEditingRegionIdx(null); // Close editing UI
    try {
      const analysis = await analyzeWhiteboard([activeBoard.originalImage], 'full', activeBoard.regions);
      const updated = { 
        ...activeBoard, 
        ...analysis, 
        pdfData: undefined, 
        status: 'completed' as const 
      };
      updateBoard(updated);
      // Auto-switch to Digitized tab when ready
      if (analysis.contentBlocks?.length) {
        setContentDisplayTab('digitized');
      }
    } catch (err) {
      console.error("Content extraction failed:", err);
      updateBoard({ ...activeBoard, title: "Content reading error", status: 'error' as const });
    } finally {
      setIsGeneratingPdf(false);
    }
  };

  const handleUpdateRegionLabel = (idx: number, newLabel: string) => {
    if (!activeBoard || !activeBoard.regions) return;
    const newRegions = [...activeBoard.regions];
    newRegions[idx] = { ...newRegions[idx], label: newLabel };
    updateBoard({ ...activeBoard, regions: newRegions });
    setEditingRegionIdx(null);
  };

  const handleDeleteRegion = (idx: number) => {
    if (!activeBoard || !activeBoard.regions) return;
    const newRegions = activeBoard.regions.filter((_, i) => i !== idx);
    updateBoard({ ...activeBoard, regions: newRegions });
    setEditingRegionIdx(null);
  };

  const handleUpdateBlockContent = (idx: number, content: string) => {
    if (!activeBoard || !activeBoard.contentBlocks) return;
    const newBlocks = [...activeBoard.contentBlocks];
    newBlocks[idx] = { ...newBlocks[idx], content };
    updateBoard({ ...activeBoard, contentBlocks: newBlocks });
    setEditingBlockIdx(null);
  };

  const handleDeleteBoard = async (id: string) => {
    setDeletingBoardId(id);
  };

  const confirmDeleteBoard = async () => {
    if (!deletingBoardId) return;
    await deleteBoard(deletingBoardId);
    if (activeBoardId === deletingBoardId) setActiveBoardId(null);
    setDeletingBoardId(null);
  };

  const handleGenerateFlashcards = async () => {
    if (!activeBoard) return;
    setIsGeneratingFlashcards(true);
    try {
      const cards = await generateFlashcards(activeBoard.text, activeBoard.math);
      setFlashcards(cards);
      setFlashcardQueue(cards);
      // Persist to MongoDB
      await updateBoard({ ...activeBoard, flashcards: cards });
      saveFlashcardsToStorage(activeBoard.id, cards);
    } catch {
      setFlashcardError("Failed to generate flashcards.");
    } finally {
      setIsGeneratingFlashcards(false);
    }
  };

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

  const handleFlashcardDragEnd = (_: unknown, info: { offset: { x: number } }) => {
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

  const handleGenerateQuiz = async () => {
    if (!activeBoard || flashcards.length === 0) return;
    setIsGeneratingQuiz(true);
    try {
      const questions = await generateQuiz(flashcards, { text: activeBoard.text, math: activeBoard.math });
      setQuizQuestions(questions);
      // Persist to MongoDB
      await updateBoard({ ...activeBoard, quiz_questions: questions });
      saveQuizToStorage(activeBoard.id, questions);
      setQuizCurrentIndex(0);
      setQuizAnswers([]);
      setQuizFinished(false);
      setStudyTab("quiz");
    } catch {} finally { setIsGeneratingQuiz(false); }
  };

  const handleQuizNext = async () => {
    if (quizCurrentIndex < quizQuestions.length - 1) {
      setQuizCurrentIndex(prev => prev + 1);
      setQuizSelectedKey(null);
      setQuizShowResult(false);
    } else {
      setQuizFinished(true);
      setIsAnalyzingQuiz(true);
      try {
        const res = await analyzeQuizResults(quizQuestions, quizAnswers);
        setQuizAnalysis(res);
      } catch { setQuizAnalysis({ strengths: "N/A", improvements: "N/A" }); }
      finally { setIsAnalyzingQuiz(false); }
    }
  };
  
  const filteredBoards = boards.filter(b => 
    (!selectedCategory || b.category === selectedCategory) &&
    (b.title.toLowerCase().includes(searchQuery.toLowerCase()) || b.summary.toLowerCase().includes(searchQuery.toLowerCase()))
  );

  const openZoomViewer = () => { setZoomScale(1); setIsZoomViewerOpen(true); };
  const closeZoomViewer = () => setIsZoomViewerOpen(false);
  const handleZoomIn = () => setZoomScale(prev => Math.min(prev + 0.25, 4));
  const handleZoomOut = () => setZoomScale(prev => Math.max(prev - 0.25, 0.5));
  const handleZoomReset = () => setZoomScale(1);
  const handleDownloadPdf = async () => {
    if (activeBoard?.pdfData) {
      const link = document.createElement('a');
      link.href = activeBoard.pdfData;
      link.download = `${activeBoard.title}.pdf`;
      link.click();
    } else {
      alert("You need to convert to PDF format (Click 'Generate PDF' in the Content section) before downloading.");
    }
  };
  const handleRestartStudy = () => { setFlashcardQueue(flashcards); setFlashcardKnownIds(new Set()); setShowFlashcardAnswer(false); dragX.set(0); };
  const handleQuizRestart = () => { setQuizCurrentIndex(0); setQuizAnswers([]); setQuizFinished(false); };
  const handleQuizSelectOption = (key: string) => !quizShowResult && setQuizSelectedKey(key);
  const handleQuizConfirmAnswer = () => {
    const isCorrect = quizSelectedKey === quizQuestions[quizCurrentIndex].correctKey;
    setQuizAnswers([...quizAnswers, { questionId: quizQuestions[quizCurrentIndex].id, selectedKey: quizSelectedKey as any, isCorrect }]);
    setQuizShowResult(true);
  };
  const currentFlashcard = flashcardQueue[0];
  const nextFlashcard = flashcardQueue[1];
  const remainingFlashcards = flashcardQueue.length;
  const knownFlashcards = flashcardKnownIds.size;
  const quizScore = quizAnswers.length > 0 ? Math.round((quizAnswers.filter(a => a.isCorrect).length / quizAnswers.length) * 100) : 0;

  return (
    <div className="min-h-screen bg-[#F8FAFC] flex flex-col font-sans text-[#1A1A1A]">
      <div className="flex-1 flex flex-col overflow-y-auto">
        {!activeBoard && !isUploadingVideo && (
          <HeroHeader 
            isAnalyzing={isAnalyzing}
            onFileUpload={handleFileUpload}
            onVideoUpload={() => { setActiveBoardId(null); setIsUploadingVideo(true); }}
          />
        )}

        <div className="container mx-auto px-4 md:px-8 py-8 flex-1">
          {isUploadingVideo ? (
            <div className="w-full">
              <VideoUploader onAnalyze={handleAnalyzeVideoFrames} isAnalyzing={isAnalyzing} />
            </div>
          ) : !activeBoard ? (
            <div className="w-full px-4 md:px-10 lg:px-20">
              {beforeBoards}
              <SubjectCategories onCategorySelect={setSelectedCategory} />
              
              <h2 className="text-2xl font-bold text-[#111827] mb-6">Digitized Boards</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-10">
                {filteredBoards.map((board) => {
                  const subject = subjects.find(s => s.id === (board.category || 'other'));
                  return (
                    <Card 
                      key={board.id} 
                      className="group cursor-pointer shadow-xl transition-all border-[#E5E7EB] rounded-2xl overflow-hidden hover:scale-[1.02] active:scale-[0.98]" 
                      style={{ background: subject?.bgImage ? `linear-gradient(rgba(255, 255, 255, 0.65), rgba(255, 255, 255, 0.65)), ${subject.bgImage}` : 'white' }}
                      onClick={() => setActiveBoardId(board.id)}
                    >
                      <div className="aspect-video relative overflow-hidden bg-gray-100">
                        {(board as any).isLite ? (
                          <div className="absolute inset-0 bg-gradient-to-r from-gray-100 via-gray-200 to-gray-100 animate-pulse" />
                        ) : (
                          <img src={board.thumbnail || board.originalImage} alt={board.title} className="w-full h-full object-cover scale-105 transition-transform duration-500" />
                        )}
                        <div className="absolute top-2 left-2 flex gap-1">
                          <Button variant="secondary" size="icon-sm" className="opacity-100 transition-opacity" onClick={(e) => { e.stopPropagation(); setEditingBoardCategoryId(board.id); }}><Tag size={14} /></Button>
                          <Button variant="secondary" size="icon-sm" className="opacity-100 transition-opacity" onClick={(e) => { e.stopPropagation(); handleDeleteBoard(board.id); }}><Trash2 size={14} /></Button>
                        </div>
                      </div>
                      <CardHeader className="p-4">
                        <div className="flex items-center gap-2 mb-1">
                          <CardTitle className="text-base font-bold line-clamp-1">{board.title}</CardTitle>
                          {subject && (
                            <Badge 
                              variant="outline" 
                              className={cn("px-2 py-0 h-5 text-[9px] font-bold uppercase tracking-wider border-none", subject.color)}
                            >
                              {subject.name}
                            </Badge>
                          )}
                        </div>
                        {(board as any).isLite ? (
                          <div className="space-y-2 mt-2">
                            <div className="h-3 bg-gray-200 rounded w-full animate-pulse" />
                            <div className="h-3 bg-gray-200 rounded w-2/3 animate-pulse" />
                          </div>
                        ) : (
                          <CardDescription className="line-clamp-2 text-xs mt-1">{board.summary}</CardDescription>
                        )}
                      </CardHeader>
                    </Card>
                  );
                })}
              </div>
              
              {afterBoards}
            </div>
          ) : (
            <div className="w-full space-y-8">
              <div className="flex items-center gap-2 text-sm text-[#6B7280]">
                <span className="hover:text-blue-600 cursor-pointer" onClick={() => setActiveBoardId(null)}>Boards</span>
                <ChevronRight size={14} />
                <span className="font-medium text-[#1A1A1A]">{activeBoard.title}</span>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                <div className="lg:col-span-1 space-y-6">
                  <Card className="rounded-2xl overflow-hidden shadow-sm">
                    <div className="aspect-[4/3] relative bg-black">
                      <img src={activeBoard.thumbnail || activeBoard.originalImage} className="w-full h-full object-contain" />
                      {! (activeBoard as any).isSummary && (
                        <Button variant="secondary" size="sm" className="absolute bottom-4 right-4 rounded-full" onClick={openZoomViewer}><Search size={14} className="mr-2" />Zoom</Button>
                      )}
                    </div>
                    <CardHeader className="p-6">
                      <CardTitle className="text-xl font-bold">{activeBoard.title}</CardTitle>
                      <CardDescription className="mt-2">{activeBoard.summary}</CardDescription>
                      <div className="mt-6 flex gap-2">
                        <Button className="flex-1 bg-blue-600 hover:bg-blue-700 rounded-xl" onClick={handleDownloadPdf} disabled={isGeneratingPdf}><Download size={16} className="mr-2" />PDF</Button>
                        <Button variant="outline" className="flex-1 rounded-xl" onClick={() => handleDeleteBoard(activeBoard.id)}><Trash2 size={16} className="mr-2" />Delete</Button>
                      </div>
                    </CardHeader>
                  </Card>
                </div>

                <div className="lg:col-span-2 space-y-6">
                  <Card className="rounded-2xl shadow-sm h-full">
                    <CardHeader className="border-b px-8 py-2">
                      <div className="flex p-1 bg-gray-100 rounded-xl w-fit">
                        <button 
                          onClick={() => setContentDisplayTab('layout')}
                          className={cn("px-4 py-2 rounded-lg text-sm font-medium transition-all", contentDisplayTab === 'layout' ? "bg-white text-blue-600 shadow-sm" : "text-gray-500 hover:text-gray-700")}
                        >
                          <ImageIcon size={16} className="inline mr-2" /> Layout
                        </button>
                        <button 
                          onClick={() => setContentDisplayTab('digitized')}
                          className={cn("px-4 py-2 rounded-lg text-sm font-medium transition-all", contentDisplayTab === 'digitized' ? "bg-white text-blue-600 shadow-sm" : "text-gray-500 hover:text-gray-700")}
                        >
                          <BookOpen size={16} className="inline mr-2" /> Digitized
                        </button>
                        <button 
                          onClick={() => setContentDisplayTab('pdf')}
                          className={cn("px-4 py-2 rounded-lg text-sm font-medium transition-all", contentDisplayTab === 'pdf' ? "bg-white text-blue-600 shadow-sm" : "text-gray-500 hover:text-gray-700")}
                        >
                          <FileText size={16} className="inline mr-2" /> PDF
                        </button>
                      </div>
                    </CardHeader>
                    <ScrollArea className="h-[550px]">
                      <div className="p-8 space-y-6">
                        {(activeBoard as any).isSummary || !activeBoard.originalImage ? (
                          <div className="flex flex-col items-center justify-center py-20 text-gray-400">
                            <div className="w-8 h-8 border-3 border-blue-100 border-t-blue-600 rounded-full animate-spin mb-4" />
                            <p className="text-sm font-bold">Loading detailed data...</p>
                          </div>
                        ) : contentDisplayTab === 'layout' ? (
                          <div className="space-y-4">
                            {activeBoard.status === 'review_layout' || activeBoard.status === 'extracting_content' ? (
                              <div className="flex items-center justify-between bg-yellow-50 p-4 rounded-xl border border-yellow-100">
                                <div>
                                  <h4 className="font-bold text-yellow-900">Layout Analysis</h4>
                                  <p className="text-xs text-yellow-700 mt-1">Please check the detected regions before extracting text.</p>
                                </div>
                                <Button 
                                  onClick={handleExtractContent} 
                                  disabled={activeBoard.status === 'extracting_content'}
                                  className="bg-yellow-600 hover:bg-yellow-700 text-white shrink-0 shadow-md"
                                >
                                  {activeBoard.status === 'extracting_content' ? (
                                    <><div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin mr-2" /> Processing...</>
                                  ) : "Confirm & Extract"}
                                </Button>
                              </div>
                            ) : null}

                            <div className="w-full relative rounded-2xl border bg-gray-100 overflow-hidden shadow-inner" style={{ aspectRatio: activeBoard.aspectRatio || 4/3 }}>
                              <img src={activeBoard.originalImage} className="absolute inset-0 w-full h-full" style={{ objectFit: 'contain' }} alt="Original" />
                              <div className="absolute inset-0 pointer-events-none">
                                {(activeBoard.regions || []).map((region: any, i: number) => {
                                  const isMath = ['display_formula', 'inline_formula', 'formula_number', 'math', 'formula'].includes(region.label);
                                  const isTable = region.label === 'table';
                                  const isImage = ['image', 'figure', 'chart', 'algorithm', 'seal'].includes(region.label);
                                  const color = isMath ? '#22c55e' : (isTable ? '#eab308' : (isImage ? '#a855f7' : '#3b82f6'));
                                  return (
                                    <div key={i} 
                                      onClick={() => setEditingRegionIdx(editingRegionIdx === i ? null : i)}
                                      style={{ 
                                      position: 'absolute', 
                                      left: `${region.bbox.x*100}%`, 
                                      top: `${region.bbox.y*100}%`, 
                                      width: `${region.bbox.width*100}%`, 
                                      height: `${region.bbox.height*100}%`,
                                      borderColor: editingRegionIdx === i ? '#f43f5e' : color,
                                      borderWidth: editingRegionIdx === i ? '3px' : '2px',
                                      backgroundColor: editingRegionIdx === i ? 'transparent' : `${color}1A`,
                                      zIndex: editingRegionIdx === i ? 50 : 10
                                    }} className="pointer-events-auto overflow-visible group cursor-pointer transition-all">
                                      <span className={cn(
                                        "absolute -top-5 left-0 text-white text-[10px] px-1.5 py-0.5 rounded-sm transition-opacity z-10 font-mono whitespace-nowrap shadow-sm",
                                        editingRegionIdx === i ? "opacity-100" : "opacity-0 group-hover:opacity-100"
                                      )} style={{ backgroundColor: editingRegionIdx === i ? '#f43f5e' : color }}>
                                        {region.label.toUpperCase()}
                                      </span>
                                      
                                      {editingRegionIdx === i && (
                                        <div className="absolute top-full left-0 mt-2 bg-white border border-gray-200 rounded-lg shadow-xl p-2 z-[60] flex flex-wrap gap-2 min-w-[200px]" onClick={e => e.stopPropagation()}>
                                          <button onClick={() => handleUpdateRegionLabel(i, 'text')} className="px-2 py-1 bg-blue-50 text-blue-600 text-[10px] font-bold rounded border border-blue-100 hover:bg-blue-100">TEXT</button>
                                          <button onClick={() => handleUpdateRegionLabel(i, 'display_formula')} className="px-2 py-1 bg-emerald-50 text-emerald-600 text-[10px] font-bold rounded border border-emerald-100 hover:bg-emerald-100">FORMULA</button>
                                          <button onClick={() => handleUpdateRegionLabel(i, 'table')} className="px-2 py-1 bg-amber-50 text-amber-600 text-[10px] font-bold rounded border border-amber-100 hover:bg-amber-100">TABLE</button>
                                          <button onClick={() => handleUpdateRegionLabel(i, 'image')} className="px-2 py-1 bg-purple-50 text-purple-600 text-[10px] font-bold rounded border border-purple-100 hover:bg-purple-100">IMAGE</button>
                                          <button onClick={() => handleDeleteRegion(i)} className="px-2 py-1 bg-red-50 text-red-600 text-[10px] font-bold rounded border border-red-100 hover:bg-red-100"><Trash2 size={10} /></button>
                                        </div>
                                      )}
                                    </div>
                                  );
                                })}
                              </div>
                            </div>
                          </div>
                        ) : contentDisplayTab === 'digitized' ? (
                          <div className="space-y-4">
                            {(!activeBoard.contentBlocks || activeBoard.contentBlocks.length === 0) ? (
                              <div className="flex flex-col items-center justify-center py-20 text-gray-400">
                                <Search size={40} className="mb-4 opacity-20" />
                                <p className="text-sm font-bold">No digitized data yet.</p>
                                <p className="text-xs mt-1">Please click "Confirm & Extract" in the Layout tab.</p>
                              </div>
                            ) : (
                              <div className="grid gap-4">
                                {activeBoard.contentBlocks.map((block, i) => (
                                  <div key={i} className="flex flex-col p-6 bg-white rounded-2xl border border-gray-100 shadow-sm hover:shadow-md transition-all duration-300 group">
                                    <div className="w-full flex justify-center bg-gray-50/50 rounded-2xl border border-gray-100/50 mb-6 p-6">
                                      <div className="relative overflow-hidden rounded-xl border border-gray-200 shadow-md bg-white"
                                           style={{ 
                                             width: block.bbox.width > 0.8 ? '100%' : `${Math.max(30, block.bbox.width * 120)}%`,
                                             aspectRatio: `${(block.bbox.width * (activeBoard.aspectRatio || 1.33)) / block.bbox.height}`,
                                             maxWidth: '100%'
                                           }}>
                                        <img 
                                          src={activeBoard.originalImage} 
                                          className="absolute top-0 left-0 max-w-none block transition-transform duration-700 group-hover:scale-[1.02]"
                                          style={{
                                            width: `${100 / block.bbox.width}%`,
                                            height: 'auto',
                                            transform: `translate(${-block.bbox.x * 100}%, ${-block.bbox.y * 100}%)`,
                                            imageRendering: 'crisp-edges'
                                          }}
                                        />
                                      </div>
                                    </div>
                                    <div className="flex-1 min-w-0">
                                      <div className="flex items-center justify-between mb-4">
                                        <Badge variant="outline" className={cn(
                                          "text-[10px] uppercase font-black tracking-widest px-3 py-1 rounded-full border-none",
                                          block.type === 'formula' ? "bg-emerald-100 text-emerald-700" : 
                                          block.type === 'table' ? "bg-amber-100 text-amber-700" :
                                          "bg-blue-100 text-blue-700"
                                        )}>
                                          {block.type}
                                        </Badge>
                                        <div className="flex gap-2">
                                          {editingBlockIdx === i ? (
                                            <div className="flex gap-1">
                                              <Button variant="outline" size="xs" className="h-6 text-emerald-600 border-emerald-200 bg-emerald-50" onClick={() => handleUpdateBlockContent(i, editingBlockContent)}>Save</Button>
                                              <Button variant="ghost" size="xs" className="h-6 text-gray-500" onClick={() => setEditingBlockIdx(null)}>Cancel</Button>
                                            </div>
                                          ) : (
                                            <Button variant="ghost" size="xs" className="h-6 opacity-0 group-hover:opacity-100 transition-opacity" onClick={() => { setEditingBlockIdx(i); setEditingBlockContent(block.content || ""); }}>Edit</Button>
                                          )}
                                          <span className="text-[10px] font-bold text-gray-300 tabular-nums">BLOCK #{i + 1}</span>
                                        </div>
                                      </div>
                                      <div className={cn(
                                        "p-5 rounded-2xl bg-gray-50/50 border border-gray-100/50",
                                        block.type === 'formula' ? "text-center py-8" : ""
                                      )}>
                                        {editingBlockIdx === i ? (
                                          <textarea 
                                            className="w-full bg-white border border-blue-200 rounded-xl p-4 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                                            rows={Math.max(3, (block.content || "").split('\n').length)}
                                            value={editingBlockContent}
                                            onChange={(e) => setEditingBlockContent(e.target.value)}
                                            autoFocus
                                          />
                                        ) : block.type === 'formula' ? (
                                          <div className="text-xl">
                                            <MathText text={`$${block.content || ""}$`} />
                                          </div>
                                        ) : block.type === 'table' ? (
                                          <div className="overflow-x-auto py-4">
                                            <div 
                                              className="min-w-full prose prose-sm max-w-none table-rendered"
                                              dangerouslySetInnerHTML={{ __html: block.content || "" }} 
                                            />
                                          </div>
                                        ) : (block.type === 'diagram' || block.type === 'table') && (block.imageContent?.startsWith('data:image') || block.content?.startsWith('data:image')) ? (
                                          <div className="flex justify-center py-4">
                                            <img 
                                              src={block.imageContent || block.content} 
                                              className="max-w-full h-auto rounded-lg shadow-sm border border-gray-100" 
                                              alt={block.type} 
                                            />
                                          </div>
                                        ) : (
                                          <p className="text-gray-700 leading-relaxed whitespace-pre-wrap font-medium">{block.content || ""}</p>
                                        )}
                                      </div>
                                    </div>
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>
                        ) : (
                          /* PDF Tab */
                          <div className="space-y-4">
                            {activeBoard.status === 'review_layout' || activeBoard.status === 'extracting_content' ? (
                              <div className="flex flex-col items-center justify-center py-20 text-gray-400">
                                {activeBoard.status === 'extracting_content' ? (
                                  <>
                                    <div className="w-10 h-10 border-3 border-blue-100 border-t-blue-600 rounded-full animate-spin mb-4" />
                                    <p className="text-sm font-bold">Extracting content and creating PDF...</p>
                                    <p className="text-xs mt-1 text-gray-300">This process may take 15-30 seconds</p>
                                  </>
                                ) : (
                                  <>
                                    <Search size={40} className="mb-4 opacity-20" />
                                    <p className="text-sm font-bold">Please complete layout analysis in the side tab.</p>
                                  </>
                                )}
                              </div>
                            ) : (activeBoard.pdfData && pdfBlobUrl) ? (
                              <div className="w-full relative rounded-2xl border bg-gray-100 overflow-hidden shadow-sm" style={{ height: '650px' }}>
                                <iframe 
                                  src={`${pdfBlobUrl}#toolbar=0&navpanes=0&scrollbar=0`} 
                                  className="w-full h-full border-0" 
                                  title="PDF Layout" 
                                />
                              </div>
                            ) : (
                              <div className="flex flex-col items-center justify-center py-20 text-gray-400">
                                <FileText size={40} className="mb-4 opacity-20" />
                                <p className="text-sm font-bold">No PDF available.</p>
                                {activeBoard.contentBlocks && activeBoard.contentBlocks.length > 0 ? (
                                  <Button 
                                    onClick={handleGeneratePdf}
                                    disabled={isGeneratingPdf}
                                    className="bg-blue-600 hover:bg-blue-700 text-white mt-4 shadow-md"
                                  >
                                    {isGeneratingPdf ? (
                                      <><div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin mr-2" /> Creating PDF...</>
                                    ) : "Create PDF Now"}
                                  </Button>
                                ) : (
                                  <p className="text-xs mt-1">Click "Confirm & Extract" in the Layout tab first.</p>
                                )}
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    </ScrollArea>
                  </Card>
                </div>
              </div>

              {/* Flashcards & Quiz Tabs */}
              <Card className="rounded-2xl shadow-sm overflow-hidden">
                <div className="border-b px-8 py-4 flex gap-4">
                  <button onClick={() => setStudyTab("flashcards")} className={cn("px-4 py-2 rounded-xl text-sm font-bold transition-all", studyTab === "flashcards" ? "bg-blue-100 text-blue-600" : "text-gray-500 hover:bg-gray-50")}>Flashcards</button>
                  <button onClick={() => setStudyTab("quiz")} className={cn("px-4 py-2 rounded-xl text-sm font-bold transition-all", studyTab === "quiz" ? "bg-blue-100 text-blue-600" : "text-gray-500 hover:bg-gray-50")}>Quiz</button>
                </div>
                <CardContent className="p-8">
                  {studyTab === "flashcards" ? (
                    currentFlashcard ? (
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
                                  Need Practice
                                </button>
                                <button
                                  disabled
                                  className="rounded-full bg-emerald-500 text-white opacity-70 px-4 py-1.5 text-sm font-medium"
                                >
                                  I Know This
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
                          className="relative min-h-[380px] rounded-3xl border border-[#E5E7EB] bg-white p-8 shadow-xl cursor-grab active:cursor-grabbing [transform-style:preserve-3d]"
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
                          <div className="absolute inset-0 flex min-h-[380px] flex-col p-8 [backface-visibility:hidden]">
                            <div>
                              <div className="text-xs uppercase tracking-[0.3em] text-[#94A3B8] font-semibold">
                                Question
                              </div>
                              <h4 className="mt-3 text-lg font-semibold text-[#111827]">
                                <MathText text={currentFlashcard.question} />
                              </h4>
                              <p className="mt-6 text-sm text-[#94A3B8]">
                                Tap to flip for the answer.
                              </p>
                            </div>
                            <div className="mt-auto flex items-center justify-between">
                              <button
                                className="rounded-full border border-[#FCA5A5] text-red-600 hover:bg-red-50 px-5 py-2 text-sm font-medium transition-colors"
                                onClick={(e) => { e.stopPropagation(); handleFlashcardThrow("left"); }}
                              >
                                Need Practice
                              </button>
                              <button
                                className="rounded-full bg-emerald-500 hover:bg-emerald-600 text-white px-5 py-2 text-sm font-medium transition-colors"
                                onClick={(e) => { e.stopPropagation(); handleFlashcardThrow("right"); }}
                              >
                                I Know This
                              </button>
                            </div>
                          </div>

                          {/* Back Side */}
                          <div className="absolute inset-0 flex min-h-[380px] flex-col p-8 [backface-visibility:hidden] [transform:rotateY(180deg)]">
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
                                Need Practice
                              </button>
                              <button
                                className="rounded-full bg-emerald-500 hover:bg-emerald-600 text-white px-5 py-2 text-sm font-medium transition-colors"
                                onClick={(e) => { e.stopPropagation(); handleFlashcardThrow("right"); }}
                              >
                                I Know This
                              </button>
                            </div>
                          </div>
                        </motion.div>

                        {/* Progress indicator */}
                        <div className="mt-6 flex items-center justify-center gap-3">
                          <Badge variant="outline" className="font-mono text-[10px] uppercase tracking-wider">Known {knownFlashcards}</Badge>
                          <Badge variant="outline" className="font-mono text-[10px] uppercase tracking-wider">Remaining {remainingFlashcards}</Badge>
                        </div>
                      </div>
                    ) : flashcards.length > 0 ? (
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
                        <h4 className="text-xl font-bold z-10">You finished the stack!</h4>
                        <p className="text-[#6B7280] mt-2 z-10">All flashcards are marked as known.</p>
                        <Button
                          onClick={handleRestartStudy}
                          className="mt-6 bg-blue-600 hover:bg-blue-700 text-white rounded-full z-10"
                        >
                          Study again
                        </Button>
                      </div>
                    ) : (
                      <div className="text-center py-12">
                        <div className="w-20 h-20 bg-blue-50 rounded-full flex items-center justify-center mx-auto mb-6">
                          <Sparkles size={32} className="text-blue-500" />
                        </div>
                        <h3 className="text-xl font-bold text-gray-800 mb-2">Ready to study?</h3>
                        <p className="text-gray-500 mb-8 max-w-xs mx-auto">Generate AI flashcards from this board to start your learning journey.</p>
                        <Button 
                          onClick={handleGenerateFlashcards} 
                          disabled={isGeneratingFlashcards}
                          className="h-12 px-8 rounded-xl bg-blue-600 hover:bg-blue-700 font-bold transition-all shadow-lg shadow-blue-100"
                        >
                          {isGeneratingFlashcards ? (
                            <><div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin mr-2" /> Generating...</>
                          ) : "Generate Flashcards"}
                        </Button>
                      </div>
                    )
                  ) : (
                    <div className="max-w-2xl mx-auto">
                      {quizQuestions.length === 0 ? (
                        <div className="text-center py-12">
                          <div className="w-20 h-20 bg-purple-50 rounded-full flex items-center justify-center mx-auto mb-6">
                            <ListChecks size={32} className="text-purple-500" />
                          </div>
                          <h3 className="text-xl font-bold text-gray-800 mb-2">Master the content</h3>
                          <p className="text-gray-500 mb-8 max-w-xs mx-auto">Complete your flashcards first or generate a quiz directly to test your knowledge.</p>
                          <Button 
                            onClick={handleGenerateQuiz} 
                            disabled={isGeneratingQuiz || flashcards.length === 0}
                            className="h-12 px-8 rounded-xl bg-purple-600 hover:bg-purple-700 font-bold transition-all shadow-lg shadow-purple-100"
                          >
                            {isGeneratingQuiz ? (
                              <><div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin mr-2" /> Creating Quiz...</>
                            ) : "Start Quiz"}
                          </Button>
                        </div>
                      ) : quizFinished ? (
                        <div className="space-y-8 animate-in fade-in zoom-in duration-500">
                          <div className="text-center">
                            <div className="w-24 h-24 rounded-full bg-gradient-to-br from-blue-400 to-blue-600 flex items-center justify-center text-white mx-auto mb-4 shadow-xl border-4 border-white">
                              <Trophy size={40} />
                            </div>
                            <h3 className="text-2xl font-black text-gray-900">Quiz Completed!</h3>
                            <p className="text-gray-500">Great job on finishing the lesson.</p>
                          </div>

                          <div className="grid grid-cols-3 gap-4">
                            <div className="bg-emerald-50 rounded-2xl p-5 text-center border border-emerald-100">
                              <div className="text-3xl font-black text-emerald-600">{quizAnswers.filter(a => a.isCorrect).length}</div>
                              <div className="text-[10px] font-bold text-emerald-700 uppercase tracking-widest mt-1">Correct</div>
                            </div>
                            <div className="bg-red-50 rounded-2xl p-5 text-center border border-red-100">
                              <div className="text-3xl font-black text-red-600">{quizAnswers.filter(a => !a.isCorrect).length}</div>
                              <div className="text-[10px] font-bold text-red-700 uppercase tracking-widest mt-1">Wrong</div>
                            </div>
                            <div className="bg-blue-50 rounded-2xl p-5 text-center border border-blue-100">
                              <div className="text-3xl font-black text-blue-600">
                                {Math.round((quizAnswers.filter(a => a.isCorrect).length / quizQuestions.length) * 100)}%
                              </div>
                              <div className="text-[10px] font-bold text-blue-700 uppercase tracking-widest mt-1">Score</div>
                            </div>
                          </div>

                          {isAnalyzingQuiz ? (
                            <div className="bg-gray-50 rounded-2xl p-8 text-center border border-gray-100">
                              <div className="w-8 h-8 border-3 border-blue-100 border-t-blue-600 rounded-full animate-spin mx-auto mb-4" />
                              <p className="text-sm font-bold text-gray-500">AI is analyzing your performance...</p>
                            </div>
                          ) : quizAnalysis && (
                            <div className="space-y-4">
                              <div className="bg-white rounded-2xl p-6 border-2 border-blue-50 shadow-sm">
                                <h4 className="flex items-center gap-2 font-bold text-blue-600 mb-3">
                                  <Sparkles size={18} /> Strengths
                                </h4>
                                <p className="text-sm text-gray-600 leading-relaxed">{quizAnalysis.strengths}</p>
                              </div>
                              <div className="bg-white rounded-2xl p-6 border-2 border-purple-50 shadow-sm">
                                <h4 className="flex items-center gap-2 font-bold text-purple-600 mb-3">
                                  <ArrowRight size={18} /> Points to Improve
                                </h4>
                                <p className="text-sm text-gray-600 leading-relaxed">{quizAnalysis.improvements}</p>
                              </div>
                            </div>
                          )}

                          <Button 
                            variant="outline" 
                            className="w-full h-12 rounded-xl font-bold"
                            onClick={() => {
                              setQuizCurrentIndex(0);
                              setQuizAnswers([]);
                              setQuizFinished(false);
                              setQuizAnalysis(null);
                            }}
                          >
                            Retake Quiz
                          </Button>
                        </div>
                      ) : (
                        <div className="space-y-8">
                          {/* Progress bar */}
                          <div className="flex items-center gap-4">
                            <div className="flex-1 h-3 bg-gray-100 rounded-full overflow-hidden border border-gray-200/50">
                              <motion.div 
                                initial={{ width: 0 }}
                                animate={{ width: `${(quizCurrentIndex / quizQuestions.length) * 100}%` }}
                                className="h-full bg-gradient-to-r from-blue-500 to-blue-600"
                              />
                            </div>
                            <span className="text-xs font-black text-gray-400 tabular-nums">
                              {quizCurrentIndex + 1} / {quizQuestions.length}
                            </span>
                          </div>

                          {/* Question */}
                          <div className="bg-blue-50/50 rounded-3xl p-8 border border-blue-100 shadow-inner">
                            <h3 className="text-xl font-bold text-gray-800 leading-tight">
                              <MathText text={quizQuestions[quizCurrentIndex].question} />
                            </h3>
                          </div>

                          {/* Options */}
                          <div className="grid gap-3">
                            {quizQuestions[quizCurrentIndex].options.map((opt) => {
                              const isSelected = quizSelectedKey === opt.key;
                              const isCorrect = opt.key === quizQuestions[quizCurrentIndex].correctKey;
                              
                              let statusClass = "border-gray-200 hover:border-blue-300 hover:bg-blue-50/30";
                              if (quizShowResult) {
                                if (isCorrect) statusClass = "border-emerald-400 bg-emerald-50 ring-4 ring-emerald-100";
                                else if (isSelected) statusClass = "border-red-400 bg-red-50 ring-4 ring-red-100";
                                else statusClass = "border-gray-100 opacity-50";
                              } else if (isSelected) {
                                statusClass = "border-blue-500 bg-blue-50 ring-4 ring-blue-100";
                              }

                              return (
                                <button
                                  key={opt.key}
                                  onClick={() => !quizShowResult && setQuizSelectedKey(opt.key)}
                                  disabled={quizShowResult}
                                  className={cn(
                                    "flex items-center gap-4 p-5 rounded-2xl border-2 text-left transition-all duration-200",
                                    statusClass
                                  )}
                                >
                                  <div className={cn(
                                    "w-10 h-10 rounded-xl flex items-center justify-center text-sm font-black transition-colors shrink-0",
                                    isSelected ? "bg-blue-600 text-white" : "bg-gray-100 text-gray-500"
                                  )}>
                                    {opt.key.toUpperCase()}
                                  </div>
                                  <span className="flex-1 font-bold text-gray-700"><MathText text={opt.text} /></span>
                                  {quizShowResult && isCorrect && <CheckCircle2 className="text-emerald-600" size={24} />}
                                  {quizShowResult && isSelected && !isCorrect && <XCircle className="text-red-600" size={24} />}
                                </button>
                              );
                            })}
                          </div>

                          <div className="flex justify-end pt-4">
                            {!quizShowResult ? (
                              <Button 
                                onClick={() => {
                                  if (quizSelectedKey) setQuizShowResult(true);
                                }}
                                disabled={!quizSelectedKey}
                                className="h-14 px-10 rounded-2xl bg-blue-600 hover:bg-blue-700 font-bold text-lg shadow-lg shadow-blue-100"
                              >
                                Confirm Answer
                              </Button>
                            ) : (
                              <Button 
                                onClick={async () => {
                                  const isCorrect = quizSelectedKey === quizQuestions[quizCurrentIndex].correctKey;
                                  const newAnswers = [...quizAnswers, { questionId: quizQuestions[quizCurrentIndex].id, selectedKey: quizSelectedKey as any, isCorrect }];
                                  setQuizAnswers(newAnswers);
                                  
                                  if (quizCurrentIndex < quizQuestions.length - 1) {
                                    setQuizCurrentIndex(quizCurrentIndex + 1);
                                    setQuizSelectedKey(null);
                                    setQuizShowResult(false);
                                  } else {
                                    setQuizFinished(true);
                                    setIsAnalyzingQuiz(true);
                                    try {
                                      const analysis = await analyzeQuizResults(quizQuestions, newAnswers);
                                      setQuizAnalysis(analysis);
                                    } catch (e) {
                                      console.error("Analysis failed", e);
                                    } finally {
                                      setIsAnalyzingQuiz(false);
                                    }
                                  }
                                }}
                                className="h-14 px-10 rounded-2xl bg-blue-600 hover:bg-blue-700 font-bold text-lg shadow-lg shadow-blue-100"
                              >
                                {quizCurrentIndex < quizQuestions.length - 1 ? "Next Question" : "View Results"}
                              </Button>
                            )}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>
          )}
        </div>
      </div>

      <AnimatePresence>
        {isAnalyzing && (
          <motion.div 
            key="analysis-overlay"
            initial={{ opacity: 0 }} 
            animate={{ opacity: 1 }} 
            exit={{ opacity: 0 }} 
            className="fixed inset-0 bg-white/80 backdrop-blur-md z-50 flex flex-col items-center justify-center p-6 text-center"
          >
            <div className="relative mb-8">
              <div className="w-24 h-24 border-4 border-blue-100 border-t-blue-600 rounded-full animate-spin" />
              <div className="absolute inset-0 flex items-center justify-center font-bold text-blue-600">
                {Math.round(digitizationProgress)}%
              </div>
            </div>
            <h3 className="text-2xl font-bold tracking-tight text-gray-900">Digitizing lesson...</h3>
            <p className="mt-2 text-gray-500 max-w-sm">The AI system is analyzing content, recognizing mathematical formulas, and generating questions automatically.</p>
            
            <div className="w-full max-w-xs h-2 bg-gray-100 rounded-full mt-8 overflow-hidden">
              <motion.div 
                className="h-full bg-blue-600"
                initial={{ width: 0 }}
                animate={{ width: `${digitizationProgress}%` }}
              />
            </div>
          </motion.div>
        )}

        {(boardsLoading && boards.length === 0) && (
          <motion.div 
            key="boards-loading-overlay"
            initial={{ opacity: 0 }} 
            animate={{ opacity: 1 }} 
            exit={{ opacity: 0 }} 
            className="fixed inset-0 bg-white z-[100] flex flex-col items-center justify-center p-6"
          >
            <div className="w-full max-w-md space-y-8 text-center">
              <div className="relative inline-block">
                <div className="w-24 h-24 border-4 border-gray-50 border-t-blue-600 rounded-full animate-spin" />
                <div className="absolute inset-0 flex items-center justify-center font-bold text-blue-600">
                  {loadingProgress}%
                </div>
              </div>
              <div>
                <h3 className="text-2xl font-bold text-gray-900 mb-2">Loading lesson data...</h3>
                <p className="text-gray-500">Data includes many high-quality images, so it may take a little time.</p>
              </div>
              <div className="w-full h-3 bg-gray-100 rounded-full overflow-hidden shadow-inner">
                <motion.div 
                  className="h-full bg-blue-600 shadow-lg shadow-blue-200"
                  initial={{ width: 0 }}
                  animate={{ width: `${loadingProgress}%` }}
                  transition={{ duration: 0.3 }}
                />
              </div>
              <div className="flex justify-between text-xs font-bold text-gray-400 uppercase tracking-widest">
                <span>Initialize</span>
                <span>Loading images</span>
                <span>Complete</span>
              </div>

              {loadingProgress > 10 && (
                <motion.div 
                  initial={{ opacity: 0 }} 
                  animate={{ opacity: 1 }} 
                  className="pt-4"
                >
                  <Button 
                    variant="ghost" 
                    className="text-blue-600 font-bold hover:bg-blue-50"
                    onClick={skipLoading}
                  >
                    Enter App (Skip loading data)
                  </Button>
                </motion.div>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
      <Balloons />

      {/* Zoom Viewer */}
      <AnimatePresence>
        {isZoomViewerOpen && activeBoard && (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="fixed inset-0 z-[60] bg-black/70 backdrop-blur-sm p-8" onClick={closeZoomViewer}>
            <motion.div initial={{ scale: 0.9 }} animate={{ scale: 1 }} className="relative mx-auto h-full w-full bg-[#0F172A] rounded-2xl p-10 overflow-auto" onClick={e => e.stopPropagation()}>
              <div className="absolute top-4 left-4 flex gap-2">
                <Button variant="secondary" size="icon-sm" onClick={handleZoomIn}><ZoomIn size={16} /></Button>
                <Button variant="secondary" size="icon-sm" onClick={handleZoomOut}><ZoomOut size={16} /></Button>
                <Button variant="secondary" size="icon-sm" onClick={handleZoomReset}><RotateCcw size={16} /></Button>
              </div>
              <Button variant="secondary" size="icon-sm" className="absolute top-4 right-4" onClick={closeZoomViewer}><X size={16} /></Button>
              <img src={activeBoard.originalImage} style={{ transform: `scale(${zoomScale})`, transformOrigin: 'top left' }} className="transition-transform duration-150" />
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Delete Confirmation Dialog */}
      <AnimatePresence>
        {deletingBoardId && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm p-4">
            <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} className="bg-white rounded-3xl shadow-2xl w-full max-w-sm overflow-hidden">
              <div className="p-8 text-center">
                <div className="w-16 h-16 bg-red-100 text-red-600 rounded-full flex items-center justify-center mx-auto mb-4">
                  <Trash2 size={32} />
                </div>
                <h2 className="text-xl font-bold text-gray-900 mb-2">Confirm delete board?</h2>
                <p className="text-sm text-gray-500 mb-8">This action cannot be undone. All digitized content and related questions will be permanently deleted.</p>
                <div className="flex gap-3">
                  <Button variant="outline" className="flex-1 rounded-xl" onClick={() => setDeletingBoardId(null)}>Cancel</Button>
                  <Button className="flex-1 bg-red-600 hover:bg-red-700 text-white rounded-xl" onClick={confirmDeleteBoard}>Delete Board</Button>
                </div>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

      {/* Category Dialog */}
      <AnimatePresence>
        {editingBoardCategoryId && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm p-4">
            <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} className="bg-white rounded-3xl shadow-2xl w-full max-w-lg overflow-hidden">
              <div className="p-6 border-b flex items-center justify-between">
                <h2 className="text-xl font-bold">Change Category</h2>
                <Button variant="ghost" size="icon" onClick={() => setEditingBoardCategoryId(null)}><X size={20} /></Button>
              </div>
              <div className="p-6 grid grid-cols-4 gap-4">
                {subjects.map(s => (
                  <button 
                    key={s.id} 
                    className="flex flex-col items-center gap-2 hover:scale-110 transition-transform" 
                    onClick={() => { 
                      const board = boards.find(b => b.id === editingBoardCategoryId);
                      if (board) {
                        updateBoard({ ...board, category: s.id });
                      }
                      setEditingBoardCategoryId(null); 
                    }}
                  >
                    <div className={cn("w-16 h-16 rounded-full flex items-center justify-center shadow-sm", s.color)}><s.icon size={24} /></div>
                    <span className="text-xs font-bold">{s.name}</span>
                  </button>
                ))}
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </div>
  );
}

