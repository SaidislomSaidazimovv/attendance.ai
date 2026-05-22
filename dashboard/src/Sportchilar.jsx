import { useState, useEffect, useCallback } from 'react'

// Xavf darajasi belgisi
const DARAJA = {
  kritik: { chip: 'bg-red-100 text-red-700', yorliq: 'Kritik' },
  xavfli: { chip: 'bg-amber-100 text-amber-700', yorliq: 'Xavfli' },
  barqaror: { chip: 'bg-green-100 text-green-700', yorliq: 'Barqaror' },
}

export default function Sportchilar({ apiBase }) {
  const [royxat, setRoyxat] = useState([])
  const [xavf, setXavf] = useState({}) // id -> daraja
  const [qidiruv, setQidiruv] = useState('')
  const [hammasi, setHammasi] = useState(false)

  const load = useCallback(async () => {
    try {
      const [r1, r2] = await Promise.all([
        fetch(`${apiBase}/api/sportchilar`),
        fetch(`${apiBase}/api/at-risk`),
      ])
      setRoyxat(await r1.json())
      const m = {}
      for (const x of await r2.json()) m[x.id] = x.daraja
      setXavf(m)
    } catch {
      /* aloqa holati header'da */
    }
  }, [apiBase])

  useEffect(() => {
    load()
  }, [load])

  const ochirish = async (ism) => {
    try {
      await fetch(`${apiBase}/api/sportchilar/ochirish`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ism }),
      })
      load()
    } catch {
      /* ignore */
    }
  }

  const filtrlangan = royxat.filter((s) =>
    s.ism.toLowerCase().includes(qidiruv.trim().toLowerCase()))

  return (
    <>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">Sportchilar</h1>
        <p className="text-slate-500 text-sm mt-0.5">
          Barcha ro'yxatdagi sportchilar — guruh va xavf holati bilan
        </p>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm">
        <div className="px-5 py-4 border-b border-slate-100 flex items-center
                        gap-3">
          <h2 className="font-semibold text-slate-900 shrink-0">Ro'yxat</h2>
          <input
            type="text"
            value={qidiruv}
            onChange={(e) => setQidiruv(e.target.value)}
            placeholder="Qidirish..."
            className="ml-auto w-44 border border-slate-300 rounded-lg px-3 py-1.5
                       text-sm focus:outline-none focus:ring-2
                       focus:ring-blue-500 focus:border-blue-500"
          />
          <span className="text-xs font-semibold text-slate-500 bg-slate-100
                           px-2.5 py-1 rounded-full shrink-0">
            {filtrlangan.length} ta
          </span>
        </div>

        {filtrlangan.length === 0 ? (
          <div className="px-6 py-16 text-center">
            <div className="text-4xl mb-2">🏃</div>
            <div className="text-slate-400">
              {royxat.length === 0
                ? "Hali sportchi ro'yxatga olinmagan"
                : "Qidiruv bo'yicha hech narsa topilmadi"}
            </div>
          </div>
        ) : (
          <>
            <div className="divide-y divide-slate-100">
              {(hammasi ? filtrlangan : filtrlangan.slice(0, 8)).map((s) => {
                const d = DARAJA[xavf[s.id]] || DARAJA.barqaror
                return (
                  <div key={s.id}
                       className="px-5 py-3 flex items-center gap-3">
                  <span className="w-9 h-9 rounded-full bg-blue-50 text-blue-600
                                   flex items-center justify-center
                                   font-semibold">
                    {s.ism.charAt(0).toUpperCase()}
                  </span>
                  <div className="min-w-0">
                    <div className="font-medium text-slate-800 truncate">
                      {s.ism}
                    </div>
                    <div className="text-slate-400 text-xs">
                      {s.guruh || "Guruh ko'rsatilmagan"}
                    </div>
                  </div>
                  <span className={`ml-auto text-xs font-semibold px-2.5 py-1
                                    rounded-full ${d.chip}`}>
                    {d.yorliq}
                  </span>
                  <button
                    onClick={() => ochirish(s.ism)}
                    title="O'chirish"
                    className="text-slate-300 hover:text-red-600 hover:bg-red-50
                               w-8 h-8 rounded-lg font-bold transition"
                  >
                    ✕
                  </button>
                </div>
              )
              })}
            </div>
            {filtrlangan.length > 8 && (
              <button
                onClick={() => setHammasi(!hammasi)}
                className="w-full py-3 text-sm font-medium text-blue-600
                           hover:bg-blue-50 border-t border-slate-100 transition"
              >
                {hammasi
                  ? "Kamroq ko'rsatish"
                  : `Ko'proq ko'rsatish (yana ${filtrlangan.length - 8} ta)`}
              </button>
            )}
          </>
        )}
      </div>
    </>
  )
}
