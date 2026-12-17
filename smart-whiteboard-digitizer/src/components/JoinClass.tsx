import { useEffect, useState, type FormEvent } from 'react';
import { classApi } from '../services/api';
import type { ClassInfo } from '../types';

/** Học sinh xem lớp đã tham gia và vào lớp mới bằng mã. */
export default function JoinClass() {
  const [classes, setClasses] = useState<ClassInfo[]>([]);
  const [code, setCode] = useState('');
  const [error, setError] = useState('');

  const load = () => classApi.list().then(setClasses).catch(() => setError('Could not load your classes.'));
  useEffect(() => { load(); }, []);

  const join = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await classApi.join(code);
      setCode('');
      await load();
    } catch (err) {
      setError((err as Error).message);
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-[#E5E7EB] p-5 shadow-sm">
      <h3 className="font-bold text-[#111827]">Your classes</h3>
      <p className="text-sm text-[#6B7280] mt-1">
        {classes.length
          ? classes.map(c => `${c.name} (${c.teacher_name})`).join(' · ')
          : 'You are not in any class yet. Ask your teacher for a class code.'}
      </p>
      <form onSubmit={join} className="mt-3 flex flex-wrap gap-2">
        <input value={code} onChange={e => setCode(e.target.value)} maxLength={16} placeholder="Class code"
          className="rounded-xl border border-[#E5E7EB] px-3 py-1.5 text-sm uppercase tracking-widest outline-none" />
        <button type="submit" disabled={!code.trim()} className="px-3 py-1.5 rounded-xl text-sm font-semibold bg-[#0068FF] text-white disabled:opacity-50">
          Join class
        </button>
      </form>
      {error && <p className="mt-2 text-sm text-red-600">{error}</p>}
    </div>
  );
}
