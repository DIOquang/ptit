import React, { useEffect, useState } from 'react';
import { BoardName } from '../components/BoardName';
import { Link, useNavigate } from 'react-router-dom';
import { boardApi, lectureApi } from '../services/api';
import type { DigitizedBoard } from '../types';
import {
  ArrowLeft, Plus, FileText, Video, Check, Sparkles
} from 'lucide-react';

export default function CreateLecture() {
  const navigate = useNavigate();
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [videoUrl, setVideoUrl] = useState('');
  const [boards, setBoards] = useState<DigitizedBoard[]>([]);
  const [selectedBoardIds, setSelectedBoardIds] = useState<string[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    boardApi.getBoards().then((data) => {
      setBoards(data.filter((b) => b.status === 'completed'));
      setIsLoading(false);
    }).catch(() => setIsLoading(false));
  }, []);

  const toggleBoard = (id: string) => {
    setSelectedBoardIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id],
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) {
      setError('Please enter a title');
      return;
    }
    if (selectedBoardIds.length === 0) {
      setError('Please select at least one board');
      return;
    }

    setIsSubmitting(true);
    setError('');
    try {
      await lectureApi.create({
        title: title.trim(),
        description: description.trim(),
        board_ids: selectedBoardIds,
        video_url: videoUrl.trim(),
      });
      navigate('/teacher');
    } catch (err: any) {
      setError(err.message || 'Lecture creation failed');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="container mx-auto px-4 md:px-8 py-8 max-w-3xl">
      {/* Page Header */}
      <div className="flex items-center gap-3 mb-6">
        <button onClick={() => navigate('/teacher')} className="p-2 rounded-lg hover:bg-gray-100 text-[#6B7280]">
          <ArrowLeft size={18} />
        </button>
        <h1 className="text-xl font-bold text-[#111827]">Create New Lecture</h1>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
          {error && (
            <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {error}
            </div>
          )}

          {/* Title */}
          <div className="bg-white rounded-2xl border border-[#E5E7EB] p-6 shadow-sm">
            <label className="block text-sm font-semibold text-[#374151] mb-2">Lecture Title *</label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., Lesson 1: Calculus and Integration"
              className="w-full px-4 py-3 rounded-xl border border-[#E5E7EB] text-sm focus:outline-none focus:ring-2 focus:ring-[#0068FF]/30 focus:border-[#0068FF]"
            />

            <label className="block text-sm font-semibold text-[#374151] mt-4 mb-2">Description</label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Brief description of the lecture content..."
              rows={3}
              className="w-full px-4 py-3 rounded-xl border border-[#E5E7EB] text-sm focus:outline-none focus:ring-2 focus:ring-[#0068FF]/30 focus:border-[#0068FF] resize-none"
            />
          </div>

          {/* Video URL */}
          <div className="bg-white rounded-2xl border border-[#E5E7EB] p-6 shadow-sm">
            <label className="block text-sm font-semibold text-[#374151] mb-2">
              <Video size={14} className="inline mr-1.5 -mt-0.5" />
              Video bài giảng (YouTube URL)
            </label>
            <input
              type="url"
              value={videoUrl}
              onChange={(e) => setVideoUrl(e.target.value)}
              placeholder="https://www.youtube.com/watch?v=..."
              className="w-full px-4 py-3 rounded-xl border border-[#E5E7EB] text-sm focus:outline-none focus:ring-2 focus:ring-[#0068FF]/30 focus:border-[#0068FF]"
            />
            <p className="text-xs text-[#9CA3AF] mt-2">Paste YouTube link or leave empty if no video</p>
          </div>

          {/* Board Selection */}
          <div className="bg-white rounded-2xl border border-[#E5E7EB] p-6 shadow-sm">
            <label className="block text-sm font-semibold text-[#374151] mb-4">
              <FileText size={14} className="inline mr-1.5 -mt-0.5" />
              Select Digitized Board *
            </label>

            {isLoading ? (
              <div className="flex items-center justify-center py-8">
                <div className="w-8 h-8 border-4 border-blue-100 border-t-[#0068FF] rounded-full animate-spin" />
              </div>
            ) : boards.length === 0 ? (
              <div className="text-center py-8">
                <p className="text-[#6B7280] text-sm">No boards available. Please digitize a whiteboard first.</p>
                <Link to="/boards" className="inline-flex items-center gap-1.5 text-[#0068FF] text-sm font-semibold mt-2 hover:underline">
                  <Plus size={14} /> Go to digitization page
                </Link>
              </div>
            ) : (
              <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                {boards.map((board) => {
                  const isSelected = selectedBoardIds.includes(board.id);
                  return (
                    <button
                      key={board.id}
                      type="button"
                      onClick={() => toggleBoard(board.id)}
                      className={`relative rounded-xl border-2 overflow-hidden transition-all text-left ${
                        isSelected
                          ? 'border-[#0068FF] ring-2 ring-blue-100'
                          : 'border-[#E5E7EB] hover:border-blue-200'
                      }`}
                    >
                      <div className="aspect-video bg-gray-100">
                        <img
                          src={board.originalImage}
                          alt={board.title}
                          className="w-full h-full object-cover"
                          referrerPolicy="no-referrer"
                        />
                      </div>
                      <div className="p-2.5">
                        <h4 className="text-xs font-semibold text-[#111827]"><BoardName title={board.title} id={board.id} /></h4>
                      </div>
                      {isSelected && (
                        <div className="absolute top-2 right-2 w-6 h-6 bg-[#0068FF] rounded-full flex items-center justify-center text-white">
                          <Check size={14} />
                        </div>
                      )}
                    </button>
                  );
                })}
              </div>
            )}

            {selectedBoardIds.length > 0 && (
              <p className="text-xs text-[#0068FF] font-semibold mt-3">
                Selected {selectedBoardIds.length} board(s)
              </p>
            )}
          </div>

          {/* Submit */}
          <div className="flex items-center justify-end gap-3">
            <button
              type="button"
              onClick={() => navigate('/teacher')}
              className="px-5 py-2.5 text-sm font-semibold text-[#6B7280] hover:text-[#111827] transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSubmitting}
              className="flex items-center gap-2 px-6 py-2.5 bg-[#0068FF] hover:bg-[#0056D2] text-white rounded-xl text-sm font-semibold transition-all disabled:opacity-60 shadow-lg shadow-blue-200/50"
            >
              {isSubmitting ? (
                <>
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  Creating...
                </>
              ) : (
                <>
                  <Sparkles size={16} /> Create Lecture
                </>
              )}
            </button>
          </div>
      </form>
    </div>
  );
}
