# Changelog

本项目的主要变更。格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## 2026-11-29

### 新增

- 为进程内短期记忆加入可选的滑动窗口与滚动摘要。保留最近的完整轮次，将移出窗口的历史合并进摘要。

### 修改

- 合并 Agent、用户、Workspace 和成员列表的分页参数处理，保留现有接口与分页行为。
- 直接运行 API 模块时复用 CLI 的服务启动逻辑。
- 将 Dashboard 的页面状态移回使用它的组件，移除两个 Pinia store、空壳组件与未使用的图标资源。
- 将工程评测指标与质量评测说明合并到 `docs/evaluation-framework.md`。

## 2026-11-11

### 新增

- Workspace 非 owner 成员可通过 `DELETE /api/v1/workspaces/{id}/members/{user_id}`
  删除自己的成员关系，无需 admin 角色
- 成员主动退出写入 `workspace.member.remove` 审计事件

### 修改

- 单条成员移除接口同时支持管理员移除他人与普通成员退出自己
- README、Workspace 文档与 TODO 同步成员自退出语义

### 修复

- 修复全新检出目录中默认 pytest basetemp 父目录未创建，导致 `tmp_path` fixture
  初始化失败的问题

### 技术记录

- 移除成员时先确认目标成员存在；仅当目标为调用者本人时绕过管理员角色检查，
  随后统一应用 owner 保护，避免普通成员删除他人或 owner 退出
- 非自退出请求在查询目标前先校验管理员角色，避免普通成员通过 `403` / `404`
  差异探测 Workspace 成员身份
- 新增 3 个 API 测试，覆盖普通成员自退出与审计、普通成员越权移除他人及
  owner 不可退出；另新增 1 个 pytest basetemp 回归测试，完整测试套件 766 项通过，
  `ruff check .` 与 `git diff --check` 通过
- 在设置运行级 basetemp 前创建 `.pytest_tmp` 父目录，避免本地历史目录掩盖
  CI 干净检出环境中的初始化缺陷

### 下一步计划

- 拆分用户名/密码登录所需的安全密码哈希、会话令牌与撤销审计
- 继续评估其他平台资源的安全批量更新与删除边界

## 2026-11-10

### 新增

- Workspace 成员新增 `DELETE /api/v1/workspaces/{id}/members/batch`：
  owner/admin 可在单次请求中原子移除最多 100 个非 owner 成员
- 批量移除响应返回请求数、实际移除数与 `missing_user_ids`，实际移除逐项写入
  `workspace.member.remove` 审计

### 修改

- `WorkspaceMemberRepository` 新增事务内批量移除能力
- README、Workspace 文档与 TODO 同步批量成员移除接口、边界和示例

### 修复

- 无

### 技术记录

- 批量接口先校验调用者角色并拒绝包含 owner 的整批请求，再在单个 SQLite 事务中
  删除实际存在的成员；缺失成员不阻塞其他合法移除
- 重复请求保持幂等，已不存在的成员进入 `missing_user_ids` 且不写审计
- 新增 8 个批量移除、权限、租户隔离、owner 保护、审计与输入校验测试

### 下一步计划

- 评估普通成员主动退出 Workspace 的权限与 owner 保护语义
- 拆分用户名/密码登录所需的安全密码哈希、会话令牌与撤销审计

## 2026-11-09

### 新增

- Workspace 成员新增 `PATCH /api/v1/workspaces/{id}/members/batch`，
  owner/admin 可在单次请求中原子更新最多 100 个非 owner 成员的角色
- 批量响应返回已更新成员、实际更新数量与 `missing_user_ids`，实际角色变化
  逐项写入 `workspace.member.update` 审计

### 修改

- `WorkspaceMemberRepository` 新增按用户批量读取与事务内角色更新能力
- README、Workspace 文档与 TODO 同步批量成员角色更新接口、边界与示例

### 修复

- 无

### 技术记录

- 批量接口先整体校验调用者角色、owner 保护和 owner 目标，再执行单事务写入；
  包含 owner 的请求不会留下部分更新
- 重复执行相同角色保持幂等，仅实际变化写入审计；缺失成员不阻塞其他合法更新
- 新增 9 个批量更新、权限、租户隔离、原子性与输入校验测试

### 下一步计划

- 评估 Workspace 成员批量移除与自退出语义
- 拆分用户名/密码登录所需的安全密码哈希、会话令牌与撤销审计

## 2026-11-07

### 新增

- Workspace 成员新增 `PATCH /api/v1/workspaces/{id}/members/{user_id}`，
  owner/admin 可将非 owner 成员调整为 `admin`、`member` 或 `viewer`
- 成员角色变更新增 `workspace.member.update` 审计事件，记录变更前后的角色

### 修改

- `WorkspaceMemberRepository` 与 `WorkspaceService` 新增角色更新能力，并复用
  Workspace 管理员权限、成员存在性与租户隔离校验
- README、Workspace 文档与 TODO 同步成员角色更新接口、保护规则和使用示例

### 修复

- 无

### 技术记录

- 保持 owner 唯一且不可通过成员接口变更：修改 owner 或分配 owner 角色分别
  返回 `403 permission_denied` 与 `422 validation_error`
- 角色未变化时保持幂等且不写无意义审计；实际变更写入
  `role: <old> -> <new>` 明细
- 新增 5 个 API/权限/审计测试，完整测试套件 745 项通过，
  `ruff check .` 与 `git diff --check` 通过

### 下一步计划

- 拆解用户名/密码注册与登录所需的安全密码哈希、会话令牌和撤销审计
- 继续评估其他平台资源的安全批量更新与删除边界

## 2026-11-06

### 新增

- Workspace 成员列表新增按 `user_id` 升序的稳定 keyset `cursor` 分页，
  响应通过 `next_cursor` 返回下一页位置，默认每页最多 100 条

### 修改

- `WorkspaceMemberRepository.list` 与 `WorkspaceService.list_members` 支持
  `after_user_id`、偏移量和每页上限，同时保留 `page/page_size` 页码分页
- README、Workspace 文档与 TODO 同步成员分页语义和使用示例

### 修复

- Workspace 遍历期间有新成员加入时，后续成员页不再因偏移量变化而重复或跳过

### 技术记录

- 游标复用现有 `KeysetCursor`，要求排序键与成员 `user_id` 一致且方向固定为
  升序；损坏、跨列表或方向不一致的游标返回 `422 validation_error`
- 每页多取一条判断是否存在下一页，`total` 始终为该 Workspace 的成员总数；
  新增 7 个参数化或独立 API 测试，完整测试套件 740 项通过，
  `ruff check .` 与 `git diff --check` 通过

### 下一步计划

- 评估 Workspace 成员角色更新接口，继续复用租户隔离与管理员权限校验
- 拆分用户名/密码登录所需的密码哈希、会话令牌与安全审计小任务

## 2026-11-05

### 新增

- Workspace 目录新增按数据库自增 `id` 升序的稳定 keyset `cursor` 分页，
  响应通过 `next_cursor` 返回下一页位置，默认每页最多 100 条

### 修改

- `WorkspaceRepository.list_for_user` 与 `WorkspaceService.list` 支持游标和页码
  分页，`total` 使用当前用户可见的 Workspace 总数
- README、Workspace 文档与 TODO 同步 Workspace 分页语义和使用示例

### 修复

- Workspace 新增后遍历目录时，后续页面不再因偏移量变化而重复或跳过记录

### 技术记录

- 游标复用现有 `KeysetCursor`，要求排序键与记录 id 一致且方向固定为升序；
  损坏、跨列表或方向不一致的游标返回 `422 validation_error`
- 每页多取一条判断是否存在下一页；新增 7 个参数化或独立 API 测试，覆盖并发新增、
  页码兼容、参数互斥与非法游标拒绝；完整测试套件 733 项通过，
  `ruff check .` 通过

### 下一步计划

- 评估 Workspace 成员目录的分页边界，并继续拆分用户名/密码登录所需的独立小任务

## 2026-11-04

### 新增

- 平台用户列表新增按数据库自增 `id` 升序的稳定 keyset `cursor` 分页，
  响应通过 `next_cursor` 返回下一页位置

### 修改

- `UserRepository.list` 与 `UserService.list` 支持 `after_id` 继续查询，
  同时保留原有 `page/page_size` 页码分页
- README、Workspace 文档与 TODO 同步用户目录分页语义和使用示例

### 修复

- 用户增长导致 offset 翻页位置漂移时，cursor 分页不再重复或跳过已读用户

### 技术记录

- 游标复用现有 `KeysetCursor`，要求排序键与记录 id 一致且方向固定为升序；
  损坏、跨列表或方向不一致的游标返回 `422 validation_error`
- 每页多取一条判断是否存在下一页；新增 7 个 API 测试，覆盖并发新增后的
  稳定翻页、页码兼容、参数互斥与非法游标拒绝；完整测试套件 726 项通过，
  `ruff check .` 通过

### 下一步计划

- 继续评估 Workspace/成员等平台目录的分页边界
- 推进用户名/密码登录设计，拆分密码哈希、会话令牌与安全审计的独立小任务

## 2026-11-03

### 新增

- 无

### 修改

- pytest 缓存恢复到标准 `.pytest_cache/`，仓库内临时测试目录改为每次运行唯一的
  `.pytest_tmp/tmp-<pid>-<timestamp>/`

### 修复

- 修复固定 `.pytest_tmp/tmp` 在受限或沙箱环境中残留拒绝访问 ACL 时，全部测试
  在 `tmp_path` 初始化阶段因 `PermissionError` 中断的问题

### 技术记录

- 在 `tests/conftest.py` 的 `pytest_configure` 阶段仅当调用方未显式指定
  `--basetemp` 时生成运行级临时目录，既保留测试产物在仓库内，也避免历史目录
  清理失败影响后续运行
- 完整测试套件 719 项通过（2 个依赖弃用警告），`ruff check .` 通过，
  `git diff --check` 通过

### 下一步计划

- 在网络与凭据可用时提交并推送积压的平台分页、批量操作和测试隔离变更

## 2026-11-01

### 新增

- Agent 新增单条部分更新接口 `PATCH /api/v1/agents/{name}`，未传字段保持原值，
  显式 `null` 可清空可空字段
- Agent 新增批量更新接口 `PATCH /api/v1/agents/batch`，单次最多更新 100 个
  当前 Workspace 可见的 Agent，并返回更新结果与 `missing_names`

### 修改

- `AgentRepository` 新增事务内批量补丁更新；`AgentService` 统一处理单条与批量
  更新，并为每个实际更新记录 `agent.update` 审计事件
- README、平台文档与 TODO 同步 Agent 更新语义、批量边界与生命周期进度

### 修复

- 兼容隔离回滚场景：`AgentRepository.update_many` 在单事务中执行，批次内任一
  合并结果校验失败会回滚整个 SQLite 批次

### 技术记录

- 使用 Pydantic `model_fields_set` 区分「未提供」和「显式传 null」；描述、
  工具与 metadata 的 `null` 分别归一化为空字符串、空数组与空对象，其余可空字段
  保持 `null`
- 批量更新按当前 Workspace 和名称定位记录，不存在或无权访问的名称统一进入
  `missing_names`；新增 13 个 API / Repository 测试，完整测试套件 705 项通过，
  `ruff check .` 通过

### 下一步计划

- 评估其他平台资源的批量更新边界，优先复用显式小批量、租户隔离和事务写入模式

## 2026-10-31

### 新增

- Agent 新增 `POST /api/v1/agents/batch-delete`，单次可按名称删除最多
  100 个当前 Workspace 可见的 Agent，并返回请求数、实际删除数和未找到的名称

### 修改

- `AgentRepository` / `AgentService` 新增事务内批量删除能力，每个实际删除的
  Agent 继续记录 `agent.unregister` 审计事件
- README、平台文档与 TODO 同步 Agent 批量删除的用法和批量操作进度

### 修复

- 无

### 技术记录

- 在单个 SQLite 事务内先确认当前 Workspace 的可见名称再删除，对不存在和无权
  访问的名称统一返回 `missing_names`，不泄露跨租户状态
- 请求拒绝空列表、重复名称、非法名称和超过 100 条的批次；新增 Repository、
  API、输入校验与写权限测试；完整测试套件 692 项通过，`ruff check .` 通过

### 下一步计划

- 评估 Agent 等资源的批量更新语义，并保持批量删除的显式、小批量边界

## 2026-10-30

### 新增

- API Key 新增 `POST /api/v1/api-keys/batch-revoke`，单次可吊销最多 100 条
  有效密钥，并返回请求数、实际吊销数和未找到的 ID

### 修改

- `ApiKeyRepository` / `ApiKeyStore` 新增事务内批量软删除能力，复用 Workspace
  可见性规则并保留审计记录
- README、平台文档与 TODO 同步批量吊销用法和 API 完善进度

### 修复

- 无

### 技术记录

- 在同一 SQLite 事务内先确认当前 Workspace 的有效 ID 再更新 `revoked_at`，
  对不存在、已吊销和无权访问的 ID 统一返回 `missing_ids`，不泄露跨租户状态
- 请求拒绝空列表、非正整数、重复 ID 和超过 100 条的批次；新增领域、API、
  Workspace 隔离与认证失效测试；完整测试套件 684 项通过，`ruff check .` 通过

### 下一步计划

- 评估 Agent 等其他资源的批量更新/删除语义，继续保留现有单条操作 API

## 2026-10-29

### 新增

- 长期 Memory 新增 `POST /api/v1/memories/batch-delete`，单次可删除最多
  100 条记录，并返回请求数、实际删除数和未找到的 ID

### 修改

- `MemoryRepository` / `LongTermMemory` 新增事务内批量删除能力，自动去重并
  复用 Workspace/user 可见性规则
- README 与 TODO 同步批量删除用法和后续批量操作范围

### 修复

- 无

### 技术记录

- 批量删除在单个 SQLite 事务中先确认可见 ID 再删除，避免返回未经实际删除的
  成功结果；对无权访问或不存在记录统一视为 `missing_ids`，不泄露跨租户状态
- 请求拒绝空列表、非正整数、重复 ID 和超过 100 条的批次；新增领域、API、
  Workspace/user 隔离与 OpenAPI 测试；完整测试套件 678 项通过，
  `ruff check .` 通过

### 下一步计划

- 评估 Agent 等其他资源的批量更新/删除语义，继续保留现有单条操作 API

## 2026-10-28

### 新增

- 无

### 修改

- pytest 的临时目录与缓存固定到已忽略的 `.pytest_tmp/`，避免受限环境无法写入系统
  `TEMP` 目录

### 修复

- 修复自动化沙箱内直接执行 `pytest` 时，全部测试在 `tmp_path` 初始化阶段因
  `PermissionError` 中断的问题

### 技术记录

- 使用 pytest `--basetemp` 和 `cache_dir` 将测试产物留在仓库内；完整测试套件
  670 项通过，`ruff check .` 通过
- 完成并验证 API Key 与 Audit 列表的稳定 keyset 游标分页收尾，包括并发新增、
  软删除、跨列表游标、损坏游标与排序方向校验

### 下一步计划

- 评估批量删除 / 批量更新的最小安全边界，并保留现有单条操作 API

## 2026-10-25

### 新增

- Audit 列表支持稳定的 keyset `cursor` 分页，通过响应头 `X-Next-Cursor`
  返回下一页位置

### 修改

- `AuditRepository.list` 与 `AuditLog.list` 增加可选 `cursor`，按
  `created_at + id` 定位，继续兼容原有 `limit` / `offset` 查询
- `GET /api/v1/audit` 保持 JSON 数组响应不变；游标模式禁止与非零
  `offset` 混用，并校验排序方向
- `README.md`、`docs/platform.md`、`TODO.md` 同步 Audit 分页用法和进度

### 修复

- 无

### 技术记录

- 为兼容既有数组响应，将下一页游标放在 `X-Next-Cursor` 响应头，而不是引入
  会改变响应结构的 envelope；每页多取一条判断是否还有下一页
- 游标记录时间戳与整数记录 id，并以相同方向和两个键做 keyset 查询，避免
  同时间戳记录及翻页期间新增记录导致重复或遗漏
- 新增 8 个存储与 API 测试，覆盖双向翻页、新增记录、末页、损坏/跨列表游标
  以及游标与 offset 的互斥校验

### 下一步计划

- 评估批量删除 / 批量更新的最小安全边界，并保留现有单条操作 API

## 2026-10-23

### 新增

- API Key 游标分页补充页大小边界测试，以及游标越过末条后的空页测试

### 修改

- 无

### 修复

- 无

### 技术记录

- 完成 API Key 列表稳定游标分页的收尾验证：新增与吊销密钥不会使后续页面
  重复或跳过记录；非法页大小和不兼容游标返回结构化的 `422 validation_error`
- 后端全量测试通过，`ruff check .` 通过

### 下一步计划

- 将 cursor 分页推广到 Audit 列表（需同时处理数组响应兼容性），再评估批量操作

## 2026-10-16

### 新增

- API Key 列表接口 `GET /api/v1/api-keys` 支持 `limit` 与稳定的 keyset `cursor`
  分页，响应新增 `next_cursor`

### 修改

- `ApiKeyRepository.list` / `ApiKeyStore.list` 新增 `limit` 与 `after_id` 参数，
  可按上一页最后一条记录的 id 继续查询
- `total` 语义明确为过滤后的总数（原为「返回条数」，密钥数量少时两者相同）
- 分页模块新增 `ensure_cursor_row_id`，统一校验指向 SQLite 整数主键的游标；
  Memory 列表路由改为复用它，删除重复的本地校验
- `docs/platform.md`、`README.md` 补充 API Key 列表分页用法

### 修复

- API Key 列表原先无上限返回全部密钥；现在默认每页 50 条，避免密钥数量增长后
  一次响应过大

### 技术记录

- 该列表沿用升序 `id` 排序，游标同时记录排序键与记录 id 并要求两者一致，
  因此 Agent 名称游标、Run History 时间游标等跨列表游标都会被拒绝（422）
- 每页多取一条记录判断是否还有下一页，末页不返回多余的 `next_cursor`
- 新增 12 个测试（API 11 个 + Repository 1 个），测试总数 647 → 659；`ruff check .` 通过

### 下一步计划

- 将 cursor 分页推广到 Audit 列表（需同时处理数组响应兼容性），再评估批量操作

## 2026-10-15

### 新增

- 长期 Memory 列表接口 `GET /api/v1/memories` 支持稳定的 keyset cursor 分页，
  响应新增 `next_cursor`

### 修改

- `MemoryRepository.list` 与 `LongTermMemory.list` 支持从时间戳 + 记录 ID 游标继续查询
- `README.md` 与 `TODO.md` 同步 Memory 分页用法和 API 完善进度

### 修复

- Memory 翻页期间删除上一页记录时，后续页面不再依赖偏移量，因此不会跳过剩余记录

### 技术记录

- 复用现有 URL-safe `PaginationCursor`，按 `created_at DESC, id DESC` 查询；每页多取一行，
  仅在确有下一页时返回游标，并拒绝非整数 ID、错误排序方向和损坏的 cursor
- 新增 7 个分页与边界测试，测试总数 640 → 647；`ruff check .` 通过

### 下一步计划

- 将 cursor 分页推广到 Audit / API Key 列表，再评估批量操作的最小安全边界

## 2026-10-14

### 新增

- Agent 列表接口 `GET /api/v1/agents` 支持稳定的 keyset cursor 分页，响应新增 `next_cursor`
- 分页模块新增 `KeysetCursor` 与 `encode_keyset_cursor` / `decode_keyset_cursor`，
  可按字符串排序键（如 Agent 名称）记录游标位置

### 修改

- `AgentRepository.list_records` 与 `AgentService.list` 支持 `cursor` / `order` 参数，
  每页多取一行判断是否还有下一页，避免末尾出现空页
- `GET /api/v1/agents` 的 `page` / `page_size` 改为可选并保持原有默认值，页码分页行为不变
- `/api/v1/runs` 复用统一的 `ensure_cursor_order` 校验，删除重复实现
- `docs/platform.md`、`README.md` 补充 Agent 列表分页用法与 cursor 复用限制

### 修复

- 无

### 技术记录

- Agent 以唯一 `name` 排序，因此游标记录名称位置而不是创建时间；两种游标都带版本标记，
  跨接口或跨列表复用会返回 `422 validation_error`，不会静默给出错误结果
- `cursor` 与 `page` 互斥，但可与 `page_size` 组合（游标模式下 `page` 恒为 1）；
  翻页期间新增或删除 Agent 不会重复或跳过记录
- 新增 12 个测试（分页 API 10 个 + Repository 2 个），测试总数 628 → 640，`ruff check .` 通过

### 下一步计划

- 将 cursor 分页推广到 Memory / Audit / API Key 列表接口，并补充批量操作能力

## 2026-09-21

### 新增

- Run History 新增稳定的 keyset cursor 分页，响应通过 `next_cursor` 返回下一页位置

### 修改

- `/api/v1/runs` 在保留 `page/page_size` 与 `limit/offset` 的同时，统一按创建时间和
  `run_id` 排序，避免同一时间戳下的分页重复或遗漏

### 修复

- 无

### 技术记录

- 使用不透明的 URL-safe Base64 cursor 记录最后一条记录的 `created_at`、`run_id` 和排序方向；
  Repository 用参数化 keyset 条件查询，不引入新依赖，也不改变旧客户端的响应结构
- 新增 8 个 cursor/API 测试；全量测试增至 628 passed，`ruff check .` 通过

### 下一步计划

- 将 cursor 分页抽象推广到其他列表接口，并补充批量操作能力

## 未发布

### 新增

- **Phase 4 — Production Engineering**
  - Evaluation 2.0：JSONL Dataset、Case/Result/Run 契约、规则 Evaluator、
    工具轨迹评分、可选 LLM Judge、并发 Runner、Report 与 Baseline/Candidate 回归
  - 新增 Evaluation API：`POST /api/v1/evaluations/run`、列表与详情；后台任务按 Workspace 隔离
  - 新增 20 个可运行 Benchmark：Tool Calling / Memory / Planning / Multi-Agent / Safety
  - OpenTelemetry：`http.request` / `agent.run` / `llm.call` / `tool.call` /
    `repository.query` Span，敏感属性过滤，OTLP HTTP 导出
  - Prometheus：运行、LLM、Tool、token、timeout 指标；默认关闭，`/metrics` 按需启用
  - Docker：多阶段 Python 3.11 image、非 root 用户、healthcheck、Compose 与 `.agentos` volume
  - GitHub Actions：Python 3.11 上自动执行 ruff、pytest 与 docker build，无真实收费密钥
  - Reliability：SSE cancellation 传播、统一 Tool timeout、parallel-safe Tool 并发、
    有界 TTL Web cache、Memory context character/token budget
  - Cost：可配置 model pricing map，按真实 TokenUsage 计算 `estimated_cost`；
    没有价格时为 `null`，不硬编码厂商价格
  - Dashboard 新增 `/api/v1/dashboard/reliability`；Evaluation Report 复用同一组
    timeout / tool error / LLM error / max iteration / cancelled 指标
  - 文档新增 `docs/evaluation-framework.md`、`docs/telemetry.md`、
    `docs/deployment.md`、`docs/reliability.md`
  - 测试增至 **619 passed**，`ruff check .` 全通过
  - 备注：当前开发机未安装 Docker，Dockerfile/Compose 做结构测试，实际镜像构建由 CI 验证


- **Multi-Tenant Agent Platform（Phase 3）**
  - 新增 users / workspaces / workspace_members 数据模型与 API
  - 请求上下文、日志、Audit 增加 `user_id` / `workspace_id`
  - Agent / Run / Memory / API Key / Audit / Dashboard / Evaluation 全部按 Workspace 隔离
  - Agent 唯一约束迁移为 `(workspace_id, name)`
  - Memory 支持 user scope 与 workspace scope
  - 新增 tools / workspace_tools / agent_tools、风险等级和 ToolSpec 可见性过滤
  - 新增 workspace_quotas、Usage API、Run 配额校验和 RateLimiter 429
  - Dashboard 新增 `/dashboard/usage`
  - 旧数据库自动迁入 default Workspace，无需删除数据库
  - 新增 8 组多租户测试，测试总数增至 **573 passed**

- **Agent Platform MVP（Prompt 第四轮）**
  - `agents` 表升级为结构化字段，并保留 `payload` 兼容旧数据库
  - 新增 `AgentService`：创建、分页列表、详情、删除和生命周期审计
  - Agent API 支持 `page/page_size`，返回完整配置、`id` 与时间戳
  - Run History 同时支持 `page/page_size` 与 `limit/offset`，新增 `token_usage`
  - 新增 Dashboard 只读接口：`overview` / `tools` / `errors`
  - `ToolRepository` 从审计事件聚合工具调用次数，不复制统计表
  - Evaluation Summary 增加顶层 `average_latency` / `average_tokens` / `average_tool_calls`
  - 新增 `dashboard:read` 权限并纳入默认数据库密钥权限
  - 新增 44 个平台测试，测试总数增至 **532 passed**

- **数据库与评估模块结构对齐**
  - 新增 `agentos.database`：`DatabaseManager`、连接管理、schema 迁移账本、
    `Repository` 基座与 `database/models.py`
  - 新增 `agentos.evaluation`：`metrics.py` / `collector.py` / `report.py`，
    保留 `runtime.evaluation` 兼容导入
  - RunRepository 对齐 `create_run` / `finish_run`，MemoryRepository 对齐
    `save_memory` / `search_memory`，既有方法继续可用
  - `core.database` 保留兼容入口，现有 API 返回格式不变
  - 新增数据库迁移、Repository 与 Evaluation 结构性测试
  - 测试增至 488 个用例；新增 `tests/test_database_package.py`、`tests/test_repository.py` 与 `tests/test_evaluation_package.py`

- **API Key 权限系统（阶段 2 安全增强）**
  - 新增 `runtime/api_keys.py`：`Permission` / `ApiKeyIdentity` / `ApiKeyStore`
  - 静态配置密钥作为管理员引导，数据库密钥支持命名、权限、签发、列表与软吊销
  - `api_keys` 表只保存 SHA-256 哈希；明文只在签发响应返回一次
  - 新增路由级 `require(permission)`，所有业务路由接入最小权限检查
  - 工具执行点校验 `tool:execute`，避免绕过路由直接执行工具
  - 新增 `GET/POST /api/v1/api-keys` 与 `DELETE /api/v1/api-keys/{id}`
  - 新增 24 个安全测试，覆盖密钥生命周期、权限边界与工具执行鉴权

- **Tool Calling（阶段 1 首项）**：模型可通过工具与外部世界交互，Runtime 自动执行工具并回填结果
  - `runtime/tools.py`：`Tool` 抽象基类、`FunctionTool` 快捷封装、`ToolRegistry` 注册表与执行器
  - 参数校验：按工具声明的 JSON Schema 校验 `required` / `type` / `enum`，未引入额外依赖
  - 错误回填：工具不存在、参数非法、执行抛异常都转为 `is_error` 结果回填给模型，不中断整次运行
  - 内置工具：`get_current_time`（按 UTC 偏移返回时间）、`calculate`（AST 白名单算术求值，不使用 `eval`）
  - `llm/base.py`：新增 `ToolSpec` / `ToolCall`，`LLMResponse.tool_calls` 与 `CompletionOptions.tools`
  - `OpenAICompatibleLLMClient`：请求体写入 `tools`，响应解析并归一化 `tool_calls`
  - Runtime 多轮循环：`_should_continue` 检测到工具调用即继续，`max_iterations` 兜底并记录 `tool_call_count`
  - API：新增 `GET /api/v1/tools`，`Agent.tools` 字段贯通注册与运行，`/health/ready` 返回工具数量
- **可观测性：trace 贯穿与审计日志**
  - 新增 `trace_id` / `tool_name` / `actor` 三个上下文字段，
    与既有 `request_id` / `run_id` / `agent_name` 一起构成完整链路
  - 上下文新增 `bind()` 上下文管理器，支持一次绑定多个字段并自动按相反顺序还原；
    字段名拼错直接抛 `ValueError`，不静默忽略
  - 请求中间件生成或透传 `X-Trace-ID`，响应头回显；
    整段请求都在绑定内，访问日志因此也带上 trace_id
  - 工具执行期间绑定 `tool_name`，一次运行调多个工具时日志不再混在一起
  - 认证中间件在密钥匹配后绑定 `actor`（当时为密钥指纹，后续升级为数据库密钥名称）
  - 新增 `runtime/audit.py` 与 `audit_logs` 表：记录「谁、什么时候、
    对什么做了什么、结果如何」，四个动作 `agent.run` / `tool.execute` /
    `agent.register` / `agent.unregister`
  - 审计的上下文字段**全部自动从 contextvars 取**，调用方只需说明做了什么
  - 新增 `GET /api/v1/audit`，支持按 action / actor / run_id / status 过滤与排序
  - 新增 `docs/observability.md`
- **数据持久化层重构**：统一 Database + Repository 两层
  - `database/connection.py`（当时为 `core/database.py`）：`Database` 统一管理连接、建目录、建表与事务
    —— 之前三个存储各写了一份 `mkdir + connect + executescript` 的重复逻辑
  - `runtime/repositories.py`：`AgentRepository` / `RunRepository` / `MemoryRepository`
    把 SQL 与「行 ↔ 模型」的转换从业务对象里搬出来
  - 三个存储改为薄外壳：只保留业务语义（重名冲突、容量淘汰、检索词抽取），
    **公开接口完全不变**，既有导入路径（`RunRecord` / `MemoryRecord`）也照常可用
- **Agent 注册表默认持久化**：`AGENTOS_REGISTRY__PERSIST` 默认改为 `true`，
  Agent 定义开箱即落盘 SQLite，不再需要显式开启
- **运行历史支持排序**：`GET /api/v1/runs?order=asc|desc`（默认 `desc` 最新在前）
- **Evaluation 基础模块**：
  - `runtime/evaluation.py`：基于运行记录聚合四类指标
    - 延迟：avg / p50 / p95 / max（线性插值分位数）
    - token：prompt / completion / total / 每次运行均值
    - 成功率：completed / 总数
    - 工具调用：合计 / 均值 / 单次最多 / 多少运行用了工具
  - `GET /api/v1/evaluation/summary`：支持按 `agent` 与 `since` 圈定范围
  - 刻意**不做质量评估**（回答好坏、是否幻觉）—— 那需要评测集与裁判模型，属后续阶段
- **SQLite 存储的健壮性修复**：目录或文件被外部删除后自动恢复
  - 此前三个存储（runs / memory / registry）只在 `__init__` 里建目录，
    运行期间手工清空 `.agentos/` 会让后续所有操作报
    `sqlite3.OperationalError: unable to open database file`（接口直接 500）
  - 改为每次连接都确保父目录存在；数据库文件是新建的则重建表结构
  - 覆盖两种场景：目录被删、只删 db 文件
- **运行记录持久化与历史查询**：解决「跑完就查不到」
  - `runtime/run_store.py`：`RunStore` / `RunRecord`，落盘 SQLite
  - 结构化字段（agent / session_id / status / created_at / tokens）建列用于过滤排序，
    完整结果序列化进 `payload` 列，避免给 `RunResult` 加字段就改表
  - **成功与失败都记录** —— 失败的运行同样需要留痕
  - 容量上限 `max_records`（默认 10000），超出按时间淘汰最旧的
  - Runtime 在 `run_stream` 成功/异常分支分别写入，两种运行方式都能覆盖
  - API：新增 `GET /api/v1/runs`（分页 + agent/session/status 过滤）
    与 `GET /api/v1/runs/{run_id}`（含完整消息轨迹）
- **Swagger UI 支持 API Key 认证**：浏览器里也能验证接口
  - 认证是中间件实现的，路由上没有声明依赖，FastAPI 不会自动生成
    `securitySchemes`，Swagger UI 也就没有地方填 Key，点任何接口都只能拿到 401
  - 新增 `install_api_key_security_scheme()`：手动注入 `APIKeyHeader` 安全方案，
    让 Swagger 出现 **Authorize** 按钮
  - 未开启认证时不注入，避免给免认证部署造成误导
  - `AGENTOS_AUTH__HEADER_NAME` 会同步反映到安全方案里
- **JSON 响应补上 charset**：修复 PowerShell 5.1 读接口中文乱码
  - 根因：Starlette 只在 `text/*` 上自动补 charset，`application/json` 不带；
    而 PS 5.1 的 `Invoke-WebRequest` 在没有 charset 时按 **ISO-8859-1** 解码
  - 新增 `JSONCharsetMiddleware`，统一给 `application/json` 响应补 `charset=utf-8`
  - 用中间件而不是自定义响应类：FastAPI 内置的 `/openapi.json` 直接返回
    `JSONResponse`，绕过 `default_response_class`，只有中间件能覆盖
  - 现在 `(Invoke-WebRequest $url -UseBasicParsing).Content` 直接可用，
    不再需要手动 `[System.Text.Encoding]::UTF8.GetString(...)`
- **Agent 持久化**：Agent 定义落盘 SQLite，重启不再丢失
  - `runtime/sqlite_registry.py`：`SQLiteAgentRegistry`，接口与内存版一致
  - 存储用 JSON payload 列而非逐字段建列，避免 Agent 模型演进时频繁改表
  - `runtime/registry.py` 抽出 `build_registry()`，按 `persist_path` 决定实现
  - 默认 Agent 缺失时补种，已存在的不覆盖（自定义不会被重启冲掉）
  - 删除同样持久化，避免「删掉的 Agent 重启后复活」
  - 新增 `RegistrySettings`：`AGENTOS_REGISTRY__PERSIST` / `__DB_PATH`
- **API Key 认证**：补齐最关键的鉴权缺口（此前任何客户端都能读全部会话与记忆）
  - `api/auth.py`：`APIKeyMiddleware`，纯 ASGI 实现，统一拦截所有 HTTP 请求
  - **默认关闭**，本地开发不受影响；对外暴露时设置 `AGENTOS_AUTH__ENABLED=true`
  - **失败关闭**：开启但未配置密钥时拒绝所有请求，配置失误不会变成安全漏洞
  - **常量时间比较**（`secrets.compare_digest`），避免通过响应时间反推密钥
  - 放行 `OPTIONS` 预检与健康探针 / 文档路径
  - 中间件顺序调整：CORS → 请求上下文 → 认证 → 路由，401 也带 `request_id` 并进访问日志
- **Multi-Agent（多 Agent 协作与消息路由）**：
  - 把 Agent 暴露成工具：新增 `delegate_to_agent`，主 Agent 可把子任务交给专门角色
  - `runtime/agent_tools.py`：`DelegateToAgentTool`，工具描述**运行时动态列出可用 Agent**
  - **深度限制**：委托链最多 3 层，深度存 `contextvars`，并发运行独立计数
  - **子 Agent 无状态运行**：父级需给出自包含任务，子 Agent 不读写父级会话记忆，避免上下文污染
  - 拒绝自我委托（A 委托给 A），避免无意义递归
  - `AgentRuntime` 新增 `enable_delegation` / `max_delegation_depth` 配置
  - API 的 `ToolSummary` 改用 `tool.spec()`，展示模型真正看到的动态描述
- **Planning（任务分解与执行计划）**：Agent 动手前先拆解任务并跟踪进度
  - `runtime/planning.py`：`ExecutionPlan` / `PlanStep` / `StepStatus`，
    计划存在 `contextvars` 里，**天然按运行隔离**，并发运行互不干扰
  - `runtime/plan_tools.py`：`create_plan` / `update_plan_step` 两个工具
  - Runtime 在**每轮调用模型前**把当前计划并入系统提示词，模型始终看得到进度
  - `RunResult.plan` 与 `RunResponse.plan` 暴露最终计划，便于观测
- **流式回复**：`POST /api/v1/runs/stream` 以 SSE 逐段推送
  - `llm/base.py`：新增 `StreamChunk` 与 `LLMClient.stream()`；
    默认实现退化为一次性返回，不支持流式的提供方无需改动
  - `OpenAICompatibleLLMClient.stream()`：解析 SSE，`tool_calls` 分片按 `index` 聚合，
    并请求 `stream_options.include_usage` 以拿到 token 用量
  - `AgentRuntime.run_stream()`：产出 `start` / `delta` / `tool_call` / `tool_result` / `end` / `error` 事件
  - `AgentRuntime.run()` 重构为 `run_stream()` 的薄封装，消除两份执行循环
  - 文本增量**边收边发**，不做整段缓冲
- **长期记忆**：跨会话持久化的记忆存储与检索
  - `runtime/long_term_memory.py`：基于 SQLite 的 `LongTermMemory`，进程重启不丢
  - 检索用关键词加权匹配：查询切成英文词与中文二元组，按命中词长度排序
    （SQLite 内置 FTS5 对中文支持差，两个字的中文词都召不回，故不走 FTS）
  - `runtime/memory_tools.py`：`remember` / `recall` 两个工具，由模型自行决定记什么
  - Runtime 新增自动召回：运行前把相关记忆并入系统提示词
  - API：新增 `GET/POST/DELETE /api/v1/memories`
  - 数据库默认落在 `.agentos/memory.db`，已加入 `.gitignore`
- **联网工具**：Agent 可以抓取网页与联网检索
  - `runtime/web_tools.py`：`fetch_url`（网页转纯文本）与 `web_search`（Tavily 兼容搜索）
  - `fetch_url` 带 SSRF 防护：仅允许 http/https，且目标必须解析到公网地址；
    回环、内网、链路本地、保留地址（含云元数据 `169.254.169.254`）全部拒绝
  - 重定向逐跳重新校验，避免「先给公网地址再 302 到内网」绕过
  - HTML 用标准库 `html.parser` 转纯文本，跳过 script/style，不引入新依赖
  - `web_search` 仅在配置 `AGENTOS_TOOLS__WEB_SEARCH_API_KEY` 时注册
  - `truncate_text` 提取为公共工具函数，供本地工具与联网工具复用
- **会话短期记忆**：Agent 可在多轮对话中记住上下文，**默认开启**
  - `runtime/memory.py`：`MemoryStore` 进程内实现，按 `session_id` 隔离会话
  - 不传 `session_id` 时落到默认会话 `default`，开箱即用；
    把 `AGENTOS_MEMORY__DEFAULT_SESSION_ID` 设为空字符串可恢复无状态
  - 优先级：显式 `session_id` > 显式 `history`（调用方自行管理）> 默认会话
  - 双容量约束：单会话消息数上限 + 全局会话数 LRU 淘汰
  - 截断按完整轮次对齐，避免拆散 `assistant(tool_calls)` 与 `tool` 结果
  - Runtime 新增 `session_id` 参数与 `RunResult.session_id`
  - API：`RunRequest.session_id`，新增 `GET/DELETE /api/v1/sessions`
- **本地工具集**：让 Agent 具备编码助手式的文件与命令能力
  - `runtime/sandbox.py`：`WorkspaceSandbox` 路径沙箱（拒绝 `..` 逃逸、外部绝对路径、
    指向外部的符号链接）与敏感文件黑名单（`.env`、私钥、API Key、`secrets/` 等）
  - `runtime/local_tools.py`：`list_directory` / `read_file` / `search_text` / `write_file` / `run_command`
  - `write_file` 默认拒绝覆盖已有文件，需模型显式传入 `overwrite=true`
  - `run_command` **默认关闭**，需 `AGENTOS_TOOLS__ALLOW_SHELL=true` 显式开启，带超时与输出截断
  - 新增 `ToolsSettings` 配置段：沙箱根目录、写/命令开关、读取与输出限额
  - 工具注册表按配置动态生成，未启用的能力不会出现在暴露给模型的工具列表中
- `examples/qwen_smoke.py`：真实模型冒烟测试脚本，走「配置 → LLM 客户端 → Agent Runtime」全链路，
  输出耗时与 token 消耗，支持 `--model` / `--models` 切换模型
- `.vscode/tasks.json`：VS Code 一键任务（启动服务、热重载、真实模型冒烟、测试、代码检查、安装依赖）
- `.vscode/settings.json`：默认解释器指向 `.venv`，启用 pytest 面板
- `.gitattributes`：统一换行符为 LF，避免跨平台无意义 diff

### 修改

- `.env.example` 补充阿里云百炼 / DashScope OpenAI 兼容模式与专属工作空间（MaaS）配置示例

### 安全

- `.gitignore` 新增密钥文件忽略规则：`*apiKey*.csv`、`*apikey*.csv`、`*-apiKey-*.*`、`secrets/`

### 技术记录

- Tool Calling 采用「模型决策 + 服务端执行」分离：模型只返回工具名与 JSON 参数，
  执行与校验全部在 `runtime` 层完成，`llm` 层只做协议编解码，保持依赖方向 `api → runtime → llm` 不变
- 工具参数用 JSON Schema 声明，只校验 `required` / `type` / `enum` 子集，避免为此引入 `jsonschema` 依赖
- 工具执行失败不抛异常而是回填错误文本，让模型有机会自我修正，同时保证单次工具故障不拖垮整个会话
- 内置时间工具刻意使用 `datetime.timezone` 固定偏移而非 `zoneinfo`：后者在 Windows 上需要额外的 `tzdata` 包
- 测试增至 97 个用例，新增 `tests/test_tools.py`（34 个）并扩展 Runtime / API / LLM 客户端的工具调用覆盖
- 本地工具采用「路径沙箱 + 敏感文件黑名单」双重防护；符号链接逃逸由 `Path.resolve()` 一并覆盖
- `run_command` 不做沙箱（shell 内部可访问任意路径），只能靠默认关闭 + 超时 + 输出截断降低风险
- 搜索遇到敏感文件时静默跳过而非报错，避免单个 `.env` 让整次搜索失败
- 测试增至 132 个用例，新增 `tests/test_local_tools.py`（35 个）覆盖沙箱、限额与命令开关
- 会话记忆只在运行**成功**时写回，失败运行不会污染历史；系统提示词不写入记忆
- 测试增至 157 个用例，新增 `tests/test_memory.py`（25 个）覆盖存储、LRU、截断与 API
- 联网抓取用 `httpx.MockTransport` 注入测试，SSRF 用例断言恶意地址**根本不会发起请求**
- 测试增至 196 个用例，新增 `tests/test_web_tools.py`（39 个）覆盖 SSRF、HTML 转换与搜索
- 默认会话开启后，显式传 `history` 的调用方会被优先尊重，避免破坏「客户端自管历史」的既有用法
- 测试增至 199 个用例，补充默认会话、关闭默认会话与 history 优先级用例
- 长期记忆用 SQLite 连接时显式 close：`with sqlite3.connect(...)` 只管理事务，不关闭连接，会泄漏句柄
- 测试夹具把长期记忆库重定向到 `tmp_path`，避免跑测试时在工作区生成 `.agentos/memory.db`
- 测试增至 232 个用例，新增 `tests/test_long_term_memory.py`（33 个）
- 流式请求不做重试：一旦开始接收数据，重放会导致内容重复
- SSE 响应带 `x-accel-buffering: no`，避免反向代理缓冲导致「流式看起来不流式」
- 测试增至 248 个用例，新增 `tests/test_streaming.py`（16 个）
- 计划注入放在**每轮循环开头**而不是运行开始：模型可能在上一轮才创建计划，
  只注入一次会导致后续轮次看不到计划
- 测试增至 271 个用例，新增 `tests/test_planning.py`（23 个）
- 委托工具必须在 Runtime 实例化过程中注册（它要引用 Runtime 自身），
  因此默认 Agent 的工具清单改为在委托工具注册**之后**再生成
- 测试增至 289 个用例，新增 `tests/test_multi_agent.py`（18 个）
- 认证放在**请求上下文内层**：`add_middleware` 后加的先执行，因此先 add 认证、
  再 add 请求上下文，401 响应才能带上 request_id 并写入访问日志
- 测试增至 307 个用例，新增 `tests/test_auth.py`（18 个）
- SQLite 注册表同样显式关闭连接；`with sqlite3.connect(...)` 只管理事务不关连接
- 测试增至 327 个用例，新增 `tests/test_sqlite_registry.py`（20 个）
- charset 中间件放在**最外层**，确保所有内层响应（含异常处理与内置路由）都被覆盖
- 测试增至 337 个用例，新增 `tests/test_responses.py`（10 个）
- 安全方案的注入用包装 `app.openapi` 实现，保持幂等；OpenAPI 本身仍走 charset 中间件
- 测试增至 342 个用例，`tests/test_auth.py` 补充 5 个 Swagger 相关用例
- `RunStore` 与 `RunResult` 之间用 `TYPE_CHECKING` 隔离，避免 run_store 与 runtime 循环导入
- 列表接口不返回消息列表，避免历史查询把上下文撑爆；详情接口才带完整轨迹
- 测试增至 364 个用例，新增 `tests/test_run_store.py`（22 个）
- 测试增至 366 个用例，补充「目录被删」「db 文件被删」两个恢复场景
- Repository 只依赖 `Database`，三个存储只依赖各自的 Repository，分层后
  SQL 不再散落在业务对象里
- 计数与合计走 SQL 聚合，分位数需要具体数值所以单独取耗时列
- 测试增至 411 个用例，新增 `tests/test_database.py`（29 个）与 `tests/test_evaluation.py`（16 个）
- 审计与运行记录分表存储：前者面向追责（量小、固定字段），后者面向排查（量大、含消息轨迹）
- 测试增至 471 个用例，新增 `tests/test_observability.py`（14 个）、`tests/test_audit.py`（22 个）与 `tests/test_api_keys.py`（24 个）
- 新增 autouse 夹具 `isolate_data_paths`：用环境变量把 runs / memory / registry
  三个落盘路径统一重定向到 `tmp_path`；只改 `settings` 夹具挡不住那些
  自行构造 `Settings(_env_file=None)` 的用例，仍会往工作区 `.agentos/` 写数据
- 实测链路：Qwen3.8-Max（自定义 API）通过 OpenAI 兼容协议接入，`POST /api/v1/runs` 端到端往返约 3.6 秒，
  单轮对话 186 tokens，注册自定义 Agent（code-reviewer）后可直接复用同一 Runtime
- 注意事项：百炼控制台下载的 CSV 里 `dashScope` 是原生端点（`/api/v1`），
  AgentOS 需要的是 `openAiCompatible` 端点（`/compatible-mode/v1`）

## 0.1.0 - 2026-09-11

### 新增

- 工程结构：`src` 布局、`pyproject.toml`（setuptools 打包、ruff 与 pytest 配置）、`agentos` 命令行入口
- FastAPI 服务：`create_app` 装配、lifespan 资源管理、统一错误响应、CORS 可选配置
- HTTP 接口：`/health`、`/health/ready`、Agent 注册/查询/列表/注销、`POST /api/v1/runs` 运行接口
- Agent Runtime 骨架：`Agent`、`Message`、`AgentRegistry`、`AgentRuntime`、`RunResult`，含迭代上限保护与用量统计
- LLM 抽象层：`LLMClient` 契约、`EchoLLMClient` 本地客户端、`OpenAICompatibleLLMClient`（重试、超时与错误映射）
- LLM 工厂：provider 注册表，内置 `echo` / `openai_compatible` / `openai`
- 配置管理：基于 pydantic-settings 的三级覆盖，支持嵌套环境变量与 `SecretStr` 密钥
- 日志系统：console / json 双格式、contextvars 请求上下文注入、敏感字段递归脱敏、请求访问日志
- 请求上下文中间件：生成并透传 `X-Request-ID`，使 API 日志与 Runtime 日志串联
- 测试：49 个用例覆盖配置、日志、LLM 客户端、Runtime 与 API
- 文档：README 重写，新增 `docs/architecture.md`、`docs/configuration.md`、`docs/development.md` 与 `.env.example`

### 修改

- README.md 从占位说明升级为完整项目说明（能力矩阵、架构图、快速开始、API 一览）
- TODO.md 阶段 0「工程基座」任务标记完成，补充后续迭代项

### 修复

- 无

### 技术记录

- 采用 `src` 布局 + Pydantic v2 模型作为层间契约，保证依赖方向单向：`api → runtime → llm`，`core` 横切复用
- LLM 层用注册表工厂解耦 provider 名称与实现，新增模型服务无需改动调用方
- 日志使用标准库 `logging` + `contextvars`，不引入第三方日志依赖，同时让 request_id / run_id 自动贯穿全链路
- 上游错误统一映射：超时 → `LLMTimeoutError`(504)，可重试状态码按指数退避重试，其余上游错误 → `LLMProviderError`(502)
- 本地链路验证：`echo` 提供方 + `agentos serve` 冒烟通过，`POST /api/v1/runs` 返回 `run_id`、用量与耗时

### 下一步计划

- Tool Calling：工具注册表、参数校验、调用结果回填（`AgentRuntime._should_continue` 扩展点）
- Memory：会话记忆与长期记忆存储
- 持久化：Agent 定义与运行记录落库
- 可观测性：指标与链路追踪接入
- 容器化与 CI 部署（需确认后接入）

[0.1.0]: https://github.com/Tanglies/AgentOS/releases/tag/v0.1.0
### Frontend Dashboard

- 新增 Vue 3 / Vite / TypeScript Dashboard，覆盖 Overview、Agents、Runs、Trace、Tools、Evaluation、Usage
- 支持 `VITE_DEMO_MODE=true` Mock 数据和真实 AgentOS API 两种模式
- 新增前端 Dockerfile、Nginx 反向代理与 Compose 联调服务
