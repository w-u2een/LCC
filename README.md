<div align="center">

# Lumi Command Center

**在 Codex 里安排多智能体协作，在本机看清谁做了什么、改了哪些文件、哪些结果已经过验证。**

4.0.2 · Windows · Python 3.12 · Codex / MCP

[![Lumi Command Center 宣传片封面，点击打开 1080p 完整版](docs/media/LCC-Promo-Cover.png)](https://raw.githubusercontent.com/w-u2een/LCC/main/docs/media/LCC-Promo-1080p.mp4)

[▶ 观看完整宣传片 · 1080p · 37 MB](https://raw.githubusercontent.com/w-u2een/LCC/main/docs/media/LCC-Promo-1080p.mp4) · [快速开始](#快速开始) · [给 ChatGPT Lumi](#给-chatgpt-lumi) · [开发文档](#开发文档)

</div>

## LCC 能做什么

假设你想给一个项目补测试。你可以让主控先找出缺少覆盖的行为，把独立的测试文件分给不同工作者，最后在本机运行测试、检查差异。打开 Lumi 看板，你能沿着同一条任务记录追踪分工、进度和复核意见。

LCC 把这套流程拆成三个可以分别使用的部分。**本地看板**展示任务和用量，**Agent Orchestrator** 提供分工规则与执行脚本，**MCP 插件**让支持它的宿主从对话中调用这些能力。只想看看记录如何呈现时，无需配置模型账号。

| 你要做的事 | LCC 提供的能力 |
| --- | --- |
| 决定是否分工 | 简单任务由主控直接做（Direct），独立实现交给工作者（Lead），需要第二种思路时请工作者独立分析（Brain） |
| 同时处理一组文件 | Batch 支持 1–8 项独立任务，最多 2 项并发。先预览清单，再用摘要确认执行 |
| 控制修改范围 | 指定可读文件与可写文件，在副本中处理。可只交付副本，或在原件未变化时按清单写回 |
| 跟踪与复核 | 查看任务历史、成员进度和复核结论，导出报告。用量快照带时间戳，不能据此推算单项费用 |
| 控制运行时间 | 支持限时许可、严格监督和急停。等待不会自动续期，恢复前需核对进程和用量 |

## 快速开始

### 1. 获取源码

在 Windows PowerShell 中运行以下命令。需要 Git 和已初始化的 Miniconda。已有 Python 3.12 的 `py312` 环境时，跳过最后一行。

```powershell
git clone https://github.com/w-u2een/LCC.git
cd LCC
conda create -n py312 python=3.12 -y
```

### 2. 写入第一条本地记录

下面的示例创建独立的演示目录，关闭用量查询，只记录一条由主控完成的任务。请在同一个 PowerShell 窗口继续操作。

```powershell
$env:LUMI_HOME = Join-Path $env:LOCALAPPDATA 'LCC-Demo'
New-Item -ItemType Directory -Force $env:LUMI_HOME | Out-Null
$settings = Join-Path $env:LUMI_HOME 'settings.json'
if (!(Test-Path $settings)) { '{"meters":false}' | Set-Content $settings -Encoding ascii }

$control = '.\agent-orchestrator\dashboard\control.py'
conda run -n py312 python -B $control direct --title "Hello LCC" --text "已完成本地看板演示，未调用模型。"
conda run -n py312 python -B $control jobs
```

第一条命令会返回任务 ID，随后列表里应出现 `Hello LCC`。重复运行 `direct` 会新增记录。

### 3. 打开看板

```powershell
conda run -n py312 python -B $control open
```

浏览器会打开本机页面。在任务列表选中 **Hello LCC**，查看刚写入的记录，再试试右上角的「导出报告」。如果浏览器没有弹出，可在同一窗口运行以下命令查看启动错误。按 Ctrl+C 结束前台服务。

```powershell
conda run --no-capture-output -n py312 python -B .\agent-orchestrator\dashboard\server.py show
```

> 看板地址含访问令牌，请勿分享完整 URL。新开终端后需重新设置 `LUMI_HOME` 和 `$control`。演示设置只影响看板数据目录，运行保护模块仍使用固定路径 `D:\Spring\AgentOrchestrator`。演示时请勿操作全局急停或恢复。

## 接入 Codex 与工作者

以下步骤适用于需要从对话调用 LCC 的用户。克隆仓库不会自动注册工具。

1. **加载分工规则。** 将 [agent-orchestrator](agent-orchestrator/) 整个目录复制或链接到 `%USERPROFILE%\.codex\skills\agent-orchestrator`。已有安装时先核对目标，避免覆盖本地配置。
2. **配置 MCP。** 在 [插件目录](market/plugins/lumi-command-center/) 将 [配置示例](market/plugins/lumi-command-center/.mcp.json.example) 复制为 `.mcp.json`。把 `command` 改为本机 `conda.exe` 的绝对路径，把 `C:/path/to/LCC` 换成仓库路径。保留参数中的 `py312`，Windows 路径可使用正斜杠。
3. **启用插件。** 在支持本地插件市场的 Codex 中添加 [market](market/) 目录，安装并启用 `lumi-command-center`，重新加载后打开新会话。也可将示例中的 `lumi` 服务按宿主的 stdio MCP 配置格式注册。先确认工具列表中有 `lcc_route`、`lcc_status` 和 `lcc_dashboard`。
4. **按需接入 AGY。** 真实委派需要另行安装并登录 AGY CLI。检查保护目录所在的 D 盘可用且可写，再运行 `agy models` 和 `agy usage` 核实可用型号与额度。首个批次请按 [AGY 教程](agent-orchestrator/references/agy.md) 准备清单，先预览，核对文件、时限和交付方式后再执行。

### 可以直接这样说

| 场景 | 给 Lumi 的指令 |
| --- | --- |
| 检查接入 | 打开 Lumi 看板，告诉我最近一项任务的状态，不派发新任务。 |
| 只看方案 | 用均衡策略判断这个模块是否适合拆分。只给建议，不调用工作者。 |
| 独立复核 | 用 Brain 模式独立分析这个修复可能遗漏的边界条件，由主控逐条验证。 |
| 批量处理 | 先预览这两份文档的校对清单。只交付副本，不写回原件。 |

## 给 ChatGPT Lumi

> **接手提示**　LCC 是本地协作工具。你负责读懂用户目标、划定权限、决定分工并验证最终结果。Astra 是项目文档中对主控的称呼，Neon 和 Helium 是可选工作者。先确认当前会话能访问哪些文件和工具。

- **只有 GitHub 链接时**，可以解释架构、检查公开源码、拟定清单。仓库不包含用户的实时任务、额度或运行状态。没有本机连接时，明确说明哪些操作尚未执行。
- **能访问本机时**，先读 [SKILL.md](agent-orchestrator/SKILL.md) 和目标项目的约定。查历史用 `lcc_status`，打开看板用 `lcc_dashboard`。例如 `lcc_route({"kind":"implement","strategy":"balanced"})` 只给出本地建议，不会发起推理。
- **执行前**，区分只读分析、交付副本和写回原件。只传任务需要的材料。真实调用需要授权和有效许可，不自动购买额度，不在失败后自行更换供应商。
- **交付时**，分别说明工作者报告了什么、主控实测了什么、还有哪些未验证。主控独立完成的工作用 `lcc_direct` 记录一次，已有任务用 `lcc_report` 或 `lcc_review` 更新。

## 数据与运行边界

看板历史保存在本机 SQLite 数据库中。启用用量查询后，服务可能访问已配置的供应商。真实委派会把选定材料发送给对应服务。不要把密钥、患者信息、私人对话或整个工作目录交给工作者。

文件清单不能提供全盘隔离，多文件写回也无法保证全部成功或全部回退。发生冲突时先检查 `changes.json` 和 `rollback.json`。急停后请按 [保护与恢复说明](agent-orchestrator/references/legacy.md) 排查，保留停机标志，勿复用旧许可。

## 开发文档

- [看板与事件记录](agent-orchestrator/dashboard/) · [MCP 工具定义](market/plugins/lumi-command-center/lumi.py) · [调度脚本](agent-orchestrator/scripts/)
- [4.0 使用与验收](LCC-4.0-验收报告.md) · [4.0.1 稳定性验收](LCC-4.0.1-验收报告.md) · [3.2 保护机制验收](LCC-3.2-验收报告.md)

验收报告记录了当时的本机环境。部分历史路径和归档工具未随仓库发布。
