# 插件安装与更新排障

[English](installation-troubleshooting.en.md)

## 在界面查看运行状态

DSH 图表的「设置 → 运行环境」显示 Python（含已检测版本）、运行依赖和行情服务三项结果。未就绪时顶栏下方会出现状态入口；先解决环境问题，再进行 FtShare Key 配置。准备依赖、校验依赖与启动服务分别显示，依赖安装完成不等同于行情服务已就绪。

缺少 Python、版本过低或缺少虚拟环境组件时，可打开官方安装页；依赖安装失败时，先检查网络和安装日志。点击「重新检查」只读取当前状态，不会安装 Python、修改配置、重复保存 Key 或重放绘图。更改安装或运行环境后仍需按提示重启／重新加载宿主；按钮不等于强制重装。

状态只来自当前宿主仍存活的启动器；记录缺失、过期归属或不可读取时显示尚未确认，不会据此断言 Python 未安装。界面只展示安全的版本、阶段和固定错误码，不展示环境变量、Key、解释器路径或安装日志。Codex 的启动状态工具也返回同一套阶段诊断；图表中的运行环境面板当前用于 DSH。

FtShare 连接错误另有对应操作：Key 错误可修改后测试，权限不足查看接口说明，限流稍后检测，网络异常重新检测；这些只读检测不会重复保存凭据。宿主管理的 Key 应在宿主设置页修改。

## Python 运行环境

插件包能安装，不代表 Python 后端已就绪。插件不会下载或安装 Python 解释器，只会在找到可用的 Python 3.11+ 后创建虚拟环境并安装依赖。已有 3.12、3.13 无需另装 3.11；Windows 还会尝试 Desktop 自带的标准 Python，但缺少 `venv/ensurepip` 的精简环境仍不能使用。macOS 不会自动选择应用私有的签名 Python 运行时。

找不到解释器时，启动日志记录 `PYTHON_NOT_FOUND`；版本低于 3.11 为 `PYTHON_VERSION_TOO_OLD`，缺少虚拟环境模块为 `PYTHON_VENV_UNAVAILABLE`。此时行情、指标与绘图服务无法启动，界面可能仍提示正在准备或恢复。FtShare Key 与这个启动条件无关，不需要因此更换 Key 或反复卸载插件。

macOS 上若 `python3 --version` 仍是 3.9，可以从 [Python 官网](https://www.python.org/downloads/)并行安装标准 Python 3.11+，保留原来的 Python，不覆盖或删除系统文件；无需为了安装 Python 先安装 Homebrew。插件会优先检测 `python3.13`、`python3.12`、`python3.11` 及常见安装路径。安装后重启 Desktop 再试。Windows 建议启用 Python Launcher；Linux 还需确认该 Python 提供 `venv`／`ensurepip`。高级用户可在启动宿主前通过 `DSH_KLINE_PYTHON` 指定解释器完整路径。现有可用虚拟环境可能被直接复用，不能只凭系统 `python` 命令缺失就判断插件不能启动。

## 先确认发生在哪一层

如果在 ChatGPT Work 里能 @Super K-Line，但插件工具列表为空，请在 **Codex → 这台电脑** 新建对话使用。工具已出现、调用返回 `runtime_preparing` 时，等运行环境就绪后再试一次只读请求。[上游问题](https://github.com/openai/codex/issues/68527)

插件市场负责调用宿主安装器。安装器在同一 profile 中处理多个插件的依赖；更新 K-Line 时，也可能因另一个插件的锁文件记录损坏而失败。`ERR_PNPM_LOCKFILE_MISSING_DEPENDENCY` 或 `Broken lockfile: no entry for ...` 表示依赖记录缺失。后面出现 `ERR_PNPM_RESOLUTION_POLICY_VIOLATIONS_UNHANDLED`，不应覆盖前面的锁文件错误，也不能仅凭这个策略错误断定等待 24 小时就会恢复。

K-Line 新版不能直接修复宿主 profile 的锁文件。不要反复卸载插件、删除整个 profile，或全局关闭供应链安全检查。

## 离线分析本次安装日志

使用 Node.js 22.19+，将 `--log` 指向市场导出的本次失败日志，或实际 profile 下 `.plugin-manager/logs/<operation>/pnpm.log`。下面的命令在独立 npm 执行环境下载诊断工具，不向故障 profile 添加插件：

```sh
npx --yes --package @ftshare-lab/dsh-kline@0.6.19 dsh-kline-doctor --log "/path/to/pnpm.log"
```

也可在已解压的安装包目录运行 `node scripts/dsh-kline-doctor.mjs --log "/path/to/pnpm.log"`。加 `--language en` 切换英文，`--json` 返回结构化结果。诊断工具只读这一个文件，不上传日志、不打印原文、凭据或路径，不调用安装器，也不修改 profile 或策略。输入上限为 2 MiB；超出时请导出单次失败操作的日志。

退出码：`1` 表示识别到支持的安装错误，`0` 表示未分类，`2` 表示输入无效。`0` 不代表安装成功；历史日志也不能证明当前 profile 仍损坏或已经修复。

## 锁文件缺少依赖条目时

1. 确认失败操作的实际 profile 目录与宿主使用的 pnpm 版本。不要在 K-Line 源码仓库中执行 profile 修复，也不要默认全局 pnpm 与桌面内置版本相同。
2. 关闭会同时写入该 profile 的安装操作，备份其中的 `package.json`、`pnpm-lock.yaml` 和 `pnpm-workspace.yaml`（若存在）。保留其他插件声明、配置和数据。
3. 在实际 profile 目录中，使用宿主同版 pnpm 尝试以下修复。`--ignore-scripts` 用于这一步锁文件修复；之后仍需通过宿主正常更新和启动插件。

```sh
pnpm install --no-frozen-lockfile --lockfile-only --fix-lockfile --ignore-scripts
```

4. 检查前后差异：缺失的 `packages`／`snapshots` 应补齐，插件版本应符合原来的声明；若出现无关升级或策略变化，应先核对。pnpm 某些版本可能自动写入 `minimumReleaseAgeExclude`，不要将其视为必然安全，也不要为了通过安装而全局放开策略。
5. 再验证依赖图，并回到市场重试更新。退出码成功但锁文件仍缺条目，不算修复成功。

```sh
pnpm install --frozen-lockfile --ignore-scripts
```

若上述方法在实际宿主版本仍失败，可在备份上验证针对性重建：只移除锁文件 `importers` 中已确认损坏的依赖记录，保留 `package.json` 中该插件的版本声明，再重新生成锁文件并复核差异。这是人工恢复步骤，诊断工具不会代做。不要将其理解为删除该插件或任意三行文本。

## 为什么目前要求 Python 3.11+

不能只放宽启动器的版本检查来声明兼容。2026-12-09 核对固定依赖并在隔离环境验证：

| Python | 当前结论 |
| --- | --- |
| 3.9 | 固定的 MCP 1.30.0 和 pydantic-settings 2.14.2 均要求 Python 3.10+，不能直接安装当前依赖栈。 |
| 3.10 | 依赖版本声明允许，但 TA-Lib 0.8.2 没有 cp310 wheel；在本机 macOS 全新 3.10 环境安装会转为源码编译，并因缺少 `ta-lib/ta_defs.h` 失败。不能视为普通用户可直接安装。 |
| 3.11、3.12、3.13 | 已有跨平台安装及行为验收。其他环境仍受系统、网络和账号权限限制。 |

依据：[MCP 1.30.0](https://pypi.org/project/mcp/1.30.0/)、[pydantic-settings 2.14.2](https://pypi.org/project/pydantic-settings/2.14.2/)、[TA-Lib 0.8.2 发行文件](https://pypi.org/project/TA-Lib/0.8.2/#files)。TA-Lib 的 Python 版本声明不代表每个版本都有预编译安装包。3.10 的这次失败不证明它无法经人工配置运行，但尚不满足插件现行的免原生编译安装要求。

系统保留 3.9，同时给插件使用独立 3.11+，与“插件直接运行在 3.9 上”是两件事。插件自动下载独立解释器尚未实现，当前不能把它当成已支持的安装路径。

## 已验证范围与限制

2026-12-07 在隔离目录中，用 DSH Desktop 0.2.2-rc.3 自带 Node 24.21.0／pnpm 11.28.5，以及 npm 官方 pnpm 12.26.0，构造 `billion-context@0.1.219(@types/node@16.9.1)` 缺失条目的情况。两版的上述 `--fix-lockfile` 方法及针对性重建均通过后续冻结安装，并完成 K-Line 0.6.14 → 0.6.16 更新；保留 billion-context 与 Node 类型包的版本。

单独运行 `--lockfile-only` 在 11.28.5 中可能成功退出但保留损坏记录。不能据此认定修复成功，也不能笼统声称所有 12.x 的 `--fix-lockfile` 都无效。此测试没有完整复现反馈日志末尾的策略异常；没有修改用户日常 profile，也没有完成原反馈环境的桌面市场按钮验收。

参考：[pnpm install 选项](https://pnpm.io/cli/install)、[市场维护者记录的同类锁文件／策略错误问题](https://github.com/dsh-market/dsh-market/issues/1075)。
