"""仅整理可核实的文字、编号和画图坐标，保留原题与参考解答的结论。"""

QUESTION_EDITS = {
    2010: {46: [("要求给出计算过程。", "要求给出#box[计算过程。]")]},
    2020: {
        37: [
            (
                'if back {line((3.5,(y1+y2)/2),(2,(y1+y2)/2-0.1),mark:(end:">",scale:0.7))}',
                'if back {line((2.25,(y1+y2)/2),(1,(y1+y2)/2-0.1),mark:(end:">",scale:0.7))}',
            ),
            (
                'else {line((4.2,(y1+y2)/2-0.25),(5.5,(y1+y2)/2-0.35),mark:(end:">",scale:0.7))}',
                'else {line((5,(y1+y2)/2-0.25),(6.3,(y1+y2)/2-0.35),mark:(end:">",scale:0.7))}',
            ),
        ]
    },
    2021: {
        42: [("b[6]；，则", "b[6]；则")],
        47: [
            ("(4,4.5),(-0.5,4.5)", "(4,3.7),(-0.5,3.7)"),
            ("label(1,5.8,[www.abc.com])", "label(1.45,5.8,[www.abc.com])"),
        ],
    },
    2024: {
        3: [("“$dots, p, v, q, dots$”", "#box[“$dots, p, v, q, dots$”]")],
        47: [("(10.4,5.5,[AS4])", "(9.4,6.25,[AS4])")],
    },
}

ANSWER_EDITS = {
    2009: {
        44: [
            (
                "单列的一个时钟周期内执行。参考答案二：",
                "单列的一个时钟周期内执行。\n\n*参考答案二：*",
            )
        ],
        47: [
            ("202.\n  118.1.0/25）", "202.118.1.0/25）"),
            ("202.\n  118.1.128/25)", "202.118.1.128/25）"),
        ],
    },
    2012: {47: [("seq=e059\n  9fefH", "seq=e0599fefH")]},
    2013: {47: [("153.\n  14.5.0/24", "153.14.5.0/24")]},
    2014: {41: [("\n1）算法的设计思想：", "\n（1）算法的设计思想：")]},
    2015: {
        41: [
            (
                "所给的结点形式不完全相同，酌情给分。",
                "所给的结点形式不完全相同，#box[酌情给分。]",
            )
        ]
    },
    2019: {
        46: [("025H = 0000 0010 0101B = 00 0000 100101B", "025H = 0000 0010 0101B")]
    },
    2021: {46: [("操作系统的初始化程序。", "操作系统的#box[初始化程序。]")]},
}

OLD_NETWORK_LEGEND = r"""  content(p(1078,165),box(stroke:.045em,inset:.4em,text(size:.65em)[
    图中：\ R1～R3为路由器；\ Switch为100Base-T交换机；\ Hub为100Base-T集线器；\
    主机H1～H4的默认域名服务\ 器均配置为201.1.1.1。
  ]))
})),caption:[题33～41图],kind:image)"""
NEW_NETWORK_LEGEND = """})),caption:[题33～41图],kind:image)

#block(above:.3em,below:.45em,inset:(x:.5em,y:.45em),width:100%,fill:rgb("#f2f5f8"))[
  #set text(size: 10.6pt)
  #set par(justify: false)
  图例　R1～R3 为路由器，Switch 为 100Base-T 交换机，Hub 为 100Base-T 集线器。

  主机 H1～H4 的默认域名服务器均配置为 201.1.1.1。
]"""


def apply_edits(text, edits, key):
    for old, new in edits:
        if text.count(old) != 1:
            raise ValueError(f"{key}: expected one occurrence of {old!r}")
        text = text.replace(old, new)
    return text


def revise_question(year, no, text):
    edits = QUESTION_EDITS.get(year, {}).get(no, [])
    if year == 2016 and 33 <= no <= 41:
        edits = [(OLD_NETWORK_LEGEND, NEW_NETWORK_LEGEND)]
    return apply_edits(text, edits, f"{year}-{no:02}q")


def revise_answer(year, no, text):
    return apply_edits(text, ANSWER_EDITS.get(year, {}).get(no, []), f"{year}-{no:02}a")
