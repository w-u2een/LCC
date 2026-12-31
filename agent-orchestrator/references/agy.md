# AGY 4.0 受管执行

先核对 agy models 和 agy usage，禁止输出账户身份。使用模型返回的完整 ID。Neon High 为 gemini-4-neon-high，Helium XHigh 为 gemini-helium-xhigh。仅在用户明确指定时考虑旧模型。缺失型号先报告，不静默替换。使用订阅额度，禁止额外付费。

## 推荐批次入口

在新建的非项目私有目录保存 UTF-8 JSON。对象键为成员 ID，值为任务。示例如下，实际执行时换成已授权的绝对本机路径和文件名。

```json
{
  "builder": {
    "model":"gemini-4-neon-high","effort":"high","mode":"single","role":"implement",
    "root":"D:/example/project","files":["src/title.ts","tests/title.ts"],
    "writes":["src/title.ts"],"delivery":"direct","timeout":900,
    "prompt":"按既定接口修复空标题。不得新增依赖。报告冲突、改动、测试和风险。"
  }
}
```

```powershell
$env:LUMI_RUN=[guid]::NewGuid().ToString('N').Substring(0,24)
$env:LUMI_TITLE='空标题修复'
$script="$HOME/.codex/skills/agent-orchestrator/scripts"
$manifest='D:/example/jobs/work.json'
$out='D:/example/jobs/run01'
conda run --no-capture-output -n py312 python -B "$script/batch.py" $manifest --out $out --bounded 1200
# 确认范围和摘要后在同一环境执行。替换 <digest>。
conda run --no-capture-output -n py312 python -B "$script/batch.py" $manifest --out $out --bounded 1200 --confirmed '<digest>'
conda run --no-capture-output -n py312 python -B "$script/jobs.py" result "$out/builder"
```

- 预览哈希绑定批次、目录、时限、成员、任务和材料。预览摘要只用于防止变化，不能代替授权。不要把敏感清单保存在项目版本库。运行目录含提示、工作副本、原件和输出。看板隐私不会清除这些文件。
- bounded 为不可续期批次时限，1 至 7200 秒。每项 timeout 为 10 至 7200 秒。排队时额度记录过期会阻止新启动。执行中允许主控离线，未提供硬金额保证。严格监督按 legacy.md 用 guard.py approve 配合 agy.py 和主动心跳。
- 单次最多 500 个明确的相对文件名，使用正斜杠，合计 64 MiB。writes 必须是 files 子集，可列出尚不存在的新文件，变更总量上限 32 MiB。不支持自动删除和重命名。角色可选 staff、explore、implement、review、research、process、test、brain。review 模式不授予写回。副本中的写权限并不等于系统级隔离。禁止将不可信脚本、私人凭据和不必要材料交给模型。
- 无文件时可省略 root/files/writes，保留原文本任务，单文件生成指定 format 为 html、svg、markdown 或 text。提示最长 8000 字符，可能出现在进程参数。工程默认流式，可显式 stream=false。
- direct 在供应商成功、文件清单和基线校验通过时自动写回。每个文件原子替换，多文件失败尽力回退，遇 rollback.json 须逐项对照 originals 和 changes.json。copy 只留成果不写回。已有用户改动优先，禁止强制覆盖。
- jobs.py wait 目录... --seconds 300 支持 --any。observe 只看状态。result 仅输出前 1200 字符及截断标记。recover 查看可恢复项。续接时新建批次和输出路径，将 resume 设为原成员绝对目录，保留原模型、权限、角色与文件范围，最多两轮。新会话重做去掉 resume。失败先核实草稿和供应商用量，禁止无条件重试。
- 看板的主控 token 只统计有日志样本覆盖的执行区间，包含同期工作，不包含完整的派单与事后验收。统计 Astra 效率须另做同题同标准对照。


## 4.0.1 故障处理

- 只读清单自动提供文件路径和 read_file 提示。源文件与审查时版本不同则保留答复，标记 source_changed，主控须重新核实。copy 无变更时记录 no_change，不认定功能完成。直接写回仍拒绝冲突。
- 长批次核对 batch-result.json 的 replan。额度记录超过 150 秒时，尚未启动的成员可能标记 quota_refresh_required。主控核实新快照后只为未启动项生成新清单、批次和目录。额度未知或耗尽时停止，禁止伪造心跳或复用旧许可。只有 premium 且无有效主控窗口时仍为未知。
- launcher 表示启动器收尾，成员 state 表示实际结果。exit_pending 先检查进程退出凭证。Windows .lck 是锁载体，文件存在不代表有人持锁，不要手工删除。
- 计量只取同一窗口一次，不累加成员采样。等待计数不含宿主外层工具。手动刷新在开启计量后查询两个账户快照，不启动推理。
