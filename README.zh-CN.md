<div align="center">

<img src="assets/banner.zh-CN.svg" alt="TreeDeltaBrief · 文件已移动，链接还在原地" width="100%">

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/TreeDeltaBrief/actions/workflows/ci.yml)

</div>

**比较仓库文件树快照，定位失效链接、新增可执行文件和大文件，发布前复核可能的文件移动。**

[交互演示](#交互演示) · [快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

## 一分钟试跑

README 指向的 `demo.txt` 已经消失。同一份唯一内容出现在 `docs/demo.txt`，报告给出新位置建议，同时保留断链提示。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python treedeltabrief.py examples/moves.json --json
```

[输入](examples/moves.json) → [完整报告](examples/moves.report.json)，`REVIEW`，退出码 `1`。

<details>
<summary>查看 JSON 示例</summary>

报告中的 `summary`

```json
{
  "added": 1,
  "removed": 1,
  "changed": 0,
  "new_executables": 0,
  "large_files": 0,
  "broken_links": 1,
  "changed_symlinks": 0,
  "possible_moves": 1
}
```

</details>

<img src="assets/concept.zh-CN.svg" alt="相同的唯一文件对象出现在 docs/demo.txt。README 仍指向已经失效的 demo.txt，等待维护者更新。" width="100%">

> 核对建议路径是否指向预期文件。相同的对象 ID 只提供移动线索，工具不会改写链接。

## 怎样判断候选移动

设置 `detect_moves: true` 后，仅当已删除的普通文件与新增文件的 Git 对象 ID、大小和模式一致，且这一组合在前后完整清单中各出现一次时，才列为候选。重复副本、模式改变、内容修改和符号链接不匹配。候选移动不改变新增和删除计数。

只有建议的源文件及目标文件都存在于新版目录中时，断链才会出现在 `details.link_suggestions`。路径均相对于仓库根目录。核对目标后需修改实际源文件并重新导出链接。工具不改写文件，也无法据此确认历史上的重命名操作。

## 交互演示

在本地打开 [demo/index.html](demo/index.html)，点击右上角的 **简体中文**。页面默认载入 **文件移动** 样例。

关闭 **检测移动** 后，失效链接仍会报告，修复建议会消失。重新开启即可核对建议路径。

<img src="assets/browser.png" alt="核对文件树变化，追踪候选路径与失效链接。" width="100%">

## 为什么用 TreeDeltaBrief

- 发布树新增可执行文件。
- 大文件混入提交。
- 链接目标丢失。

## 工作原理

比较两份文件清单，区分新增、删除与修改。检查新增可执行权限、超出大小限制的新增或修改文件，以及目标缺失的本地链接。

## 快速开始

也可以打开 [demo/index.html](demo/index.html)，切换到中文后任选三组样例之一，或编辑 JSON 并点击 **重新分析**。

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python treedeltabrief.py examples/clean.json
python -m pip install .
treedeltabrief examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
treedeltabrief examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="TreeDeltaBrief 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from treedeltabrief import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["max_bytes"] = 15
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "added": 1,
  "removed": 0,
  "changed": 1,
  "new_executables": 0,
  "large_files": 1,
  "broken_links": 0,
  "changed_symlinks": 0
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
treedeltabrief examples/clean.json --json > report.json
```

## 输入与输出

`before` 和 `after` 的每项包含 `path`、`mode`（`100644`、`100755` 或 `120000`）、字节数 `size` 和 40 或 64 位小写十六进制 `sha`。`links` 中的 `source`、`target` 要相对于仓库根目录。`max_bytes` 必须为正整数。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `before` | 数组 (1) | 数组 (1) |
| `after` | 数组 (2) | 数组 (2) |
| `links` | 数组 (1) | 数组 (1) |
| `max_bytes` | `100` | `100` |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `added` | `1` | `1` |
| `removed` | `0` | `0` |
| `changed` | `1` | `1` |
| `new_executables` | `0` | `1` |
| `large_files` | `0` | `1` |
| `broken_links` | `0` | `1` |
| `changed_symlinks` | `0` | `0` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
treedeltabrief [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

工具只比较清单。请先解析链接并转换为相对于仓库根目录的路径。它不解析任意 Markdown，不跟随符号链接，候选移动也无法证明实际 Git 历史。

## 从本地 Git 仓库导出文件清单

在至少有两次提交的本地 Git 仓库中，分别导出当前提交与其第一父提交的清单。该操作无需切换检出版本、推送或访问网络。导出器支持 UTF-8 路径和 Git 文件对象（blob），遇到子模块会拒绝导出。

```python
from pathlib import Path
from treedeltabrief import export_git_tree, analyze

repo = Path(".")
before = export_git_tree(repo, "HEAD^")
after = export_git_tree(repo, "HEAD")
print(analyze({"before": before, "after": after, "links": [], "max_bytes": 10_000_000}, repo))
```

## 参考命令

本地清单导出器调用 [git ls-tree](https://git-scm.com/docs/git-ls-tree.html) 读取提交中的文件条目。TreeDeltaBrief 补充发布前的检查提示，具体内容差异仍可用 `git diff` 查看。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
