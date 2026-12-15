# ProofPath 部署平台对比单（2026-12-15 侦察 · 部署场由 Zoey 拍板）

> 结论先行：**推荐 Railway**。原因只有一条，但是生死级的：我们的全部数据
> （JD 库、确认单、任务、作业、评分）都存在本地文件 + SQLite 里——
> 平台必须挂**持久卷**才保得住。Render 免费档不挂盘（官方明说"Free services
> can't use disks"），每次重新部署数据归零；Railway 免费档带 0.5GB 持久卷。
> 数据依据：两家官方定价页 2026-11 版 + docs.azhubern.com（Zeabur）。

## 三家对比（免费档）

| | Railway（推荐） | Render | Zeabur（国内友好） |
|---|---|---|---|
| 持久卷 | ✓ 0.5GB，**数据随卷活** | ✗ 免费档**不能挂盘** | ✓ 有持久卷 |
| 费用 | $0/月，每月 $5 额度，无需信用卡 | $0/月，750 实例小时 | $0/月有免费额度（Serverless 模式） |
| 休眠 | 闲 5-10 分钟睡，来请求即醒（睡时数据保留） | 闲 15 分钟睡，醒要约 1 分钟 | 有免费额度限制 |
| 内存上限 | 0.5GB（我们够用：FastAPI 轻量） | 512MB | 按套餐 |
| 域名 | *.up.railway.app | *.onrender.com | *.zeabur.app |
| 部署方式 | 连 GitHub 自动构建 | 同左 | 同左 |
| 国内访问 | 一般（无墙内直连保证） | 一般 | **较好** |
| Dockerfile | ✓ 已备好 | ✓ 已备好 | ✓ 已备好 |

## 关键决策点（就一条）

**SQLite/文件数据要不要活过重新部署？** 要 → Railway（或付费 Render $0.25/GB 挂盘）。
不要（纯演示、数据可以每次重新长）→ Render 也行，冷启动还更简单。

我们的答案显然是「要」——作业和评分是她的学习证据，不能每次部署洗一次。

## 部署日的操作单（Railway 路线，全程约 15 分钟）

1. railway.com 注册（用 GitHub 账号登录，免信用卡）
2. New Project → **Deploy from GitHub repo** → 选 zhouyr188/proofpath（需先推送最新 commit）
3. 认到根目录的 Dockerfile，自动构建（云端跑 npm build + pip install，不用本机 Docker）
4. Settings 里配两样：
   - 环境变量：`ZHIPU_API_KEY`（你的钥匙，从 backend/.env 抄）——**只贴在平台里，不进 git**
   - Volume：挂 0.5GB，Mount path 填 `/app/data`（数据全落这）
5. Deploy → 拿到 xxx.up.railway.app 域名
6. 线上验收（我来）：/health 版本 → 首页 → 贴 JD → 拆解 → 建任务 → 交作业 → 评分 → 证据卡，全链路
7. 最后一眼她看：链接发出去能打开，项目上线

## 已备好的部署物料（12-15 这批一起提交）

- `Dockerfile`：多阶段构建（Node build 前端 → Python 伺服后端+静态站，两平台通用）
- `.dockerignore`：瘦身清单（data/.env/node_modules 不进镜像）
- `main.py` 数据根目录认 `PROOFPATH_DATA_DIR` 环境变量（本地不设=仓库根 data/，零改动；已验：环境变量指向的卷里真落了数据，本地 data/ 没被碰）

## 遗留提醒

- 12-14 的三件套（README 三件）还没敲——加上今天这批一起提交（git-pack-1215.md 已并入 Dockerfile 等）
- Profile 置顶 Pin 还没做（你的 30 秒）
