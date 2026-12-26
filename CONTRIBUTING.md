# 一起整理 408 仿大观

报错时写清招生年份、原题号和版本，页码可以选填。比如「2026 年第 45 题，A4 纸笔版第 258 页」。如果是题面差异，附上原卷来源或具体页码。排版问题可以同时写明阅读器和缩放比例。

## 第一次改一题

1. 按[构建说明](使用说明/制作教程.md)完成环境检查和输入准备。
2. 打开 [src/notes/2011.txt](src/notes/2011.txt)，找到 `2011-01`。保留行首的题号和空格，只改后面的正文。简析用 UTF-8 纯文本，每题一行。
3. 在装好依赖的环境运行 `python daguan.py preview 2011-01`。打开 `tmp/2011-01.pdf`，看题干、公式和简析的断行。
4. 准备提交时，运行 `python daguan.py build` 和 `python daguan.py verify`。改动会影响题卡高度时，一并看一下所在专题和 A4 版的相邻页面。

## 改哪里

| 修改内容 | 文件 |
| --- | --- |
| 选择题简析、历年综合题提示 | [src/notes](src/notes)、[src/notes-app](src/notes-app)，按年份分文件 |
| 2027 综合题解答 | [src/recall-solutions.typ](src/recall-solutions.typ)，保留 `// 41` 至 `// 47` 分隔行 |
| 历年题面或参考解答中的字句和图表 | [src/editorial.py](src/editorial.py) 的 `QUESTION_EDITS`、`ANSWER_EDITS`。用唯一的旧片段配对新片段，替换失败会报出题号 |
| 提取规则和共用题面 | [src/extract.py](src/extract.py)、[src/recall.py](src/recall.py) |
| 专题顺序、考点名称 | [src/boards.py](src/boards.py) 的 `spec`、`new_names`、`label` |
| 字体、公式、题面内部间距 | [src/style.typ](src/style.typ) 和 [src/typeset.py](src/typeset.py) |
| 大图的卡片净距、栏距、组间距 | [src/packing.py](src/packing.py) 的 `V`、`CG`、`XG` 和 `YG` |
| 题签、电子书目录和页内跳转 | [src/pdfdraw.py](src/pdfdraw.py)、[src/publish.py](src/publish.py) |
| 纸笔版作答区和跨页规则 | [workbook/plan.py](workbook/plan.py) 的 `need`、`face`，页面绘制见 [workbook/build.py](workbook/build.py) |
| 紧凑版与逐题页码 | [workbook/compact.py](workbook/compact.py)、[src/page_index.py](src/page_index.py) |

## 更新年份或更换题源

当前规则对应 2009—2026 年历年卷和一套 2027 回忆卷，每卷 47 题。增加年份时需要同步维护以下部分。

1. 记录新资料的来源、版本和使用范围，更新 `inputs.lock.json`。涉及分类脚本时先检查脚本的变化，再更新摘要。
2. 核对题号、题序、分值、共用材料和对应解答，确认回忆版标记。若用正式题稿替换回忆版，沿用同一组题号，避免重复收录。
3. 更新年份范围、分类表、年度索引格、专题与题量统计、A4 页眉页脚和导航。检查新题是否影响跨页、题签位置和纸笔留白。
4. 用新数据更新校验基准。完整构建、检查后运行 `python tools/update_docs.py` 更新专题页码和目录预览，再核对首页示例和发布记录。

## 提交改动

一次提交聚焦一类问题。说明改动理由和已做的检查。涉及内容订正时附出处，涉及排版时指出受影响的页码。仓库的 [成品](成品) 目录收录六册 PDF。[逐题索引](使用说明/逐题索引.csv)与各册使用相同的题号。发布新版时，在打包后运行 `python tools/sync_pdfs.py` 同步这些文件。原始资料、字体和缓存留在本地。
