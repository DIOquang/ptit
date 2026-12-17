import React, { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Sparkles, Search, History, Settings, User, LogOut, BookOpen, ClipboardList, LayoutDashboard, FileText, GraduationCap, Trophy, Plus, Users, Activity } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { useAuth } from "../contexts/AuthContext";
import { useBoards } from "../contexts/BoardContext";
import { getObservabilityUrl } from "../services/api";

interface NavbarProps {
  /** Only needed when rendered inside App.tsx (boards page) */
  searchQuery?: string;
  setSearchQuery?: (val: string) => void;
  onHomeClick?: () => void;
  activeMenu?: string;
  setActiveMenu?: (val: string) => void;
}

export function Navbar({ searchQuery, setSearchQuery, onHomeClick, activeMenu, setActiveMenu }: NavbarProps) {
  const { user, logout, isAuthenticated } = useAuth();
  const { setActiveBoardId } = useBoards();
  const location = useLocation();
  const navigate = useNavigate();

  const [observabilityUrl, setObservabilityUrl] = useState<string | null>(null);
  useEffect(() => {
    setObservabilityUrl(null);
    if (user?.role !== 'teacher') return;
    let active = true;
    getObservabilityUrl()
      .then((url) => { if (active) setObservabilityUrl(url); })
      .catch(() => {});
    return () => { active = false; };
  }, [user?.id, user?.role]);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  // Determine active nav item from the current route
  const currentPath = location.pathname;

  // Build menu items based on role
  const getMenuItems = () => {
    if (!isAuthenticated || !user) return [];

    if (user.role === 'teacher') {
      return [
        { key: 'dashboard', label: 'Home', path: '/teacher', icon: LayoutDashboard },
        { key: 'lectures', label: 'Assigned Lessons', path: '/teacher/assignments/list', icon: ClipboardList },
        { key: 'assignments', label: 'Assign', path: '/teacher/assignments/new', icon: Plus },
        { key: 'students', label: 'Students', path: '/teacher/students', icon: Users },
      ];
    }

    // student
    return [
        { key: 'dashboard', label: 'Home', path: '/student', icon: LayoutDashboard },
    ];
  };

  const menuItems = getMenuItems();

  const isItemActive = (item: { key: string; path: string }) => {
    if (item.path === '/teacher' && currentPath === '/teacher') return true;
    if (item.path === '/student' && currentPath === '/student') return true;
    if (item.path !== '/teacher' && item.path !== '/student' && currentPath.startsWith(item.path)) return true;
    return false;
  };

  const handleMenuClick = (item: { key: string; path: string }) => {
    if (item.key === 'dashboard') {
      setActiveBoardId(null);
    }
    if (item.key === 'boards' && onHomeClick) {
      // If already on boards page, reset the view
      if (currentPath === '/boards') {
        onHomeClick();
        return;
      }
    }
    navigate(item.path);
  };

  return (
    <nav className="sticky top-0 z-50 w-full bg-white/80 backdrop-blur-md border-b border-[#E5E7EB] shadow-sm">
      <div className="container mx-auto px-4 md:px-8 h-20 flex items-center justify-between">
        
        {/* Logo Left */}
        <div 
          className="flex items-center gap-3 cursor-pointer group shrink-0"
          onClick={() => {
            setActiveBoardId(null);
            if (currentPath === '/boards' && onHomeClick) {
              onHomeClick();
            } else if (user?.role === 'teacher') {
              navigate('/teacher');
            } else if (user?.role === 'student') {
              navigate('/student');
            } else {
              navigate('/');
            }
          }}
        >
          <div className="w-10 h-10 bg-[#0068FF] rounded-xl flex items-center justify-center text-white shadow-lg shadow-blue-100 group-hover:scale-105 transition-transform">
            <Sparkles size={24} />
          </div>
          <div className="relative">
            <h1 className="font-black text-3xl tracking-tighter text-[#111827]">
              {user?.role === 'student' ? (
                <>Learning <span className="text-[#0068FF]">Management System</span></>
              ) : (
                <>Board<span className="text-[#0068FF]">Vision.</span></>
              )}
            </h1>
          </div>
        </div>

        {/* Center Menu (Desktop only) */}
        <div className="hidden md:flex items-center gap-1">
          {menuItems.map((item) => {
            const active = isItemActive(item);
            return (
              <button
                key={item.key}
                onClick={() => handleMenuClick(item)}
                className={`flex items-center gap-1.5 px-4 py-2 rounded-lg text-[15px] font-medium transition-colors ${
                  active
                    ? 'text-[#0068FF] bg-blue-50'
                    : 'text-[#4B5563] hover:text-[#0068FF] hover:bg-gray-50'
                }`}
              >
                <item.icon size={16} />
                {item.label}
              </button>
            );
          })}
        </div>

        {/* Right Section */}
        <div className="flex items-center gap-4">
          {/* Search (only on boards page) */}
          {currentPath === '/boards' && setSearchQuery && (
            <div className="relative hidden lg:block w-64">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-[#9CA3AF]" size={16} />
              <Input
                placeholder="Search boards..."
                className="pl-10 bg-[#F3F4F6] border-none h-10 text-sm rounded-full focus-visible:ring-[#0068FF]/30"
                value={searchQuery || ''}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>
          )}

          <div className="flex items-center gap-3 border-l border-[#E5E7EB] pl-4 ml-2">
            {/* User Profile */}
            {isAuthenticated && user ? (
              <div className="flex items-center gap-2">
                {observabilityUrl && (
                  <a
                    href={observabilityUrl}
                    target="_blank"
                    rel="noreferrer"
                    title="Trace chatbot trên Langfuse"
                    className="inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-semibold text-[#4B5563] hover:text-[#0068FF] hover:bg-blue-50"
                  >
                    <Activity size={14} /> <span className="hidden lg:inline">Observability</span>
                  </a>
                )}

                {/* Role badge */}
                <span className={`hidden sm:inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider ${
                  user.role === 'teacher'
                    ? 'bg-blue-50 text-[#0068FF]'
                    : 'bg-emerald-50 text-emerald-600'
                }`}>
                  {user.role === 'teacher' ? (
                    <><BookOpen size={10} /> Teacher</>
                  ) : (
                    <><GraduationCap size={10} /> Student</>
                  )}
                </span>

                <div className="flex items-center gap-2 cursor-pointer ml-1 bg-[#F3F4F6] hover:bg-[#E5E7EB] p-1 pr-3 rounded-full transition-colors border border-transparent hover:border-gray-200">
                  <div 
                    className="w-8 h-8 rounded-full flex items-center justify-center text-white text-sm font-bold"
                    style={{ backgroundColor: user.avatar_color || '#0068FF' }}
                  >
                    {user.full_name?.[0]?.toUpperCase() || 'U'}
                  </div>
                  <span className="text-sm font-semibold hidden sm:block text-[#374151]">{user.full_name}</span>
                </div>
                <button
                  onClick={handleLogout}
                  className="p-2 rounded-full text-[#9CA3AF] hover:text-red-500 hover:bg-red-50 transition-colors"
                  title="Logout"
                >
                  <LogOut size={16} />
                </button>
              </div>
            ) : (
              <Link
                to="/login"
                className="flex items-center gap-2 px-4 py-2 bg-[#0068FF] text-white rounded-full text-sm font-semibold hover:bg-[#0056D2] transition-colors"
              >
                Login
              </Link>
            )}
          </div>
        </div>

      </div>

      {/* Mobile Bottom Nav */}
      {isAuthenticated && menuItems.length > 0 && (
        <div className="md:hidden flex items-center border-t border-[#F3F4F6] overflow-x-auto">
          {menuItems.map((item) => {
            const active = isItemActive(item);
            return (
              <button
                key={item.key}
                onClick={() => handleMenuClick(item)}
                className={`flex-1 flex flex-col items-center gap-0.5 py-2.5 text-[10px] font-semibold transition-colors min-w-[70px] ${
                  active ? 'text-[#0068FF] bg-blue-50/50' : 'text-[#9CA3AF]'
                }`}
              >
                <item.icon size={16} />
                {item.label}
              </button>
            );
          })}
        </div>
      )}
    </nav>
  );
}
