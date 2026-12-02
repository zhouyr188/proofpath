import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// task-06：dev 服务器把 /api 开头的请求转发给后端 8000 口——
// 浏览器眼里「我请求的和页面同源」，CORS 这道关卡根本不存在，后端一行不用改。
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''), // /api/jd → /jd（剥掉前缀再转给后端）
      },
    },
  },
})
