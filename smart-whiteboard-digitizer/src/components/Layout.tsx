import { Outlet } from 'react-router-dom';
import { Navbar } from './Navbar';
import { Footer } from './Footer';
import ChatBot from './ChatBot';
import { useAuth } from '../contexts/AuthContext';

/**
 * Shared layout wrapper for all non-boards pages.
 * Provides the same Navbar + Footer as the boards (App.tsx) page.
 * Includes the floating AI ChatBot widget (teachers only).
 */
export function Layout() {
  const { user } = useAuth();
  return (
    <div className="min-h-screen flex flex-col bg-[#F8F9FA] text-[#1A1A1A] font-sans">
      <Navbar />
      <main className="flex-1 flex flex-col">
        <Outlet />
      </main>
      <Footer />
      {user?.role === 'teacher' && <ChatBot />}
    </div>
  );
}
