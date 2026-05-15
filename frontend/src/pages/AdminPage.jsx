import { useEffect, useState } from "react"
import { useNavigate } from "react-router-dom"
import { useAuth } from "../context/AuthContext"
import {
  getStats, getUsers, deleteUser, updateUser,
  getMovies, deleteMovie,
  trainModel, getTrainingStatus,
} from "../services/api"
import Navbar from "../components/Navbar"

// ── Stat card ─────────────────────────────────────────────────────────────────
function StatCard({ label, value, color = "text-white" }) {
  const display = value == null ? "—" : typeof value === "number" ? value.toLocaleString() : value
  return (
    <div className="bg-white/5 border border-white/10 rounded-2xl px-6 py-5 flex flex-col gap-1">
      <span className="text-white/40 text-xs uppercase tracking-widest">{label}</span>
      <span className={`text-3xl font-black ${color}`}>{display}</span>
    </div>
  )
}

// ── Section wrapper ───────────────────────────────────────────────────────────
function Section({ title, children }) {
  return (
    <div className="bg-white/3 border border-white/8 rounded-2xl overflow-hidden">
      <div className="px-6 py-4 border-b border-white/8 bg-white/3">
        <h2 className="text-white font-semibold text-sm uppercase tracking-wider">{title}</h2>
      </div>
      <div className="overflow-x-auto">{children}</div>
    </div>
  )
}

const TABS = ["Overview", "Users", "Movies", "ML Training"]

export default function AdminPage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [tab, setTab] = useState("Overview")

  // data
  const [stats,          setStats]          = useState(null)
  const [users,          setUsers]          = useState([])
  const [movies,         setMovies]         = useState([])
  const [trainingStatus, setTrainingStatus] = useState(null)
  const [loadingUsers,   setLoadingUsers]   = useState(false)
  const [loadingMovies,  setLoadingMovies]  = useState(false)
  const [training,       setTraining]       = useState(false)
  const [trainMsg,       setTrainMsg]       = useState("")

  // Guard: redirect non-admins
  useEffect(() => {
    if (user && !user.is_admin) navigate("/movies", { replace: true })
  }, [user, navigate])

  // Load data per tab
  useEffect(() => {
    if (tab === "Overview") {
      getStats().then(setStats).catch(() => {})
      getTrainingStatus().then(setTrainingStatus).catch(() => {})
    }
    if (tab === "Users") {
      setLoadingUsers(true)
      getUsers().then(setUsers).finally(() => setLoadingUsers(false))
    }
    if (tab === "Movies") {
      setLoadingMovies(true)
      getMovies("").then(setMovies).finally(() => setLoadingMovies(false))
    }
    if (tab === "ML Training") {
      getTrainingStatus().then(setTrainingStatus).catch(() => {})
    }
  }, [tab])

  const handleDeleteUser = async (u) => {
    if (!window.confirm(`Delete user "${u.username}"?`)) return
    await deleteUser(u.id)
    setUsers(prev => prev.filter(x => x.id !== u.id))
  }

  const handleToggleAdmin = async (u) => {
    const updated = await updateUser(u.id, { is_admin: !u.is_admin })
    setUsers(prev => prev.map(x => x.id === u.id ? { ...x, ...updated } : x))
  }

  const handleDeleteMovie = async (m) => {
    if (!window.confirm(`Delete "${m.title}"?`)) return
    await deleteMovie(m.id)
    setMovies(prev => prev.filter(x => x.id !== m.id))
  }

  const handleTrain = async () => {
    setTraining(true)
    setTrainMsg("")
    try {
      const res = await trainModel()
      setTrainMsg(res.message || "Training started!")
      setTimeout(() => getTrainingStatus().then(setTrainingStatus).catch(() => {}), 2000)
    } catch (e) {
      setTrainMsg("Failed to start training.")
    }
    setTraining(false)
  }

  return (
    <div className="min-h-screen bg-[#0e0f13] text-white pb-20 sm:pb-0">
      <Navbar />

      <div className="max-w-7xl mx-auto px-4 sm:px-10 py-8">

        {/* Header */}
        <div className="mb-8">
          <h1 className="text-2xl sm:text-3xl font-black text-white">Admin Dashboard</h1>
          <p className="text-white/40 text-sm mt-1">Manage users, movies, and the recommendation engine</p>
        </div>

        {/* Tabs */}
        <div className="flex gap-1 mb-8 bg-white/5 rounded-xl p-1 w-fit">
          {TABS.map(t => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`px-4 py-2 rounded-lg text-sm font-semibold transition-all cursor-pointer ${
                tab === t ? "bg-[#890202] text-white" : "text-white/50 hover:text-white"
              }`}
            >{t}</button>
          ))}
        </div>

        {/* ── OVERVIEW ── */}
        {tab === "Overview" && (
          <div className="flex flex-col gap-8">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <StatCard label="Total Users"   value={stats?.users}         color="text-blue-400" />
              <StatCard label="Active Users"  value={stats?.active_users}  color="text-cyan-400" />
              <StatCard label="Total Movies"  value={stats?.movies}        color="text-yellow-400" />
              <StatCard label="Admins"        value={stats?.admins}        color="text-[#ff6b6b]" />
              <StatCard label="Reviews"       value={stats?.interactions}  color="text-pink-400" />
              <StatCard label="Genres"        value={stats?.genres}        color="text-purple-400" />
              <StatCard label="Directors"     value={stats?.directors}     color="text-orange-400" />
              <StatCard label="ML Status"     value={trainingStatus?.status || "—"} color="text-green-400" />
            </div>

            {trainingStatus && (
              <Section title="Last Training Run">
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 p-6">
                  <div><p className="text-white/40 text-xs mb-1">Status</p><p className="text-white font-semibold">{trainingStatus.status}</p></div>
                  <div><p className="text-white/40 text-xs mb-1">Users Vectorized</p><p className="text-white font-semibold">{trainingStatus.user_vector_count}</p></div>
                  <div><p className="text-white/40 text-xs mb-1">Movies Vectorized</p><p className="text-white font-semibold">{trainingStatus.movie_vector_count}</p></div>
                  <div><p className="text-white/40 text-xs mb-1">Interactions Used</p><p className="text-white font-semibold">{trainingStatus.interaction_count}</p></div>
                  {trainingStatus.started_at && <div><p className="text-white/40 text-xs mb-1">Started</p><p className="text-white font-semibold">{new Date(trainingStatus.started_at).toLocaleString()}</p></div>}
                  {trainingStatus.finished_at && <div><p className="text-white/40 text-xs mb-1">Finished</p><p className="text-white font-semibold">{new Date(trainingStatus.finished_at).toLocaleString()}</p></div>}
                </div>
              </Section>
            )}
          </div>
        )}

        {/* ── USERS ── */}
        {tab === "Users" && (
          <Section title={`Users (${users.length})`}>
            {loadingUsers ? (
              <div className="p-8 text-white/40 text-sm text-center">Loading...</div>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-white/40 text-xs uppercase tracking-wider border-b border-white/8">
                    <th className="text-left px-6 py-3">ID</th>
                    <th className="text-left px-6 py-3">Username</th>
                    <th className="text-left px-6 py-3">Email</th>
                    <th className="text-left px-6 py-3">Role</th>
                    <th className="text-left px-6 py-3">Joined</th>
                    <th className="text-right px-6 py-3">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u, i) => (
                    <tr key={u.id} className={`border-b border-white/5 ${i % 2 === 0 ? "" : "bg-white/2"} hover:bg-white/5 transition`}>
                      <td className="px-6 py-3 text-white/40">{u.id}</td>
                      <td className="px-6 py-3 text-white font-medium">{u.username}</td>
                      <td className="px-6 py-3 text-white/60">{u.email}</td>
                      <td className="px-6 py-3">
                        <div className="flex gap-1.5 flex-wrap">
                          <span className={`text-xs font-bold px-2 py-0.5 rounded-full ${
                            u.is_admin
                              ? "bg-[#890202]/30 text-[#ff6b6b]"
                              : "bg-white/10 text-white/50"
                          }`}>
                            {u.is_admin ? "Admin" : "User"}
                          </span>
                          <span className={`text-xs font-bold px-2 py-0.5 rounded-full ${
                            u.is_active
                              ? "bg-green-500/15 text-green-400"
                              : "bg-red-500/15 text-red-400"
                          }`}>
                            {u.is_active ? "Active" : "Inactive"}
                          </span>
                        </div>
                      </td>
                      <td className="px-6 py-3 text-white/40">{new Date(u.created_at).toLocaleDateString()}</td>
                      <td className="px-6 py-3 text-right">
                        <div className="flex gap-2 justify-end">
                          {u.id !== user?.id && (
                            <button
                              onClick={() => handleToggleAdmin(u)}
                              className="text-xs text-white/40 hover:text-white border border-white/15 hover:border-white/40 px-2 py-1 rounded-lg transition cursor-pointer"
                            >
                              {u.is_admin ? "Remove Admin" : "Make Admin"}
                            </button>
                          )}
                          {u.id !== user?.id && (
                            <button
                              onClick={async () => {
                                const updated = await updateUser(u.id, { is_active: !u.is_active })
                                setUsers(prev => prev.map(x => x.id === u.id ? { ...x, ...updated } : x))
                              }}
                              className={`text-xs border px-2 py-1 rounded-lg transition cursor-pointer ${
                                u.is_active
                                  ? "text-yellow-400/70 hover:text-yellow-400 border-yellow-400/20 hover:border-yellow-400/50"
                                  : "text-green-400/70 hover:text-green-400 border-green-400/20 hover:border-green-400/50"
                              }`}
                            >
                              {u.is_active ? "Deactivate" : "Activate"}
                            </button>
                          )}
                          {u.id !== user?.id && (
                            <button
                              onClick={() => handleDeleteUser(u)}
                              className="text-xs text-red-400/60 hover:text-red-400 border border-red-400/20 hover:border-red-400/50 px-2 py-1 rounded-lg transition cursor-pointer"
                            >Delete</button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Section>
        )}

        {/* ── MOVIES ── */}
        {tab === "Movies" && (
          <Section title={`Movies (${movies.length})`}>
            {loadingMovies ? (
              <div className="p-8 text-white/40 text-sm text-center">Loading...</div>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-white/40 text-xs uppercase tracking-wider border-b border-white/8">
                    <th className="text-left px-6 py-3">ID</th>
                    <th className="text-left px-6 py-3">Title</th>
                    <th className="text-left px-6 py-3">Year</th>
                    <th className="text-left px-6 py-3">IMDb</th>
                    <th className="text-right px-6 py-3">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {movies.map((m, i) => (
                    <tr key={m.id} className={`border-b border-white/5 ${i % 2 === 0 ? "" : "bg-white/2"} hover:bg-white/5 transition`}>
                      <td className="px-6 py-3 text-white/40">{m.id}</td>
                      <td className="px-6 py-3">
                        <div className="flex items-center gap-3">
                          {m.poster && <img src={m.poster} alt="" className="w-8 h-11 object-cover rounded" />}
                          <span className="text-white font-medium">{m.title}</span>
                        </div>
                      </td>
                      <td className="px-6 py-3 text-white/50">{m.year}</td>
                      <td className="px-6 py-3 text-yellow-400 font-semibold">{m.rating || "—"}</td>
                      <td className="px-6 py-3 text-right">
                        <button
                          onClick={() => handleDeleteMovie(m)}
                          className="text-xs text-red-400/60 hover:text-red-400 border border-red-400/20 hover:border-red-400/50 px-2 py-1 rounded-lg transition cursor-pointer"
                        >Delete</button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Section>
        )}

        {/* ── ML TRAINING ── */}
        {tab === "ML Training" && (
          <div className="flex flex-col gap-6">
            <Section title="Recommendation Engine">
              <div className="p-6 flex flex-col gap-6">
                {trainingStatus ? (
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
                    <div><p className="text-white/40 text-xs mb-1">Status</p>
                      <span className={`text-sm font-bold ${trainingStatus.status === "completed" ? "text-green-400" : trainingStatus.status === "running" ? "text-yellow-400" : "text-white/60"}`}>
                        {trainingStatus.status}
                      </span>
                    </div>
                    <div><p className="text-white/40 text-xs mb-1">Users Vectorized</p><p className="text-white font-semibold">{trainingStatus.user_vector_count}</p></div>
                    <div><p className="text-white/40 text-xs mb-1">Movies Vectorized</p><p className="text-white font-semibold">{trainingStatus.movie_vector_count}</p></div>
                    <div><p className="text-white/40 text-xs mb-1">Interactions Used</p><p className="text-white font-semibold">{trainingStatus.interaction_count}</p></div>
                    {trainingStatus.started_at && <div><p className="text-white/40 text-xs mb-1">Started</p><p className="text-white/70 text-xs">{new Date(trainingStatus.started_at).toLocaleString()}</p></div>}
                    {trainingStatus.finished_at && <div><p className="text-white/40 text-xs mb-1">Finished</p><p className="text-white/70 text-xs">{new Date(trainingStatus.finished_at).toLocaleString()}</p></div>}
                    {trainingStatus.message && <div className="col-span-2 sm:col-span-3"><p className="text-white/40 text-xs mb-1">Message</p><p className="text-white/70 text-xs">{trainingStatus.message}</p></div>}
                  </div>
                ) : (
                  <p className="text-white/40 text-sm">No training data available yet.</p>
                )}

                <div className="flex items-center gap-4 pt-2 border-t border-white/8">
                  <button
                    onClick={handleTrain}
                    disabled={training}
                    className="flex items-center gap-2 px-6 py-2.5 rounded-xl text-sm font-semibold text-white transition-opacity disabled:opacity-50 cursor-pointer"
                    style={{ background: "#890202" }}
                  >
                    {training ? (
                      <><span className="w-3.5 h-3.5 border-2 border-white/30 border-t-white rounded-full animate-spin" />Training...</>
                    ) : "▶ Train Model"}
                  </button>
                  <button
                    onClick={() => getTrainingStatus().then(setTrainingStatus).catch(() => {})}
                    className="text-sm text-white/50 hover:text-white border border-white/15 px-4 py-2.5 rounded-xl transition cursor-pointer"
                  >↻ Refresh Status</button>
                  {trainMsg && <span className="text-sm text-green-400">{trainMsg}</span>}
                </div>
              </div>
            </Section>
          </div>
        )}

      </div>
    </div>
  )
}
