"""Build a local multi-host distribution without changing any install identity."""
import argparse
from pathlib import Path
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
GUIDE = """Super K-Line | 本地测试包 · Local test build

解压外层 ZIP 后，按宿主选择一个入口。不要将外层 ZIP 直接导入市场。
Extract this bundle first. Choose the matching entry for your host.

DeepSeek Harness
  DeepSeek-Harness.tgz 是独立的 Harness 安装包。保留已有安装身份，不要重复安装。
  Use the Harness package only with DeepSeek Harness. Keep existing installations.

Codex
  解压 MCP.zip，按 Codex 本地插件流程使用其中的插件目录。原有市场安装不变。
  Extract MCP.zip for the Codex local plugin directory.

WorkBuddy
  解压 MCP.zip 并保留该目录。需要 Node.js 22.19+ 和 Python 3.11+。
  Extract MCP.zip to a permanent directory. Run there with Node.js 22.19+ and Python 3.11+.
  node scripts/run-workbuddy.mjs --bootstrap-runtime
  node scripts/run-workbuddy.mjs --config
  在自定义连接器中合并输出的 superkline 条目，保留其他配置。详见目录内 README。
  Merge the superkline entry into custom MCP connectors. See README for details.
  WorkBuddy Desktop 5.13.1 默认尝试在右侧打开分析图，左侧图表折叠为一行。可点击摘要还原。加密快照保存 7 天。使用 --inline 手动展开，--no-restore 停用快照。未收到渲染回执时只查状态，不重发编辑。
  In WorkBuddy Desktop 5.13.1 analysis charts request the right panel and collapse inline. Click the summary to reopen. Encrypted snapshots expire in 7 days. Use --inline for manual expansion and --no-restore to disable snapshots. Check pending edits without replaying them.
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    output = parser.parse_args().output.resolve()
    if output.suffix.lower() != ".zip" or output.exists():
        parser.error("choose a new .zip path")
    with tempfile.TemporaryDirectory(prefix="superkline-bundle-") as scratch:
        dsh = Path(scratch) / "DeepSeek-Harness.tgz"
        mcp = Path(scratch) / "MCP.zip"
        for script, target in [("build-release-package", dsh), ("build-codex-package", mcp),
                               ("verify-codex-package", mcp)]:
            subprocess.run(["node", f"scripts/{script}.mjs", target], check=True, cwd=ROOT)
        output.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output, "x", zipfile.ZIP_DEFLATED) as bundle:
            bundle.writestr("INSTALL.txt", GUIDE)
            for path in (dsh, mcp):
                bundle.write(path, path.name)


if __name__ == "__main__":
    main()
