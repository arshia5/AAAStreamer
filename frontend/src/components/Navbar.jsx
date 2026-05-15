import { Link, useLocation } from "react-router-dom"
import { useAuth } from "../context/AuthContext"

const NAV_ITEMS = [
  { to: "/movies",  label: "Home",     icon: "🏠" },
  { to: "/search",  label: "Search",   icon: "🔍" },
  { to: "/lists",   label: "My Lists", icon: "📋" },
]

export default function Navbar() {
  const { user, logoutUser } = useAuth()
  const { pathname } = useLocation()

  return (
    <>
      {/* ── Top navbar ── */}
      <nav className="sticky top-0 z-40 bg-[#0e0f13]/90 backdrop-blur-md border-b border-white/10 px-4 sm:px-10 py-4 flex items-center justify-between">
        <div className="flex items-center gap-8">
          <span className="text-white font-bold text-lg">🎬 AAAstreamer</span>

          {/* Desktop nav links */}
          <div className="hidden sm:flex items-center gap-1">
            {NAV_ITEMS.map(({ to, label }) => {
              const active = pathname === to
              return (
                <Link
                  key={to}
                  to={to}
                  className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-all ${
                    active
                      ? "text-white bg-white/10 border-b-2 border-[#890202]"
                      : "text-white/50 hover:text-white hover:bg-white/5"
                  }`}
                >
                  {label}
                </Link>
              )
            })}
          </div>
        </div>

        <div className="flex items-center gap-4">
          <span className="text-white/50 text-sm hidden sm:block">
            Hey, <span className="text-white font-medium">{user?.username}</span> 👋
          </span>
          {user?.is_admin && (
            <Link
              to="/admin"
              className={`text-sm font-semibold px-3 py-1.5 rounded-lg transition ${
                pathname === "/admin"
                  ? "bg-[#890202]/30 text-[#ff6b6b]"
                  : "text-white/50 hover:text-white border border-white/20 hover:border-white/40"
              }`}
            >Admin</Link>
          )}
          <button
            onClick={logoutUser}
            className="text-sm text-white/60 hover:text-white border border-white/20 hover:border-white/50 px-3 py-1.5 rounded-lg transition cursor-pointer"
          >
            Sign out
          </button>
        </div>
      </nav>

      {/* ── Mobile bottom tab bar ── */}
      <div className="fixed bottom-0 left-0 right-0 z-40 sm:hidden bg-[#0e0f13]/95 backdrop-blur-md border-t border-white/10 flex">
        {NAV_ITEMS.map(({ to, label, icon }) => {
          const active = pathname === to
          return (
            <Link
              key={to}
              to={to}
              className={`flex-1 flex flex-col items-center gap-0.5 py-2.5 text-[10px] font-medium transition-all ${
                active ? "text-white" : "text-white/40"
              }`}
            >
              <span className="text-lg leading-none">{icon}</span>
              {label}
              {active && <span className="w-4 h-0.5 rounded-full bg-[#890202]" />}
            </Link>
          )
        })}
      </div>
    </>
  )
}
