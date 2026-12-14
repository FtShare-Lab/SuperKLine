# 跨插件只读自选接口 v1

版本要求：`superkline@0.8.2` 起提供本服务及 `superkline/watchlist` 类型导出；`0.8.1` 及更早版本不包含该接口。正式分发状态以 GitHub Release 与 npm 为准。

Super K-Line 在 DeepSeek Harness 内提供 Cordis 服务 `superkline.watchlist.v1`。其他受信任插件可读取同一份自选，无需模型中转、复制自选文件、访问私有 HTTP 路由或读取凭据。它不打开图表，也不修改收藏夹或发起交易。

## 授权和实际范围

默认关闭。本机用户在已有 Super K-Line 服务插件的 `config` 中启用；不要重复添加另一份 K 线插件，也不要修改 npm 包目录：

```yaml
watchlistSharing:
  enabled: true
  groupIds: [default] # 只共享这些分组；省略该项表示全部，[] 表示不共享任何分组
```

宿主服务注入是同进程协作机制，不是恶意插件安全沙箱。此开关授权同一宿主中能访问该服务的受信任插件读取指定范围，不声称提供逐插件身份认证或 ACL；调用方填写 `plugin_id` 不会扩大权限。不要向不受信任的插件开放共享。关闭、停用或重载提供方会撤销旧服务句柄；已在途的读取也会被拒绝。

实际自选仍使用原存储，不搬迁或自动合并。返回的 `scope.kind` 为 `local_user` 或 `configured_storage`，`scope.id` 是稳定的不透明存储标识；不返回目录路径。默认存储是本机用户级，不能将它宣传成已经按 Desktop/Web profile 隔离。配置 `DSH_KLINE_STATE_DIR` 时遵循该目录的实际范围。不同宿主实例可能读到同一存储，但服务授权配置仍属于各自宿主。

Codex 自选仍是当前 MCP 连接的内存状态，不提供这个 DeepSeek Harness 服务，不自动读取或同步 Desktop 的自选。本接口没有增加远程、跨设备或云端共享，也没有跨插件写入权限。

宿主服务注册和撤销遵循其公开 [Cordis Context API](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/cordis-api/context.md)。

## 接入

接入方使用当前宿主的 Cordis `inject` / `provide`；服务名称包含版本号。安装来源仍可为 `superkline`，无需把整个宿主添加到运行依赖。TypeScript 类型可从 `superkline/watchlist` 导入：

```ts
import type { WatchlistServiceV1 } from 'superkline/watchlist'
export const inject = ['superkline.watchlist.v1']
export function apply(ctx) {
  const watchlist = ctx['superkline.watchlist.v1'] as WatchlistServiceV1
  // 在用户请求刷新时调用；先检查 capabilities，再读取。
}
```

完整独立消费者见 [watchlist-reader.mjs](https://github.com/FtShare-Lab/SuperKLine/blob/main/examples/watchlist-reader.mjs)。它提供 `example.superklineWatchlistReader.refresh(groupId?)`，通过共享服务获取快照或分页合并，不保留长期副本。此示例是接入参考，不表示金融工作台等现有产品已自动完成适配。宿主在缺少提供方时不会激活强依赖消费者；需要可选功能时使用 `ctx.inject(['superkline.watchlist.v1'], callback)` 并在作用域退出时清除消费者界面和旧数据。

## 契约

所有方法异步返回 `{ok, schema_version: 1, ...}`；错误返回稳定 `error` 和下一步提示 `message`，不返回部分数据或私有异常文本。

| 方法 | 输入 | 成功结果 |
| --- | --- | --- |
| `capabilities()` | 无 | `provider: superkline`、`read`、`write: false`、实际作用域、方法列表与容量。关闭时 `read: false`，不读取存储。 |
| `get_snapshot()` | 无 | 同一份读取所得的 `revision`、毫秒 `updated_at`、`scope`、授权范围内的 `groups` 和 `items`。 |
| `list_groups()` | 无 | 同一快照版本、更新时间、作用域与分组列表。 |
| `list_items(query?)` | 可选 `group_id`、`limit`（1–100，默认 50）、不透明 `cursor` | 该页 `items`、当前快照 `revision`、`updated_at`、`scope`、`total`、`has_more`、`next_cursor`。 |

分组字段为 `id/name/order`；条目为 `symbol/name/group_id/order`。保留原标的代码、名称、组 ID 与组内相对顺序，同票跨组保留多条归属，不为计算去重而删除分组信息。`order` 沿用源快照中的序号，授权过滤后允许有间隔；消费者只排序，不将它当作数组下标。容量沿用原客户端的 12 组、200 条归属记录。

分页引用绑定服务实例、当前内容快照和分组过滤条件，并校验签名。数据在分页间变化时返回 `watchlist_revision_conflict`，调用方必须丢弃已累积页并从第一页重新读取；即使外部改动没有递增 revision，也会检查内容变化。服务重启后旧 cursor 无效。`updated_at: 0` 表示尚无保存时间，不能解释为刚更新。

## 错误处理

| `error` | 调用方下一步 |
| --- | --- |
| `watchlist_permission_denied` | 本机用户尚未启用共享或分组不在授权范围；不要改用文件/私有路由绕过。 |
| `watchlist_service_unavailable` | 服务已撤销；等待宿主重新注入，丢弃旧句柄和分页引用。 |
| `watchlist_backend_unavailable` | 依赖/后端未就绪或连接失败；检查插件运行环境后重试，不解释为空自选。 |
| `watchlist_group_not_found` | 授权范围内的分组不存在；重读分组列表。 |
| `watchlist_revision_conflict` | 丢弃部分页，从第一页重读。 |
| `watchlist_cursor_invalid` | cursor 损坏、过滤条件不匹配或服务已重启；从第一页开始。 |
| `watchlist_storage_invalid` / `watchlist_storage_unreadable` | 保留旧缓存并明确显示不可用，让用户检查原插件存储；不修复、清空或覆盖文件。 |
| `watchlist_schema_unsupported` | 更新兼容版本；不按空列表处理。 |
| `watchlist_invalid_request` / `watchlist_configuration_invalid` / `watchlist_invalid_response` | 核对 v1 参数、提供方配置或版本。 |

这是只读 v1。增量写入、跨进程事务、幂等修改和逐插件权限体系不在本接口内，后续须单独实施和验收。
