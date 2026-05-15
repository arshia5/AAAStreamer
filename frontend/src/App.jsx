import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom"
import { Component } from "react"
import { AuthProvider, useAuth } from "./context/AuthContext"
import HomePage from "./pages/HomePage"
import LoginPage from "./pages/LoginPage"
import RegisterPage from "./pages/RegisterPage"
import MoviesPage from "./pages/MoviesPage"
import MovieDetailPage from "./pages/MovieDetailPage"
import OnboardingPage from "./pages/OnboardingPage"
import SearchPage from "./pages/SearchPage"
import ListPage from "./pages/ListPage"
import AdminPage from "./pages/AdminPage"

class ErrorBoundary extends Component {
  state = { error: null }
  static getDerivedStateFromError(error) { return { error } }
  render() {
    if (this.state.error) return (
      <div style={{ background: "#0e0f13", color: "white", padding: 40, minHeight: "100vh", fontFamily: "monospace" }}>
        <h2 style={{ color: "#ff6b6b" }}>Page crashed — error below:</h2>
        <pre style={{ color: "#ffd700", whiteSpace: "pre-wrap", fontSize: 13 }}>{String(this.state.error)}</pre>
      </div>
    )
    return this.props.children
  }
}

// Blocks access to a route if user is not logged in
function ProtectedRoute({ children }) {
  const { user } = useAuth()
  if (!user) return <Navigate to="/login" replace />
  return children
}

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          {/* Public routes */}
          <Route path="/" element={<HomePage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          {/* Onboarding (protected, runs once after register) */}
          <Route path="/onboarding" element={<ProtectedRoute><OnboardingPage /></ProtectedRoute>} />

          {/* ⚡ PREVIEW ONLY — remove before launch */}
          <Route path="/preview-onboarding" element={<OnboardingPage />} />

          {/* Protected routes */}
          <Route path="/movies" element={<ProtectedRoute><MoviesPage /></ProtectedRoute>} />
          <Route path="/movies/:id" element={<ProtectedRoute><ErrorBoundary><MovieDetailPage /></ErrorBoundary></ProtectedRoute>} />
          <Route path="/search" element={<ProtectedRoute><SearchPage /></ProtectedRoute>} />
          <Route path="/lists" element={<ProtectedRoute><ListPage /></ProtectedRoute>} />
          <Route path="/admin" element={<ProtectedRoute><AdminPage /></ProtectedRoute>} />

          {/* Default redirect */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}

export default App
