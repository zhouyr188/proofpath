# 开发任务卡 task-08 · confirm 驳回提示：条数+原因（W3 交互层收尾 · 自主场）

- 创建：2026-12-03（Zoey「开始今天的，可以做40分钟」授权）
- 对应 D-014 衍生待办：「confirm 驳回时提示条数+原因」，W3 挂账的最后一条

## 一、需求

现在 confirm 只回计数（kept: 11, rejected: 1），驳回了哪几条要看回什么字段——手滑驳回错了不容易当场发现。
补一层提示：confirm 返回新增 rejected_items（每条带 id + description 摘要），前端确认后把「驳回了 N 条：R2-描述…」显示出来。防误操作走提示，不走禁止（D-014 原则）。

## 二、涉及文件

- backend/main.py：confirm 返回体加 rejected_items（改一个函数，≈5 行）
- frontend/src/App.tsx：确认后显示驳回提示（≈10 行）
- 版本 0.5.0 → 0.6.0

## 三、实现思路

- confirm 里已有 kept/rejected 两个列表变量，把 rejected 列表转成 [{id, description}] 塞进返回体——零件早就齐，只是没出货
- 「原因」= 被驳回条目的内容摘要（机器不知道人的理由，把驳回的东西亮出来让「手滑」当场可见；人给理由的输入框是后场的事，本卡不做）
- 前端确认后清空草稿区，把驳回提示显示在操作留痕上方

## 四、验收标准（docs/task08-check.py）

1. extract jd-01 → confirm 驳回一条真实编号 → 200，返回含 rejected_items: [{id, description}]，条数与 rejected 计数一致
2. 一条不驳回（rejected_ids: []）→ 200，rejected_items 为空列表（合法态，D-014：空清单/全保留都是真实结论）
3. GET requirements 与 confirm 结果一致（被驳回不在清单）
4. 前端 build 全绿；确认后页面显示「驳回了 N 条」提示
5. 回归：task04-check.py 全绿（confirm 改动不伤旧功能）

## 五、裁决记录

- 2026-12-03 自主场执行；「人填驳回理由」记为后场想法（若她要，加 body 可选字段）。
