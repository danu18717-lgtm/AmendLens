import { createRoot } from 'react-dom/client'
import '@fontsource/noto-sans-kannada/kannada-400.css'
import '@fontsource/noto-sans-kannada/kannada-600.css'
import { App } from './app'
import './style.css'

createRoot(document.getElementById('root')!).render(<App />)
