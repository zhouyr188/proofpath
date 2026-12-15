# 12-15 git 内容包（task-15 生产模式 + README 门面 + docs 重组 · 三批一起上云）

> task-15 六条全过 + 回归五绿；README 作品集化；docs/ 54 文件重组四区，四脚本新位置复跑全绿。
> **推完这批，项目就剩最后一场：部署上线。**

## 三件套（在 ~/Desktop/proofpath 下敲）

```bash
git add .
git commit -m "W6补三四: task-15生产模式(FastAPI挂dist静态站+同源分流import.meta.env.DEV, CORS前提不成立, 六探针全过v0.9.2) + README作品集化(防幻觉三防线/快速开始/仓库地图, 补.env.example+requirements.txt) + 页面标题脚手架名改ProofPath + docs重组(cards/checks分区, git mv保历史, 四脚本新位置复跑全绿); 配合仓库12-14转公开"
git push
```

## 这批有什么（三场合一起）

**12-14 转公开场**：README 全面重写（防幻觉三防线=项目立身之本、快速开始、仓库地图）+ backend/.env.example（钥匙模板）+ requirements.txt

**12-15 周二场（task-15 生产模式）**：
- backend/main.py：StaticFiles 挂载（+16 行）+ 版本 0.9.2
- frontend/src/App.tsx：API_BASE 同源分流（+4 行）
- frontend/index.html：标题 pp-frontend-tmp → ProofPath · 求职能力证据链
- docs/cards/task-15-production-mode.md + docs/checks/task15-check.py（六条全过）

**docs 重组**：13 个验收脚本 → checks/、15 张任务卡 → cards/（git mv 保历史）+ docs/README.md 地图 + 主 README 两处路径同步

## 推完喊我一声，我做两件事

1. 复跑 clone 验收（新 README 在 GitHub 上真渲染）
2. 出**部署平台对比单**（Railway/Render/Zeabur 免费档：跑不跑得动 FastAPI+SQLite、会不会休眠、链接长什么样）——你拍板选哪个，部署那天的按钮就是你的了

## 顺手记的两只虫（都在 docs/cards/task-15 卡里）

- 验收脚本首页探针写「ProofPath in html」——React 单页的 HTML 是壳，curl 看不到肉是正常；探针改验壳特征
- 页面标题还是脚手架模板名 "pp-frontend-tmp"——公开仓库的门面，已改
