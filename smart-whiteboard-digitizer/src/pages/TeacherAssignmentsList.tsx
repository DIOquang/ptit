import { useEffect, useState, type KeyboardEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useBoards } from '../contexts/BoardContext';
import { assignmentApi } from '../services/api';
import type { Assignment } from '../types';
import {
  ClipboardList, Plus, Trophy, Trash2, FileText,
  Users, BarChart3, ImageIcon, ScanLine, ArrowRight
} from 'lucide-react';
import { Separator } from '@/components/ui/separator';

export default function TeacherAssignmentsList() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const { boards } = useBoards();
  const [assignments, setAssignments] = useState<Assignment[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  const totalStudents = new Set(assignments.flatMap((a) => a.assigned_to || [])).size;
  const totalSubmissions = assignments.reduce((sum, a) => sum + (a.submission_count || 0), 0);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setIsLoading(assignments.length === 0);
    try {
      const a = await assignmentApi.list();
      setAssignments(a);
    } catch (err) {
      console.error('Failed to load data:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleDeleteAssignment = async (id: string) => {
    if (!confirm('Delete this assignment?')) return;
    try {
      await assignmentApi.delete(id);
      setAssignments((prev) => prev.filter((a) => a.id !== id));
    } catch (err) {
      alert('Delete failed');
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-32">
        <div className="w-10 h-10 border-4 border-blue-100 border-t-[#0068FF] rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 md:px-8 py-12 max-w-5xl">
      <div className="space-y-8 mb-12">
        <div>
          <h2 className="text-3xl font-bold text-[#111827] mb-1">
            Welcome, {user?.full_name} 👋
          </h2>
          <p className="text-[#6B7280]">This is an overview of your activities and teaching tools</p>
        </div>

        {/* Stats Row */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { icon: ImageIcon, label: 'Lessons (Boards)', value: boards.length, color: 'bg-blue-50 text-[#0068FF]' },
            { icon: ClipboardList, label: 'Assigned Exercises', value: assignments.length, color: 'bg-purple-50 text-purple-600' },
            { icon: Users, label: 'Students', value: totalStudents, color: 'bg-emerald-50 text-emerald-600', to: '/teacher/students' },
            { icon: Trophy, label: 'Submissions', value: totalSubmissions, color: 'bg-amber-50 text-amber-600' },
          ].map((stat) => (
            <div
              key={stat.label}
              {...('to' in stat && stat.to ? {
                role: 'link', tabIndex: 0, title: 'View students',
                onClick: () => navigate(stat.to!),
                onKeyDown: (e: KeyboardEvent) => { if (e.key === 'Enter') navigate(stat.to!); },
              } : {})}
              className={`bg-white rounded-2xl border border-[#E5E7EB] p-5 shadow-sm hover:shadow-md transition-shadow ${'to' in stat ? 'cursor-pointer hover:border-emerald-400' : ''}`}
            >
              <div className={`w-10 h-10 rounded-xl flex items-center justify-center mb-3 ${stat.color}`}>
                <stat.icon size={20} />
              </div>
              <div className="text-2xl font-bold text-[#111827]">{stat.value}</div>
              <div className="text-sm text-[#6B7280] text-xs">{stat.label}</div>
            </div>
          ))}
        </div>

        {/* Quick Actions */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <button
            onClick={() => navigate('/teacher')}
            className="group bg-white border border-[#E5E7EB] rounded-2xl p-6 shadow-sm hover:shadow-md transition-all flex items-center gap-4 text-left"
          >
            <div className="w-12 h-12 rounded-2xl bg-blue-50 flex items-center justify-center text-[#0068FF]">
              <ScanLine size={24} />
            </div>
            <div className="flex-1">
              <h3 className="font-bold text-lg text-[#111827]">Digitize Lesson</h3>
              <p className="text-[#6B7280] text-sm">Take a photo or upload a whiteboard video</p>
            </div>
            <ArrowRight size={20} className="text-[#9CA3AF] group-hover:translate-x-1 group-hover:text-[#0068FF] transition-all" />
          </button>

          <Link
            to="/teacher/assignments/new"
            className="group bg-white border border-[#E5E7EB] rounded-2xl p-6 shadow-sm hover:shadow-md transition-all flex items-center gap-4"
          >
            <div className="w-12 h-12 rounded-2xl bg-purple-50 flex items-center justify-center text-purple-600">
              <ClipboardList size={24} />
            </div>
            <div className="flex-1">
              <h3 className="font-bold text-lg text-[#111827]">Create New Assignment</h3>
              <p className="text-[#6B7280] text-sm">Choose a board and create a Quiz with AI</p>
            </div>
            <ArrowRight size={20} className="text-[#9CA3AF] group-hover:translate-x-1 group-hover:text-purple-600 transition-all" />
          </Link>
        </div>

        {/* Recent Assignments */}
        {assignments.length > 0 && (
          <div>
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-xl font-bold text-[#111827]">Recent Assignments</h3>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {assignments.slice(0, 4).map((a) => (
                <div
                  key={a.id}
                  className="bg-white rounded-xl border border-[#E5E7EB] p-4 flex items-center justify-between shadow-sm hover:shadow-md transition-shadow"
                >
                  <div className="flex items-center gap-4">
                    <div className="w-10 h-10 rounded-xl bg-purple-50 flex items-center justify-center text-purple-600">
                      <ClipboardList size={18} />
                    </div>
                    <div>
                      <h4 className="font-semibold text-sm text-[#111827] line-clamp-1">{a.title}</h4>
                      <p className="text-xs text-[#6B7280]">{a.student_count || 0} students · {a.submission_count || 0} submitted</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Link
                      to={`/teacher/assignments/${a.id}/leaderboard`}
                      className="text-[#0068FF] hover:bg-blue-50 p-2 rounded-lg transition-colors"
                    >
                      <Trophy size={16} />
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        <Separator />

        {/* Assignments Management List */}
        <section>
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-2xl font-bold text-[#111827]">Manage All Assignments</h2>
            <Link to="/teacher/assignments/new" className="text-[#0068FF] text-sm font-semibold hover:underline flex items-center gap-1">
              <Plus size={14} /> New Assignment
            </Link>
          </div>
          
          {assignments.length === 0 ? (
            <div className="bg-gray-50 rounded-2xl p-12 text-center border-2 border-dashed border-gray-200">
              <ClipboardList size={40} className="mx-auto text-gray-300 mb-4" />
              <p className="text-[#6B7280]">You haven't assigned any exercises to students yet.</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-3">
              {assignments.map((a) => (
                <div key={a.id} className="bg-white rounded-xl border border-[#E5E7EB] p-4 flex items-center justify-between shadow-sm hover:border-blue-200 transition-colors">
                  <div className="flex items-center gap-4">
                    <div className="w-12 h-12 rounded-lg bg-gray-50 border border-gray-100 flex items-center justify-center text-purple-500">
                      <FileText size={20} />
                    </div>
                    <div>
                      <h4 className="font-bold text-[#111827]">{a.title}</h4>
                      <p className="text-xs text-[#6B7280]">
                        Lesson: <span className="font-medium text-[#374151]">{a.board_title || 'N/A'} #{a.board_id}</span> · {a.quiz_questions?.length || 0} questions
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Link to={`/teacher/assignments/${a.id}/leaderboard`} className="p-2.5 text-[#0068FF] hover:bg-blue-50 rounded-xl transition-colors" title="View Leaderboard">
                      <Trophy size={18} />
                    </Link>
                    <button onClick={() => handleDeleteAssignment(a.id)} className="p-2.5 text-gray-400 hover:text-red-500 hover:bg-red-50 rounded-xl transition-colors" title="Delete Assignment">
                      <Trash2 size={18} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
