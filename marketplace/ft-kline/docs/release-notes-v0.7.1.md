# 非凸 K 线助手 v0.7.1

## 设置更简洁

- 按「使用与连接／界面偏好／帮助与更新」分组，改善展开状态、间距与可读性。
- 简介和帮助精简文字，统一使用 DeepSeek Harness 全称，并说明 Codex 的使用方式。
- Codex 的会话 Key、自选保留和升级提示随宿主展示；切换中英文后仍保持正确，不重置输入中的 Key。

## 首次使用与连接恢复

- 修复首次安装准备依赖时刷新页面会跳过欢迎页的问题；环境就绪后继续显示，完成后不重复弹出。
- Codex 图表连接中断时引导重新打开图表，不再进入不可用的本机环境检测。
- 修复 Codex 的宿主语言／主题跟随、版本号显示及不适用控件隐藏。
- 更新 Codex 图表资源标识，避免加载旧设置页面。
- 修复 Codex 本地重绘后的图表会话引用，避免后续绘图、撤销与重做报会话不一致。

免费行情数据覆盖依公开源、接口及账号权限而定。运行需要 Python 3.11+。

## 更新

- **DeepSeek Harness Desktop**：在应用内插件页／市场更新，完成后重启应用。
- **Codex**：刷新已添加的 FtShare 插件源并更新插件，再重新打开 Codex。桌面图表依宿主 MCP Apps 能力提供；CLI 仅返回数据与分析。
- 独立 Web profile：`dsh plugin --profile web add @ftshare-lab/dsh-kline@0.7.1`；该命令不用于 Desktop profile。

[完整更新日志](../CHANGELOG.md) · [验收记录](release-acceptance-v0.7.1.md)
