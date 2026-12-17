import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Search, Users } from 'lucide-react';
import { classApi, studentApi } from '../services/api';
import type { ClassInfo, StudentDetail, StudentInfo } from '../types';

const date = (value?: string | null) => (value ? new Date(value).toLocaleDateString('vi-VN') : '—');

function Avatar({ name, color }: { name: string; color?: string }) {
  return (
    <span className="w-9 h-9 shrink-0 rounded-full flex items-center justify-center text-white text-sm font-bold"
      style={{ backgroundColor: color || '#0068FF' }}>
      {name.trim().split(/\s+/).pop()?.charAt(0).toUpperCase()}
    </span>
  );
}

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-xl border border-[#E5E7EB] bg-[#F8F9FA] px-4 py-3">
      <div className="text-xs text-[#6B7280]">{label}</div>
      <div className="text-xl font-bold text-[#111827]">{value}</div>
    </div>
  );
}

export default function StudentsPage() {
  const [students, setStudents] = useState<StudentInfo[] | null>(null);
  const [classes, setClasses] = useState<ClassInfo[]>([]);
  const [classFilter, setClassFilter] = useState(''); // id lớp
  const [newClass, setNewClass] = useState('');
  const [version, setVersion] = useState(0); // tăng để tải lại sau khi đổi thành viên
  const [query, setQuery] = useState('');
  // Lưu học sinh đang chọn trên URL để trang khác (bảng xếp hạng) mở thẳng tới.
  const [params, setParams] = useSearchParams();
  const selectedId = params.get('student') || '';
  const setSelectedId = (id: string) => setParams({ student: id }, { replace: true });
  const [detail, setDetail] = useState<StudentDetail | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([studentApi.list(true), classApi.list()])
      .then(([list, cls]) => { setStudents(list); setClasses(cls); })
      .catch(() => { setStudents([]); setError('Could not load students.'); });
  }, [version]);

  useEffect(() => {
    setDetail(null);
    if (!selectedId) return;
    let current = true; // bỏ kết quả cũ nếu giáo viên đã bấm sang học sinh khác
    setError('');
    studentApi.detail(selectedId)
      .then(d => { if (current) setDetail(d); })
      .catch(() => { if (current) setError('Could not load this student.'); });
    return () => { current = false; };
  }, [selectedId, version]);

  const change = async (action: () => Promise<unknown>) => {
    setError('');
    try {
      await action();
      setVersion(v => v + 1);
    } catch (e) {
      setError((e as Error).message);
    }
  };

  if (!students) {
    return (
      <div className="flex items-center justify-center py-32">
        <div className="w-10 h-10 border-4 border-blue-100 border-t-[#0068FF] rounded-full animate-spin" />
      </div>
    );
  }

  const selectedClass = classes.find(c => c.id === classFilter);
  const needle = query.trim().toLowerCase();
  const shown = students.filter(s =>
    (!needle || s.full_name.toLowerCase().includes(needle) || s.email.toLowerCase().includes(needle)));
  const groups = (selectedClass ? [selectedClass] : classes)
    .map(c => ({ name: c.name, members: shown.filter(s => c.student_ids?.includes(s.id)) }))
    .filter(g => g.members.length);
  const chip = (active: boolean) =>
    `px-3 py-1.5 rounded-xl text-sm font-semibold ${active ? 'bg-[#0068FF] text-white' : 'bg-white border border-[#E5E7EB] text-[#374151] hover:bg-[#F3F4F6]'}`;

  return (
    <div className="container mx-auto px-4 md:px-8 py-10 max-w-6xl">
      <h1 className="text-2xl font-bold text-[#111827] flex items-center gap-2"><Users size={22} /> Students</h1>
      <p className="text-sm text-[#6B7280] mt-1">{students.length} students in {classes.length} classes</p>

      <form className="mt-4 flex flex-wrap items-center gap-2"
        onSubmit={e => { e.preventDefault(); change(async () => { await classApi.create(newClass); setNewClass(''); }); }}>
        <input value={newClass} onChange={e => setNewClass(e.target.value)} maxLength={40} placeholder="New class name"
          className="rounded-xl border border-[#E5E7EB] bg-white px-3 py-1.5 text-sm outline-none" />
        <button type="submit" disabled={!newClass.trim()} className="px-3 py-1.5 rounded-xl text-sm font-semibold bg-[#0068FF] text-white disabled:opacity-50">
          Create class
        </button>
      </form>

      <div className="mt-4 flex flex-wrap items-center gap-2">
        <button type="button" className={chip(!selectedClass)} onClick={() => setClassFilter('')}>All ({students.length})</button>
        {classes.map(c => (
          <button key={c.id} type="button" className={chip(classFilter === c.id)} onClick={() => setClassFilter(c.id)}>
            {c.name} ({c.student_ids?.length ?? 0})
          </button>
        ))}
        <label className="ml-auto flex items-center gap-2 rounded-xl border border-[#E5E7EB] bg-white px-3 py-1.5">
          <Search size={14} className="text-[#9CA3AF]" />
          <input value={query} onChange={e => setQuery(e.target.value)} placeholder="Search name or email" className="text-sm outline-none" />
        </label>
      </div>
      {selectedClass && (
        <div className="mt-3 flex flex-wrap items-center gap-3 rounded-xl border border-[#E5E7EB] bg-white px-4 py-3 text-sm">
          <span className="text-[#6B7280]">Class code:</span>
          <code className="text-lg font-bold tracking-widest text-[#111827] select-all">{selectedClass.code}</code>
          <span className="text-[#6B7280]">Students enter this code on their home page to join.</span>
          <button type="button" className="ml-auto text-sm font-semibold text-red-600"
            onClick={() => window.confirm(`Delete class "${selectedClass.name}"? Existing assignments and results are kept.`)
              && change(() => classApi.remove(selectedClass.id))}>
            Delete class
          </button>
        </div>
      )}
      {error && <p className="mt-3 text-sm text-red-600">{error}</p>}

      <div className="mt-5 grid gap-5 lg:grid-cols-[320px_1fr] items-start">
        <div className="space-y-4 lg:max-h-[70vh] max-h-80 overflow-y-auto">
          {groups.length === 0 && (
            <p className="text-sm text-[#9CA3AF]">
              {classes.length === 0 ? 'Create a class, then share its code with your students.' : 'No students found.'}
            </p>
          )}
          {groups.map(g => (
            <section key={g.name}>
              <h2 className="text-xs font-bold uppercase text-[#6B7280] mb-1">{g.name}</h2>
              {g.members.map(s => (
                <button key={s.id} type="button" onClick={() => setSelectedId(s.id)}
                  className={`w-full flex items-center gap-3 rounded-xl px-3 py-2 text-left border ${s.id === selectedId ? 'border-[#0068FF]/40 bg-[#0068FF]/5' : 'border-transparent hover:bg-white'}`}>
                  <Avatar name={s.full_name} color={s.avatar_color} />
                  <span className="min-w-0">
                    <span className="block text-sm font-semibold text-[#111827] break-words">{s.full_name}</span>
                    <span className="block text-xs text-[#6B7280] break-all">{s.email}</span>
                  </span>
                </button>
              ))}
            </section>
          ))}
        </div>

        <div className="rounded-2xl border border-[#E5E7EB] bg-white p-5 min-h-64">
          {!detail ? (
            <p className="text-sm text-[#9CA3AF] text-center py-20">
              {selectedId && !error ? 'Loading…' : 'Select a student to see details.'}
            </p>
          ) : (
            <>
              <div className="flex items-center gap-3">
                <Avatar name={detail.full_name} color={detail.avatar_color} />
                <div className="min-w-0">
                  <h2 className="text-lg font-bold text-[#111827]">{detail.full_name}</h2>
                  <p className="text-sm text-[#6B7280] break-all">
                    {detail.email} · {detail.classrooms.join(', ')} · Joined {date(detail.created_at)}
                  </p>
                </div>
              </div>
              <div className="mt-2 flex flex-wrap gap-2">
                {classes.filter(c => c.student_ids?.includes(detail.id)).map(c => (
                  <button key={c.id} type="button" className="rounded-lg border border-[#E5E7EB] px-2 py-1 text-xs text-red-600"
                    onClick={() => window.confirm(`Remove ${detail.full_name} from "${c.name}"?`)
                      && change(async () => {
                        await classApi.removeStudent(c.id, detail.id);
                        if (detail.classrooms.length === 1) setParams({}, { replace: true });
                      })}>
                    Remove from {c.name}
                  </button>
                ))}
              </div>
              <div className="mt-4 grid grid-cols-3 gap-3">
                <Stat label="Assigned" value={detail.assignments.length} />
                <Stat label="Submitted" value={detail.submitted} />
                <Stat label="Average score" value={detail.average_score ?? '—'} />
              </div>
              <h3 className="mt-5 text-sm font-bold text-[#111827]">Your assignments</h3>
              {detail.assignments.length === 0 && <p className="text-sm text-[#9CA3AF] mt-2">You have not assigned anything to this student.</p>}
              <ul className="mt-2 divide-y divide-[#F3F4F6]">
                {detail.assignments.map(a => (
                  <li key={a.id} className="py-3">
                    <div className="flex items-start justify-between gap-3">
                      <span className="text-sm font-semibold text-[#111827] break-words min-w-0">{a.title}</span>
                      <span className={`shrink-0 text-sm font-bold ${a.score != null ? 'text-[#111827]' : 'text-amber-600'}`}>
                        {a.score != null ? `${a.score}/100` : 'Not submitted'}
                      </span>
                    </div>
                    <div className="text-xs text-[#6B7280] mt-0.5">
                      Due {date(a.due_date)}
                      {a.submitted_at && ` · Submitted ${date(a.submitted_at)} · ${a.time_spent_sec}s`}
                    </div>
                    {a.strengths && <div className="text-xs text-[#374151] mt-1">Strengths: {a.strengths}</div>}
                    {a.improvements && <div className="text-xs text-[#374151]">To improve: {a.improvements}</div>}
                  </li>
                ))}
              </ul>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
