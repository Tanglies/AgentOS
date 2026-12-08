import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import AppShell from './layouts/AppShell.vue'
import router from './router'
import './style.css'

createApp(AppShell).use(router).use(ElementPlus).mount('#app')
