# ProofPath 前端（task-06 · 最薄版）

一个文件讲完全流程：贴 JD → AI 拆解 → 勾选驳回 → 确认 → 看清单 → 建任务/删任务。

## 起步（三条命令）

前提：后端在跑（backend 目录 `.venv/bin/uvicorn main:app --reload`，8000 口）。

```bash
cd frontend
npm install     # 第一次才要（node_modules 不进 git）
npm run dev     # 开发服务器，浏览器开 http://localhost:5173
```

## 结构

- src/App.tsx——全部页面逻辑（单文件，故意不拆组件：读得懂是第一优先级）
- vite.config.ts——/api 代理到后端 8000（同源戏法：浏览器以为在和 5173 说话，CORS 不存在，后端零改动）

## 命令

- `npm run dev`——开发（带代理）
- `npm run build`——tsc 类型检查 + 打包到 dist/
- `npm run lint`——oxlint 扫 src/

## 还没做（防铺开）

- 样式美化（等 Zoey 挑方案）、路由拆页、组件化——后场
- 生产部署——W7 再议
