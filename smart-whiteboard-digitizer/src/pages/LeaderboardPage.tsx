import { useEffect, useState, type KeyboardEvent } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { submissionApi, assignmentApi } from '../services/api';
import type { LeaderboardEntry } from '../types';
import {
  ArrowLeft, Trophy, Clock, Medal, Crown
} from 'lucide-react';

function formatTime(seconds: number): string {
  if (!seconds) return '--';
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}:${s.toString().padStart(2, '0')}`;
}

export default function LeaderboardPage() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [leaderboard, setLeaderboard] = useState<LeaderboardEntry[]>([]);
  const [assignmentTitle, setAssignmentTitle] = useState('');
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    Promise.all([
      submissionApi.getLeaderboard(id),
      assignmentApi.get(id).catch(() => null),
    ])
      .then(([lb, assignment]) => {
        setLeaderboard(lb);
        if (assignment) setAssignmentTitle(assignment.title);
      })
      .catch(console.error)
      .finally(() => setIsLoading(false));
  }, [id]);

  // Chỉ giáo viên mở được hồ sơ học sinh.
  const profileProps = (studentId: string) => user?.role !== 'teacher' ? {} : {
    role: 'link', tabIndex: 0, title: 'View student details',
    onClick: () => navigate(`/teacher/students?student=${studentId}`),
    onKeyDown: (e: KeyboardEvent) => { if (e.key === 'Enter') navigate(`/teacher/students?student=${studentId}`); },
  };
  const linkClass = user?.role === 'teacher' ? 'cursor-pointer hover:text-[#0068FF] hover:underline' : '';

  const goBack = () => {
    if (user?.role === 'teacher') navigate('/teacher/assignments/list');
    else navigate('/student');
  };

  return (
    <div className="container mx-auto px-4 md:px-8 py-8 max-w-3xl">
      {/* Page Header */}
      <div className="flex items-center gap-3 mb-6">
        <button onClick={goBack} className="p-2 rounded-lg hover:bg-gray-100 text-[#6B7280]">
          <ArrowLeft size={18} />
        </button>
        <h1 className="text-xl font-bold text-[#111827]">Leaderboard</h1>
      </div>
        {isLoading ? (
          <div className="flex items-center justify-center py-32">
            <div className="w-10 h-10 border-4 border-amber-100 border-t-amber-500 rounded-full animate-spin" />
          </div>
        ) : (
          <div className="space-y-6">
            {/* Header */}
            <div className="text-center mb-8">
              <div className="w-16 h-16 rounded-full bg-gradient-to-br from-amber-400 to-amber-600 flex items-center justify-center text-white mx-auto mb-4 shadow-lg">
                <Trophy size={32} />
              </div>
              <h2 className="text-2xl font-bold text-[#111827]">Leaderboard</h2>
              {assignmentTitle && (
                <p className="text-[#6B7280] mt-1">{assignmentTitle}</p>
              )}
            </div>

            {leaderboard.length === 0 ? (
              <div className="text-center py-16">
                <p className="text-[#6B7280]">No students have submitted yet</p>
              </div>
            ) : (
              <>
                {/* Top 3 Podium */}
                {leaderboard.length >= 3 && (
                  <div className="flex items-end justify-center gap-4 mb-8">
                    {/* 2nd place */}
                    <div className="flex flex-col items-center">
                      <div
                        className="w-14 h-14 rounded-full flex items-center justify-center text-white text-lg font-bold border-4 border-gray-300"
                        style={{ backgroundColor: leaderboard[1].avatar_color }}
                      >
                        {leaderboard[1].student_name[0]?.toUpperCase()}
                      </div>
                      <div className="bg-gray-200 rounded-t-xl w-24 h-20 mt-3 flex flex-col items-center justify-center">
                        <Medal size={18} className="text-gray-500" />
                        <span className="text-lg font-bold text-gray-700">{leaderboard[1].score}%</span>
                      </div>
                      <p className={`text-xs font-semibold text-[#6B7280] mt-1 text-center truncate w-24 ${linkClass}`} {...profileProps(leaderboard[1].student_id)}>
                        {leaderboard[1].student_name}
                      </p>
                    </div>

                    {/* 1st place */}
                    <div className="flex flex-col items-center -mt-4">
                      <Crown size={24} className="text-amber-500 mb-1" />
                      <div
                        className="w-16 h-16 rounded-full flex items-center justify-center text-white text-xl font-bold border-4 border-amber-400"
                        style={{ backgroundColor: leaderboard[0].avatar_color }}
                      >
                        {leaderboard[0].student_name[0]?.toUpperCase()}
                      </div>
                      <div className="bg-gradient-to-b from-amber-400 to-amber-500 rounded-t-xl w-28 h-28 mt-3 flex flex-col items-center justify-center text-white">
                        <Trophy size={22} />
                        <span className="text-2xl font-bold">{leaderboard[0].score}%</span>
                      </div>
                      <p className={`text-xs font-bold text-[#111827] mt-1 text-center truncate w-28 ${linkClass}`} {...profileProps(leaderboard[0].student_id)}>
                        {leaderboard[0].student_name}
                      </p>
                    </div>

                    {/* 3rd place */}
                    <div className="flex flex-col items-center">
                      <div
                        className="w-14 h-14 rounded-full flex items-center justify-center text-white text-lg font-bold border-4 border-amber-700"
                        style={{ backgroundColor: leaderboard[2].avatar_color }}
                      >
                        {leaderboard[2].student_name[0]?.toUpperCase()}
                      </div>
                      <div className="bg-amber-100 rounded-t-xl w-24 h-16 mt-3 flex flex-col items-center justify-center">
                        <Medal size={18} className="text-amber-700" />
                        <span className="text-lg font-bold text-amber-800">{leaderboard[2].score}%</span>
                      </div>
                      <p className={`text-xs font-semibold text-[#6B7280] mt-1 text-center truncate w-24 ${linkClass}`} {...profileProps(leaderboard[2].student_id)}>
                        {leaderboard[2].student_name}
                      </p>
                    </div>
                  </div>
                )}

                {/* Full table */}
                <div className="bg-white rounded-2xl border border-[#E5E7EB] overflow-hidden shadow-sm">
                  <div className="grid grid-cols-[50px_1fr_80px_80px_100px] gap-2 px-4 py-3 bg-gray-50 text-xs font-bold uppercase tracking-wider text-[#9CA3AF]">
                    <div>#</div>
                    <div>Student</div>
                    <div className="text-center">Score</div>
                    <div className="text-center">Time</div>
                    <div className="text-right">Submitted Date</div>
                  </div>

                  {leaderboard.map((entry) => {
                    const isCurrentUser = entry.student_id === user?.id;
                    return (
                      <div
                        key={entry.student_id}
                        className={`grid grid-cols-[50px_1fr_80px_80px_100px] gap-2 px-4 py-3 border-t border-[#F3F4F6] items-center ${
                          isCurrentUser ? 'bg-blue-50/50' : 'hover:bg-gray-50'
                        } ${entry.rank <= 3 ? 'font-semibold' : ''}`}
                      >
                        <div className="flex items-center">
                          {entry.rank === 1 ? (
                            <span className="text-amber-500 text-lg">🥇</span>
                          ) : entry.rank === 2 ? (
                            <span className="text-gray-400 text-lg">🥈</span>
                          ) : entry.rank === 3 ? (
                            <span className="text-amber-700 text-lg">🥉</span>
                          ) : (
                            <span className="text-sm text-[#9CA3AF] font-semibold pl-1">{entry.rank}</span>
                          )}
                        </div>

                        <div className="flex items-center gap-2.5 min-w-0">
                          <div
                            className="w-8 h-8 rounded-full flex items-center justify-center text-white text-xs font-bold shrink-0"
                            style={{ backgroundColor: entry.avatar_color }}
                          >
                            {entry.student_name[0]?.toUpperCase()}
                          </div>
                          <span className={`text-sm text-[#111827] truncate ${linkClass}`} {...profileProps(entry.student_id)}>
                            {entry.student_name}
                            {isCurrentUser && (
                              <span className="text-[#0068FF] text-xs ml-1">(You)</span>
                            )}
                          </span>
                        </div>

                        <div className="text-center">
                          <span
                            className={`text-sm font-bold ${
                              entry.score >= 80
                                ? 'text-emerald-600'
                                : entry.score >= 50
                                  ? 'text-amber-600'
                                  : 'text-red-600'
                            }`}
                          >
                            {entry.score}%
                          </span>
                        </div>

                        <div className="text-center flex items-center justify-center gap-1 text-xs text-[#6B7280]">
                          <Clock size={12} />
                          {formatTime(entry.time_spent_sec)}
                        </div>

                        <div className="text-right text-xs text-[#9CA3AF]">
                          {entry.submitted_at
                            ? new Date(entry.submitted_at).toLocaleDateString()
                            : '--'}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </>
            )}
          </div>
        )}
    </div>
  );
}
