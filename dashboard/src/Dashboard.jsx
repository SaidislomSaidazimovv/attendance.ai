import { useState, useEffect } from 'react'

// Rang sxemalari — dizayn tizimi (UI-REJA 5-qism)
const RANG = {
  green: { chip: 'bg-green-50 text-green-600', num: 'text-green-600' },
  red: { chip: 'bg-red-50 text-red-600', num: 'text-red-600' },
  blue: { chip: 'bg-blue-50 text-blue-600', num: 'text-blue-600' },
  slate: { chip: 'bg-slate-100 text-slate-600', num: 'text-slate-900' },
}

function StatCard({ emoji, label, value, accent, bar }) {
  const r = RANG[accent]
  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5">
      <span className={`w-11 h-11 rounded-xl flex items-center justify-center
                        text-xl ${r.chip}`}>
        {emoji}
      </span>
      <div className={`text-4xl font-bold mt-4 ${r.num}`}>{value}</div>
      <div className="text-slate-500 text-sm mt-1">{label}</div>
      {bar !== undefined && (
        <div className="mt-3 h-2 bg-slate-100 rounded-full overflow-hidden">
          <div
            className="h-full bg-blue-500 rounded-full transition-all duration-500"
            style={{ width: `${bar}%` }}
          />
        </div>
      )}
    </div>
  )
}

export default function Dashboard({ apiBase }) {
  const [data, setData] = useState(null)

  useEffect(() => {
    let active = true
    const load = async () => {
      try {
        const res = await fetch(`${apiBase}/api/dashboard`)
        const json = await res.json()
        if (active) setData(json)
      } catch {
        /* aloqa holati App header'da ko'rsatiladi */
      }
    }
    load()
    const timer = setInterval(load, 3000) // har 3 soniyada yangilanadi
    return () => {
      active = false
      clearInterval(timer)
    }
  }, [apiBase])

  const keldi = data?.keldi ?? 0
  const kelmadi = data?.kelmadi ?? 0
  const jami = data?.jami_bolalar ?? 0
  const foiz = jami > 0 ? Math.round((keldi / jami) * 100) : 0
  const oqim = data?.jonli_oqim ?? []

  return (
    <>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">Bosh sahifa</h1>
        <p className="text-slate-500 text-sm mt-0.5">
          Bugungi davomat holati — jonli yangilanadi
        </p>
      </div>

      {/* Statistika kartalari */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <StatCard emoji="✅" label="Bugun keldi" value={keldi} accent="green" />
        <StatCard emoji="🏠" label="Kelmadi" value={kelmadi} accent="red" />
        <StatCard emoji="👥" label="Jami bolalar" value={jami} accent="blue" />
        <StatCard emoji="📈" label="Davomat foizi" value={`${foiz}%`}
                  accent="slate" bar={foiz} />
      </div>

      {/* Jonli oqim */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm">
        <div className="px-5 py-4 border-b border-slate-100 flex items-center gap-2">
          <span className="relative flex w-2.5 h-2.5">
            <span className="absolute inline-flex w-full h-full rounded-full
                             bg-red-400 opacity-75 animate-ping" />
            <span className="relative inline-flex w-2.5 h-2.5 rounded-full
                             bg-red-500" />
          </span>
          <h2 className="font-semibold text-slate-900">Jonli oqim</h2>
          <span className="ml-auto text-slate-400 text-sm">
            {oqim.length} ta yozuv
          </span>
        </div>

        {oqim.length === 0 ? (
          <div className="px-6 py-16 text-center">
            <div className="text-4xl mb-2">🕊️</div>
            <div className="text-slate-400">Hozircha hech kim kelmagan</div>
            <div className="text-slate-300 text-sm mt-1">
              Skaner orqali bola tanilganda shu yerda paydo bo'ladi
            </div>
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {oqim.map((row, i) => {
              const kirdi = row.holat !== 'CHIQDI'
              return (
                <div key={i} className="px-5 py-3 flex items-center gap-3">
                  <span
                    className={`w-9 h-9 rounded-full flex items-center justify-center
                                text-sm font-semibold ${
                                  kirdi
                                    ? 'bg-green-50 text-green-600'
                                    : 'bg-blue-50 text-blue-600'
                                }`}
                  >
                    {row.ism.charAt(0).toUpperCase()}
                  </span>
                  <div className="min-w-0">
                    <div className="font-medium text-slate-800 truncate">
                      {row.ism}
                    </div>
                    <div className="text-slate-400 text-xs">{row.vaqt}</div>
                  </div>
                  <span
                    className={`ml-auto text-xs font-semibold px-2.5 py-1
                                rounded-full ${
                                  kirdi
                                    ? 'text-green-700 bg-green-50'
                                    : 'text-blue-700 bg-blue-50'
                                }`}
                  >
                    {kirdi ? '↓ KIRDI' : '↑ CHIQDI'}
                  </span>
                </div>
              )
            })}
          </div>
        )}
      </div>

      <p className="text-slate-400 text-xs mt-5 text-center">
        Ma'lumotlar har 3 soniyada avtomatik yangilanadi
      </p>
    </>
  )
}
