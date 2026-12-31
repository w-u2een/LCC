---
name: lumi-panel
description: Lumi Command Center 4.0 原生协作、任务状态、执行、验收与额度。
---

默认复用原生侧栏，未打开时 lcc_center，用户指定独立网页才 lcc_dashboard(view=web)。不可分享临时链接。查看进度不触发推理。普通工作按全局 agent-orchestrator/SKILL.md 自主分工，优先使用现有任务授权。默认均衡，省 Astra 时用 save，DSH 仅明确要求时考虑。

lcc_route 本地推荐。lcc_prepare 预览单个 AGY 文本清单或明确授权的 DSH，AGY 可提供 bounded_seconds 限时许可，运行中无需心跳且不持续监测主控额度。lcc_dispatch 只执行已授权且未更改的预览。严格监督须按全局规则用同一主控线程主动续约，禁止模拟心跳。限时模式用 lcc_wait 或 lcc_wait_batch 长等待。lcc_observe 仅按需，lcc_result 只回传元数据，正文留在本地，lcc_recover 不执行重试。文件、续接、批量 AGY 走全局 Skill 的 batch.py。

验收前检查证据、错误和差异，受隐私规则约束，未知用量不当作零。急停先确认锁停再确认退出，禁止自行解锁。
