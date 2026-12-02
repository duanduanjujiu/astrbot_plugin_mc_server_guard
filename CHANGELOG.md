# 更新日志

本文档记录 AstrBot Minecraft 多服务器监控插件（AI 修改版）的版本更新历史。

---

## [1.2.2] - 2026-12

### 🔧 适配 AstrBot v4.30

升级到 AstrBot v4.30.2 后的兼容性检查与修正（本插件在 v4.30.2 上加载、监控正常，
以下为顺带发现的真实问题）：

- **QQ 官方主动消息 Markdown**：v4.30 起 QQ 官方机器人的主动消息默认按 Markdown
  渲染，旧配置项 `use_markdown` 被移除。本插件通知均为纯文本，现通过
  `MessageChain.use_markdown(False)` 显式关闭 Markdown（旧版本无该接口时自动跳过），
  避免 MOTD / 玩家名中的 `*`、`_`、`#` 被误解析成格式符号。
- **修正平台候选枚举名**：`PlatformAdapterType` 中 QQ 官方适配器是 `QQOFFICIAL`
  （无下划线），原代码写成 `QQ_OFFICIAL`，该候选永远不会命中；同时新增
  `_supports_group_send()`，只有真正提供 `client.api.call_action` 的 OneBot
  协议端（AIOCQHTTP）才会被用于旧版"纯群号"发送，避免误选不支持的适配器。
- **Python 3.12**：v4.30 起 AstrBot 强制 Python >= 3.12；本插件代码与测试已在
  Python 3.12.16 + AstrBot 4.30.2 环境验证通过（`requires-python >= 3.10` 保持不变，
  以兼容旧版 AstrBot）。
- 新增 `tests/test_services.py`（消息链 Markdown 关闭、群消息客户端能力检测、
  平台候选枚举名有效性），测试总数 63。

> v4.30 未发现影响本插件加载或运行的破坏性 API 变更；`Context.get_platform`
> 自 v4.0 起标记 deprecated 但仍可用，暂保持现状以避免引入不稳定的内部接口。

---

## [1.2.1] - 2026-10

### 🐛 修复：插件热更新后无法加载

- **现象**：v1.2.0 通过 AstrBot WebUI 更新后插件加载失败：
  `ImportError: cannot import name 'FetchResult' from 'minecraft_multi_monitor.models'`。
- **原因**：插件通过 `sys.path` 以顶层包名导入 `minecraft_multi_monitor`，而
  AstrBot 重载插件只会移除 `data.plugins.<plugin>` 模块，旧的顶层子包仍留在
  `sys.modules`。v1.2.0 新增的 `FetchResult`（以及 `address` 模块）在旧的
  `models` 缓存里不存在，于是更新后首次重载直接 ImportError。
- **修复**：导入子包前调用 `_purge_stale_package("minecraft_multi_monitor")`，
  只清理 `__file__` 位于本插件目录的模块，避免误删其他插件的同名包。此后
  插件更新后**直接重载即可生效，无需重启 AstrBot**。
- 新增对应单元测试（清理本插件目录内的缓存、保留其他目录的同名模块）。

---

## [1.2.0] - 2026-10

### 🚀 运行时健壮性与运维改进

- **通知发送异步化**：状态变化通知先入队，由后台 worker 串行发送。此前
  `notify()` 会在监控循环里同步 await（无可用平台时 `wait_for_platform_ready`
  最长等 12s），平台故障会拖慢整轮检测。队列上限 100 条，满时丢弃最旧通知。
- **新增 `/mc_reload`（管理员）**：重新读取 WebUI 配置并重建服务器列表 / 状态 /
  锁，若监控在运行则自动重启；同时清空 DNS 解析缓存。修改配置后不必再重载插件。
- **区分"解析失败"与"服务器离线"**：新增 `FetchResult` 错误分类
  （`resolve` / `timeout` / `network` / `protocol`）。DNS 或 SRV 解析失败只跳过
  本轮并记 warning，不再计入 `consecutive_failures`，避免本机 DNS 故障误报离线。
- **DNS 解析缓存**：`resolve_server_target` 增加 TTL 缓存（成功 300s、失败 30s），
  避免每轮轮询都重复解析 A/AAAA/SRV 记录。
- **IPv6 支持**：新增 `minecraft_multi_monitor/address.py`，统一处理
  `[2001:db8::1]:25566`、裸 IPv6 字面量与 `host:port`；旧版 `server_ip` 字段
  在拼接时自动补方括号，修复 `::1` 被错误拆成 `(":", 1)` 的问题。
- **`/mc_query` 并发 + 全局冷却**：多台服务器并发探测，并加 3 秒全局冷却，
  防止任何成员高频刷查询触发大量探测（查询仍对所有用户开放）。
- **ADMIN 门禁**：`/mc_start_server_monitor`、`/mc_stop_server_monitor` 现在与
  reset / reload / push_* 一致，仅管理员可调用。
- **日志降噪**：已降级的失联服务器把逐次重试的 WARNING 降到 DEBUG。
- **延迟展示**：Java SLP 探测到的 `latency_ms` 现在会显示为「📶 延迟」。
- **清理死代码**：移除未使用的 `software` / `map_name` 字段、`last_success_ts`、
  `RuntimeTarget.is_empty` 与未被使用的 `_monitor_tick` 空分支；`FetchResult`
  统一了拉取结果的返回形态。
- **测试**：单元测试增至 55 个用例，新增通知队列、错误分类、配置重载、
  IPv6、DNS 缓存、查询限流等覆盖。
- **CI**：新增 `.github/workflows/ci.yml`（ruff + unittest，Python 3.10/3.12）。

---

## [1.1.1] - 2026-10

### 🐛 协议健壮性修复

- **超时不再回退 Legacy Ping**：Python 3.11+ 的 `asyncio.TimeoutError` 是内建
  `TimeoutError` 的别名，而后者继承自 `OSError`，旧的回退条件
  `except (IncompleteReadError, ValueError, OSError)` 会把"服务器不可达"误判为
  "该换协议"。结果是丢包型离线服务器单轮探测耗时翻倍（5s × 2 协议 × 2 重试
  ≈ 20s）。现在超时直接失败，只有连接被关闭、响应异常、非超时网络错误才回退。
- **Legacy Ping 分片读取**：旧实现用单次 `reader.read(65536)`，`StreamReader.read()`
  只要缓冲区有数据就返回，慢链路/代理把响应拆成多个 TCP 段时会解析出错误的
  在线人数与空 MOTD。现改为循环读取直到 EOF 或空闲超时（2s），上限 64 KiB。
- **多服务器并发探测**：监控循环由串行 `for ... await` 改为 `asyncio.gather`，
  单台服务器超时不再拖慢其他服务器的检测节拍；单台异常仍互相隔离。
- **SRV 解析 IPv4 优先修正**：`resolve_host` 之前固定返回 `infos[0]`，当系统把
  AAAA 记录排在前面时会返回 IPv6；现在返回真正命中的 AF_INET 项。
- **Bedrock 默认端口修正**：未显式填写端口时，`server_type: bedrock` 使用 19132
  （旧逻辑固定 25565，基岩服会连不上）；Java 版仍为 25565。
- **SLP 响应体上限**：状态包长度超过 2 MiB 直接判为异常，避免异常/恶意服务端
  触发超大内存分配。

### 📦 规范与工程化

- **移除已废弃的 `@register` 装饰器**：AstrBot 3.5.19+ 会自动识别 `Star` 子类，
  插件元数据以 `metadata.yaml` 为准（见 AstrBot 官方插件开发文档）。
- **新增 `tests/` 单元测试**（30 个用例，`unittest`，无需启动 AstrBot）：
  覆盖 Legacy Ping 解析/分片读取、超时回退行为、Bedrock 默认端口、SRV 主机解析、
  上下线滞回与玩家进出 diff。
- **`pyproject.toml` 增加 ruff 配置**（`target-version`、`line-length`、
  lint 规则与 `main.py` 的 E402 例外），按开发文档要求统一格式化。
- README / `_conf_schema.json` 同步更新协议说明、默认端口、测试命令。

---

## [1.1.0] - 2026-09

### 📦 维护性重构（按 AstrBot 官方开发文档合规化）

- **命令名去空格**：`mc查询` 等含空格的命令被 AstrBot 解析成 `mc` + `查询` 两个 token，注册不上。已全部改为下划线：
  - `/mc查询` → `/mc_query`
  - `/mc重置监控` → `/mc_reset_monitor`（并加 ADMIN 权限）
  - `/mc推送目标` → `/mc_push_target`
  - `/mc推送测试` → `/mc_push_test`
  - 用户提示文本 / README / CHANGELOG / `_conf_schema.json` hint 同步
- **修复 `mc_reset_monitor` 竞态**：原实现直接替换 `server_states` / `server_locks`，运行中的 `_monitor_tick` 会孤立修改旧 `ServerState` 对象。改为 stop-then-reset：先 cancel + await monitor task（3s 超时），再清空状态；同时加 ADMIN 权限（之前任何用户可调用）。
- **`enable_auto_monitor` 默认值修复**：schema 默认 `true`，但 `load_settings` 兜底 `false`——静默不一致。现统一为 `True`。
- **默认值集中化**：把 `check_interval = 45` / `min 5` / `enable_auto_monitor` 默认值提取到 `models.py` 的常量；schema / config / resolve_check_interval 都引用同一处。
- **删除未文档化的 `servers` 字段兜底**：config.py 不再回退读取 `servers`，只支持 `server_entries`。
- **新增 `pyproject.toml`**：声明 `aiohttp` + `dnspython` 依赖和 `requires-python >= 3.10`，与 TS3 插件一致。
- **`metadata.yaml` 补 `short_desc` + `support_platforms`**：声明支持 `aiocqhttp` / `qq_official` / `satori`。
- **小修**：`safe_int` 异常从 `Exception` 收紧到 `(TypeError, ValueError)`。
- **作者归属**：author / repo URL 从 `pengjinrui` 改为 `duanduanjujiu`。

---

## [1.0.1] - 2026-09

### 🔀 聊天指令加 mc 前缀（避免与 astrbot_plugin_ts3_server_guard 冲突）

- `/查询` → `/mc_query`
- `/推送目标` → `/mc_push_target`
- `/推送测试` → `/mc_push_test`
- `/start_server_monitor` → `/mc_start_server_monitor`
- `/stop_server_monitor` → `/mc_stop_server_monitor`
- `/重置监控` → `/mc_reset_monitor`
- 旧指令名不再生效，请改用带前缀的新指令。

---

## [1.0.0] - 2026-09

### 初始发布（AI 修改版，基于 xlyang 上游 0.1.0）

- 本地 SLP / RAKNET 直连监控 Java/Bedrock 多服务器（沿用上游）
- 上下线滞回确认、单服务器异常隔离、防僵尸监控任务、失联降频
- 推送目标支持 UMO（`/mc_push_target <UMO|QQ群号|本群>`、`/mc_push_test`）
