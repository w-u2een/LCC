# Lumi Command Center

在自己的 Codex 里分配任务、看多个 AI 并行工作，再由主控复核结果和文件改动。

[![点击打开 1080p 宣传片](docs/media/LCC-Promo-Cover.png)](https://raw.githubusercontent.com/w-u2een/LCC/main/docs/media/LCC-Promo-1080p.mp4)

[观看宣传片 · 1080p](https://raw.githubusercontent.com/w-u2een/LCC/main/docs/media/LCC-Promo-1080p.mp4)（部分浏览器会下载视频）

| 多人协作演示 · 模拟数据 | 本地看板 · 示例任务实拍 |
| --- | --- |
| ![模拟分工](docs/media/collaboration.png) | ![Windows 看板](docs/media/dashboard.png) |

**[下载 Windows x64 便携预览版](https://github.com/w-u2een/LCC/actions/runs/53001173603/artifacts/18344611980)** · [只体验离线演示](https://github.com/w-u2een/LCC/releases/download/v4.1.0-rc.1/demo.html) · [构建与验证记录](https://github.com/w-u2een/LCC/actions/runs/53001173603)

Windows 预览包未签名，下载需要登录 GitHub，构建保留至 2027-03-31，下载后先解压外层，再解压其中的 `Lumi-Windows-x64.zip`。`SHA256.txt` 对应内层文件。

## 我需要什么账号？

| 想做什么 | 需要什么 | 费用 |
| --- | --- | --- |
| 体验完整分工流程 | 下载并打开 demo.html，使用现代浏览器 | 离线模拟，无需登录 |
| 查看本机任务和报告 | Windows x64 便携包，已含 Python | 无需模型账号 |
| 让自己的 Codex 操作看板 | 已可用的 Codex，允许配置本地 MCP 工具 | 按已有 Codex 服务计费 |
| 让其他 AI 真实执行任务 | 另行安装并登录 AGY CLI，核实可用模型与额度 | 消耗对应服务额度。可选 DSH 中转可能额外收费 |

Lumi 是协作工具的名字。你可以继续用自己的 Codex 和提示词。文档里的 Astra 指负责决策和验收的主控，Neon 与 Helium 是可选工作者。只有 Codex 账号也能使用看板和主控记录，无法凭它获得其他服务的推理权限。

## 三步快速开始

1. **下载并解压**到固定的个人目录。无需 Git、Conda、D 盘或管理员权限。只看演示可直接打开下载的 `demo.html`。
2. **双击 Lumi.exe**，点「体验模拟协作」。观察 Neon 修复导出逻辑、Helium 补充测试，再看 Astra 复核。可以暂停、逐步推进、重播和查看报告。演示不会写入真实任务。
3. **打开本地看板**。首次使用没有历史记录是正常的。要从对话操作，先关闭 Codex，回到欢迎窗口点「一键配置 Codex」，核对路径并确认。重新打开 Codex，在新会话试试下面这句话。

> 请用 lcc_status 查看最近的任务，再用 lcc_dashboard 打开看板。只读，不调用工作者。

以后可双击 `Dashboard.exe` 直接打开看板。开发者可用 [源码启动方式](docs/setup.md)。MCP 自检验证本地服务能响应，宿主是否成功加载请在 Codex 中确认。普通网页聊天无法仅凭仓库链接读取你的电脑。

## 可以怎么用？

- **改代码前**　“判断这个模块适不适合拆分，只给方案。” 主控可以自己完成小修，也可以对独立问题征求第二种意见。
- **批量校对**　“先预览这两份文档的任务清单，只交付副本。” 支持 1–8 个独立任务，最多 2 项并发。
- **验收时**　“列出实际修改的文件、主控运行过的测试，以及仍未验证的结论。” 在看板回看进度、复核意见并导出报告。

## 隐私与安全

配置、历史、运行保护和急停标志默认位于 `%LOCALAPPDATA%\LumiCommandCenter`。自定义 `LUMI_HOME` 时请让所有进程使用同一个绝对路径。旧版用户请先阅读[升级说明](docs/setup.md)。不要同时运行两套保护目录。

看板仅监听本机。请勿分享带令牌的访问地址。本地数据库未加密，用量查询默认关闭。真实委派会向相应服务发送所选材料，请排除密钥、患者资料和私人对话。文件清单不提供全盘隔离。急停后仍需核实进程和上游费用，参阅[恢复说明](agent-orchestrator/references/legacy.md)。

## 开发者与进阶使用

[源码安装、备份和卸载](docs/setup.md) · [AGY 批次教程](agent-orchestrator/references/agy.md) · [分工规则](agent-orchestrator/SKILL.md) · [给 ChatGPT Lumi 的接手说明](docs/for-lumi.md)
