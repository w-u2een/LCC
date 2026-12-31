# 路由和计费

doctor.py 只列 Headless 的实际默认路由和 llm-pi-ai 显式模型。不会枚举远端供应商的全部别名。模型键为 provider/model，空档位列表表示不覆盖推理强度。桌面版的选择不能证明 Headless 含有该路由。路由缺失时先检查 profile，不能静默换模型。仅用临时 --patch，不永久修改默认模型。

凭据就绪信息仅为配置检查。若 Headless 关闭本地 credentials，除非该任务获准使用既有本地凭据，否则不打开。请勿打印凭据、请求正文、未过滤的 dump-config 或完整会话日志。拒绝把密钥写入清单和进程参数。

usage.py SESSION_ID [--after SEQ] [--rates PRICE_FILE] 会从 DSH_HOME/sessions 下读取对应 session.v4.jsonl.zstd 并递归核对 subagent/catalog。子会话独立记账，team 标识仅根会话持有。只累加已报告的 assistant/message.usage。inputTokens 已与 cacheReadTokens 分开时不要再次扣减缓存。不要重复加推理量。usage.requests 表示记录了用量的响应数，不能代替网关的请求账单。

可选 JSON 价格格式为 {"standard":[1,2,0.1,1.25],"threshold":100000,"long":[2,3,0.2,2.5]}。这里仅演示文件格式。四项依次是非缓存输入、输出、缓存读取、缓存写入的每百万单价。按单个请求判断超长上下文，无分段时省略 threshold 和 long。仅限全体同一计费规则时使用。没有用户提供或已核验的现价就不估价。真实扣费必须来自账单或用户反馈，脚本的 actual 始终为空。标题、重试、不同缓存期限和额外倍率可能产生差额。
