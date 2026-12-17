import React, { createContext, useContext, useState, useEffect, useCallback, useRef } from 'react';
import { DigitizedBoard } from '../types';
import { boardApi } from '../services/api';
import { useAuth } from './AuthContext';

interface BoardContextType {
  boards: DigitizedBoard[];
  isLoading: boolean;
  loadingProgress: number;
  fetchBoards: () => Promise<void>;
  skipLoading: () => void;
  getBoardDetail: (id: string) => Promise<DigitizedBoard | null>;
  addBoard: (board: DigitizedBoard) => Promise<void>;
  updateBoard: (board: DigitizedBoard) => void;
  deleteBoard: (id: string) => Promise<void>;
  activeBoardId: string | null;
  setActiveBoardId: (id: string | null) => void;
}

const BoardContext = createContext<BoardContextType | undefined>(undefined);

export function BoardProvider({ children }: { children: React.ReactNode }) {
  const { user, isAuthenticated } = useAuth();
  const [boards, setBoards] = useState<DigitizedBoard[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [loadingProgress, setLoadingProgress] = useState(0);
  const [hasLoaded, setHasLoaded] = useState(false);
  const [activeBoardId, setActiveBoardId] = useState<string | null>(null);
  const progressIntervalRef = useRef<any>(null);

  const fetchBoards = useCallback(async () => {
    if (!isAuthenticated || user?.role !== 'teacher') return;
    
    setIsLoading(true);
    setLoadingProgress(0);

    progressIntervalRef.current = setInterval(() => {
      setLoadingProgress(prev => {
        if (prev >= 95) return prev;
        const inc = prev < 50 ? 10 : (prev < 80 ? 5 : 2);
        return prev + inc;
      });
    }, 100);

    try {
      // Add timeout to fetch
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 15000);

      const data = await boardApi.getBoards(controller.signal);
      clearTimeout(timeoutId);
      
      // Initial lite list
      const liteBoards = data.map(b => ({ ...b, isSummary: true, isLite: true }));
      setBoards(liteBoards);
      setHasLoaded(true);
      setLoadingProgress(100);

      // Background progressive loading of thumbnails/summaries
      liteBoards.forEach(async (board) => {
        try {
          const summary = await boardApi.getBoardSummary(board.id);
          setBoards(current => current.map(b => 
            b.id === board.id ? { ...summary, isSummary: true, isLite: false } : b
          ));
        } catch (e) {
          console.error(`Failed to load summary for board ${board.id}`, e);
        }
      });

    } catch (err: any) {
      if (err.name === 'AbortError') {
        console.warn('Fetch boards timed out');
      } else {
        console.error('Failed to fetch boards:', err);
      }
      // Even if it fails, we set hasLoaded to true to let user in
      setHasLoaded(true);
    } finally {
      clearInterval(progressIntervalRef.current);
      setIsLoading(false);
    }
  }, [isAuthenticated, user]);

  const skipLoading = useCallback(() => {
    setHasLoaded(true);
    setIsLoading(false);
    clearInterval(progressIntervalRef.current);
  }, []);

  const getBoardDetail = useCallback(async (id: string) => {
    const existing = boards.find(b => b.id === id);
    if (existing && !(existing as any).isSummary) return existing;
    
    try {
      const detail = await boardApi.getBoardDetail(id);
      setBoards(prev => prev.map(b => b.id === id ? detail : b));
      return detail;
    } catch (err) {
      console.error('Failed to fetch board detail:', err);
      return existing || null;
    }
  }, [boards]);

  useEffect(() => {
    if (isAuthenticated && user?.role === 'teacher' && !hasLoaded) {
      fetchBoards();
    }
  }, [isAuthenticated, user, hasLoaded, fetchBoards]);

  // Chatbot vừa thêm Quiz/Flashcard vào một bảng ở phía server.
  useEffect(() => {
    const refresh = async (event: Event) => {
      const id = (event as CustomEvent<string>).detail;
      try {
        const { quiz_questions, flashcards } = await boardApi.getBoardDetail(id);
        setBoards(prev => prev.map(b => b.id === id ? { ...b, quiz_questions, flashcards } : b));
      } catch (err) {
        console.error('Failed to refresh board study set:', err);
      }
    };
    window.addEventListener('board-study-set-changed', refresh);
    return () => window.removeEventListener('board-study-set-changed', refresh);
  }, []);

  const addBoard = async (board: DigitizedBoard) => {
    // Thêm vào danh sách ngay để updateBoard (kết quả phân tích) luôn tìm thấy bảng,
    // rồi mới lưu lên server; nếu lưu lỗi thì gỡ bảng ra.
    setBoards(prev => [board, ...prev]);
    try {
      await boardApi.saveBoard(board);
    } catch (err) {
      console.error('Failed to add board:', err);
      setBoards(prev => prev.filter(b => b.id !== board.id));
    }
  };

  const updateBoard = async (board: DigitizedBoard) => {
    // Optimistic UI update
    setBoards(prev => prev.map(b => b.id === board.id ? board : b));
    try {
      await boardApi.saveBoard(board);
    } catch (err) {
      console.error('Failed to update board on server:', err);
    }
  };

  const deleteBoard = async (id: string) => {
    try {
      await boardApi.deleteBoard(id);
      setBoards(prev => prev.filter(b => b.id !== id));
    } catch (err) {
      console.error('Failed to delete board:', err);
      throw err;
    }
  };

  return (
    <BoardContext.Provider value={{ 
      boards, isLoading, loadingProgress, fetchBoards, skipLoading, 
      getBoardDetail, addBoard, updateBoard, deleteBoard,
      activeBoardId, setActiveBoardId
    }}>
      {children}
    </BoardContext.Provider>
  );
}

export function useBoards() {
  const context = useContext(BoardContext);
  if (context === undefined) {
    throw new Error('useBoards must be used within a BoardProvider');
  }
  return context;
}
