# 12-15 git 内容包（最终版 · 12-14 转公开 + 12-15 三场 · 41 项一起上云）

> task-15 生产模式六条全过（v0.9.2）+ README 作品集化 + docs 重组 + 部署物料齐备。
> **推完这批，项目就剩最后一场：部署上线（她按 Deploy 按钮）。**

## 三件套（在 ~/Desktop/proofpath 下敲）

```bash
git add .
git commit -m "W6补三至五: task-15生产模式(FastAPI挂dist静态站+同源分流import.meta.env.DEV, CORS前提不成立, 六探针全过v0.9.2) + 数据根认PROOFPATH_DATA_DIR环境变量(平台挂卷数据保住, 本地零改动, 卷真章双验) + Dockerfile多阶段构建+.dockerignore(部署物料) + README作品集化(防幻觉三防线/快速开始/仓库地图, 补.env.example+requirements.txt) + 页面标题脚手架名改ProofPath + docs重组(cards/checks分区git mv保历史, 四脚本新位置复跑全绿) + deploy-options平台对比单(Render免费档不挂盘数据归零, 推Railway); 配合仓库12-14转公开"
git push
```

## 这批有什么（12-14 + 12-15，三场并一笔）

1. **README 作品集化**：重写首屏（防幻觉三防线=立身之本/快速开始/仓库地图）+ .env.example + requirements.txt
2. **task-15 生产模式**：FastAPI 挂 dist 静态站、前端同源分流、页面标题正名、task15-check 六条全过（v0.9.2）
3. **部署物料**：Dockerfile（多阶段构建双平台通用）、.dockerignore、main.py 数据根认环境变量（卷真章：数据落卷、本地不碰）
4. **docs 重组**：15 张卡进 cards/、13 个脚本进 checks/（git mv 保历史）、docs/README.md 地图
5. **平台对比单**：docs/deploy-options.md——部署场她拍板用（推荐 Railway：Render 免费档不挂盘，数据每次部署归零）

## 推完喊我，剩三步收官

1. 我复跑 clone 验收新门面（README 在 GitHub 真渲染）
2. 你看 docs/deploy-options.md 拍板平台（5 分钟）
3. 部署场：你注册+连仓库+按 Deploy 按钮，我给配置指令+线上全链路验收——**项目上线**
