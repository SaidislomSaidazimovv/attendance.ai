import { useState, useEffect } from 'react'

// Sport turiga qarab belgi
const SPORT_ICON = {
  Futbol: '⚽', Gimnastika: '🤸', Suzish: '🏊', Kurash: '🥋',
  Basketbol: '🏀', Tennis: '🎾',
}

export default function Guruhlar({ apiBase }) {
  const [guruhlar, setGuruhlar] = useState([])

  useEffect(() => {
    let active = true
    const load = async () => {
      try {
        const res = await fetch(`${apiBase}/api/guruhlar`)
        const j = await res.json()
        if (active) setGuruhlar(j)
      } catch {
        /* aloqa holati header'da */
      }
    }
    load()
    const t = setInterval(load, 10000)
    return () => {
      active = false
      clearInterval(t)
    }
  }, [apiBase])

  const jamiSportchi = guruhlar.reduce(
    (s, g) => s + (g.sportchilar_soni || 0), 0)

  return (
    <>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">Guruhlar</h1>
        <p className="text-slate-500 text-sm mt-0.5">
          Sport guruhlari, murabbiylar va mashg'ulot jadvali
        </p>
      </div>

      {guruhlar.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm
                        px-6 py-16 text-center">
          <div className="text-4xl mb-2">📋</div>
          <div className="text-slate-400">Hali guruh yaratilmagan</div>
          <div className="text-slate-300 text-sm mt-1">
            Sportchi qo'shilganda guruh avtomatik yaratiladi
          </div>
        </div>
      ) : (
        <>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {guruhlar.map((g) => (
              <div key={g.id}
                   className="bg-white rounded-2xl border border-slate-200
                              shadow-sm p-5">
                <div className="flex items-center gap-3">
                  <span className="w-11 h-11 rounded-xl bg-blue-50 flex
                                   items-center justify-center text-xl">
                    {SPORT_ICON[g.sport_turi] || '🏅'}
                  </span>
                  <div className="min-w-0">
                    <div className="font-semibold text-slate-900 truncate">
                      {g.nom}
                    </div>
                    <div className="text-slate-400 text-xs">
                      {g.sport_turi || 'Sport'}
                    </div>
                  </div>
                  <span className="ml-auto text-2xl font-bold text-blue-600">
                    {g.sportchilar_soni}
                  </span>
                </div>
                <div className="mt-4 pt-4 border-t border-slate-100 space-y-1.5">
                  <div className="flex items-center gap-2 text-sm">
                    <span className="text-slate-400">Murabbiy:</span>
                    <span className="text-slate-700 font-medium">
                      {g.murabbiy || "—"}
                    </span>
                  </div>
                  <div className="flex items-center gap-2 text-sm">
                    <span className="text-slate-400">Jadval:</span>
                    <span className="text-slate-700">{g.jadval || "—"}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
          <p className="text-slate-400 text-xs mt-5 text-center">
            Jami {guruhlar.length} ta guruh · {jamiSportchi} ta sportchi
          </p>
        </>
      )}
    </>
  )
}
