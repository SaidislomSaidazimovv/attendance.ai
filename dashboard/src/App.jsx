import { useState, useEffect } from 'react'
import Dashboard from './Dashboard.jsx'
import Enrollment from './Enrollment.jsx'
import Scanner from './Scanner.jsx'
import AtRisk from './AtRisk.jsx'
import Sportchilar from './Sportchilar.jsx'
import Guruhlar from './Guruhlar.jsx'

// Bo'sh — backend dashboard'ni o'zi beradi (bitta servis, bir xil origin).
// Shunda ngrok linki ham, localhost ham bir xil ishlaydi.
const API_BASE = ''
const MUASSASA = 'Yulduz sport maktabi'

const NAV = [
  { id: 'dashboard', label: 'Bosh sahifa' },
  { id: 'scanner', label: 'Skaner' },
  { id: 'sportchilar', label: 'Sportchilar' },
  { id: 'guruhlar', label: 'Guruhlar' },
  { id: 'atrisk', label: 'Xavf tahlili' },
  { id: 'enroll', label: "Qo'shish" },
]

export default function App() {
  const [view, setView] = useState('dashboard')
  const [online, setOnline] = useState(true)

  // Backend bilan aloqani davriy tekshiramiz
  useEffect(() => {
    let active = true
    const ping = async () => {
      try {
        const res = await fetch(`${API_BASE}/api/health`)
        if (active) setOnline(res.ok)
      } catch {
        if (active) setOnline(false)
      }
    }
    ping()
    const t = setInterval(ping, 5000)
    return () => {
      active = false
      clearInterval(t)
    }
  }, [])

  const d = new Date()
  const sana = `${String(d.getDate()).padStart(2, '0')}.`
    + `${String(d.getMonth() + 1).padStart(2, '0')}.${d.getFullYear()}`

  return (
    <div className="min-h-screen bg-slate-50 text-slate-800">
      {/* ===== Sarlavha ===== */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-20">
        <div className="max-w-6xl mx-auto px-6 py-3 flex flex-wrap
                        items-center gap-x-5 gap-y-3">
          {/* Brend */}
          <div className="flex items-center gap-3 shrink-0">
            <div className="w-10 h-10 rounded-xl bg-blue-600 flex items-center
                            justify-center shadow-sm shadow-blue-600/30">
              <svg viewBox="0 0 24 24" className="w-5 h-5 text-white" fill="none"
                   stroke="currentColor" strokeWidth="2.2"
                   strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
                <path d="M9 12l2 2 4-4" />
              </svg>
            </div>
            <div className="leading-tight">
              <div className="font-bold text-slate-900 text-[15px]">Ishonch</div>
              <div className="text-slate-400 text-xs">{MUASSASA}</div>
            </div>
          </div>

          {/* Navigatsiya */}
          <nav className="flex flex-wrap items-center gap-1">
            {NAV.map((n) => (
              <button
                key={n.id}
                onClick={() => setView(n.id)}
                className={`px-3.5 py-2 rounded-lg text-sm font-medium
                            transition whitespace-nowrap ${
                              view === n.id
                                ? 'bg-blue-600 text-white shadow-sm shadow-blue-600/30'
                                : 'text-slate-600 hover:bg-slate-100'
                            }`}
              >
                {n.label}
              </button>
            ))}
          </nav>

          {/* O'ng — sana + aloqa holati */}
          <div className="ml-auto flex items-center gap-3 shrink-0">
            <span className="text-slate-400 text-sm hidden lg:block">{sana}</span>
            <span
              className={`flex items-center gap-2 text-xs font-semibold px-3 py-1.5
                          rounded-full whitespace-nowrap ${
                            online
                              ? 'text-green-700 bg-green-50'
                              : 'text-red-700 bg-red-50'
                          }`}
            >
              <span className="relative flex w-2 h-2">
                {online && (
                  <span className="absolute inline-flex w-full h-full rounded-full
                                   bg-green-400 opacity-75 animate-ping" />
                )}
                <span
                  className={`relative inline-flex w-2 h-2 rounded-full ${
                    online ? 'bg-green-500' : 'bg-red-500'
                  }`}
                />
              </span>
              {online ? 'Ulangan' : 'Aloqa uzildi'}
            </span>
          </div>
        </div>
      </header>

      {/* ===== Asosiy maydon ===== */}
      <main className="max-w-6xl mx-auto px-6 py-8">
        {view === 'dashboard' && <Dashboard apiBase={API_BASE} />}
        {view === 'scanner' && <Scanner apiBase={API_BASE} />}
        {view === 'sportchilar' && <Sportchilar apiBase={API_BASE} />}
        {view === 'guruhlar' && <Guruhlar apiBase={API_BASE} />}
        {view === 'atrisk' && <AtRisk apiBase={API_BASE} />}
        {view === 'enroll' && <Enrollment apiBase={API_BASE} />}
      </main>

      <footer className="max-w-6xl mx-auto px-6 pb-8 text-center">
        <p className="text-slate-400 text-xs">
          Ishonch · Sport maktablari uchun AI davomat tizimi
        </p>
      </footer>
    </div>
  )
}
