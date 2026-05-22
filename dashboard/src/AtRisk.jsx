import { useState, useEffect } from 'react'

// Xavf darajasiga qarab ranglar
const DARAJA = {
  kritik: { bg: 'bg-red-50', bd: 'border-red-200', tx: 'text-red-600',
            bar: 'bg-red-500', chip: 'bg-red-100 text-red-700',
            yorliq: 'Kritik' },
  xavfli: { bg: 'bg-amber-50', bd: 'border-amber-200', tx: 'text-amber-600',
            bar: 'bg-amber-500', chip: 'bg-amber-100 text-amber-700',
            yorliq: 'Xavfli' },
  barqaror: { bg: 'bg-green-50', bd: 'border-green-200', tx: 'text-green-600',
              bar: 'bg-green-500', chip: 'bg-green-100 text-green-700',
              yorliq: 'Barqaror' },
}

function RiskRow({ r }) {
  const d = DARAJA[r.daraja] || DARAJA.barqaror
  return (
    <div className="px-5 py-4 flex items-start gap-4">
      <span className={`w-10 h-10 shrink-0 rounded-full flex items-center
                        justify-center font-semibold ${d.chip}`}>
        {r.ism.charAt(0).toUpperCase()}
      </span>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <span className="font-semibold text-slate-800">{r.ism}</span>
          <span className="text-slate-400 text-xs">{r.guruh}</span>
          <span className={`ml-auto text-xs font-semibold px-2.5 py-1
                            rounded-full ${d.chip}`}>
            {d.yorliq} · {r.skor}
          </span>
        </div>
        {/* xavf bari */}
        <div className="mt-2 h-2 bg-slate-100 rounded-full overflow-hidden">
          <div className={`h-full rounded-full ${d.bar}`}
               style={{ width: `${r.skor}%` }} />
        </div>
        {/* sabablar */}
        {r.sabablar && r.sabablar.length > 0 && (
          <div className="mt-2 flex flex-wrap gap-1.5">
            {r.sabablar.map((s, i) => (
              <span key={i} className="text-xs text-slate-500 bg-slate-100
                                       px-2 py-0.5 rounded">
                {s}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

export default function AtRisk({ apiBase }) {
  const [royxat, setRoyxat] = useState([])

  useEffect(() => {
    let active = true
    const load = async () => {
      try {
        const res = await fetch(`${apiBase}/api/at-risk`)
        const j = await res.json()
        if (active) setRoyxat(j)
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

  const kritik = royxat.filter((r) => r.daraja === 'kritik')
  const xavfli = royxat.filter((r) => r.daraja === 'xavfli')
  const barqaror = royxat.filter((r) => r.daraja === 'barqaror')
  const xavfRoyxat = [...kritik, ...xavfli]

  return (
    <>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">Xavf tahlili</h1>
        <p className="text-slate-500 text-sm mt-0.5">
          Ketib qolish xavfi ostidagi sportchilar — AI bashorati va sabablari
        </p>
      </div>

      {/* Umumiy holat */}
      <div className="grid grid-cols-3 gap-4 mb-6">
        {[
          ['kritik', kritik.length, '🔴', 'Kritik xavf'],
          ['xavfli', xavfli.length, '🟠', 'Xavf ostida'],
          ['barqaror', barqaror.length, '🟢', 'Barqaror'],
        ].map(([key, son, icon, label]) => {
          const d = DARAJA[key]
          return (
            <div key={key}
                 className={`rounded-2xl border ${d.bd} ${d.bg} p-5`}>
              <div className="text-2xl">{icon}</div>
              <div className={`text-4xl font-bold mt-2 ${d.tx}`}>{son}</div>
              <div className="text-slate-500 text-sm mt-0.5">{label}</div>
            </div>
          )
        })}
      </div>

      {/* Xavf ostidagilar ro'yxati */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm">
        <div className="px-5 py-4 border-b border-slate-100 flex items-center">
          <h2 className="font-semibold text-slate-900">
            Xavf ostidagi sportchilar
          </h2>
          <span className="ml-auto text-slate-400 text-sm">
            {xavfRoyxat.length} ta
          </span>
        </div>
        {xavfRoyxat.length === 0 ? (
          <div className="px-6 py-16 text-center">
            <div className="text-4xl mb-2">✅</div>
            <div className="text-slate-400">
              Xavf ostida sportchi yo'q — davomat barqaror
            </div>
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {xavfRoyxat.map((r) => <RiskRow key={r.id} r={r} />)}
          </div>
        )}
      </div>

      <p className="text-slate-400 text-xs mt-5 text-center">
        AI har bir sportchining davomat naqshini tahlil qiladi —
        ketma-ket qoldirishlar, trend va faollik asosida
      </p>
    </>
  )
}
