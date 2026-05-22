import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import './index.css'

// Eslatma: StrictMode ataylab ishlatilmaydi — u development rejimida har bir
// komponentni ikki marta mount qiladi, bu esa skaner kamerasini ikki marta
// ochib yuboradi (kamera bitta egaga tegishli).
ReactDOM.createRoot(document.getElementById('root')).render(<App />)
