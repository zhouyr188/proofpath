# 开发任务卡 task-15 · 生产模式准备（W6 收官前置 · 周二自主场）

- 创建：2026-12-15 周二（Zoey「继续安排今天的然后做完我一起提交」——今天把这批一起上云）
- 部署那一下是她的（12-08 规矩），但「让仓库能被部署」是我的活：开发模式靠 vite 代理，生产环境没有 vite——本卡把生产链路在**本地**调通并验收，部署那天只剩「选平台+按按钮」。

## 一、需求

1. **后端静态挂载**：FastAPI 把 frontend/dist 挂上（StaticFiles），生产模式一条命令同时服务页面+接口，CORS 关卡天然不存在（同源）。找不到 dist 时启动报人话（提示先 build），不裸崩。
2. **前端生产适配**：api() 的 fetch 路径从写死 `/api` 前缀改为「dev 用 /api、生产同源直连」——`import.meta.env.DEV` 分流，一行判断。
3. **生产冒烟脚本**：docs/task15-check.py——build → 起生产服（8000 新起，避开 21197 dev 服）→ 六探针（/health v0.9.2、/、/api 前缀探针、真接口 /jd/30、evidence-card 全链路、页面 JS 资源 200）→ 杀进程清场。
4. **顺手治老病**：docs/（54 个文件）里 .md 与 -check.py 混放——验收脚本挪 docs/checks/，任务卡挪 docs/cards/，留 docs/README.md 当地图。挪动全走 git mv 保历史。
5. 版本 0.9.1 → 0.9.2（生产模式=能力新增）。

## 二、设计口径（师傅代记待追认）

1. **dist 不进 git**（.gitignore 已有）——部署平台自己跑 build，仓库只带源码。
2. **dev 行为零改动**：vite 代理那条路原样保留，task04~14 九个验收脚本一个不改——生产模式是「另一扇门」，不是「换门」。
3. docs 重组是纯文件移动+两处内部引用修正（git-pack 里的旧路径不追改——历史文档不追写）。

## 三、涉及文件

- backend/main.py：+12 行（StaticFiles 挂载+人话报错）
- frontend/src/App.tsx：api() 一处分流（+3 行）
- docs/checks/ + docs/cards/：git mv 重组
- docs/task15-check.py（→挪进 checks/）：新建
- README.md 快速开始 + 仓库地图：补生产模式一节

## 四、验收标准（docs/checks/task15-check.py，真跑）

1. build 绿 → 生产服（8000）起得来：/health 返回 v0.9.2
2. GET / → 200 HTML（页面真在，不是 404 白板）
3. 页面引用的 JS/CSS 资源真 200（防「HTML 在、资源死」的假绿）
4. 真接口冒烟：GET /jd/30 → 200 JSON；GET /jd/30/evidence-card → 汇总数字齐
5. dev 零破坏：task04-check + task12-check 原样全绿（回归）
6. 清场：杀生产进程，不留孤儿；dev 服 21197 不动

## 五、她的验收活（部署日）

她已经不需要验收本卡——本卡验收脚本全绿即「部署就绪」。部署那天她的按钮是「部署平台确认键」，我的活是提前备好平台对比+步骤单。
