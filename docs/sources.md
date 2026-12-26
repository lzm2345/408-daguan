# 编排思路、题源与解答

## 为什么按考点编排

B 站 UP 主[澄潇宇](https://space.bilibili.com/6536560)在《考研数学大观》中把相关题型放在一起。他在[概率统计题库的介绍](https://www.bilibili.com/opus/1142230274497576992)里谈到，把真题与典型例题分类，按类型回顾，挑出薄弱部分集中练习。数学大观的配套资料见其[线性代数大观视频](https://www.bilibili.com/video/BV1aeUWYUEiT/)介绍中的公众号「帕拉迪宇」。

《408 仿大观》沿用按题型复习的思路，独立整理计算机学科专业基础的四科真题。先分专题，再把考点相近的题放在一起，组内按年份排列。同一道题有多个考点时，只在主考点下排一次，逐题索引保留交叉考点。需要共用前题的图或条件时，题面上会补入相应材料。

## 哪些内容来自哪里

| 内容 | 采用的资料与处理 |
| --- | --- |
| 2009—2026 年题面、参考答案及初步分类 | [DzmingLi/408-official-resources 的固定版本](https://github.com/DzmingLi/408-official-resources/tree/5853c0eb1b0a7c8487e852271a7443e13e417943)。从年度卷提取 18 × 47 道题，沿用上游分类线索，重新组合成 46 个专题 |
| 2009—2014 年综合题参考解答 | 据[上游说明](https://github.com/DzmingLi/408-official-resources/blob/5853c0eb1b0a7c8487e852271a7443e13e417943/README.org)，这部分采用高等教育出版社 2015 版《考研计算机专业基础综合历年真题标准解析》。其余年份的历年卷参考解答主要来自考试大纲 |
| 2027 年回忆卷 | [Anki Pipeline 单年资源](https://chnragdoll.github.io/anki-pipeline/resources/annual2027.cs408/)中的「真题试卷」和「答案速查」，对应 [exams-2027](https://github.com/CHNragdoll/anki-pipeline/releases/tag/exams-2027) 下的 `2027-408.zip`。保留这份回忆卷的题序、选项顺序和图表，按原题号拆页 |
| 本项目补写的内容 | 760 条选择题简析、2009—2026 年的 126 条综合题提示、2027 年的 7 道综合题参考解答，均有 AI 参与编写。可以按题号在 [notes](../src/notes)、[notes-app](../src/notes-app) 和 [recall-solutions.typ](../src/recall-solutions.typ) 找到 |
| 编排与检索 | 专题分组、大图布局、题签跳转、逐题版、两本 A4 册和跨版本索引，在本项目中生成 |

## 综合题里的提示和原解答怎么区分

以 2015 年第 41 题为例，蓝绿色的[开头提示](../src/notes-app/2015.txt#L1)由本项目补写。后面的算法思路、C 语言实现和评分说明取自[上游 2015 年参考解答](https://github.com/DzmingLi/408-official-resources/blob/5853c0eb1b0a7c8487e852271a7443e13e417943/历年真题+参考解答/2015/2015-答案.typ#L43-L114)，可对照 2016 年考试大纲附录中 2015 年试题参考答案的印刷页第 70—72 页。

## 容易遇到的版本差异

- **2012 年第 17 题**　大纲答案列 C，按本册印刷题面推算得到 A。解答页把两种结果和对应条件放在一起。
- **2021 年第 15 题**　原转录稿写作「按字节编址」。本册据 2022 年大纲 PDF 第 62 页，采用「按字编址」。
- **2027 年第 7、26、27 题**　不同回忆稿的选项文字或顺序有差异。跨版本核对时，请同时看选项内容和答案字母。
- **历史考点**　从年度卷补入了 2012 年第 18 题、2013 年第 20 和 37 题、2014 年第 18 题，涉及微指令编码、RAID 和 HDLC。标记依据见上游[真题订正与注解](https://github.com/DzmingLi/408-official-resources/blob/5853c0eb1b0a7c8487e852271a7443e13e417943/真题订正.org)。

## 输入与使用范围

[输入清单](../inputs.lock.json)记录版本和文件摘要，方便复现同一批题稿。题面、原参考解答和图示各有来源，项目代码的许可范围与这些材料分开。再利用时可查阅[图标来源记录](https://github.com/DzmingLi/408-official-resources/blob/5853c0eb1b0a7c8487e852271a7443e13e417943/assets/README.org)及 [Anki Pipeline 许可](https://github.com/CHNragdoll/anki-pipeline/blob/main/LICENSE)。
