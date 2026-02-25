import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import './style.css'

import { createPinia } from 'pinia'   // ⭐ Pinia import

const app = createApp(App)

app.use(router)
app.use(createPinia())               // ⭐ Pinia 등록

app.mount('#app')