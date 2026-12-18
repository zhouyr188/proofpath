# 12-17 git 内容包（虫四修复 + 12 脚本路径大修 + deploy-check + Railway 指令单 · 16 项）

> deploy-check 十环全绿；12 个验收脚本全套回归通过——**docs 重组以来第一次全套真跑**。
> 推完这批，仓库回到「全绿基线」，就等你 Railway 按钮了。

## 三件套（在 ~/Desktop/proofpath 下敲）

```bash
git add .
git commit -m "虫四收官: extract通路装两层防线(strict失败先修再重发) + 修复器加手滑④缝合术(GLM数组壳丢失, ],{→,{只动结构符, 留证/tmp/proofpath-bad-extract.json); 12脚本全量回归: docs重组遗留REPO路径大修(7个parent.parent+task08绝对路径, 公开仓库可clone即跑), task10b同步12-08提取法新合同(dict返回值, 九条含手滑④回归); deploy-check十环验收脚本(冷启动唤醒+GLM三发重试+自动清场, 本地十绿); Railway部署指令单; 全套12脚本回归全绿"
git push
```

## 这批是什么（三块）

1. **虫四修复**（backend/main.py）：extract 从裸解析装上评分同款防线（strict→修复器→重发）；修复器加④缝合正则。实战验证：今晨必 502 的拆解，修后十环全绿。
2. **12 脚本路径大修**：docs 重组（12-15）把脚本挪进 checks/ 后 REPO 路径全错，当天复跑的四个恰好不带病灶、漏了其他——今天全套回归全数揪出修净。顺手把 task08/14/15 写死的 /Users/admin 绝对路径全改相对（公开仓库 clone 到任何人机器都能跑）。
3. **deploy-check.py**（新）：线上十环验收脚本——你的域名一出来我就拿它跑线上。**Railway 指令单**（docs/deploy-railway-guide.md）：你照着点的那份。

## 你现在就差两个动作

1. **三件套**（上面三条）
2. **Railway**：docs/deploy-railway-guide.md 的 6 步——注册→连仓库→配钥匙和挂卷→**你按 Deploy**→把域名发我

域名一到，十环线上验收，收官。
