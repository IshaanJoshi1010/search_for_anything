import { useState, useEffect, useRef } from 'react'
import { onAuthStateChanged, signInWithPopup, signOut, User } from 'firebase/auth'
import { auth, googleProvider } from './firebase'
import { MemoryResult, StatsResponse } from './types'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8765'

async function apiFetch(path: string, user: User, options: RequestInit = {}) {
  const token = await user.getIdToken()
  return fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
      ...(options.headers ?? {}),
    },
  })
}

const FILE_ICONS: Record<string, string> = {
  '.pdf': '📄', '.txt': '📝', '.md': '📝',
  '.png': '🖼️', '.jpg': '🖼️', '.jpeg': '🖼️', '.gif': '🖼️',
  '.mp4': '🎬', '.mov': '🎬',
  '.mp3': '🎵', '.m4a': '🎵', '.wav': '🎵',
}
const fileIcon = (ext: string) => FILE_ICONS[ext] ?? '📁'
const formatBytes = (b: number) => b < 1024 ? `${b} B` : b < 1048576 ? `${(b/1024).toFixed(1)} KB` : `${(b/1048576).toFixed(1)} MB`
const formatDate = (iso: string) => iso ? new Date(iso).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) : ''
const simColor = (s: number) => s >= 0.8 ? 'text-emerald-400' : s >= 0.6 ? 'text-yellow-400' : 'text-gray-400'

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false)
  return (
    <button
      onClick={() => { navigator.clipboard.writeText(text); setCopied(true); setTimeout(() => setCopied(false), 2000) }}
      className="text-xs text-gray-500 hover:text-white transition px-2 py-1 rounded bg-gray-800 flex-shrink-0"
    >
      {copied ? '✓' : 'Copy'}
    </button>
  )
}

function CodeBlock({ children }: { children: string }) {
  return (
    <div className="relative mt-2 group">
      <pre className="bg-gray-950 border border-gray-800 rounded-lg p-3 text-xs text-gray-300 overflow-x-auto">{children}</pre>
      <div className="absolute right-2 top-2"><CopyButton text={children} /></div>
    </div>
  )
}

function Step({ n, done, title, children }: { n: number; done: boolean; title: string; children?: React.ReactNode }) {
  return (
    <div className={`rounded-xl border p-5 transition-colors ${done ? 'border-emerald-500/30 bg-emerald-500/5' : 'border-gray-800 bg-gray-900/50'}`}>
      <div className="flex items-start gap-4">
        <div className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold flex-shrink-0 mt-0.5 ${done ? 'bg-emerald-500 text-white' : 'bg-gray-800 text-gray-400'}`}>
          {done ? '✓' : n}
        </div>
        <div className="flex-1 min-w-0">
          <p className={`font-semibold ${done ? 'text-emerald-400' : 'text-white'}`}>{title}</p>
          {!done && children && <div className="mt-2 text-sm text-gray-400 space-y-2">{children}</div>}
        </div>
      </div>
    </div>
  )
}

function ResultCard({ result, onDelete }: { result: MemoryResult; onDelete: () => void }) {
  return (
    <div className="bg-gray-900/80 border border-gray-800 rounded-xl p-4 hover:border-gray-600 transition-colors group">
      <div className="flex items-start gap-3">
        <span className="text-2xl flex-shrink-0 mt-0.5">{fileIcon(result.file_type)}</span>
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between gap-2">
            <p className="font-medium text-white truncate">{result.file_name}</p>
            <div className="flex items-center gap-2 flex-shrink-0">
              <span className={`text-sm font-mono font-semibold ${simColor(result.similarity)}`}>
                {Math.round(result.similarity * 100)}%
              </span>
              <button
                onClick={onDelete}
                className="opacity-0 group-hover:opacity-100 text-gray-600 hover:text-red-400 transition-all text-sm"
                title="Remove from index"
              >✕</button>
            </div>
          </div>
          <p className="text-xs text-gray-600 truncate mt-0.5">{result.file_path}</p>
          {result.snippet && <p className="text-gray-400 text-sm mt-2 line-clamp-2 leading-relaxed">{result.snippet}</p>}
          <div className="flex gap-3 mt-2 text-xs text-gray-600">
            <span>{formatDate(result.created_at)}</span>
            <span>·</span>
            <span>{formatBytes(result.file_size)}</span>
            <span>·</span>
            <span className="uppercase">{result.file_type.replace('.', '')}</span>
          </div>
        </div>
      </div>
    </div>
  )
}

function SignInPage() {
  const [loading, setLoading] = useState(false)
  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-gray-950 px-4">
      <div className="text-center max-w-md w-full">
        <div className="text-6xl mb-6">🔍</div>
        <h1 className="text-4xl font-bold text-white mb-3">Search Memory</h1>
        <p className="text-gray-400 text-lg mb-10 leading-relaxed">
          AI-powered semantic search across all your files — images, videos, audio, PDFs, and documents.
        </p>
        <button
          onClick={async () => { setLoading(true); try { await signInWithPopup(auth, googleProvider) } catch { setLoading(false) } }}
          disabled={loading}
          className="flex items-center gap-3 mx-auto bg-white text-gray-900 font-semibold px-6 py-3 rounded-xl hover:bg-gray-100 transition-colors disabled:opacity-50 shadow-lg"
        >
          <svg className="w-5 h-5" viewBox="0 0 24 24">
            <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
            <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
            <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/>
            <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
          </svg>
          {loading ? 'Signing in…' : 'Continue with Google'}
        </button>
      </div>
    </div>
  )
}

function Dashboard({ user }: { user: User }) {
  const [stats, setStats] = useState<StatsResponse | null>(null)
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<MemoryResult[]>([])
  const [searching, setSearching] = useState(false)
  const [searchError, setSearchError] = useState('')
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  useEffect(() => {
    apiFetch('/stats', user).then(r => r.json()).then(setStats).catch(() => {})
  }, [user])

  useEffect(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current)
    if (query.trim().length < 2) { setResults([]); setSearching(false); return }
    setSearching(true)
    setSearchError('')
    debounceRef.current = setTimeout(async () => {
      try {
        const r = await apiFetch(`/search?q=${encodeURIComponent(query)}&limit=20`, user)
        if (!r.ok) throw new Error(`HTTP ${r.status}`)
        const data = await r.json()
        setResults(data.results ?? [])
      } catch {
        setSearchError('Search failed — is the backend running?')
        setResults([])
      } finally {
        setSearching(false)
      }
    }, 350)
  }, [query, user])

  const handleDelete = async (result: MemoryResult) => {
    try {
      await apiFetch(`/memory/${result.id}`, user, { method: 'DELETE' })
      setResults(prev => prev.filter(r => r.id !== result.id))
      if (stats) setStats({ ...stats, total_memories: Math.max(0, stats.total_memories - 1) })
    } catch { /* ignore */ }
  }

  const indexed = stats?.total_memories ?? 0
  const isSearching = query.trim().length >= 2

  return (
    <div className="min-h-screen bg-gray-950">
      <header className="border-b border-gray-800/60 px-6 py-4 backdrop-blur-sm sticky top-0 bg-gray-950/90 z-10">
        <div className="max-w-3xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-lg">🔍</span>
            <span className="font-semibold text-white">Search Memory</span>
          </div>
          <div className="flex items-center gap-4">
            {stats && <span className="text-sm text-gray-500 tabular-nums">{indexed.toLocaleString()} memories</span>}
            <div className="flex items-center gap-2">
              {user.photoURL && <img src={user.photoURL} alt="" className="w-7 h-7 rounded-full" />}
              <button onClick={() => signOut(auth)} className="text-sm text-gray-500 hover:text-white transition-colors">
                Sign out
              </button>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-3xl mx-auto px-6 py-8">
        {/* Search */}
        <div className="relative mb-8">
          <span className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500 text-xl pointer-events-none">🔍</span>
          <input
            type="text"
            value={query}
            onChange={e => setQuery(e.target.value)}
            placeholder="Search — try 'beach sunset', 'tax return', 'meeting notes'…"
            className="w-full bg-gray-900 border border-gray-700 rounded-2xl pl-12 pr-12 py-4 text-white placeholder-gray-600 text-base focus:outline-none focus:border-indigo-500/70 focus:ring-1 focus:ring-indigo-500/30 transition-all"
            autoFocus
          />
          {searching && (
            <div className="absolute right-4 top-1/2 -translate-y-1/2 w-5 h-5 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin" />
          )}
        </div>

        {/* Results */}
        {isSearching ? (
          searchError ? (
            <div className="text-red-400 text-sm bg-red-500/10 border border-red-500/20 rounded-xl p-4">{searchError}</div>
          ) : results.length === 0 && !searching ? (
            <div className="text-center text-gray-600 py-16">
              <p className="text-4xl mb-3">🤷</p>
              <p>No memories match "{query}"</p>
            </div>
          ) : (
            <div className="space-y-3">
              {results.map(r => <ResultCard key={r.id} result={r} onDelete={() => handleDelete(r)} />)}
            </div>
          )
        ) : (
          /* Onboarding */
          <div className="space-y-3">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-base font-semibold text-gray-300">Getting started</h2>
              {indexed > 0 && <span className="text-sm text-emerald-400">{indexed.toLocaleString()} files indexed ✓</span>}
            </div>

            <Step n={1} done title="Sign in with Google" />

            <Step n={2} done={indexed > 0} title="Install & start the local agent">
              <p>Clone the repo and run setup:</p>
              <CodeBlock>{`git clone https://github.com/yourusername/search_for_anything\ncd search_for_anything\nbash setup.sh`}</CodeBlock>
              <p className="mt-1">Add your UID to <span className="text-indigo-400 font-mono">.env</span>:</p>
              <div className="flex items-center gap-2 mt-1">
                <code className="text-xs text-indigo-400 bg-gray-950 border border-gray-800 px-3 py-2 rounded-lg flex-1 truncate">FIREBASE_UID={user.uid}</code>
                <CopyButton text={`FIREBASE_UID=${user.uid}`} />
              </div>
              <p className="mt-1">Then start:</p>
              <CodeBlock>{`bash launch.sh`}</CodeBlock>
            </Step>

            <Step n={3} done={indexed > 0} title="Index your existing files">
              <p>Run the backfill to embed files you already have:</p>
              <CodeBlock>{`python scripts/backfill.py --dirs ~/Downloads ~/Documents ~/Desktop`}</CodeBlock>
              <p className="text-gray-500">~$0.10 per 5,000 files. New files are indexed automatically.</p>
            </Step>

            <Step n={4} done={indexed > 0} title="Search!">
              <p>Type anything in the search bar above.</p>
            </Step>

            {indexed > 0 && (
              <div className="mt-6 bg-indigo-500/10 border border-indigo-500/20 rounded-xl p-5 text-center">
                <p className="text-xl mb-1">🎉</p>
                <p className="text-white font-semibold">You're all set!</p>
                <p className="text-gray-400 text-sm mt-1">Type anything in the search bar to find your files.</p>
              </div>
            )}

            {/* Stats breakdown */}
            {stats && stats.total_memories > 0 && Object.keys(stats.by_type).length > 0 && (
              <div className="border border-gray-800 rounded-xl p-4 mt-2">
                <p className="text-xs text-gray-500 mb-3 font-medium uppercase tracking-wide">Indexed by type</p>
                <div className="grid grid-cols-3 gap-2">
                  {Object.entries(stats.by_type).sort((a, b) => b[1] - a[1]).map(([ext, count]) => (
                    <div key={ext} className="flex items-center gap-2">
                      <span>{fileIcon(ext)}</span>
                      <span className="text-xs text-gray-400">{ext}</span>
                      <span className="text-xs text-gray-600 ml-auto tabular-nums">{count}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  )
}

export default function App() {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => onAuthStateChanged(auth, u => { setUser(u); setLoading(false) }), [])

  if (loading) return (
    <div className="min-h-screen bg-gray-950 flex items-center justify-center">
      <div className="w-8 h-8 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin" />
    </div>
  )

  return user ? <Dashboard user={user} /> : <SignInPage />
}
