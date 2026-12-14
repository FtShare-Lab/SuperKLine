# FtShare 地址迁移 · v0.6.19

官网入口迁往 `https://ftai.chat/`，API Key 管理使用 `https://ftai.chat/api-keys`，接口文档使用 `https://ftai.chat/ftshare-gateway/doc/`。设置、欢迎页和帮助中的注册／登录返回 Key 管理页；顶部与市场页来源链接继续进入官网。

## 推广链接与请求分开处理

DSH／Codex 的动态入口、页面静态备用链接、README、指南和 Python 返回的来源文档保持 `utm_source=dsh_kline`。DSH campaign 为 `dsh`，Codex 为 `codex`，entry 由 content 区分。旧官网、旧账号页和旧文档地址经辅助函数规范化，其他查询参数及片段保留。构建校验拒绝新的可点击内容继续使用旧入口，并检查登录回跳的目标和 UTM。

SDK 1.0.7 仍内置旧官方网关。K-Line 在创建客户端时将其旧官方默认地址替换为 `https://ftai.chat/ftshare-gateway/`，不修改 SDK 全局配置；自定义 `FTSHARE_BASE_URL`／SDK 配置保持不变。接口相对路径、API Key 请求头、超时与原有同网关重试规则不变；API 请求不加 UTM，不尝试新旧网关来规避 401／403／429。

本插件没有直接连接远程 FtShare MCP 网关的配置，现有 MCP 来源说明仍指向官方源码仓库；因此不添加新的 MCP/OAuth 集成。其他产品的网关限流器不在本插件内。

## 验证边界

2026-12-09 的匿名 HTTP 检查中，新首页、API Key 页和能力文档均返回 200；新行情路径返回 JSON 400、未重定向。该检查仅确认路由可达，不能证明账号权限或带 Key 取数成功。远程 MCP 普通 GET 返回 406，不能据此认定 MCP 协议连接失败；本次不将其算作 MCP 功能验收。

回归测试使用已安装的 SDK、隔离配置与模拟响应，核对新网关、保留自定义网关、单次请求 URL／参数／Key 头以及不修改全局状态。没有读取真实 Key 或登录官方用户账号。迁移后的通道 live-verification 标记均重置为待验证，不继承旧网关的成功记录。真实 DSH 安装、鉴权与 Codex 包启动以本版发布验收记录为准。
