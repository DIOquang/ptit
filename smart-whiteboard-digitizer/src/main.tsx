import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { BoardProvider } from './contexts/BoardContext';
import { ProtectedRoute } from './components/ProtectedRoute';
import { Layout } from './components/Layout';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import TeacherDashboard from './pages/TeacherDashboard';
import TeacherAssignmentsList from './pages/TeacherAssignmentsList';
import StudentDashboard from './pages/StudentDashboard';
import CreateLecture from './pages/CreateLecture';
import CreateAssignment from './pages/CreateAssignment';
import AssignmentView from './pages/AssignmentView';
import LeaderboardPage from './pages/LeaderboardPage';
import StudentsPage from './pages/StudentsPage';
import './index.css';
import 'katex/dist/katex.min.css';

function AppRoutes() {
  const { isAuthenticated, user, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F8F9FA]">
        <div className="w-12 h-12 border-4 border-blue-100 border-t-[#0068FF] rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <Routes>
      {/* Public routes (no layout) */}
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      {/* /boards redirects to teacher dashboard (digitize tab is now inside dashboard) */}
      <Route path="/boards" element={<Navigate to="/teacher" replace />} />

      {/* All other pages share the Layout (Navbar + Footer) */}
      <Route element={<Layout />}>
        {/* Teacher routes */}
        <Route
          path="/teacher"
          element={
            <ProtectedRoute requiredRole="teacher">
              <TeacherDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/teacher/assignments/list"
          element={
            <ProtectedRoute requiredRole="teacher">
              <TeacherAssignmentsList />
            </ProtectedRoute>
          }
        />
        <Route
          path="/teacher/students"
          element={
            <ProtectedRoute requiredRole="teacher">
              <StudentsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/teacher/lectures/new"
          element={
            <ProtectedRoute requiredRole="teacher">
              <CreateLecture />
            </ProtectedRoute>
          }
        />
        <Route
          path="/teacher/assignments/new"
          element={
            <ProtectedRoute requiredRole="teacher">
              <CreateAssignment />
            </ProtectedRoute>
          }
        />
        <Route
          path="/teacher/assignments/:id/leaderboard"
          element={
            <ProtectedRoute requiredRole="teacher">
              <LeaderboardPage />
            </ProtectedRoute>
          }
        />

        {/* Student routes */}
        <Route
          path="/student"
          element={
            <ProtectedRoute requiredRole="student">
              <StudentDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/student/assignments/:id"
          element={
            <ProtectedRoute requiredRole="student">
              <AssignmentView />
            </ProtectedRoute>
          }
        />
        <Route
          path="/student/assignments/:id/leaderboard"
          element={
            <ProtectedRoute requiredRole="student">
              <LeaderboardPage />
            </ProtectedRoute>
          }
        />
      </Route>

      {/* Default redirect */}
      <Route
        path="*"
        element={
          isAuthenticated ? (
            <Navigate to={user?.role === 'teacher' ? '/teacher' : '/student'} replace />
          ) : (
            <Navigate to="/login" replace />
          )
        }
      />
    </Routes>
  );
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <BoardProvider>
          <AppRoutes />
        </BoardProvider>
      </AuthProvider>
    </BrowserRouter>
  </StrictMode>,
);
