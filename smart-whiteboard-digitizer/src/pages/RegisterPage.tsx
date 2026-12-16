import React, { useState } from 'react';
import { Link, Navigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Sparkles, Mail, Lock, User, ArrowRight, Eye, EyeOff, GraduationCap, BookOpen } from 'lucide-react';

export default function RegisterPage() {
  const { register, isAuthenticated, user } = useAuth();
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [role, setRole] = useState<'teacher' | 'student' | ''>('');
  const [inviteCode, setInviteCode] = useState('');
  const [error, setError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (isAuthenticated && user) {
    return <Navigate to={user.role === 'teacher' ? '/teacher' : '/student'} replace />;
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!role) {
      setError('Please select a role');
      return;
    }
    if (password.length < 8) {
      setError('Password must be at least 8 characters');
      return;
    }
    setError('');
    setIsSubmitting(true);
    try {
      await register(email, password, fullName, role, inviteCode);
    } catch (err: any) {
      setError(err.message || 'Registration failed');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex">
      {/* Left: Branding Panel */}
      <div className="hidden lg:flex lg:w-1/2 bg-gradient-to-br from-[#8B5CF6] via-[#7C3AED] to-[#6D28D9] relative overflow-hidden">
        <div className="absolute inset-0 opacity-10">
          <div className="absolute top-20 left-20 w-64 h-64 rounded-full bg-white/20 blur-3xl" />
          <div className="absolute bottom-32 right-16 w-80 h-80 rounded-full bg-white/15 blur-3xl" />
        </div>
        <div className="relative z-10 flex flex-col justify-center px-16 text-white">
          <div className="flex items-center gap-3 mb-8">
            <div className="w-14 h-14 bg-white/20 backdrop-blur-sm rounded-2xl flex items-center justify-center">
              <Sparkles size={28} />
            </div>
            <h1 className="text-3xl font-black tracking-tighter">Board<span className="text-white/80">Vision</span></h1>
          </div>
          <h2 className="text-4xl font-bold leading-tight mb-4">
            Join now<br />to get started
          </h2>
          <p className="text-purple-100 text-lg leading-relaxed max-w-md">
            Teachers create digital lectures and assign exercises. Students learn and take quizzes online — simple and effective.
          </p>
        </div>
      </div>

      {/* Right: Register Form */}
      <div className="flex-1 flex items-center justify-center px-6 py-12 bg-[#F8F9FA]">
        <div className="w-full max-w-md">
          {/* Mobile logo */}
          <div className="flex items-center gap-3 mb-8 lg:hidden">
            <div className="w-10 h-10 bg-[#8B5CF6] rounded-xl flex items-center justify-center text-white">
              <Sparkles size={20} />
            </div>
            <h1 className="text-2xl font-black tracking-tighter text-[#111827]">Board<span className="text-[#0068FF]">Vision</span></h1>
          </div>

          <h2 className="text-3xl font-bold text-[#111827] mb-2">Register Account</h2>
          <p className="text-[#6B7280] mb-8">
            Already have an account?{' '}
            <Link to="/login" className="text-[#0068FF] font-semibold hover:underline">
              Login
            </Link>
          </p>

          {error && (
            <div className="mb-6 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">
            {/* Role Selection */}
            <div>
              <label className="block text-sm font-semibold text-[#374151] mb-3">You are a</label>
              <div className="grid grid-cols-2 gap-3">
                <button
                  type="button"
                  onClick={() => setRole('teacher')}
                  className={`flex flex-col items-center gap-2 p-5 rounded-2xl border-2 transition-all ${
                    role === 'teacher'
                      ? 'border-[#0068FF] bg-blue-50 ring-2 ring-blue-100'
                      : 'border-[#E5E7EB] bg-white hover:border-blue-200 hover:bg-blue-50/50'
                  }`}
                >
                  <div className={`w-12 h-12 rounded-full flex items-center justify-center ${
                    role === 'teacher' ? 'bg-[#0068FF] text-white' : 'bg-gray-100 text-gray-500'
                  }`}>
                    <BookOpen size={22} />
                  </div>
                  <span className={`text-sm font-semibold ${role === 'teacher' ? 'text-[#0068FF]' : 'text-[#374151]'}`}>
                    Teacher
                  </span>
                </button>

                <button
                  type="button"
                  onClick={() => setRole('student')}
                  className={`flex flex-col items-center gap-2 p-5 rounded-2xl border-2 transition-all ${
                    role === 'student'
                      ? 'border-[#10B981] bg-emerald-50 ring-2 ring-emerald-100'
                      : 'border-[#E5E7EB] bg-white hover:border-emerald-200 hover:bg-emerald-50/50'
                  }`}
                >
                  <div className={`w-12 h-12 rounded-full flex items-center justify-center ${
                    role === 'student' ? 'bg-[#10B981] text-white' : 'bg-gray-100 text-gray-500'
                  }`}>
                    <GraduationCap size={22} />
                  </div>
                  <span className={`text-sm font-semibold ${role === 'student' ? 'text-[#10B981]' : 'text-[#374151]'}`}>
                    Student
                  </span>
                </button>
              </div>
            </div>

            <div>
              <label className="block text-sm font-semibold text-[#374151] mb-2">Full Name</label>
              <div className="relative">
                <User className="absolute left-4 top-1/2 -translate-y-1/2 text-[#9CA3AF]" size={18} />
                <input
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  required
                  placeholder="John Doe"
                  className="w-full pl-12 pr-4 py-3.5 rounded-xl border border-[#E5E7EB] bg-white text-sm focus:outline-none focus:ring-2 focus:ring-[#0068FF]/30 focus:border-[#0068FF] transition-all"
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-semibold text-[#374151] mb-2">Email</label>
              <div className="relative">
                <Mail className="absolute left-4 top-1/2 -translate-y-1/2 text-[#9CA3AF]" size={18} />
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  placeholder="your@email.com"
                  className="w-full pl-12 pr-4 py-3.5 rounded-xl border border-[#E5E7EB] bg-white text-sm focus:outline-none focus:ring-2 focus:ring-[#0068FF]/30 focus:border-[#0068FF] transition-all"
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-semibold text-[#374151] mb-2">Password</label>
              <div className="relative">
                <Lock className="absolute left-4 top-1/2 -translate-y-1/2 text-[#9CA3AF]" size={18} />
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  placeholder="••••••••"
                  className="w-full pl-12 pr-12 py-3.5 rounded-xl border border-[#E5E7EB] bg-white text-sm focus:outline-none focus:ring-2 focus:ring-[#0068FF]/30 focus:border-[#0068FF] transition-all"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-4 top-1/2 -translate-y-1/2 text-[#9CA3AF] hover:text-[#6B7280]"
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </div>

            {role === 'teacher' && (
              <div>
                <label className="block text-sm font-semibold text-[#374151] mb-2">Teacher invite code</label>
                <input
                  type="password"
                  value={inviteCode}
                  onChange={(e) => setInviteCode(e.target.value)}
                  required
                  placeholder="Provided by your administrator"
                  className="w-full px-4 py-3.5 rounded-xl border border-[#E5E7EB] bg-white text-sm focus:outline-none focus:ring-2 focus:ring-[#0068FF]/30 focus:border-[#0068FF] transition-all"
                />
              </div>
            )}

            <button
              type="submit"
              disabled={isSubmitting || !role}
              className="w-full flex items-center justify-center gap-2 py-3.5 px-6 bg-[#0068FF] hover:bg-[#0056D2] text-white font-semibold rounded-xl transition-all disabled:opacity-60 disabled:cursor-not-allowed shadow-lg shadow-blue-200"
            >
              {isSubmitting ? (
                <>
                  <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  Creating account...
                </>
              ) : (
                <>
                  Create Account
                  <ArrowRight size={18} />
                </>
              )}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
