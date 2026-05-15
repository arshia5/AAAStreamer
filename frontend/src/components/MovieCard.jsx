import { Link } from "react-router-dom"

export default function MovieCard({ movie, onWatchlist, inWatchlist, isWatched }) {
  return (
    <div className="flex-shrink-0 w-[130px] sm:w-[148px] group flex flex-col">
      <Link to={`/movies/${movie.id}`} className="block relative">
        <div className="relative overflow-hidden rounded-xl">
          <img
            src={movie.poster}
            alt={movie.title}
            className="w-full h-[195px] sm:h-[222px] object-cover group-hover:brightness-75 transition-all duration-200"
          />

          {/* Watched checkmark */}
          {isWatched && (
            <div className="absolute bottom-2 left-2 w-6 h-6 rounded-full bg-[#890202] flex items-center justify-center shadow">
              <svg viewBox="0 0 12 12" className="w-3.5 h-3.5">
                <path d="M1.5 6.5L4.5 9.5L10.5 3" stroke="white" strokeWidth="1.5" fill="none" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
            </div>
          )}

          {/* Three-dot watchlist toggle */}
          {onWatchlist && (
            <button
              onClick={(e) => { e.preventDefault(); onWatchlist(movie) }}
              className="absolute top-2 right-2 w-6 h-6 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity cursor-pointer"
              title={inWatchlist ? "Remove from watchlist" : "Add to watchlist"}
            >
              <div className="flex flex-col gap-[3px]">
                <span className={`w-1 h-1 rounded-full ${inWatchlist ? "bg-[#890202]" : "bg-white"}`} />
                <span className={`w-1 h-1 rounded-full ${inWatchlist ? "bg-[#890202]" : "bg-white"}`} />
                <span className={`w-1 h-1 rounded-full ${inWatchlist ? "bg-[#890202]" : "bg-white"}`} />
              </div>
            </button>
          )}
        </div>
      </Link>

      {/* Metadata row */}
      <div className="flex items-center gap-3 mt-1.5 px-0.5">
        <span className="flex items-center gap-1 text-white/40 text-[11px]">
          <svg viewBox="0 0 16 16" className="w-3 h-3 fill-current flex-shrink-0">
            <rect x="1" y="3" width="14" height="10" rx="1.5" />
            <rect x="3" y="1" width="2" height="3" rx="0.5" className="fill-[#16171d]" />
            <rect x="7" y="1" width="2" height="3" rx="0.5" className="fill-[#16171d]" />
            <rect x="11" y="1" width="2" height="3" rx="0.5" className="fill-[#16171d]" />
            <rect x="3" y="12" width="2" height="3" rx="0.5" className="fill-[#16171d]" />
            <rect x="7" y="12" width="2" height="3" rx="0.5" className="fill-[#16171d]" />
            <rect x="11" y="12" width="2" height="3" rx="0.5" className="fill-[#16171d]" />
          </svg>
          {movie.year}
        </span>
        <span className="flex items-center gap-1 text-white/40 text-[11px]">
          <svg viewBox="0 0 16 16" className="w-3 h-3 fill-yellow-400/70 flex-shrink-0">
            <path d="M8 1l1.8 3.6 4 .6-2.9 2.8.7 4-3.6-1.9-3.6 1.9.7-4L2.2 5.2l4-.6z"/>
          </svg>
          {movie.rating}
        </span>
      </div>

      <p className="text-white/70 text-[11px] sm:text-xs mt-0.5 px-0.5 truncate">{movie.title}</p>
    </div>
  )
}
