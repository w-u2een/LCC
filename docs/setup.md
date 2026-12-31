# 安装、升级和卸载

## Windows 便携包

从仓库首页下载 Windows x64 预览包。核对 SHA256.txt 后完整解压到个人可写目录。预览版未签名，请遵循本机安全策略。

- 双击 Lumi.exe 进入引导。选「体验模拟协作」只打开离线 HTML。
- 双击 Dashboard.exe 直接打开本机看板。可右键发送到桌面创建快捷方式。已有服务会复用。没有活动任务时，服务空闲约 30 分钟后退出。
- 配置 Codex 前请关闭宿主。向导在 CODEX_HOME（默认用户目录下的 .codex）的 config.toml 添加一个 stdio MCP 服务，并创建 skills/agent-orchestrator 目录联接。请保持解压目录位置不变。若已有同名项，向导会拒绝覆盖。无需再添加插件市场。受组织策略限制时，先确认宿主允许自定义 MCP。
- 重新打开 Codex 后检查工具列表。仅显示「MCP 自检通过」说明本机服务能响应，不能证明宿主已加载或模型已登录。AGY 仍需独立安装、登录并检查额度。旧版 DSH 日志读取另需配置 zstd。

## 升级与移除

先停止任务，核实所有工作者退出并备份数据目录。4.0.x 的旧目录不会自动迁移。若需沿用，启动任何新版组件前将用户级 LUMI_HOME 设为旧数据目录的完整绝对路径，并重启所有相关程序。不要在旧实例仍运行或急停未解除时切换目录。

从便携版升级时，在旧目录打开 Lumi.exe，选择「移除 Codex 接入」。确认后移除本程序创建的目录联接和配置段。再解压新版并重新接入。遇到路径变化或配置冲突时停止操作，参考数据目录 backups 内的备份人工核对，避免覆盖其他改动。

卸载时完成移除接入，待看板服务退出后删除便携目录和自己创建的快捷方式。默认保留历史记录和配置备份。确认无在途任务、停机状态或其他共用实例后，可自行删除专属数据目录。备份可能含其他服务的敏感设置，请妥善保管。

## 源码运行

Windows x64 上使用含 Tk 的 Python 3.12。以下命令在仓库根目录执行，任选一种环境。

```powershell
# venv
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install PyYAML
.\.venv\Scripts\python.exe -B welcome.py

# uv
uv run --python 3.12 --with PyYAML welcome.py

# Conda
conda create -n lumi python=3.12 pyyaml -y
conda run -n lumi python -B welcome.py
```

持久接入请选择稳定的解释器路径。uv 临时环境适合体验，缓存清理后需重新配置。源码版 LCC-STOP.cmd 使用当前 PATH 的 Python，便携版优先使用内置解释器。急停后务必核实进程与账单。

[Codex MCP 配置参考](https://developers.openai.com/codex/mcp/) · [源码分工策略](../agent-orchestrator/SKILL.md)
