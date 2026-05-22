import { useState, useEffect } from 'react'

// Skaner holatiga qarab panel ko'rinishi (rang, belgi, sarlavha)
const STIL = {
  OFF: { bg: 'bg-slate-50', bd: 'border-slate-200', tx: 'text-slate-500',
         icon: '⚪', sarlavha: "Skaner o'chiq" },
  BOSHLANMOQDA: { bg: 'bg-blue-50', bd: 'border-blue-200', tx: 'text-blue-600',
                  icon: '⏳', sarlavha: 'Ishga tushmoqda' },
  KUTILMOQDA: { bg: 'bg-slate-50', bd: 'border-slate-200', tx: 'text-slate-600',
                icon: '👤', sarlavha: 'Kutilmoqda' },
  ANIQLANMOQDA: { bg: 'bg-blue-50', bd: 'border-blue-200', tx: 'text-blue-600',
                  icon: '🔍', sarlavha: 'Aniqlanmoqda' },
  NOTANISH: { bg: 'bg-red-50', bd: 'border-red-200', tx: 'text-red-600',
              icon: '❓', sarlavha: 'Notanish yuz' },
  SOXTA: { bg: 'bg-red-50', bd: 'border-red-200', tx: 'text-red-600',
           icon: '⚠️', sarlavha: 'Soxta urinish' },
  PIRPIRAT: { bg: 'bg-blue-50', bd: 'border-blue-200', tx: 'text-blue-600',
              icon: '👁️', sarlavha: 'Tasdiqlash kerak' },
  QAYD_ETILDI: { bg: 'bg-green-50', bd: 'border-green-200', tx: 'text-green-600',
                 icon: '✅', sarlavha: 'Qayd etildi' },
  XATO: { bg: 'bg-red-50', bd: 'border-red-200', tx: 'text-red-600',
          icon: '❌', sarlavha: 'Xatolik' },
}

const QADAMLAR = [
  { n: '1', t: 'Kameraga qarang' },
  { n: '2', t: 'Tizim yuzingizni taniydi' },
  { n: '3', t: "Ko'zingizni bir marta pirpirating" },
  { n: '4', t: 'Davomat qayd etiladi, ota-onaga xabar boradi' },
]

export default function Scanner({ apiBase }) {
  const [holat, setHolat] = useState({
    holat: 'BOSHLANMOQDA', xabar: 'Kamera ochilmoqda...', ism: null,
  })

  useEffect(() => {
    // Sahifa ochilganda skanerni ishga tushiramiz
    fetch(`${apiBase}/api/skaner/boshlash`, { method: 'POST' }).catch(() => {})

    let active = true
    const poll = async () => {
      try {
        const res = await fetch(`${apiBase}/api/skaner/holat`)
        const json = await res.json()
        if (active) setHolat(json)
      } catch {
        /* aloqa holati header'da ko'rsatiladi */
      }
    }
    poll()
    const timer = setInterval(poll, 700)

    return () => {
      active = false
      clearInterval(timer)
      // Sahifadan chiqilganda skanerni to'xtatamiz — kamera bo'shaydi
      fetch(`${apiBase}/api/skaner/toxtatish`, { method: 'POST' }).catch(() => {})
    }
  }, [apiBase])

  const s = STIL[holat.holat] || STIL.OFF

  return (
    <>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">
          Skaner — Kirish nuqtasi
        </h1>
        <p className="text-slate-500 text-sm mt-0.5">
          Kamera oldiga keling — tizim yuzingizni taniydi va tasdiqlash uchun
          ko'z pirpiratishni so'raydi
        </p>
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        {/* Jonli video oqimi */}
        <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200
                        shadow-sm overflow-hidden">
          <div className="px-5 py-3 border-b border-slate-100 flex items-center gap-2">
            <span className="relative flex w-2.5 h-2.5">
              <span className="absolute inline-flex w-full h-full rounded-full
                               bg-red-400 opacity-75 animate-ping" />
              <span className="relative inline-flex w-2.5 h-2.5 rounded-full
                               bg-red-500" />
            </span>
            <h2 className="font-semibold text-slate-900">Jonli kamera</h2>
            <span className="ml-auto text-slate-400 text-xs">
              Real-time · anti-spoofing yoniq
            </span>
          </div>
          <img
            src={`${apiBase}/api/skaner/stream`}
            alt="skaner video oqimi"
            className="w-full bg-slate-900 block"
          />
        </div>

        {/* Holat paneli */}
        <div className="space-y-4">
          <div className={`rounded-2xl border ${s.bd} ${s.bg} p-6 text-center`}>
            <div className="text-5xl">{s.icon}</div>
            <div className={`text-xl font-bold mt-3 ${s.tx}`}>{s.sarlavha}</div>
            {holat.ism && (
              <div className="text-slate-900 font-semibold mt-1 text-lg">
                {holat.ism}
              </div>
            )}
            <div className="text-slate-600 text-sm mt-2">{holat.xabar}</div>
            {holat.kirdi_chiqdi && (
              <span
                className={`inline-block mt-3 text-xs font-semibold px-3 py-1
                            rounded-full ${
                              holat.kirdi_chiqdi === 'CHIQDI'
                                ? 'text-blue-700 bg-blue-100'
                                : 'text-green-700 bg-green-100'
                            }`}
              >
                {holat.kirdi_chiqdi === 'CHIQDI' ? '↑ CHIQDI' : '↓ KIRDI'}
              </span>
            )}
          </div>

          {/* Yo'riqnoma */}
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5">
            <h3 className="font-semibold text-slate-900 mb-3">Qanday ishlaydi</h3>
            <div className="space-y-2.5">
              {QADAMLAR.map((q) => (
                <div key={q.n} className="flex items-center gap-3">
                  <span className="w-6 h-6 shrink-0 rounded-full bg-blue-50
                                   text-blue-600 text-xs font-bold flex
                                   items-center justify-center">
                    {q.n}
                  </span>
                  <span className="text-sm text-slate-600">{q.t}</span>
                </div>
              ))}
            </div>
            <div className="mt-4 pt-4 border-t border-slate-100 flex gap-2">
              <span className="text-base">🛡️</span>
              <p className="text-slate-400 text-xs">
                Fotosurat yoki ekrandagi rasm tizimni alday olmaydi —
                anti-spoofing va ko'z pirpiratish tekshiruvi himoya qiladi.
              </p>
            </div>
          </div>
        </div>
      </div>
    </>
  )
}
