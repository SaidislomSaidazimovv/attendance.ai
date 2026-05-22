import { useState, useEffect, useCallback } from 'react'

// Rang sxemalari — dizayn tizimi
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

const OQIM_KORSAT = 8

export default function Dashboard({ apiBase }) {
  const [data, setData] = useState(null)
  const [insight, setInsight] = useState(null)
  const [insightYuk, setInsightYuk] = useState(false)
  const [hammaOqim, setHammaOqim] = useState(false)

  // Dashboard statistikasi — har 3 soniyada
  useEffect(() => {
    let active = true
    const load = async () => {
      try {
        const res = await fetch(`${apiBase}/api/dashboard`)
        const json = await res.json()
        if (active) setData(json)
      } catch {
        /* aloqa holati header'da */
      }
    }
    load()
    const timer = setInterval(load, 3000)
    return () => {
      active = false
      clearInterval(timer)
    }
  }, [apiBase])

  // AI Insights — bazani tahlil qilib, LLM xulosa beradi
  const insightYukla = useCallback(async () => {
    setInsightYuk(true)
    try {
      const res = await fetch(`${apiBase}/api/insights`)
      setInsight(await res.json())
    } catch {
      /* aloqa holati header'da */
    } finally {
      setInsightYuk(false)
    }
  }, [apiBase])

  useEffect(() => {
    insightYukla()
    const t = setInterval(insightYukla, 60000)
    return () => clearInterval(t)
  }, [insightYukla])

  const keldi = data?.keldi ?? 0
  const kelmadi = data?.kelmadi ?? 0
  const jami = data?.jami_sportchilar ?? 0
  const foiz = jami > 0 ? Math.round((keldi / jami) * 100) : 0
  const oqim = data?.jonli_oqim ?? []
  const oqimKor = hammaOqim ? oqim : oqim.slice(0, OQIM_KORSAT)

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
        <StatCard emoji="👥" label="Jami sportchilar" value={jami}
                  accent="blue" />
        <StatCard emoji="📈" label="Davomat foizi" value={`${foiz}%`}
                  accent="slate" bar={foiz} />
      </div>

      {/* AI Insights */}
      <div className="bg-white rounded-2xl border border-blue-200 shadow-sm
                      mb-6 overflow-hidden">
        <div className="px-5 py-3 bg-blue-50 border-b border-blue-100
                        flex items-center gap-2">
          <span className="text-lg">✨</span>
          <h2 className="font-semibold text-slate-900">AI Insights</h2>
          {insight && (
            <span
              className={`text-xs font-semibold px-2.5 py-1 rounded-full ${
                insight.manba === 'ai'
                  ? 'bg-blue-100 text-blue-700'
                  : 'bg-slate-100 text-slate-600'
              }`}
            >
              {insight.manba === 'ai' ? 'AI tahlili' : 'Avtomatik'}
            </span>
          )}
          <button
            onClick={insightYukla}
            disabled={insightYuk}
            title="Yangilash"
            className="ml-auto w-8 h-8 rounded-lg text-slate-400
                       hover:text-blue-600 hover:bg-blue-100 transition
                       disabled:opacity-40 text-lg leading-none"
          >
            <span className={insightYuk ? 'inline-block animate-spin' : ''}>
              ↻
            </span>
          </button>
        </div>
        <div className="px-5 py-4">
          {insight ? (
            <>
              <p className="text-slate-700 leading-relaxed">{insight.matn}</p>
              <div className="mt-3 flex items-center gap-2 flex-wrap">
                {insight.kritik_soni > 0 && (
                  <span className="text-xs font-semibold px-2.5 py-1
                                   rounded-full bg-red-100 text-red-700">
                    {insight.kritik_soni} kritik
                  </span>
                )}
                {insight.xavfli_soni > 0 && (
                  <span className="text-xs font-semibold px-2.5 py-1
                                   rounded-full bg-amber-100 text-amber-700">
                    {insight.xavfli_soni} xavfli
                  </span>
                )}
                <span className="ml-auto text-slate-400 text-xs">
                  Jonli ma'lumotlar bazasi tahlili asosida
                </span>
              </div>
            </>
          ) : (
            <p className="text-slate-400">
              {insightYuk
                ? "Ma'lumotlar bazasi tahlil qilinmoqda..."
                : 'Tahlil yuklanmoqda...'}
            </p>
          )}
        </div>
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
              Skaner orqali sportchi tanilganda shu yerda paydo bo'ladi
            </div>
          </div>
        ) : (
          <>
            <div className="divide-y divide-slate-100">
              {oqimKor.map((row, i) => {
                const kirdi = row.holat !== 'CHIQDI'
                return (
                  <div key={i} className="px-5 py-3 flex items-center gap-3">
                    <span
                      className={`w-9 h-9 rounded-full flex items-center
                                  justify-center text-sm font-semibold ${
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
            {oqim.length > OQIM_KORSAT && (
              <button
                onClick={() => setHammaOqim(!hammaOqim)}
                className="w-full py-3 text-sm font-medium text-blue-600
                           hover:bg-blue-50 border-t border-slate-100 transition"
              >
                {hammaOqim
                  ? "Kamroq ko'rsatish"
                  : `Ko'proq ko'rsatish (yana ${oqim.length - OQIM_KORSAT} ta)`}
              </button>
            )}
          </>
        )}
      </div>

      <p className="text-slate-400 text-xs mt-5 text-center">
        Ma'lumotlar har 3 soniyada avtomatik yangilanadi
      </p>
    </>
  )
}
