# Lumi Command Center 4.0.2

[4.0.1 稳定性验收](LCC-4.0.1-验收报告.md) · [4.0 使用与验收](LCC-4.0-验收报告.md) · [分工策略](agent-orchestrator/SKILL.md) · [受管批次](agent-orchestrator/references/agy.md)

这里是本机 LCC 的源码目录。日常修改直接在这里进行。已安装的全局 Skill 和插件通过 Windows 联接或符号链接读取这里的文件。移动、清空或切换此目录的版本会影响后续运行。

| 位置 | 内容 |
| --- | --- |
| [agent-orchestrator](agent-orchestrator/) | 全局 Skill、调度脚本、模型说明 |
| [dashboard](agent-orchestrator/dashboard/) | 看板、网页服务、事件与用量 |
| [market](market/plugins/lumi-command-center/) | 本地插件、原生侧栏与 MCP 桥接 |
| [archive/work](archive/work/) | 原开发工作区、设计评审、测试与早期版本 |
| [archive/outputs](archive/outputs/) | 历次交付、截图和启动器 |
| [rollback](rollback/) | 改版前的 2.2 程序快照 |

## 本机运行

在 Codex 里说「打开原生 Lumi 看板」，或运行 [独立网页版启动器](archive/outputs/Lumi%20Command%20Center.cmd)。原有插件和 Skill 入口保留。已打开的面板可能需要重新打开才能加载新代码。

运行数据仍由 D:\Spring\AgentOrchestrator 管理。保留它和用户目录下的全局 Skill 入口。历史数据库、访问链接与锁文件不在本仓库。旧目录的 work、outputs 和运行目录的 market、rollback 直接指向本项目，改动会同步生效。

## 隐私与恢复

archive、rollback 和 .local 已排除在 Git 之外。历史备份和日志可能含有私人内容，勿将整个目录公开或打包分享。插件配置含本机绝对路径。迁移时的文件哈希和入口映射见 .local，原始程序文件另存在两个磁盘的 migration-backup-20261228-191903 目录，实际位置见 .local/migration.txt。

在项目根目录运行以下离线回归检查。历史工作区里的构建、发布和备份脚本只作存档，部分会覆盖文件。

    conda run --no-capture-output -n py312 python -B archive/work/test-global.py

## 3.2 离线核查

以下检查使用临时数据库和模拟响应，不派发模型。浏览器测试需要 py312 内的 Playwright 与本机 Chrome。

    conda run --no-capture-output -n py312 python -B agent-orchestrator/tests/guard_test.py
    conda run --no-capture-output -n py312 python -B agent-orchestrator/tests/regression32.py
    conda run --no-capture-output -n py312 python -B agent-orchestrator/tests/browser32.py

更新后重新打开看板并让 Codex 重新加载插件，旧进程不会自动加载新版保护。保护数据库沿用 guard31.db，独立停机标志位于 D:\Spring\AgentOrchestrator\STOP.latched。不要删除标志或复用升级前的许可。恢复前先核对进程与上游账单。
