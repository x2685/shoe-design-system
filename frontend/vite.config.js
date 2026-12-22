import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import AutoImport from 'unplugin-auto-import/vite'
import Components from 'unplugin-vue-components/vite'
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers'

// 开发环境将 /api 与 /static 代理到 FastAPI 后端
export default defineConfig({
  plugins: [
    vue(),
    // Element Plus API（ElMessage、ElMessageBox 等）按需自动导入并注入对应样式
    AutoImport({
      resolvers: [ElementPlusResolver()],
      dts: false,
    }),
    // Element Plus 组件与指令（v-loading 等）按需解析并注入对应样式
    Components({
      resolvers: [ElementPlusResolver()],
      dts: false,
    }),
  ],
  server: {
    host: '0.0.0.0',
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
      '/static': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
  build: {
    // Three.js（含 GLTFLoader / OrbitControls / RoomEnvironment）按需分包，
    // 只在首次进入 3D 预览时加载，单独放宽该懒加载 chunk 的体积提示阈值。
    chunkSizeWarningLimit: 700,
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (!id.includes('node_modules')) return undefined
          if (id.includes('node_modules/three/')) return 'three'
          if (id.includes('element-plus')) return 'element-plus'
          if (
            id.includes('node_modules/vue/') ||
            id.includes('node_modules/@vue/') ||
            id.includes('node_modules/vue-router/') ||
            id.includes('node_modules/pinia/') ||
            id.includes('node_modules/vue-demi/')
          ) {
            return 'vue-vendor'
          }
          return 'vendor'
        },
      },
    },
  },
})
