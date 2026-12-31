# 运行与交接

在调用者工作目录执行，路径以本机全局安装为例。py312 需要 PyYAML，读取本机 v4 日志使用该环境 Library/bin/zstd.exe。使用可信的 CLI 和工作根目录。

```powershell
$S = "$HOME\.codex\skills\agent-orchestrator\scripts"
$env:PYTHONUTF8='1'
conda run --no-capture-output -n py312 python -B "$S\doctor.py"
conda run --no-capture-output -n py312 python -B "$S\dispatch.py" work/job.json --out work/preview
```

以下为独立执行阶段。仅在用户明确选择本批方案并确认费用、材料和权限后运行。预览、批准和派发保持相同工作目录，混合批次沿用已经登记的唯一批次号并一次批准完整清单。主控按 SKILL.md 监督并主动核查心跳。

```powershell
$env:LUMI_RUN = [guid]::NewGuid().ToString('N').Substring(0,24)
$env:LUMI_TITLE = '本轮任务'
conda run --no-capture-output -n py312 python -B "$S\guard.py" approve --dsh work/job.json
if ($LASTEXITCODE -ne 0) { throw '批准失败，停止派发' }
conda run --no-capture-output -n py312 python -B "$S\dispatch.py" work/job.json --out work/run1 --execute --confirmed
conda run --no-capture-output -n py312 python -B "$S\monitor.py" work/run1
```

本机检查和预览需启动 Conda 与 DSH，可能耗时数十秒。预览只准备目录和配置，不运行推理。每次 --out 必须是新目录。预览和实际运行都会复制 files，勿传密钥。传入绝对文件路径或相对调用者目录的路径，文件须不同名，副本直接放在 workspace 根目录。新建 JSON，不要直接运行来自第三方的清单。

```json
{"id":"task1","mode":"single","model":"PROVIDER/MODEL","prompt":"只在当前目录写一个 report.md，列明证据和不确定性。","files":["work/input.md"],"write":true,"timeout":1800}
```

- 替换 model 为 doctor 显示的完整键。可选 effort 取该键声明的档位。id 使用字母数字、下划线或短横线。timeout 是每项任务整轮秒数，10–7200。默认只读。向提示词写明文件边界、验收标准和停止条件。不要将其他助手作为新的调度器。
- review 必须只读。提供独立材料，先独立回答再对照原结论。Codex 核实差异后自行修正，不自动采纳。
- 并行时 JSON 顶层改成 single 或 review 对象数组，1–8 项，各有独立工作目录。使用 parallel.py 替换 dispatch.py 并加 --workers 2（1–4）。不支持嵌套 Swarm 和并发续接。不要用进程池拆分来规避限额。
- swarm 用 dispatch.py，在单对象里设 mode 为 swarm、members 为 1–4（默认 2）。临时开启 agent-team，限制子级深度 1 和活跃成员数。成员在同一目录，事先分配不同文件。成员总数还有提示词约束与事后检查，活跃上限不等于总调用上限。检查 usage.json 的 sessions、tasks 和 tools 以及结果内容。缺失成员、任务未完成或证据不足时标记 team_unverified。不要将其描述为成功组队。
- 续接 single 或 review 时保持相同 mode、model、effort 和 write，去掉 files，增加 "resume":"work/run1/task1" 并填写新 prompt。仅使用可信的本脚本运行记录。原会话 ID 及原目录须匹配，沿用原 workspace，先保存原始成果。新运行记录写入新 --out。只按新增事件计算用量。不要同时向同一会话提交多个请求。
- 每项结果写在 --out/id 下。status.json 有状态、秒数、会话 ID、工具和退出码。answer.md 是最终回复，usage.json 是日志汇总。工作文件位于 status.json 的 cwd。运行时可以在另一个终端执行 monitor.py。
