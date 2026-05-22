import { useState, useEffect, useCallback, useRef } from 'react'

function Field({ label, value, onChange, placeholder, disabled, hint }) {
  return (
    <div>
      <label className="block text-sm font-medium text-slate-700 mb-1.5">
        {label}
      </label>
      <input
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        disabled={disabled}
        className="w-full border border-slate-300 rounded-lg px-3 py-2.5 text-sm
                   text-slate-800 placeholder:text-slate-400
                   disabled:bg-slate-100 transition
                   focus:outline-none focus:ring-2 focus:ring-blue-500
                   focus:border-blue-500"
      />
      {hint && <p className="text-slate-400 text-xs mt-1">{hint}</p>}
    </div>
  )
}

export default function Enrollment({ apiBase }) {
  const [ism, setIsm] = useState('')
  const [guruh, setGuruh] = useState('')
  const [telefon, setTelefon] = useState('')
  const [telegramId, setTelegramId] = useState('')
  const [holat, setHolat] = useState('idle') // idle|countdown|loading|ok|error
  const [sanoq, setSanoq] = useState(0)
  const [xabar, setXabar] = useState('')
  const [rasm, setRasm] = useState(null)
  const [kamera, setKamera] = useState('yuklanmoqda') // yuklanmoqda|tayyor|xato
  const [kameraXabar, setKameraXabar] = useState('Kamera ulanmoqda...')
  const [bolalar, setBolalar] = useState([])
  const [hammasi, setHammasi] = useState(false)

  const videoRef = useRef(null)
  const canvasRef = useRef(null)

  const loadBolalar = useCallback(async () => {
    try {
      const res = await fetch(`${apiBase}/api/sportchilar`)
      setBolalar(await res.json())
    } catch {
      /* aloqa holati header'da */
    }
  }, [apiBase])

  useEffect(() => {
    loadBolalar()
  }, [loadBolalar])

  // Brauzer kamerasini ochamiz (oldindan ko'rish uchun)
  useEffect(() => {
    let stream = null
    let stopped = false
    const xatoSababi = (e) => ({
      NotAllowedError:
        "Kameraga ruxsat berilmadi — manzil panelidagi kamera belgisini "
        + 'bosib ruxsat bering, sahifani yangilang',
      NotFoundError: 'Kamera topilmadi — qurilma ulanganini tekshiring',
      NotReadableError:
        'Kamera band — boshqa dasturni yoping (Zoom, Camera ilovasi)',
      OverconstrainedError: "Kamera bu sozlamani qo'llamaydi",
      SecurityError: 'Sahifa xavfsiz emas — HTTPS yoki localhost kerak',
    }[e && e.name] || `Kamera xatosi: ${(e && (e.name || e.message)) || '?'}`)

    const start = async () => {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        setKamera('xato')
        setKameraXabar("Brauzer kamerani qo'llamaydi yoki sahifa HTTPS emas")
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
        setKamera('tayyor')
      } catch (e) {
        setKamera('xato')
        setKameraXabar(xatoSababi(e))
      }
    }
    start()
    return () => {
      stopped = true
      if (stream) stream.getTracks().forEach((t) => t.stop())
    }
  }, [])

  // Videodan bitta kadrni base64 (JPEG) ko'rinishida olamiz
  const kadrOl = () => {
    const v = videoRef.current
    const c = canvasRef.current
    if (!v || !c || v.videoWidth === 0) return null
    c.width = v.videoWidth
    c.height = v.videoHeight
    c.getContext('2d').drawImage(v, 0, 0)
    return c.toDataURL('image/jpeg', 0.85)
  }

  const submit = async () => {
    if (!ism.trim()) {
      setHolat('error')
      setXabar('Iltimos, ismni kiriting')
      return
    }
    if (kamera !== 'tayyor') {
      setHolat('error')
      setXabar("Kamera tayyor emas — brauzer ruxsatini tekshiring")
      return
    }
    setRasm(null)
    setXabar('')
    // 3-2-1 sanoq — odam tayyor bo'lsin
    for (let n = 3; n >= 1; n--) {
      setHolat('countdown')
      setSanoq(n)
      await new Promise((r) => setTimeout(r, 1000))
    }
    setHolat('loading')
    const img = kadrOl()
    if (!img) {
      setHolat('error')
      setXabar("Kameradan kadr olinmadi — qaytadan urining")
      return
    }
    try {
      const res = await fetch(`${apiBase}/api/enroll`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ism, guruh, ota_ona_telefoni: telefon,
          telegram_chat_id: telegramId, image: img,
        }),
      })
      const json = await res.json()
      if (json.ok) {
        setHolat('ok')
        setXabar(json.xabar)
        setRasm(json.rasm_base64)
        setIsm('')
        setGuruh('')
        setTelefon('')
        setTelegramId('')
        loadBolalar()
      } else {
        setHolat('error')
        setXabar(json.xabar)
      }
    } catch {
      setHolat('error')
      setXabar("Serverga ulanib bo'lmadi")
    }
  }

  const deleteBola = async (nomi) => {
    try {
      await fetch(`${apiBase}/api/sportchilar/ochirish`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ism: nomi }),
      })
      loadBolalar()
    } catch {
      /* ignore */
    }
  }

  const busy = holat === 'countdown' || holat === 'loading'

  return (
    <>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">Sportchi qo'shish</h1>
        <p className="text-slate-500 text-sm mt-0.5">
          Sportchini brauzer kamerasidan suratga olib, tizimga ro'yxatga oling
        </p>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Chap — ro'yxatga olish formasi */}
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-7">
          <div className="space-y-4">
            <Field label="Ism familiya" value={ism} onChange={setIsm}
                   placeholder="Masalan: Aziz Karimov" disabled={busy} />
            <Field label="Guruh" value={guruh} onChange={setGuruh}
                   placeholder="Masalan: Futbol U-10" disabled={busy} />
            <Field label="Ota-ona telefoni" value={telefon} onChange={setTelefon}
                   placeholder="+998 90 123 45 67" disabled={busy} />
            <Field label="Ota-ona Telegram chat ID" value={telegramId}
                   onChange={setTelegramId} placeholder="Masalan: 123456789"
                   disabled={busy}
                   hint="Ixtiyoriy — kiritilsa keldi/chiqdi xabari aynan shu
                         ota-onaga yuboriladi" />
          </div>

          {/* Kamera oldindan ko'rinishi */}
          <div className="mt-5 relative rounded-xl overflow-hidden bg-slate-900">
            <video
              ref={videoRef}
              playsInline
              muted
              className="w-full block scale-x-[-1]"
            />
            {kamera !== 'tayyor' && (
              <div className="absolute inset-0 flex flex-col items-center
                              justify-center text-center px-6 bg-slate-900/90">
                <div className="text-3xl mb-1">
                  {kamera === 'xato' ? '🚫' : '📷'}
                </div>
                <div className="text-white text-sm font-medium">
                  {kameraXabar}
                </div>
              </div>
            )}
            {holat === 'countdown' && (
              <div className="absolute inset-0 flex flex-col items-center
                              justify-center bg-slate-900/70">
                <div className="text-7xl font-bold text-white tabular-nums">
                  {sanoq}
                </div>
                <div className="text-white mt-1 font-medium">
                  Kameraga qarang!
                </div>
              </div>
            )}
            {holat === 'loading' && (
              <div className="absolute inset-0 flex items-center justify-center
                              bg-slate-900/70">
                <div className="text-white font-semibold">
                  📸 Saqlanyapti...
                </div>
              </div>
            )}
          </div>

          <button
            onClick={submit}
            disabled={busy}
            className="mt-4 w-full bg-blue-600 text-white font-semibold py-3
                       rounded-xl hover:bg-blue-700 active:bg-blue-800
                       shadow-sm shadow-blue-600/30 transition
                       disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {busy ? 'Bajarilmoqda...' : "Ro'yxatga olish"}
          </button>

          {holat === 'ok' && (
            <div className="mt-5 p-4 bg-green-50 border border-green-200
                            rounded-xl flex items-center gap-4">
              {rasm && (
                <img
                  src={`data:image/jpeg;base64,${rasm}`}
                  alt="ro'yxatga olingan yuz"
                  className="w-20 h-20 object-cover rounded-lg border
                             border-green-200"
                />
              )}
              <div>
                <div className="text-green-700 font-semibold">
                  ✅ Ro'yxatga olindi
                </div>
                <div className="text-green-600 text-sm mt-0.5">{xabar}</div>
              </div>
            </div>
          )}

          {holat === 'error' && (
            <div className="mt-5 p-4 bg-red-50 border border-red-200 rounded-xl">
              <div className="text-red-700 font-semibold">❌ Xatolik</div>
              <div className="text-red-600 text-sm mt-0.5">{xabar}</div>
            </div>
          )}
        </div>

        {/* O'ng — ro'yxatdagi sportchilar */}
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm
                        h-fit">
          <div className="px-5 py-4 border-b border-slate-100 flex items-center">
            <h2 className="font-semibold text-slate-900">Ro'yxatdagi sportchilar</h2>
            <span className="ml-auto text-xs font-semibold text-slate-500
                             bg-slate-100 px-2.5 py-1 rounded-full">
              {bolalar.length} ta
            </span>
          </div>
          {bolalar.length === 0 ? (
            <div className="px-6 py-16 text-center">
              <div className="text-4xl mb-2">📋</div>
              <div className="text-slate-400">
                Hali hech kim ro'yxatga olinmagan
              </div>
            </div>
          ) : (
            <>
              <div className="divide-y divide-slate-100">
                {(hammasi ? bolalar : bolalar.slice(0, 6)).map((b) => (
                  <div key={b.id}
                       className="px-5 py-3 flex items-center gap-3">
                    <span className="w-9 h-9 rounded-full bg-blue-50
                                     text-blue-600 flex items-center
                                     justify-center font-semibold">
                      {b.ism.charAt(0).toUpperCase()}
                    </span>
                    <div className="min-w-0">
                      <div className="font-medium text-slate-800 truncate">
                        {b.ism}
                      </div>
                      <div className="text-slate-400 text-xs">
                        {b.guruh || "Guruh ko'rsatilmagan"}
                      </div>
                    </div>
                    <button
                      onClick={() => deleteBola(b.ism)}
                      title="O'chirish"
                      className="ml-auto text-slate-300 hover:text-red-600
                                 hover:bg-red-50 w-8 h-8 rounded-lg font-bold
                                 transition"
                    >
                      ✕
                    </button>
                  </div>
                ))}
              </div>
              {bolalar.length > 6 && (
                <button
                  onClick={() => setHammasi(!hammasi)}
                  className="w-full py-3 text-sm font-medium text-blue-600
                             hover:bg-blue-50 border-t border-slate-100
                             transition"
                >
                  {hammasi
                    ? "Kamroq ko'rsatish"
                    : `Ko'proq ko'rsatish (yana ${bolalar.length - 6} ta)`}
                </button>
              )}
            </>
          )}
        </div>
      </div>

      {/* Kadr olish uchun yashirin canvas */}
      <canvas ref={canvasRef} className="hidden" />
    </>
  )
}
