import { useEffect, useState } from "react"
import { useParams, useNavigate } from "react-router-dom"
import { getMovieById, getComments, submitReview, getMovieLinks, sentimentLabel, deleteReview, updateReview, getSimilarMovies } from "../services/api"
import { Link } from "react-router-dom"
import { useAuth } from "../context/AuthContext"

// ── Watchlist & Watched stored in localStorage ───────────────────────────────
function useUserLists() {
  const [watched, setWatched] = useState(() => {
    try { return JSON.parse(localStorage.getItem("watched") || "[]") } catch { return [] }
  })
  const [watchlist, setWatchlist] = useState(() => {
    try { return JSON.parse(localStorage.getItem("watchlist") || "[]") } catch { return [] }
  })

  const toggleWatched = (movie) => {
    setWatched((prev) => {
      const exists = prev.find((m) => m.id === movie.id)
      const updated = exists ? prev.filter((m) => m.id !== movie.id) : [...prev, movie]
      localStorage.setItem("watched", JSON.stringify(updated))
      return updated
    })
  }
  const toggleWatchlist = (movie) => {
    setWatchlist((prev) => {
      const exists = prev.find((m) => m.id === movie.id)
      const updated = exists ? prev.filter((m) => m.id !== movie.id) : [...prev, movie]
      localStorage.setItem("watchlist", JSON.stringify(updated))
      return updated
    })
  }

  const isWatched   = (id) => watched.some((m) => m.id === id)
  const isWatchlist = (id) => watchlist.some((m) => m.id === id)
  return { toggleWatched, toggleWatchlist, isWatched, isWatchlist }
}

// ── Star picker (interactive, 1–10) ─────────────────────────────────────────
function StarPicker({ value, onChange }) {
  const [hovered, setHovered] = useState(0)
  return (
    <div className="flex flex-col gap-2">
      <div className="flex gap-0.5">
        {[1,2,3,4,5,6,7,8,9,10].map((s) => (
          <button key={s} type="button"
            onClick={() => onChange(s)}
            onMouseEnter={() => setHovered(s)}
            onMouseLeave={() => setHovered(0)}
            className="text-xl cursor-pointer transition-transform hover:scale-125"
          >
            <span className={s <= (hovered || value) ? "text-yellow-400" : "text-white/20"}>★</span>
          </button>
        ))}
      </div>
      {value > 0 && (
        <div className="flex items-center gap-2">
          <span className="text-2xl font-bold text-white">{value}</span>
          <span className="text-white/40 text-sm">/ 10</span>
        </div>
      )}
    </div>
  )
}

// ── Avatar circle ────────────────────────────────────────────────────────────
function Avatar({ letter }) {
  const colors = ["bg-red-700", "bg-blue-700", "bg-green-700", "bg-purple-700", "bg-orange-600"]
  const idx = letter.charCodeAt(0) % colors.length
  return (
    <div className={`w-9 h-9 rounded-full flex items-center justify-center text-white font-bold text-sm flex-shrink-0 ${colors[idx]}`}>
      {letter}
    </div>
  )
}

// ── Collapsible comment body ─────────────────────────────────────────────────
function CollapsibleComment({ text }) {
  const [expanded, setExpanded] = useState(false)
  return (
    <div className="mt-1">
      <p className={`text-white/60 text-sm leading-relaxed ${!expanded ? "line-clamp-2" : ""}`}>
        {text}
      </p>
      {text && text.length > 120 && (
        <button
          onClick={() => setExpanded(v => !v)}
          className="text-xs text-white/40 hover:text-white/70 mt-1 cursor-pointer transition"
        >
          {expanded ? "Show less ↑" : "Read more ↓"}
        </button>
      )}
    </div>
  )
}

// ── Score badge ───────────────────────────────────────────────────────────────
function ScoreBadge({ logo, score, color }) {
  return (
    <div className="flex items-center gap-2 bg-white/5 border border-white/10 rounded-xl px-3 py-2">
      <img src={logo} alt="" className="h-5 object-contain" />
      <span className={`text-base font-bold ${color}`}>{score}</span>
    </div>
  )
}

// ── Inline meta item ─────────────────────────────────────────────────────────
function MetaItem({ label, value }) {
  if (!value) return null
  return (
    <p className="text-sm text-white/60">
      <span className="text-white/40">{label}: </span>{value}
    </p>
  )
}

// ── Sentiment panel ───────────────────────────────────────────────────────────
function SentimentPanel({ sentiment }) {
  if (!sentiment) return null
  const isPositive = sentiment.label === "Positive"
  const isMixed    = sentiment.label === "Mixed"
  const color = isPositive ? "text-green-400" : isMixed ? "text-yellow-400" : "text-red-400"
  const bg    = isPositive ? "bg-green-500/10 border-green-500/20" : isMixed ? "bg-yellow-500/10 border-yellow-500/20" : "bg-red-500/10 border-red-500/20"

  return (
    <div className={`rounded-2xl border p-5 ${bg}`}>
      <h3 className="text-white font-semibold text-sm mb-3">Sentiment</h3>
      <span className={`text-sm font-semibold ${color} block mb-3`}>{sentiment.label}</span>
      <ul className="flex flex-col gap-1.5">
        {sentiment.points.map((p, i) => (
          <li key={i} className="flex items-start gap-2 text-white/60 text-xs">
            <span className={`mt-0.5 ${color}`}>•</span>
            {p}
          </li>
        ))}
      </ul>
    </div>
  )
}

// ── Main page ────────────────────────────────────────────────────────────────
export default function MovieDetailPage() {
  const { id }     = useParams()
  const navigate   = useNavigate()
  const { user }   = useAuth()
  const lists      = useUserLists()

  const [movie,    setMovie]    = useState(null)
  const [comments, setComments] = useState([])
  const [similar,  setSimilar]  = useState([])
  const [loading,  setLoading]  = useState(true)
  const [showAllReviews, setShowAllReviews] = useState(false)

  const [myComment,  setMyComment]  = useState("")
  const [myRating,   setMyRating]   = useState(0)
  const [submitting, setSubmitting] = useState(false)
  const [submitted,  setSubmitted]  = useState(false)

  const [editingId,   setEditingId]   = useState(null)
  const [editText,    setEditText]    = useState("")
  const [editRating,  setEditRating]  = useState(0)
  const [editSaving,  setEditSaving]  = useState(false)

  useEffect(() => {
    setLoading(true)
    Promise.all([
      getMovieById(id),
      getComments(id).catch(() => []),
      getMovieLinks(id, "genres"),
      getMovieLinks(id, "directors"),
      getMovieLinks(id, "writers"),
      getMovieLinks(id, "actors"),
      getMovieLinks(id, "languages"),
      getMovieLinks(id, "countries"),
      getSimilarMovies(id).catch(() => []),
    ])
      .then(([m, c, genres, directors, writers, actors, languages, countries, sim]) => {
        setMovie({
          ...m,
          genre:    genres.join(", "),
          director: directors.join(", "),
          writers:  writers.join(", "),
          actors:   actors.join(", "),
          language: languages.join(", "),
          country:  countries.join(", "),
          cast:     actors.map(name => ({ name })),
        })
        setComments(c)
        setSimilar(sim)
      })
      .catch((err) => console.error("Failed to load movie:", err))
      .finally(() => setLoading(false))
  }, [id])

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!myComment.trim() || !myRating) return
    setSubmitting(true)
    await submitReview(id, myComment, myRating)
    setComments((prev) => [{
      id: Date.now(),
      user: user?.username || "you",
      avatar: (user?.username?.[0] || "U").toUpperCase(),
      text: myComment,
      rating: myRating,
      date: "just now",
    }, ...prev])
    setMyComment("")
    setMyRating(0)
    setSubmitting(false)
    setSubmitted(true)
    setTimeout(() => setSubmitted(false), 3000)
  }

  const handleDelete = async (c) => {
    if (!window.confirm("Delete this review?")) return
    await deleteReview(c.movie_id)
    setComments(prev => prev.filter(x => x.id !== c.id))
  }

  const handleEditSave = async (c) => {
    if (!editText.trim() || !editRating) return
    setEditSaving(true)
    const updated = await updateReview(c.movie_id, editText, editRating)
    setComments(prev => prev.map(x => x.id === c.id
      ? { ...x, text: editText, rating: editRating, sentiment: updated.sentiment }
      : x
    ))
    setEditingId(null)
    setEditSaving(false)
  }

  if (loading) return (
    <div className="min-h-screen bg-[#0e0f13] flex items-center justify-center text-white/50">Loading...</div>
  )
  if (!movie) return (
    <div className="min-h-screen bg-[#0e0f13] flex items-center justify-center text-white/50">Movie not found.</div>
  )

  const watched   = lists.isWatched(movie.id)
  const watchlist = lists.isWatchlist(movie.id)

  return (
    <div className="min-h-screen bg-[#0e0f13] text-white">

      {/* ── Top bar ── */}
      <div className="sticky top-0 z-40 bg-[#0e0f13]/90 backdrop-blur-md border-b border-white/10 px-4 sm:px-10 py-4 flex items-center gap-4">
        <button onClick={() => navigate(-1)}
          className="text-white/60 hover:text-white text-sm flex items-center gap-1.5 transition cursor-pointer">
          ← Back
        </button>
        <span className="text-white/30">|</span>
        <span className="text-white/70 text-sm truncate">{movie.title}</span>
      </div>

      <div className="max-w-6xl mx-auto px-4 sm:px-8 py-10">

        {/* ── Two-column layout ── */}
        <div className="flex flex-col lg:flex-row gap-10">

          {/* ── LEFT: main content ── */}
          <div className="flex-1 min-w-0">

            {/* Header: poster + info */}
            <div className="flex flex-col sm:flex-row gap-8 mb-8">

              {/* Poster */}
              <div className="flex-shrink-0 self-center sm:self-start">
                <img
                  src={movie.poster}
                  alt={movie.title}
                  className="w-44 sm:w-52 rounded-2xl shadow-2xl border border-white/10 object-cover"
                />
              </div>

              {/* Info */}
              <div className="flex flex-col gap-4 justify-center">
                <div>
                  <h1 className="text-2xl sm:text-3xl font-bold leading-tight mb-1">{movie.title}</h1>
                  <p className="text-white/40 text-sm">
                    Directed by <span className="text-white/70">{movie.director}</span>
                  </p>
                </div>

                {/* Chips */}
                <div className="flex flex-wrap items-center gap-2 text-xs text-white/60">
                  <span className="bg-white/10 px-2.5 py-1 rounded-full">{movie.year}</span>
                  <span className="bg-white/10 px-2.5 py-1 rounded-full">{movie.duration}</span>
                  <span className="bg-white/10 px-2.5 py-1 rounded-full">{movie.genre}</span>
                </div>

                {/* Score badges */}
                <div className="flex flex-wrap gap-2">
                  {movie.imdb && (
                    <ScoreBadge logo="/IMDB_Logo_2016.svg.png" score={movie.imdb} color="text-yellow-400" />
                  )}
                  {movie.rotten_tomatoes && (
                    <ScoreBadge logo="/Rotten_Tomatoes.svg.png" score={`${movie.rotten_tomatoes}%`} color="text-red-400" />
                  )}
                  {movie.metacritic && (
                    <ScoreBadge logo="/metacritic.svg.png" score={movie.metacritic} color="text-green-400" />
                  )}
                </div>

                {/* Inline metadata */}
                <div className="flex flex-col gap-1 mt-1">
                  <MetaItem label="Writers"  value={movie.writers} />
                  <MetaItem label="Actors"   value={movie.actors} />
                  <MetaItem label="Language" value={movie.language} />
                  <MetaItem label="Country"  value={movie.country} />
                </div>

                {/* Action buttons */}
                <div className="flex gap-3 flex-wrap">
                  <button
                    onClick={() => lists.toggleWatched(movie)}
                    className={`flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold border transition-all cursor-pointer
                      ${watched
                        ? "bg-[#890202]/20 border-[#890202]/60 text-white"
                        : "bg-white/5 border-white/15 text-white/60 hover:bg-white/10 hover:text-white"
                      }`}
                  >
                    <span>{watched ? "✓" : "○"}</span>
                    {watched ? "Watched" : "Mark as Watched"}
                  </button>
                  <button
                    onClick={() => lists.toggleWatchlist(movie)}
                    className={`flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold border transition-all cursor-pointer
                      ${watchlist
                        ? "bg-white/15 border-white/40 text-white"
                        : "bg-white/5 border-white/15 text-white/60 hover:bg-white/10 hover:text-white"
                      }`}
                  >
                    <span>{watchlist ? "🔖" : "🔖"}</span>
                    {watchlist ? "In Watchlist" : "Add to Watchlist"}
                  </button>
                </div>
              </div>
            </div>

            {/* Cast */}
            {movie.cast?.length > 0 && (
              <div className="mb-8">
                <h2 className="text-base font-semibold text-white mb-3">Actors</h2>
                <div className="flex flex-wrap gap-2">
                  {movie.cast.map((actor, i) => (
                    <span key={i} className="text-xs text-white/70 bg-white/8 border border-white/10 px-3 py-1.5 rounded-full">
                      {actor.name}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* Summary */}
            <div className="mb-8">
              <h2 className="text-base font-semibold text-white mb-2">Summary</h2>
              <p className="text-white/60 leading-relaxed text-sm">{movie.plot}</p>
            </div>

            <div className="border-t border-white/10 mb-8" />

            {/* Leave a review */}
            <div className="mb-10">
              <h2 className="text-base font-semibold mb-4">Leave a Review</h2>
              <form onSubmit={handleSubmit} className="flex flex-col gap-4">
                <textarea
                  value={myComment}
                  onChange={(e) => setMyComment(e.target.value)}
                  placeholder="Write your thoughts about this movie..."
                  rows={3}
                  className="w-full bg-white/5 border border-white/15 rounded-xl px-4 py-3 text-sm text-white placeholder-white/30 resize-none focus:outline-none focus:border-[#890202]/60"
                />
                <div className="flex items-center gap-2">
                  <span className="text-white/50 text-sm">Your rating:</span>
                  <StarPicker value={myRating} onChange={setMyRating} />
                  {/* rating label now inside StarPicker */}
                </div>
                <div className="flex items-center gap-3">
                  <button
                    type="submit"
                    disabled={!myComment.trim() || !myRating || submitting}
                    className="px-6 py-2.5 rounded-xl text-sm font-semibold text-white transition-opacity disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
                    style={{ background: "#890202" }}
                  >
                    {submitting ? "Posting..." : "Post Review"}
                  </button>
                  {submitted && <span className="text-green-400 text-sm">✓ Review posted!</span>}
                </div>
              </form>
            </div>

            <div className="border-t border-white/10 mb-8" />

            {/* Reviews */}
            <div>
              <h2 className="text-base font-semibold mb-6">
                Reviews
                <span className="ml-2 text-white/30 font-normal text-sm">({comments.length})</span>
              </h2>

              {comments.length === 0 ? (
                <p className="text-white/40 text-sm text-center py-8">No reviews yet. Be the first!</p>
              ) : (() => {
                // Put current user's comment first
                const sorted = [
                  ...comments.filter(c => c.user_id === user?.id),
                  ...comments.filter(c => c.user_id !== user?.id),
                ]
                return (
                <div className="flex flex-col gap-6">
                  {sorted.slice(0, 2).map((c) => (
                    <div key={c.id} className="flex gap-4">
                      <Avatar letter={c.avatar} />
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-1 flex-wrap">
                          <span className="text-white font-medium text-sm">{c.user}</span>
                          {c.rating && (
                            <span className="text-yellow-400 text-xs">{c.rating}/10 ★</span>
                          )}
                          {c.sentiment != null && (() => {
                            const s = sentimentLabel(c.sentiment)
                            return (
                              <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-pink-500/15 text-pink-300 border border-pink-400/25">
                                ✦ {Number(c.sentiment).toFixed(1)}/10
                              </span>
                            )
                          })()}
                          <span className="text-white/30 text-xs">{c.date}</span>
                          {c.user_id === user?.id && (
                            <div className="ml-auto flex gap-2">
                              <button
                                onClick={() => { setEditingId(c.id); setEditText(c.text); setEditRating(c.rating) }}
                                className="text-xs text-white/40 hover:text-white/80 transition cursor-pointer"
                              >Edit</button>
                              <button
                                onClick={() => handleDelete(c)}
                                className="text-xs text-red-400/60 hover:text-red-400 transition cursor-pointer"
                              >Delete</button>
                            </div>
                          )}
                        </div>

                        {editingId === c.id ? (
                          <div className="flex flex-col gap-2 mt-2">
                            <textarea
                              value={editText}
                              onChange={e => setEditText(e.target.value)}
                              rows={3}
                              className="w-full bg-white/5 border border-white/15 rounded-xl px-4 py-3 text-sm text-white placeholder-white/30 resize-none focus:outline-none focus:border-[#890202]/60"
                            />
                            <div className="flex items-center gap-2">
                              <span className="text-white/50 text-sm">Rating:</span>
                              <StarPicker value={editRating} onChange={setEditRating} />
                            </div>
                            <div className="flex gap-2">
                              <button
                                onClick={() => handleEditSave(c)}
                                disabled={editSaving}
                                className="px-4 py-1.5 rounded-lg text-xs font-semibold text-white disabled:opacity-50 cursor-pointer"
                                style={{ background: "#890202" }}
                              >{editSaving ? "Saving..." : "Save"}</button>
                              <button
                                onClick={() => setEditingId(null)}
                                className="px-4 py-1.5 rounded-lg text-xs font-semibold text-white/50 hover:text-white border border-white/15 cursor-pointer"
                              >Cancel</button>
                            </div>
                          </div>
                        ) : (
                          <CollapsibleComment text={c.text} />
                        )}
                      </div>
                    </div>
                  ))}

                  {sorted.length > 2 && (
                    <button
                      onClick={() => setShowAllReviews(true)}
                      className="text-sm text-white/50 hover:text-white border border-white/15 hover:border-white/40 rounded-xl py-2.5 transition cursor-pointer"
                    >
                      Show all {sorted.length} reviews ↗
                    </button>
                  )}
                </div>
                )
              })()}
            </div>

            {/* All Reviews Modal */}
            {showAllReviews && (
              <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center p-0 sm:p-6">
                <div className="absolute inset-0 bg-black/70 backdrop-blur-sm" onClick={() => setShowAllReviews(false)} />
                <div className="relative bg-[#16171d] border border-white/10 rounded-t-3xl sm:rounded-2xl w-full sm:max-w-2xl max-h-[85vh] flex flex-col shadow-2xl">
                  {/* Modal header */}
                  <div className="flex items-center justify-between px-6 py-4 border-b border-white/10 flex-shrink-0">
                    <h3 className="text-white font-semibold">
                      All Reviews
                      <span className="ml-2 text-white/30 font-normal text-sm">({comments.length})</span>
                    </h3>
                    <button onClick={() => setShowAllReviews(false)} className="text-white/40 hover:text-white text-2xl leading-none cursor-pointer">×</button>
                  </div>
                  {/* Scrollable list */}
                  <div className="overflow-y-auto px-6 py-4 flex flex-col gap-6">
                    {[...comments.filter(c => c.user_id === user?.id), ...comments.filter(c => c.user_id !== user?.id)].map((c) => (
                      <div key={c.id} className="flex gap-4">
                        <Avatar letter={c.avatar} />
                        <div className="flex-1">
                          <div className="flex items-center gap-2 mb-1 flex-wrap">
                            <span className="text-white font-medium text-sm">{c.user}</span>
                            {c.rating && <span className="text-yellow-400 text-xs">{c.rating}/10 ★</span>}
                            {c.sentiment != null && (
                              <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-pink-500/15 text-pink-300 border border-pink-400/25">
                                ✦ {Number(c.sentiment).toFixed(1)}/10
                              </span>
                            )}
                            <span className="text-white/30 text-xs">{c.date}</span>
                            {c.user_id === user?.id && (
                              <div className="ml-auto flex gap-2">
                                <button onClick={() => { setShowAllReviews(false); setEditingId(c.id); setEditText(c.text); setEditRating(c.rating) }}
                                  className="text-xs text-white/40 hover:text-white/80 transition cursor-pointer">Edit</button>
                                <button onClick={() => { handleDelete(c); if (comments.length <= 1) setShowAllReviews(false) }}
                                  className="text-xs text-red-400/60 hover:text-red-400 transition cursor-pointer">Delete</button>
                              </div>
                            )}
                          </div>
                          <CollapsibleComment text={c.text} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* Similar Movies */}
            {similar.length > 0 && (
              <div className="mt-10">
                <div className="border-t border-white/10 mb-8" />
                <h2 className="text-base font-semibold mb-4">Similar Movies</h2>
                <div className="flex gap-3 overflow-x-auto pb-2 [&::-webkit-scrollbar]:hidden">
                  {similar.map(m => (
                    <Link key={m.id} to={`/movies/${m.id}`} className="flex-shrink-0 w-[110px] group">
                      <div className="relative overflow-hidden rounded-xl">
                        {m.poster
                          ? <img src={m.poster} alt={m.title} className="w-full h-[163px] object-cover group-hover:brightness-75 transition-all duration-200" />
                          : <div className="w-full h-[163px] bg-white/10 rounded-xl flex items-center justify-center text-white/20 text-xs">No poster</div>
                        }
                      </div>
                      <p className="text-white/70 text-[11px] mt-1.5 truncate">{m.title}</p>
                      <p className="text-white/30 text-[10px]">{m.year}</p>
                    </Link>
                  ))}
                </div>
              </div>
            )}

            <div className="h-16" />
          </div>

          {/* ── RIGHT: sidebar ── */}
          <div className="lg:w-72 flex-shrink-0">
            <div className="lg:sticky lg:top-24 flex flex-col gap-5">
              <SentimentPanel sentiment={movie.sentiment} />

              {/* Stats box */}
              <div className="bg-white/3 border border-white/8 rounded-2xl p-5">
                <h3 className="text-white font-semibold text-sm mb-4">Community Score</h3>
                {comments.length > 0 ? (() => {
                  const avg = comments.reduce((s, c) => s + (c.rating || 0), 0) / comments.length
                  const full = Math.round(avg)
                  return (
                    <>
                      {/* Number in center with stars around */}
                      <div className="flex flex-col items-center gap-2 py-2">
                        <div className="w-20 h-20 rounded-full border-4 border-yellow-400/60 flex items-center justify-center">
                          <div className="text-center">
                            <span className="text-3xl font-black text-white leading-none">{avg.toFixed(1)}</span>
                            <p className="text-white/40 text-[10px] leading-none mt-0.5">/10</p>
                          </div>
                        </div>
                        <div className="flex gap-0.5">
                          {[1,2,3,4,5,6,7,8,9,10].map((s) => (
                            <span key={s} className={`text-sm ${s <= full ? "text-yellow-400" : "text-white/15"}`}>★</span>
                          ))}
                        </div>
                        <p className="text-white/40 text-xs">
                          {comments.length} review{comments.length !== 1 ? "s" : ""}
                        </p>
                      </div>
                    </>
                  )
                })() : (
                  <p className="text-white/30 text-sm">No reviews yet</p>
                )}
              </div>
            </div>
          </div>

        </div>
      </div>
    </div>
  )
}
