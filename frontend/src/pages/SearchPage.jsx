import { useEffect, useState, useRef } from "react"
import { getMovies } from "../services/api"
import Navbar from "../components/Navbar"
import MovieCard from "../components/MovieCard"

function SkeletonGrid({ count = 10 }) {
  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="flex flex-col gap-2 animate-pulse">
          <div className="w-full aspect-[2/3] rounded-xl bg-white/10" />
          <div className="h-3 rounded bg-white/10 w-3/4" />
          <div className="h-2.5 rounded bg-white/5 w-1/2" />
        </div>
      ))}
    </div>
  )
}

export default function SearchPage() {
  const [query, setQuery]               = useState("")
  const [results, setResults]           = useState([])
  const [discover, setDiscover]         = useState([])
  const [searching, setSearching]       = useState(false)
  const [loadingDiscover, setLoadingDiscover] = useState(true)
  const debounceRef                     = useRef(null)
  const inputRef                        = useRef(null)

  // Load all movies once for the Discover section (shuffled)
  useEffect(() => {
    getMovies("").then((data) => {
      const shuffled = [...data].sort(() => Math.random() - 0.5)
      setDiscover(shuffled)
      setLoadingDiscover(false)
    })
    // Auto-focus the search input on mount
    inputRef.current?.focus()
  }, [])

  const handleSearch = (value) => {
    setQuery(value)
    clearTimeout(debounceRef.current)
    if (!value.trim()) { setResults([]); return }
    setSearching(true)
    debounceRef.current = setTimeout(() => {
      getMovies(value)
        .then((data) => { setResults(data); setSearching(false) })
        .catch(() => setSearching(false))
    }, 350)
  }

  const isSearching = query.trim().length > 0

  return (
    <div className="min-h-screen bg-[#0e0f13] text-white pb-20 sm:pb-0">
      <Navbar />

      <div className="max-w-7xl mx-auto px-4 sm:px-10 py-10">

        {/* ── Search bar ── */}
        <div className="mb-10">
          <h1 className="text-2xl sm:text-3xl font-bold mb-6">Search</h1>
          <div className="relative max-w-2xl">
            <span className="absolute left-4 top-1/2 -translate-y-1/2 text-white/30 text-lg">🔍</span>
            <input
              ref={inputRef}
              type="text"
              value={query}
              onChange={(e) => handleSearch(e.target.value)}
              placeholder="Search for a movie..."
              className="w-full pl-12 pr-12 py-3.5 rounded-2xl bg-white/5 border border-white/15 text-white placeholder-white/30 text-base focus:outline-none focus:border-[#890202]/60 transition"
            />
            {query && (
              <button
                onClick={() => handleSearch("")}
                className="absolute right-4 top-1/2 -translate-y-1/2 text-white/30 hover:text-white/70 text-2xl leading-none cursor-pointer"
              >
                ×
              </button>
            )}
          </div>
        </div>

        {/* ── Search results ── */}
        {isSearching && (
          <>
            {searching ? (
              <SkeletonGrid />
            ) : results.length === 0 ? (
              <div className="text-center py-20">
                <p className="text-4xl mb-4">🎬</p>
                <p className="text-white/40 text-sm">No movies found for "<span className="text-white/60">{query}</span>"</p>
              </div>
            ) : (
              <>
                <p className="text-white/30 text-xs mb-5">
                  {results.length} result{results.length !== 1 ? "s" : ""} for "<span className="text-white/50">{query}</span>"
                </p>
                <div className="flex flex-wrap gap-2">
                  {results.map((m) => <MovieCard key={m.id} movie={m} />)}
                </div>
              </>
            )}
          </>
        )}

        {/* ── Discover (shown when not searching) ── */}
        {!isSearching && (
          <>
            <div className="flex items-center gap-3 mb-5">
              <h2 className="text-white font-semibold text-lg">Discover</h2>
              <span className="bg-white/10 text-white/50 text-[10px] font-bold px-2 py-0.5 rounded-full uppercase tracking-wide">Random picks</span>
            </div>
            {loadingDiscover ? (
              <SkeletonGrid />
            ) : (
              <div className="flex flex-wrap gap-2">
                {discover.map((m) => <MovieCard key={m.id} movie={m} />)}
              </div>
            )}
          </>
        )}

      </div>
    </div>
  )
}
