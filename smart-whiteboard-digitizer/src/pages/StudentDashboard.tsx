import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { assignmentApi } from '../services/api';
import type { Assignment } from '../types';
import {
  ClipboardList, Trophy, Calendar, ArrowRight,
  CheckCircle2, Clock, BookOpen, BarChart3, GraduationCap, Sparkles
} from 'lucide-react';
import JoinClass from '../components/JoinClass';
import sidebarBg from "../assets/sidebar-bg.jpg";

export default function StudentDashboard() {
  const { user } = useAuth();
  const [assignments, setAssignments] = useState<Assignment[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    loadAssignments();
  }, []);

  const loadAssignments = async () => {
    setIsLoading(assignments.length === 0);
    try {
      const data = await assignmentApi.list();
      setAssignments(data);
    } catch (err) {
      console.error('Failed to load assignments:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const pending = assignments.filter((a) => !a.has_submitted);
  const completed = assignments.filter((a) => a.has_submitted);
  const avgScore =
    completed.length > 0
      ? Math.round(completed.reduce((sum, a) => sum + (a.my_score || 0), 0) / completed.length)
      : 0;

  return (
    <div className="container mx-auto px-4 md:px-10 lg:px-20 py-8">
      {isLoading ? (
        <div className="flex items-center justify-center py-32">
          <div className="w-10 h-10 border-4 border-blue-100 border-t-[#0068FF] rounded-full animate-spin" />
        </div>
      ) : (
        <div className="space-y-8">
          <div className="relative w-full overflow-hidden rounded-[32px] bg-cover bg-center shadow-xl mb-8"
               style={{
                 backgroundImage: `linear-gradient(to right, rgba(0,0,0,0.8) 0%, rgba(0,0,0,0.2) 60%), url(${sidebarBg})`,
                 height: '34vw',
                 minHeight: '400px'
               }}>
            <div className="absolute flex flex-col items-start gap-3 bottom-[15%] left-[5%] animate-in fade-in slide-in-from-left duration-1000">
              <div className="px-3 py-1 bg-[#0068FF]/20 backdrop-blur-md border border-[#0068FF]/30 rounded-full flex items-center gap-2 text-blue-300 text-xs font-bold uppercase tracking-widest">
                <GraduationCap size={14} /> Student Learning Portal
              </div>
              <h2 className="text-3xl lg:text-[2.8vw] font-black text-white leading-tight drop-shadow-lg">
                Elevate your knowledge <br/> with <span className="text-[#0068FF]">Learning System</span>
              </h2>
              <p className="text-white/80 text-sm lg:text-[0.9vw] max-w-md hidden md:block">
                Review knowledge through digitized lectures, practice with Flashcards, and test your skills.
              </p>
            </div>
          </div>

          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <h2 className="text-2xl font-black text-[#111827] tracking-tight">
                Welcome, {user?.full_name} 👋
              </h2>
              <p className="text-[#6B7280] font-medium">You have <span className="text-[#0068FF]">{pending.length} assignments</span> waiting to be completed</p>
            </div>
            <div className="flex items-center gap-2 bg-blue-50 px-4 py-2 rounded-2xl border border-blue-100">
              <Trophy className="text-[#0068FF]" size={20} />
              <div className="text-sm">
                <span className="text-[#6B7280]">Your Rank:</span> <span className="font-bold text-[#0068FF]">Top 5%</span>
              </div>
            </div>
          </div>

          <JoinClass />

          {/* Stats */}
          <div className="grid grid-cols-3 gap-4">
            <div className="bg-white rounded-2xl border border-[#E5E7EB] p-5 shadow-sm">
              <div className="w-10 h-10 rounded-xl bg-amber-50 flex items-center justify-center text-amber-600 mb-3">
                <Clock size={20} />
              </div>
              <div className="text-2xl font-bold text-[#111827]">{pending.length}</div>
              <div className="text-sm text-[#6B7280]">Pending</div>
            </div>
            <div className="bg-white rounded-2xl border border-[#E5E7EB] p-5 shadow-sm">
              <div className="w-10 h-10 rounded-xl bg-emerald-50 flex items-center justify-center text-emerald-600 mb-3">
                <CheckCircle2 size={20} />
              </div>
              <div className="text-2xl font-bold text-[#111827]">{completed.length}</div>
              <div className="text-sm text-[#6B7280]">Completed</div>
            </div>
            <div className="bg-white rounded-2xl border border-[#E5E7EB] p-5 shadow-sm">
              <div className="w-10 h-10 rounded-xl bg-blue-50 flex items-center justify-center text-[#0068FF] mb-3">
                <BarChart3 size={20} />
              </div>
              <div className="text-2xl font-bold text-[#111827]">{avgScore}%</div>
              <div className="text-sm text-[#6B7280]">Avg Score</div>
            </div>
          </div>

          {/* Pending Assignments */}
          {pending.length > 0 && (
            <div>
              <h3 className="text-lg font-bold text-[#111827] mb-4 flex items-center gap-2">
                <Clock size={18} className="text-amber-500" />
                Pending Assignments
              </h3>
              <div className="space-y-3">
                {pending.map((a) => (
                  <Link
                    key={a.id}
                    to={`/student/assignments/${a.id}`}
                    className="group bg-white rounded-xl border border-[#E5E7EB] p-5 shadow-sm hover:shadow-md hover:border-blue-200 transition-all flex items-center justify-between"
                  >
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-amber-400 to-amber-500 flex items-center justify-center text-white">
                        <ClipboardList size={22} />
                      </div>
                      <div>
                        <h4 className="font-bold text-[#111827] group-hover:text-[#0068FF] transition-colors">
                          {a.title}
                        </h4>
                        <p className="text-sm text-[#6B7280] mt-0.5">
                          {a.board_title} · {a.quiz_questions?.length || 0} questions
                        </p>
                        {a.due_date && (
                          <p className="text-xs text-amber-600 mt-1 flex items-center gap-1">
                            <Calendar size={10} /> Due: {new Date(a.due_date).toLocaleDateString()}
                          </p>
                        )}
                      </div>
                    </div>
                    <ArrowRight size={18} className="text-[#9CA3AF] group-hover:text-[#0068FF] group-hover:translate-x-1 transition-all" />
                  </Link>
                ))}
              </div>
            </div>
          )}

          {/* Completed Assignments */}
          {completed.length > 0 && (
            <div>
              <h3 className="text-lg font-bold text-[#111827] mb-4 flex items-center gap-2">
                <CheckCircle2 size={18} className="text-emerald-500" />
                Completed
              </h3>
              <div className="space-y-3">
                {completed.map((a) => (
                  <Link
                    key={a.id}
                    to={`/student/assignments/${a.id}`}
                    className="group bg-white rounded-xl border border-[#E5E7EB] p-5 shadow-sm hover:shadow-md transition-all flex items-center justify-between"
                  >
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-emerald-400 to-emerald-500 flex items-center justify-center text-white">
                        <CheckCircle2 size={22} />
                      </div>
                      <div>
                        <h4 className="font-semibold text-[#111827]">{a.title}</h4>
                        <p className="text-sm text-[#6B7280] mt-0.5">{a.board_title}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <div className="text-right">
                        <div className="text-lg font-bold text-emerald-600">{a.my_score || 0}%</div>
                        <div className="text-xs text-[#9CA3AF]">Score</div>
                      </div>
                      <ArrowRight size={16} className="text-[#9CA3AF]" />
                    </div>
                  </Link>
                ))}
              </div>
            </div>
          )}

          {assignments.length === 0 && (
            <div className="text-center py-20">
              <div className="w-16 h-16 rounded-full bg-emerald-50 flex items-center justify-center text-emerald-600 mx-auto mb-4">
                <BookOpen size={28} />
              </div>
              <h3 className="text-lg font-bold text-[#111827] mb-2">No assignments yet</h3>
              <p className="text-[#6B7280]">Your teacher will assign exercises to you soon!</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
