import { useEffect, useState } from "react"
import { Link } from "react-router-dom"
import { getRecommendations } from "../services/api"
import { useAuth } from "../context/AuthContext"
import Navbar from "../components/Navbar"

function MovieCard({ movie }) {
  return (
    <Link
      to={`/movies/${movie.id}`}
      className="group flex flex-col"
    >
      <div className="relative overflow-hidden rounded-xl border border-white/10 group-hover:border-[#890202]/70 transition-all duration-200 shadow-md">
        <img
          src={movie.poster}
          alt={movie.title}
          className="w-full aspect-[2/3] object-cover group-hover:scale-[1.03] transition-transform duration-200"
        />
        <div className="absolute top-2 right-2 bg-black/70 text-yellow-400 text-xs font-bold px-1.5 py-0.5 rounded-md">
          ★ {movie.rating}
        </div>
        {/* Hover overlay */}
        <div className="absolute inset-0 bg-black/50 opacity-0 group-hover:opacity-100 transition-opacity duration-200 flex items-center justify-center">
          <span className="text-white text-xs font-semibold border border-white/60 px-3 py-1.5 rounded-lg">
            View Details
          </span>
        </div>
      </div>
      <div className="mt-2 px-0.5">
        <p className="text-white text-xs sm:text-sm font-medium truncate">{movie.title}</p>
        <p className="text-white/40 text-[11px] truncate">{movie.year} · {movie.genre}</p>
      </div>
    </Link>
  )
}

export default function RecommendationsPage() {
  const { user } = useAuth()
  const [recommendations, setRecommendations] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")

  useEffect(() => {
    setLoading(true)
    getRecommendations()
      .then((data) => {
        setRecommendations(data)
        setLoading(false)
      })
      .catch(() => {
        setError("Failed to load recommendations. Try again later.")
        setLoading(false)
      })
  }, [])

  return (
    <div className="min-h-screen bg-[#0e0f13] text-white pb-20 sm:pb-0">
      <Navbar />

      <div className="max-w-7xl mx-auto px-4 sm:px-10 py-10">

        {/* Header */}
        <div className="mb-8">
          <h1 className="text-2xl sm:text-3xl font-bold text-white">
            Picked for You
          </h1>
          <p className="text-white/50 text-sm mt-1">
            Based on your reviews and taste — updated as you watch more
          </p>
        </div>

        {/* Loading */}
        {loading && (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
            {Array.from({ length: 10 }).map((_, i) => (
              <div key={i} className="flex flex-col gap-2 animate-pulse">
                <div className="w-full aspect-[2/3] rounded-xl bg-white/10" />
                <div className="h-3 rounded bg-white/10 w-3/4" />
                <div className="h-2.5 rounded bg-white/5 w-1/2" />
              </div>
            ))}
          </div>
        )}

        {/* Error */}
        {!loading && error && (
          <div className="text-center py-20">
            <p className="text-white/40 text-sm mb-4">{error}</p>
            <button
              onClick={() => window.location.reload()}
              className="text-sm text-white border border-white/20 px-4 py-2 rounded-lg hover:bg-white/10 transition"
            >
              Retry
            </button>
          </div>
        )}

        {/* Empty state — no reviews yet */}
        {!loading && !error && recommendations.length === 0 && (
          <div className="text-center py-20 border border-white/10 rounded-2xl">
            <p className="text-4xl mb-4">🎬</p>
            <h2 className="text-white font-semibold text-lg mb-2">No recommendations yet</h2>
            <p className="text-white/40 text-sm mb-6 max-w-sm mx-auto">
              Start reviewing movies and we'll personalise your feed based on what you love.
            </p>
            <Link
              to="/movies"
              className="inline-block text-white font-semibold px-6 py-2.5 rounded-lg text-sm hover:opacity-85 transition"
              style={{ background: "#890202" }}
            >
              Browse Movies
            </Link>
          </div>
        )}

        {/* Results grid */}
        {!loading && !error && recommendations.length > 0 && (
          <>
            <p className="text-white/30 text-xs mb-5">
              {recommendations.length} recommendation{recommendations.length !== 1 ? "s" : ""}
            </p>
            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4 sm:gap-5">
              {recommendations.map((movie) => (
                <MovieCard key={movie.id} movie={movie} />
              ))}
            </div>
          </>
        )}

      </div>
    </div>
  )
}
