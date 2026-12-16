import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import 'element-plus/dist/index.css'

import App from './App.vue'
import router from './router'
import { setUnauthorizedHandler } from './api/http'
import './styles/main.css'

const app = createApp(App)
const pinia = createPinia()

// 先安装 Pinia，路由守卫与拦截器会在运行时读取登录状态
app.use(pinia)
app.use(router)
app.use(ElementPlus, { locale: zhCn })

// 令牌失效时统一跳转登录页
setUnauthorizedHandler(() => {
  if (router.currentRoute.value.path !== '/login') {
    router.replace('/login')
  }
})

app.mount('#app')
