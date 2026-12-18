# ProofPath 部署指令单（Railway 版 · 给 Zoey · 全程约 15 分钟）

> 你的按钮：第 5 步的 **Deploy**。
> 我的活：每步做完卡在哪儿，喊我，我马上接管处理。

## 起飞前状态（2026-12-15）

- 仓库最新：6279e72（v0.9.2，生产模式+Dockerfile 全在）
- 平台已选：Railway（免费档：$5/月额度 + 0.5GB 持久卷，无需信用卡）
- 线上会是一个**全新的空库**——30 号 JD 和你 Mac 上的数据不上云（data/ 永不进 git，这是隐私规矩）。线上第一次贴 JD 从 1 号发牌，完全正常。

## 步骤（每步做完打勾）

**① 注册（2 分钟）**
railway.com → 右上 Login with GitHub → 授权（你的 zhouyr188 账号）

**② 建项目（1 分钟）**
Dashboard → **New Project** → **Deploy from GitHub repo** → 列表里选 `proofpath`
（看不到仓库就点 Configure GitHub App 把 zhouyr188 授权上）

**③ 自动构建（约 3-5 分钟，不用动）**
它认到根目录的 `Dockerfile`，云端自己跑：npm ci → npm run build → pip install。
失败会红——截图给我，我看 build 日志。

**④ 配两样（3 分钟，部署前必配）**
   - **钥匙**：服务卡片 → Variables 标签 → Add Variable：
     - `ZHIPU_API_KEY` = 打开 ~/Desktop/proofpath/backend/.env 把 ZHIPU_API_KEY 那行的值整串抄进去
     - `GLM_MODEL` = glm-4-flash
   - **挂卷**：Settings → Volumes → **New Volume**：大小默认 0.5GB，**Mount path 填 `/app/data`**（一个字都不能差）

**⑤ 你的按钮：Deploy（1 分钟）**
Settings 或顶部 → **Deploy Latest Commit** → 等它变绿

**⑥ 拿域名（1 分钟）**
Settings → Networking → **Generate Domain** → 得到 `xxx.up.railway.app`

## 然后交给我

把生成的域名发我，我立刻做**线上全链路验收**：
/health 版本 → 首页 → 贴 JD → 拆解 → 确认 → 建任务 → 交作业 → 评分 → 进步轨迹 → 证据卡，十环真跑。
全绿后，链接就能进简历了——ProofPath 上线。

（指令单同版存于仓库 docs/deploy-railway-guide.md，随代码走）

## 已替你扫掉的雷（不用你管）

- 线上空卷不炸：四个数据柜的 mkdir 都在代码里
- 数据不会随部署丢：挂了 Volume 落 /app/data
- 不用本机 Docker：云端构建
- 钥匙不进 git：只贴在平台 Variables 里
- 免费额度：$5/月够这台小服务醒着跑；闲 5-10 分钟睡、来请求即醒（醒约几秒）
