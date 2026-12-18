<img src="assets/superkline-market.png" alt="超级K线助手图标" width="64" height="64" />

# 超级K线助手 · Super K-Line

**免费行情数据。** 在 DeepSeek Harness、Codex 和 WorkBuddy 里边聊边看 K 线、比较股票，让 AI 画线和撤销。支持的历史日线可免 Key 体验，免费覆盖依公开源与账号权限而定。

简体中文 · [English](README.en.md) · [最新版本](https://github.com/FtShare-Lab/SuperKLine/releases/latest?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen)

## AI 一键安装

在桌面应用里直接发一句话：

| 应用 | 复制到对话 |
| --- | --- |
| Codex | 帮我安装 `superkline@ftshare`。 |
| DeepSeek Harness | 帮我安装 `superkline` 插件。 |
| WorkBuddy | 帮我从 FtShare 市场安装 `superkline`。 |

DeepSeek Harness 也可以直接在 **插件 → 添加插件** 输入 `superkline`。装好后，试一句「打开上证指数日 K」。

<details>
<summary>找不到插件？展开标准安装</summary>

### DeepSeek Harness Desktop

打开 **插件 → 添加插件**，输入 `superkline`，安装后点 **立即启用**。已有旧包或金融工作台组合包时，从原入口更新。见[迁移指引](docs/superkline-migration.md)。

### Codex

如果找不到 `superkline@ftshare`，发「请先添加 FtShare-Lab/SuperKLine 插件市场，再安装 superkline@ftshare」。已添加市场时，也可在 **Plugins → Super K-Line** 点 **Install**。[手动配置](docs/guide.md#在-codex-中使用)

### WorkBuddy Desktop（插件市场）

如果还没有 FtShare 市场，到 **专家·技能·连接器 → 技能 → 套件**，点 **＋** 添加下方地址，然后在 **ftshare** 市场安装 `superkline`。

```text
https://github.com/FtShare-Lab/SuperKLine/archive/refs/heads/main.zip
```

旧套件卡可能显示字母 S 和 `superkline`。

</details>

## 试试看

- 「打开上证指数日 K，并显示行情来源。」
- 「对比招商银行和平安银行最近一个月的走势。」
- 「在当前图标出近期支撑位，然后撤销刚才的画线。」

[![Super K-Line 日 K 图表](docs/images/superkline/chart.png)](docs/images/superkline/chart.png)

## 指南与反馈

- [安装、更新和设置](docs/guide.md) · [运行环境与排障](docs/installation-troubleshooting.md)
- [自选与巡检](docs/watchlist-workflows.md) · [绘图示例](docs/drawing-examples.md) · [免 Key 行情范围](docs/anonymous-market-support.md)
- [免费申请 FtShare Key](https://ftai.chat/api-keys?utm_source=dsh_kline&utm_medium=AI&utm_campaign=dsh) · [反馈问题](https://github.com/FtShare-Lab/SuperKLine/issues?utm_source=dsh_kline&utm_medium=github&utm_campaign=community) · [微信群二维码](docs/images/wechat-community.jpg)

[更新日志](CHANGELOG.md) · [MIT License](LICENSE) · [前端来源](PROVENANCE.md)
