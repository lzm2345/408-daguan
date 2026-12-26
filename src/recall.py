"""将已发布的 2027 单年题卷按 PDF 书签拆为独立矢量题面。"""

import json
import re
import zipfile

import pymupdf as f

from extract import T, record

topics = """ds-02-01 顺序表与链表的比较
ds-03-01 入栈与出栈次序
ds-04-02 二叉树的遍历
ds-05-04 最短路径
ds-04-03 森林与二叉树的转换
ds-04-04 堆及其应用
ds-06-02 折半查找法
ds-06-03 平衡二叉树
ds-06-03 红黑树
ds-07-05 快速排序
ds-07-09 排序算法的分析与应用
coa-04-06 编译器、汇编器和链接器的基本概念
coa-01-02 计算机性能指标
coa-04-04 大端与小端
coa-02-02 加/减运算
coa-02-04 浮点数的表示
coa-03-04 DRAM芯片和内存条
coa-04-03 寻址方式
coa-04-03 子程序调用与返回
coa-04-01 指令系统的基本概念
coa-02-03 带符号整数的表示和运算
coa-05-06 结构冒险、数据冒险和控制冒险的处理
os-01-02 操作系统发展历程
os-01-03 中断和异常的处理
os-01-04 操作系统结构
os-03-02 写时复制
os-02-02 CPU调度算法
os-02-02 上下文及其切换机制
os-03-02 页框分配与回收
os-04-01 文件的操作
os-04-01 文件的物理结构
os-05-01 异构设备与 NPU
cn-05-01 传输层的功能
cn-01-01 计算机网络的主要性能指标
cn-04-03 ARP协议、DHCP协议与ICMP协议
cn-03-03 选择重传协议（SR）
cn-03-06 交换机自学习与帧转发
cn-05-03 TCP连接管理
cn-05-03 TCP可靠传输
cn-06-02 域名解析过程
ds-02-02 数组上的滑动窗口
ds-05-04 最小（代价）生成树
coa-03-07 页式虚拟存储器
coa-06-03 程序中断方式
os-03-01 页式管理
os-02-03 信号量
cn-04-06 路由表与分组转发""".splitlines()


def extract_pdf(save=True):
    z = zipfile.ZipFile("sources/anki27.zip")

    def get(tag):
        return f.open(
            stream=z.read(next(name for name in z.namelist() if tag in name)),
            filetype="pdf",
        )

    src = get("真题试卷")
    ans = get("答案速查")
    key = re.findall(r"^[ABCD]$", ans[1].get_text(), re.M)
    assert len(key) == 40
    if save:
        print("2027 回忆卷已读入")
    dest = f.open()
    entries = [
        (no - 1, src[no - 1].rect.height - det["to"].y)
        for lev, t, no, det in src.get_toc(False)
        if lev == 2
    ] + [(11, 794.0)]
    assert len(entries) == 48
    bank = []
    for n, ((start, top), (end, bot)) in enumerate(zip(entries, entries[1:]), 1):
        boxes = []
        for pn in range(start, end + 1):
            s = src[pn]
            y0 = top if pn == start else 64
            y1 = bot if pn == end else 794
            if n == 40:
                y1 = 469
            if y1 - y0 < 11:
                continue
            clip = f.Rect(67, y0, 523, y1)
            ink = f.Rect()
            for typ, b in s.get_bboxlog():
                if typ not in ("fill-text", "stroke-text", "fill-path", "stroke-path"):
                    continue
                r = f.Rect(b)
                if r.width > 500 or r.height > 750:
                    continue
                if not r.is_empty and y0 <= (r.y0 + r.y1) / 2 <= y1:
                    ink |= r
            if not ink:
                continue
            clip.y0 = max(clip.y0, ink.y0 - 1)
            clip.y1 = min(clip.y1, ink.y1 + 1)
            clip.x0 = 69.0
            clip.x1 = 522.0
            boxes.append((pn, clip))
        scale = 480.0 / 453.0
        new = dest.new_page(
            width=740,
            height=sum(c.height * scale for pn, c in boxes) + 28 + 3 * (len(boxes) - 1),
        )
        y = 14.0
        qq = ""
        for pn, c in boxes:
            page = src[pn]
            text = page.get_text(clip=c)
            qq += text
            tmp = f.open()
            tmp.insert_pdf(src, from_page=pn, to_page=pn, links=False, annots=False)
            sp = tmp[0]
            for reg in [
                f.Rect(0, 0, sp.rect.width, c.y0 - 0.8),
                f.Rect(0, c.y1 + 0.8, sp.rect.width, sp.rect.height),
            ]:
                sp.add_redact_annot(reg, fill=False)
            sp.apply_redactions(images=0, graphics=1)
            if pn == start:
                # 原卷号只用于拆题和验收，成品在题签内统一显示年份和原题号。
                first, following = sp.get_text("words", clip=c)[:2]
                assert first[4] == f"{n}." and 2 < following[0] - first[2], (
                    n,
                    first,
                    following,
                )
                number_box = f.Rect(first[:4]) + (-0.2, -0.2, 0.2, 0.2)
                sp.add_redact_annot(number_box, fill=False)
                sp.apply_redactions(images=0, graphics=0)
            nr = f.Rect(130, y, 610, y + c.height * scale)
            new.show_pdf_page(nr, tmp, 0, clip=c)
            y = nr.y1 + 3
        assert qq.startswith(f"{n}. "), (n, qq[:45])
        points = 2 if n <= 40 else int(re.search(r"（(\d+) *分）", qq)[1])
        a = key[n - 1] if n <= 40 else "参见分步解答"
        if n <= 40:
            assert all(z + "." in qq for z in "ABCD"), (n, qq)
        final = new.get_text()
        assert not re.search("GitHub|解析】|全国硕士|真题试卷|综合应用题：", final)
        stem = qq[len(str(n)) + 1 :].strip()
        assert "".join(final.split()) == "".join(stem.split()), (
            n,
            final[:60],
            stem[:60],
        )
        bank.append(
            record(2027, n, points, tuple(topics[n - 1].split(" ", 1)), stem, a)
        )
    assert len(bank) == 47 and sum(d["points"] for d in bank) == 150
    if not save:
        return bank, dest
    dest.save("tmp/recallq.pdf", garbage=4, deflate=True, use_objstms=1)
    (T / "recall.json").write_text(
        json.dumps(bank, ensure_ascii=False, indent=1), "utf8"
    )
    print("recall q", len(dest))


if __name__ == "__main__":
    extract_pdf()
