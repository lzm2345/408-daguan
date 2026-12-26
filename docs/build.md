# 从源码生成 408 仿大观

这套流程在 **Windows、Python 3.13、中文系统字体** 下验证。用终端进入仓库根目录。以下示例使用 PowerShell，无需激活环境。Typst 编译器由 Python 包提供。

## 第一次运行

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe daguan.py check
.\.venv\Scripts\python.exe daguan.py prepare
.\.venv\Scripts\python.exe daguan.py preview 2011-01
```

打开 `tmp/2011-01.pdf`，能看到一张带简析的题卡。改动 `src/notes/2011.txt` 第一行后再运行最后一条命令，就可以检查断行。单题预览显示题干和解答，整页位置在构建成册后查看。

`check` 检查 Python 包、字体、简析题号和回忆卷解答的分段。排版使用微软雅黑、宋体、Arial、Times New Roman、Consolas、Segoe UI Symbol 和 Cambria Math。缺少字体时按提示安装对应的系统字体。字体版本变化可能影响分页。

`prepare` 按 [输入清单](../inputs.lock.json) 从 GitHub 和 Typst 包仓库取回题稿、分类脚本、题图、回忆卷和绘图依赖，逐文件校验 SHA-256。首次构建会运行其中的上游分类脚本。可在[来源页](sources.md)查看固定版本。已经通过校验的文件会跳过，网络中断后可以重跑。输入文件有本地修改时会提示路径并保留原文件。

## 生成成品

```powershell
.\.venv\Scripts\python.exe daguan.py build
.\.venv\Scripts\python.exe daguan.py verify
```

| 位置 | 内容 |
| --- | --- |
| `output/pdf/` | 有无答案大图、两本 A4 做题册 |
| `output/逐题阅读/` | 有无答案逐题版 |
| `output/` | 分专题 ZIP 和跨版本索引 CSV |
| `tmp/checks/` | 大图、逐题版、专题包和链接检查结果 |
| `tmp/workbook/`、`tmp/workbook/compact/` | 两本 A4 册的分页表、抽样页和验证报告 |

`verify` 核对题号、标题、文字提取、页内位置、书签、跳转、分专题文件和两册 A4 的题面与页码。它检查排版和数据一致性，答案推导需要人工复核。构建后改过源码或产物，请重新执行 `build`。保持 Python 默认模式，校验代码使用了 `assert`。

## 缓存、离线构建和打包

在已安装依赖的电脑上，可以从另一份执行过 `prepare` 的项目复制固定输入，跳过联网下载。把示例路径换成实际项目目录。

```powershell
.\.venv\Scripts\python.exe daguan.py prepare --from "D:\已有工程\408-daguan"
```

打包时在 `build` 后执行 `python daguan.py package`，这里的 `python` 指装好依赖的解释器。它先执行完整校验，再将六册 PDF、专题 ZIP、索引 CSV 和 `SHA256SUMS.txt` 写到 `dist/`。打包只在本地进行。

`sources/`、`tmp/`、`output/`、`dist/` 都在 Git 忽略列表中。把可复用的改动保存在 `src/` 或 `workbook/`。遇到 PDF 正在使用的报错，请先关闭该文件再重试。

## 检查源码

在仓库根目录运行以下命令，可检查语法、简析编号、解答分段、文档链接及输入清单。仓库还附有一份可选的 [GitHub Actions 示例](source.yml.example)，默认未启用。

```powershell
python -m compileall -q daguan.py src workbook tools
python -X utf8 tools/check_source.py
```
