import axios from "axios"
import { mockMovies, mockRecommendations, mockUser, mockComments } from "./mockData"

const USE_MOCK = false // ← true = mock data, false = real backend

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://127.0.0.1:8000",
})

function saveTokens(access, refresh) {
  localStorage.setItem("token", access)
  localStorage.setItem("refresh_token", refresh)
}

function getTokenExpiry(token) {
  try {
    return JSON.parse(atob(token.split(".")[1])).exp * 1000
  } catch { return null }
}

let refreshPromise = null

async function refreshTokens() {
  if (refreshPromise) return refreshPromise
  refreshPromise = (async () => {
    const refresh = localStorage.getItem("refresh_token")
    if (!refresh) throw new Error("No refresh token")
    const res = await axios.post(
      `${api.defaults.baseURL}/auth/refresh`,
      { refresh_token: refresh }
    )
    saveTokens(res.data.access_token, res.data.refresh_token)
    return res.data.access_token
  })().finally(() => { refreshPromise = null })
  return refreshPromise
}

api.interceptors.request.use(async (config) => {
  const token = localStorage.getItem("token")
  if (token) {
    const expiry = getTokenExpiry(token)
    if (expiry && Date.now() > expiry - 60_000) {
      try {
        const newToken = await refreshTokens()
        config.headers.Authorization = `Bearer ${newToken}`
        return config
      } catch { /* fall through to use existing token */ }
    }
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true
      try {
        const newToken = await refreshTokens()
        original.headers.Authorization = `Bearer ${newToken}`
        return api(original)
      } catch {
        localStorage.removeItem("token")
        localStorage.removeItem("refresh_token")
        window.location.href = "/login"
      }
    }
    return Promise.reject(error)
  }
)

// Map backend MovieRead → frontend shape
function mapMovie(m) {
  const mins = m.duration || 0
  return {
    id: m.id,
    title: m.movie_title,
    year: m.year,
    genre: "",           // fetched separately via /movies/{id}/links/genres if needed
    rating: m.imdb_score || 0,
    duration: mins ? `${Math.floor(mins / 60)}h ${mins % 60}m` : "",
    director: "",
    writers: "",
    actors: "",
    language: "",
    country: "",
    plot: m.plot || "",
    poster: m.poster_url || null,
    imdb: m.imdb_score,
    rotten_tomatoes: m.rotten_tomatoes,
    metacritic: m.metacritic,
    rated: m.rated || "",
    released: m.released || "",
    box_office: m.box_office || "",
    cast: [],
    sentiment: null,    // computed from interactions
  }
}

// Map backend InteractionRead → frontend comment shape (username resolved separately)
function mapInteraction(i, usernameMap = {}) {
  const username = usernameMap[i.user_id] || `user_${i.user_id}`
  return {
    id: `${i.user_id}-${i.movie_id}`,
    user_id: i.user_id,
    movie_id: i.movie_id,
    user: username,
    avatar: username[0].toUpperCase(),
    text: i.review_body,
    title: i.review_title,
    rating: i.rating,
    sentiment: i.sentiment,
    date: new Date(i.created_at).toLocaleDateString(),
  }
}

// Derive sentiment label from numeric score (0–10 scale from backend)
export function sentimentLabel(score) {
  if (score === null || score === undefined) return null
  if (score >= 6)  return { label: "Positive", color: "text-green-400", bg: "bg-green-500/10 border-green-500/20" }
  if (score >= 2)  return { label: "Mixed",    color: "text-yellow-400", bg: "bg-yellow-500/10 border-yellow-500/20" }
  return               { label: "Negative",   color: "text-red-400",   bg: "bg-red-500/10 border-red-500/20" }
}

// ─── AUTH ────────────────────────────────────────────────────────────────────

export const login = async (username, password) => {
  if (USE_MOCK) {
    if (username === "liana" && password === "1234") return { token: "fake-jwt-token", user: mockUser }
    throw new Error("Invalid username or password")
  }
  const res = await api.post("/auth/login", { username, password })
  const { access_token, refresh_token } = res.data
  localStorage.setItem("refresh_token", refresh_token)
  const userRes = await api.get("/users/me", {
    headers: { Authorization: `Bearer ${access_token}` },
  })
  return { token: access_token, user: userRes.data }
}

export const register = async (username, email, password) => {
  if (USE_MOCK) return { token: "fake-jwt-token", user: { ...mockUser, username, email } }
  // Register returns UserRead (no token) → login afterwards
  await api.post("/auth/register", { username, email, password })
  return login(username, password)
}

// ─── MOVIES ──────────────────────────────────────────────────────────────────

export const getMovies = async (search = "") => {
  if (USE_MOCK) return mockMovies.filter(m => m.title.toLowerCase().includes(search.toLowerCase()))
  const res = await api.get("/movies/", { params: { limit: 100 } })
  const movies = res.data.map(mapMovie)
  if (search) return movies.filter(m => m.title.toLowerCase().includes(search.toLowerCase()))
  return movies
}

export const getMovieById = async (id) => {
  if (USE_MOCK) {
    const movie = mockMovies.find(m => m.id === Number(id))
    if (!movie) throw new Error("Movie not found")
    return movie
  }
  const res = await api.get(`/movies/${id}`)
  return mapMovie(res.data)
}

export const getTopRated = async () => {
  if (USE_MOCK) return [...mockMovies].sort((a, b) => b.rating - a.rating)
  const res = await api.get("/movies/", { params: { limit: 100 } })
  return res.data.map(mapMovie).sort((a, b) => (b.rating || 0) - (a.rating || 0))
}

export const getRecommendations = async () => {
  if (USE_MOCK) return mockRecommendations
  try {
    const res = await api.get("/recommendations/me")
    return res.data.map(r => mapMovie(r.movie))
  } catch {
    // Fall back to shuffled movies if recommendations not ready
    const res = await api.get("/movies/", { params: { limit: 100 } })
    return res.data.map(mapMovie).sort(() => Math.random() - 0.5).slice(0, 20)
  }
}

export const getSimilarMovies = async (movieId) => {
  if (USE_MOCK) {
    const movie = mockMovies.find(m => m.id === Number(movieId))
    if (!movie) return []
    return mockMovies.filter(m => m.id !== movie.id).slice(0, 8)
  }
  try {
    const res = await api.get(`/movies/${movieId}/similar`, { params: { limit: 10 } })
    return res.data.map(r => mapMovie(r.movie))
  } catch {
    const res = await api.get("/movies/", { params: { limit: 100 } })
    return res.data.map(mapMovie).filter(m => m.id !== Number(movieId)).slice(0, 10)
  }
}

export const deleteReview = async (movieId) => {
  await api.delete(`/interactions/${movieId}`)
}

export const updateReview = async (movieId, reviewText, rating) => {
  const res = await api.patch(`/interactions/${movieId}`, {
    rating: Number(rating),
    review_title: reviewText.slice(0, 50),
    review_body: reviewText,
  })
  return res.data
}

// Fetch named links for a movie: genres | directors | writers | actors | languages | countries
const LINK_SINGULAR = {
  genres: "genre", directors: "director", writers: "writer",
  actors: "actor", languages: "language", countries: "country",
}

export const getMovieLinks = async (movieId, linkName) => {
  if (USE_MOCK) return []
  try {
    const res = await api.get(`/movies/${movieId}/links/${linkName}`)
    const data = res.data
    if (!Array.isArray(data) || data.length === 0) return []

    // Each item is {movie_id: N, genre_id: M} — extract the entity ID
    const singular = LINK_SINGULAR[linkName] || linkName.replace(/s$/, "")
    const idKey = `${singular}_id`
    const ids = data.map(item => item[idKey]).filter(id => id != null)

    // Fetch names from /genres/1, /directors/2, etc. in parallel
    const names = await Promise.all(
      ids.map(id => api.get(`/${linkName}/${id}`).then(r => r.data.name).catch(() => null))
    )
    return names.filter(Boolean)
  } catch { return [] }
}

// ─── INTERACTIONS (reviews) ──────────────────────────────────────────────────

export const getComments = async (movieId) => {
  if (USE_MOCK) return mockComments[movieId] || []
  const res = await api.get("/interactions/", { params: { movie_id: movieId, limit: 100 } })
  const interactions = res.data
  if (interactions.length === 0) return []

  // Fetch usernames for all unique user IDs in parallel
  const uniqueIds = [...new Set(interactions.map(i => i.user_id))]
  const users = await Promise.all(
    uniqueIds.map(uid => api.get(`/users/${uid}`).then(r => r.data).catch(() => null))
  )
  const usernameMap = {}
  users.forEach(u => { if (u) usernameMap[u.id] = u.username })

  return interactions.map(i => mapInteraction(i, usernameMap))
}

export const submitReview = async (movieId, reviewText, rating) => {
  if (USE_MOCK) return { success: true, sentiment: 0.8 }
  const res = await api.post("/interactions/", {
    movie_id: Number(movieId),
    rating: Number(rating),
    review_title: reviewText.slice(0, 50),
    review_body: reviewText,
  })
  return res.data
}

// ─── STATUSES (watched / watchlist) ─────────────────────────────────────────

export const addStatus = async (movieId, status) => {
  // status: "watched" | "watchlist" | "favorite" | "disliked"
  if (USE_MOCK) return { success: true }
  await api.post("/statuses/", { movie_id: Number(movieId), status })
}

export const removeStatus = async (movieId, status) => {
  if (USE_MOCK) return { success: true }
  await api.delete(`/statuses/${movieId}/${status}`)
}

export const getStatuses = async () => {
  if (USE_MOCK) return []
  const res = await api.get("/statuses/", { params: { limit: 500 } })
  return res.data
}

// ─── ADMIN ───────────────────────────────────────────────────────────────────

export const getStats = async () => {
  const res = await api.get("/stats/counts")
  return res.data
}

export const getUsers = async () => {
  const res = await api.get("/users/", { params: { limit: 500 } })
  return res.data
}

export const deleteUser = async (userId) => {
  await api.delete(`/users/${userId}`)
}

export const updateUser = async (userId, data) => {
  const res = await api.patch(`/users/${userId}`, data)
  return res.data
}

export const deleteMovie = async (movieId) => {
  await api.delete(`/movies/${movieId}`)
}

export const trainModel = async () => {
  const res = await api.post("/recommendations/train")
  return res.data
}

export const getTrainingStatus = async () => {
  const res = await api.get("/recommendations/train/status")
  return res.data
}

// ─── ONBOARDING ──────────────────────────────────────────────────────────────

export const submitOnboarding = async (reviews) => {
  if (USE_MOCK) return { success: true }
  for (const r of reviews) {
    try {
      await api.post("/interactions/", {
        movie_id: Number(r.movieId),
        rating: Number(r.rating),
        review_title: r.text.slice(0, 50),
        review_body: r.text,
      })
    } catch { /* skip if movie id doesn't exist in backend */ }
  }
  return { success: true }
}
