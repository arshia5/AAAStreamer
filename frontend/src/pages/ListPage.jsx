import { useState } from "react"
import { Link } from "react-router-dom"
import Navbar from "../components/Navbar"
import MovieCard from "../components/MovieCard"

function EmptyState({ tab }) {
  return (
    <div className="text-center py-20 border border-white/10 rounded-2xl">
      <p className="text-4xl mb-4">{tab === "watched" ? "✅" : "🔖"}</p>
      <h2 className="text-white font-semibold text-lg mb-2">
        {tab === "watched" ? "Nothing watched yet" : "Your watchlist is empty"}
      </h2>
      <p className="text-white/40 text-sm mb-6 max-w-xs mx-auto">
        {tab === "watched"
          ? "Mark movies as watched from the movie page."
          : "Save movies to your watchlist to find them here."}
      </p>
      <Link
        to="/movies"
        className="inline-block text-white font-semibold px-6 py-2.5 rounded-lg text-sm hover:opacity-85 transition"
        style={{ background: "#890202" }}
      >
        Browse Movies
      </Link>
    </div>
  )
}

function useList(key) {
  const [items, setItems] = useState(() => {
    try { return JSON.parse(localStorage.getItem(key) || "[]") } catch { return [] }
  })

  const remove = (id) => {
    setItems((prev) => {
      const updated = prev.filter((m) => m.id !== id)
      localStorage.setItem(key, JSON.stringify(updated))
      return updated
    })
  }

  return { items, remove }
}

const TABS = [
  { id: "watchlist", label: "Watchlist", icon: "🔖" },
  { id: "watched",   label: "Watched",   icon: "✅" },
]

export default function ListPage() {
  const [activeTab, setActiveTab] = useState("watchlist")
  const watchlist = useList("watchlist")
  const watched   = useList("watched")

  const current = activeTab === "watchlist" ? watchlist : watched

  return (
    <div className="min-h-screen bg-[#0e0f13] text-white pb-20 sm:pb-0">
      <Navbar />

      <div className="max-w-7xl mx-auto px-4 sm:px-10 py-10">

        {/* Header */}
        <h1 className="text-2xl sm:text-3xl font-bold mb-8">My Lists</h1>

        {/* Tabs */}
        <div className="flex gap-2 mb-8 border-b border-white/10 pb-0">
          {TABS.map(({ id, label, icon }) => (
            <button
              key={id}
              onClick={() => setActiveTab(id)}
              className={`flex items-center gap-2 px-5 py-2.5 text-sm font-semibold rounded-t-xl transition-all cursor-pointer border-b-2 -mb-px
                ${activeTab === id
                  ? "text-white border-[#890202] bg-white/5"
                  : "text-white/40 border-transparent hover:text-white/70"
                }`}
            >
              <span>{icon}</span>
              {label}
              <span className={`text-xs px-1.5 py-0.5 rounded-full font-bold ${
                activeTab === id ? "bg-[#890202]/30 text-white" : "bg-white/10 text-white/40"
              }`}>
                {id === "watchlist" ? watchlist.items.length : watched.items.length}
              </span>
            </button>
          ))}
        </div>

        {/* Content */}
        {current.items.length === 0 ? (
          <EmptyState tab={activeTab} />
        ) : (
          <>
            <p className="text-white/30 text-xs mb-5">
              {current.items.length} movie{current.items.length !== 1 ? "s" : ""}
            </p>
            <div className="flex flex-wrap gap-2">
              {current.items.map((movie) => (
                <MovieCard
                  key={movie.id}
                  movie={movie}
                  onWatchlist={() => current.remove(movie.id)}
                  inWatchlist={true}
                />
              ))}
            </div>
          </>
        )}

      </div>
    </div>
  )
}
