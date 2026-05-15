import { useEffect, useState } from "react"
import { getTopRated, getRecommendations, getSimilarMovies } from "../services/api"
import { useAuth } from "../context/AuthContext"
import Navbar from "../components/Navbar"
import MovieCard from "../components/MovieCard"

// ── Watchlist hook ────────────────────────────────────────────────────────────
function useWatchlist() {
  const [watchlist, setWatchlist] = useState(() => {
    try { return JSON.parse(localStorage.getItem("watchlist") || "[]") } catch { return [] }
  })
  const toggle = (movie) => {
    setWatchlist((prev) => {
      const exists = prev.find((m) => m.id === movie.id)
      const updated = exists ? prev.filter((m) => m.id !== movie.id) : [...prev, movie]
      localStorage.setItem("watchlist", JSON.stringify(updated))
      return updated
    })
  }
  const isInList = (id) => watchlist.some((m) => m.id === id)
  return { toggle, isInList }
}

// ── Watched hook ──────────────────────────────────────────────────────────────
function useWatched() {
  const [watched] = useState(() => {
    try { return JSON.parse(localStorage.getItem("watched") || "[]") } catch { return [] }
  })
  const isWatched = (id) => watched.some((m) => m.id === id)
  return { isWatched }
}

// ── Skeleton row ──────────────────────────────────────────────────────────────
function SkeletonRow() {
  return (
    <div className="flex gap-1.5 overflow-x-hidden px-4 sm:px-10">
      {Array.from({ length: 8 }).map((_, i) => (
        <div key={i} className="flex-shrink-0 w-[130px] sm:w-[148px] animate-pulse">
          <div className="w-full h-[195px] sm:h-[222px] rounded-sm bg-white/10" />
          <div className="h-2.5 rounded mt-2 bg-white/10 w-1/2" />
          <div className="h-2 rounded mt-1 bg-white/5 w-2/3" />
        </div>
      ))}
    </div>
  )
}

// ── Section with Trakt-style header (collapsible) ────────────────────────────
function Section({ title, subtitle, movies, loading, watchlistProps, watchedProps }) {
  if (!loading && movies.length === 0) return null
  return (
    <div className="mb-8">
      <div className="flex items-center gap-3 mb-4 px-4 sm:px-10">
        <div className="w-2 h-2 rounded-full bg-white/30" />
        <h2 className="text-white font-semibold text-base sm:text-lg">{title}</h2>
        {subtitle && <span className="text-white/40 text-sm italic truncate">{subtitle}</span>}
      </div>
      {loading ? <SkeletonRow /> : (
        <div className="flex gap-1.5 overflow-x-auto px-4 sm:px-10 pb-2 [&::-webkit-scrollbar]:hidden">
          {movies.map((m) => (
            <MovieCard
              key={m.id}
              movie={m}
              onWatchlist={watchlistProps.toggle}
              inWatchlist={watchlistProps.isInList(m.id)}
              isWatched={watchedProps.isWatched(m.id)}
            />
          ))}
        </div>
      )}
    </div>
  )
}

// ── Main page ─────────────────────────────────────────────────────────────────
export default function MoviesPage() {
  const { user } = useAuth()
  const watchlistProps = useWatchlist()
  const watchedProps   = useWatched()

  const [topRated,     setTopRated]     = useState([])
  const [recommended,  setRecommended]  = useState([])
  const [similar,      setSimilar]      = useState([])
  const [becauseMovie, setBecauseMovie] = useState(null)

  const [loadingTop, setLoadingTop] = useState(true)
  const [loadingRec, setLoadingRec] = useState(true)
  const [loadingSim, setLoadingSim] = useState(false)

  useEffect(() => {
    getTopRated().then(setTopRated).finally(() => setLoadingTop(false))
    getRecommendations().then(setRecommended).finally(() => setLoadingRec(false))

    try {
      const watched = JSON.parse(localStorage.getItem("watched") || "[]")
      if (watched.length > 0) {
        const last = watched[watched.length - 1]
        setBecauseMovie(last)
        setLoadingSim(true)
        getSimilarMovies(last.id).then(setSimilar).finally(() => setLoadingSim(false))
      }
    } catch { /* ignore */ }
  }, [])

  return (
    <div className="min-h-screen bg-[#16171d] text-white pb-20 sm:pb-0">
      <Navbar />

      {/* Greeting */}
      <div className="px-4 sm:px-10 pt-8 pb-6">
        <h1 className="text-xl sm:text-2xl font-bold text-white">
          Welcome back, <span style={{ color: "#890202" }}>{user?.username}</span>
        </h1>
        <p className="text-white/40 mt-0.5 text-sm">Here's what's waiting for you</p>
      </div>

      <Section
        title="Top Rated"
        movies={topRated}
        loading={loadingTop}
        watchlistProps={watchlistProps}
        watchedProps={watchedProps}
      />

      <Section
        title="Recommended"
        movies={recommended}
        loading={loadingRec}
        watchlistProps={watchlistProps}
        watchedProps={watchedProps}
      />

      {(becauseMovie || loadingSim) && (
        <Section
          title="Because you watched"
          subtitle={becauseMovie?.title}
          movies={similar}
          loading={loadingSim}
          watchlistProps={watchlistProps}
          watchedProps={watchedProps}
        />
      )}

      <div className="h-8" />
    </div>
  )
}
