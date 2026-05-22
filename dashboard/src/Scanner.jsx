import { useState, useEffect, useRef } from 'react'

// Skaner holatiga qarab panel ko'rinishi (rang, belgi, sarlavha)
const STIL = {
  KAMERA: { bg: 'bg-blue-50', bd: 'border-blue-200', tx: 'text-blue-600',
            icon: '📷', sarlavha: 'Kamera tayyorlanmoqda' },
  RUXSAT: { bg: 'bg-red-50', bd: 'border-red-200', tx: 'text-red-600',
            icon: '🚫', sarlavha: 'Kamera ochilmadi' },
  KUTILMOQDA: { bg: 'bg-slate-50', bd: 'border-slate-200', tx: 'text-slate-600',
                icon: '👤', sarlavha: 'Kutilmoqda' },
  NOTANISH: { bg: 'bg-red-50', bd: 'border-red-200', tx: 'text-red-600',
              icon: '❓', sarlavha: 'Notanish yuz' },
  SOXTA: { bg: 'bg-red-50', bd: 'border-red-200', tx: 'text-red-600',
           icon: '⚠️', sarlavha: 'Soxta urinish' },
  BURING: { bg: 'bg-blue-50', bd: 'border-blue-200', tx: 'text-blue-600',
            icon: '🔄', sarlavha: 'Boshingizni buring' },
  PIRPIRAT: { bg: 'bg-blue-50', bd: 'border-blue-200', tx: 'text-blue-600',
              icon: '👁️', sarlavha: "Ko'z pirpirating" },
  QAYD_ETILDI: { bg: 'bg-green-50', bd: 'border-green-200', tx: 'text-green-600',
                 icon: '✅', sarlavha: 'Qayd etildi' },
  XATO: { bg: 'bg-red-50', bd: 'border-red-200', tx: 'text-red-600',
          icon: '❌', sarlavha: 'Xatolik' },
}

const QADAMLAR = [
  { n: '1', t: 'Kameraga qarang' },
  { n: '2', t: 'Tizim yuzingizni taniydi' },
  { n: '3', t: "So'ralgan tomonga boshingizni buring (5s)" },
  { n: '4', t: "So'ng ko'zingizni pirpirating (5s)" },
  { n: '5', t: 'Davomat qayd etiladi, ota-onaga xabar boradi' },
]

export default function Scanner({ apiBase }) {
  const [holat, setHolat] = useState({
    holat: 'KAMERA', xabar: 'Brauzer kamerasi ulanmoqda...', ism: null,
  })
  const videoRef = useRef(null)
  const canvasRef = useRef(null)

  useEffect(() => {
    let stream = null
    let timer = null
    let stopped = false
    let busy = false
    const sessionId =
      (crypto.randomUUID && crypto.randomUUID()) ||
      `s-${Date.now()}-${Math.random()}`

    // Bitta kadrni olib, serverga tekshirishga yuboramiz
    const tick = async () => {
      if (busy || stopped) return
      const v = videoRef.current
      const c = canvasRef.current
      if (!v || !c || v.videoWidth === 0) return
      busy = true
      try {
        c.width = v.videoWidth
        c.height = v.videoHeight
        c.getContext('2d').drawImage(v, 0, 0)
        const img = c.toDataURL('image/jpeg', 0.7)
        const res = await fetch(`${apiBase}/api/skaner/tekshir`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ session_id: sessionId, image: img }),
        })
        const json = await res.json()
        if (!stopped) setHolat(json)
      } catch {
        /* aloqa holati header'da ko'rsatiladi */
      } finally {
        busy = false
      }
    }

    // Kamera xatosini odam tushunadigan sababga aylantiramiz
    const xatoSababi = (e) => ({
      NotAllowedError:
        "Kameraga ruxsat berilmadi — manzil panelidagi kamera belgisini "
        + "bosib ruxsat bering, so'ng sahifani yangilang",
      NotFoundError: 'Kamera topilmadi — qurilma ulanganini tekshiring',
      NotReadableError:
        'Kamera band — uni ishlatayotgan boshqa dasturni yoping '
        + '(Zoom, Camera ilovasi yoki server skaneri)',
      OverconstrainedError: "Kamera bu sozlamani qo'llab-quvvatlamaydi",
      SecurityError: 'Sahifa xavfsiz emas — HTTPS yoki localhost kerak',
    }[e && e.name] || `Kamera xatosi: ${(e && (e.name || e.message)) || '?'}`)

    // Brauzer kamerasini ochamiz
    const start = async () => {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        setHolat({
          holat: 'RUXSAT', ism: null,
          xabar: "Brauzer kamerani qo'llamaydi yoki sahifa HTTPS emas",
        })
        return
      }
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: true,
          audio: false,
        })
        if (stopped) {
          stream.getTracks().forEach((t) => t.stop())
          return
        }
        videoRef.current.srcObject = stream
        await videoRef.current.play()
        setHolat({
          holat: 'KUTILMOQDA', ism: null,
          xabar: "Yuzingizni kameraga ko'rsating",
        })
        timer = setInterval(tick, 300)
      } catch (e) {
        setHolat({ holat: 'RUXSAT', ism: null, xabar: xatoSababi(e) })
      }
    }

    start()
    return () => {
      stopped = true
      if (timer) clearInterval(timer)
      if (stream) stream.getTracks().forEach((t) => t.stop())
    }
  }, [apiBase])

  const s = STIL[holat.holat] || STIL.KAMERA

  return (
    <>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">
          Skaner — Kirish nuqtasi
        </h1>
        <p className="text-slate-500 text-sm mt-0.5">
          Kameraga qarang — tizim yuzingizni taniydi, so'ng boshingizni
          burish va ko'z pirpiratishni so'raydi
        </p>
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        {/* Jonli kamera (brauzer) */}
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
              Sizning kameramngiz · anti-spoofing yoniq
            </span>
          </div>
          <div className="relative bg-slate-900">
            <video
              ref={videoRef}
              playsInline
              muted
              className="w-full block scale-x-[-1]"
            />
            {holat.holat === 'RUXSAT' && (
              <div className="absolute inset-0 flex flex-col items-center
                              justify-center text-center px-6 bg-slate-900/90">
                <div className="text-4xl mb-2">🚫</div>
                <div className="text-white font-semibold">
                  Kamera ochilmadi
                </div>
                <div className="text-slate-400 text-sm mt-1">
                  {holat.xabar}
                </div>
              </div>
            )}
          </div>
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
                anti-spoofing, bosh burish va ko'z pirpiratish tekshiradi.
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Kadr olish uchun yashirin canvas */}
      <canvas ref={canvasRef} className="hidden" />
    </>
  )
}
