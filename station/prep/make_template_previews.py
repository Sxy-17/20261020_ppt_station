#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""样张生成器：为库里每篇 .md 生成一张 640×360 样张（选模板零等待 + 翻库看效果）

为什么样张住库里（library/aesthetics/previews/）：库是可迁移资产包，
样张随篇走——拷走库即自带预览；"可再生"不违背（生成器在本脚本，
随时可重跑），但资产完整性优先于 gitignore 维度的"可再生不入库"。

样张内容固定（标题/三要点/小流程/大数字锚点）——选模板=选语言，
与用户内容无关；确认后再全量生成。

样张文字必须是**中性占位**（R30 / 教训 #46）：库随仓库开源，任何来自用户课件的
主题词、术语、页码、数字都不得进入库文件——哪怕只是"借个标题当样例"也不行。

画法按 type 分：template 用通用版式页；diagram-recipe / motion / page-role /
narrative-flow 各按该篇正文写的规矩画一张示意（每篇一个函数，宁可直白不抽象）。
没色板的篇目借用 applies 里点名的那套模板色板（见 PALETTE_OF）。
用法：
    .venv/Scripts/python station/prep/make_template_previews.py
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "library" / "aesthetics"
OUT = LIB / "previews"

W, H = 640, 360

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


# ───────────────────────── 小工具 ─────────────────────────

def lum(hexc: str) -> float:
    h = hexc.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def blend(fg: str, bg: str, a: float) -> str:
    """fg 以透明度 a 叠在 bg 上的结果色——样张是给浏览器看的，但导出链对
    stroke-opacity 支持不确定，直接算成实色最稳。"""
    f = [int(fg.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    b = [int(bg.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#%02X%02X%02X" % tuple(round(f[i] * a + b[i] * (1 - a)) for i in range(3))


def arrow_tri(x1, y1, x2, y2, size=7, fill="#000"):
    """从 (x1,y1) 指向 (x2,y2) 的小三角，顶点落在 (x2,y2)。曲线箭头传切线方向。"""
    a = math.atan2(y2 - y1, x2 - x1)
    bx, by = x2 - size * math.cos(a), y2 - size * math.sin(a)
    px, py = -math.sin(a) * size * 0.55, math.cos(a) * size * 0.55
    return (f'<polygon points="{x2:.1f},{y2:.1f} {bx + px:.1f},{by + py:.1f} '
            f'{bx - px:.1f},{by - py:.1f}" fill="{fill}"/>')


def parse_frontmatter(text: str) -> dict:
    m = re.search(r"^---\n(.*?)\n---", text, re.S)
    out = {}
    if not m:
        return out
    cur_key = None
    for ln in m.group(1).splitlines():
        kv = re.match(r"^([\w-]+):\s*(.*)$", ln)
        if kv:
            cur_key, val = kv.group(1), kv.group(2).strip().strip('"')
            out[cur_key] = val
        elif re.match(r"^\s", ln) and cur_key:
            sub = re.match(r"^\s+([\w-]+):\s*(.+)$", ln)
            if sub:
                out[f"{cur_key}.{sub.group(1)}"] = sub.group(2).strip().strip('"')
    return out


# 没有色板的篇目 → 借哪套模板的色板（按 applies 里点名的模板）
PALETTE_OF = {
    "diagram-recipe-deepspace-layers": "template-sci-deepspace",
    "diagram-recipe-editorial-flow": "template-academic-editorial",
    "diagram-recipe-whiteboard-arrows": "template-ink-notes",
    "motion-stagger-nodes": "template-academic-modern",
    "motion-timeline-reveal": "template-academic-modern",
    "page-role-data-impact": "template-academic-modern",
    "page-role-formula": "template-academic-modern",
    "page-role-hero-number": "template-academic-modern",
    "narrative-flow-progress-report": "template-academic-modern",
}


class P:
    """一篇的样张用色/字体：自身 frontmatter 优先，缺的从借用模板补。"""

    def __init__(self, fm: dict, base: dict):
        g = lambda k, d="": fm.get(k) or base.get(k) or d
        self.bg = g("palette.background", "#FFFFFF")
        self.card = g("palette.secondary_bg", "#F5F7FA")
        self.prim = g("palette.primary", "#1F4E79")
        self.acc = g("palette.accent", "#C25E00")
        self.text = g("palette.body_text", "#1D2430")
        self.dark = lum(self.bg) < 0.5
        self.sub = "#8A94A0" if not self.dark else "#9FB0AC"
        self.heading = g("fonts.heading", "Microsoft YaHei").split(" / ")[0].strip()
        self.body = g("fonts.body", "Microsoft YaHei").split(" / ")[0].strip()
        self.mono = g("fonts.mono", "Consolas").split(" / ")[0].strip()
        self.id = fm.get("id", "?")
        self.name = fm.get("name", "")
        self.type = fm.get("type", "")


def wrap(p: P, body: str, caption: str) -> str:
    """非模板类样张的外壳：底色 + 左上眉题 + 正文 + 底部一行"这篇的规矩"摘要 + 右下 specimen 标。"""
    serif = any(k in p.heading for k in ("楷", "宋", "楷体"))
    hf = f"{p.heading}, serif" if serif else f"{p.heading}, sans-serif"
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="{p.body}, sans-serif">
  <rect width="{W}" height="{H}" fill="{p.bg}"/>
  <text x="28" y="28" font-family="{hf}" font-size="13" font-weight="bold" fill="{p.text}">{p.name}</text>
  <text x="28" y="44" font-size="11" fill="{p.sub}">{ {'diagram-recipe':'图形配方','motion':'动效配方','page-role':'页面角色','narrative-flow':'叙事流'}.get(p.type, p.type) } · 模板样张</text>
  <text x="{W-28}" y="28" font-size="10.5" fill="{p.sub}" text-anchor="end">specimen · {p.id}</text>
{body}
  <text x="28" y="336" font-size="10.5" fill="{p.sub}">{caption}</text>
</svg>
'''


# ───────────────────────── template：通用版式页 ─────────────────────────

def specimen_template(fm: dict) -> str:
    p = P(fm, {})
    serif = any(k in p.heading for k in ("楷", "宋", "楷体"))
    tf = f"{p.heading}, serif" if serif else f"{p.heading}, sans-serif"
    # 模板气质微调（关键词启发，够用不过度）
    radius = 18 if "柔和" in p.name else (0 if "瑞士" in p.name else 10)
    stroke_card = "none" if "柔和" not in p.name else "#00000018"

    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="{p.body}, sans-serif">
  <rect width="{W}" height="{H}" fill="{p.bg}"/>
  <rect x="28" y="34" width="6" height="64" fill="{p.prim}"/>
  <text x="48" y="66" font-family="{tf}" font-size="30" font-weight="bold" fill="{p.text}">标题文字示例</text>
  <text x="48" y="94" font-size="13" fill="{p.sub}">模板样张 · {p.name}</text>

  <g font-size="14" fill="{p.text}">
    <text x="48" y="140">· 要点一：正文示例文字，用于展示字号与行距</text>
    <text x="48" y="166">· 要点二：正文示例文字，用于展示颜色与层级</text>
    <text x="48" y="192">· 要点三：正文示例文字，用于展示列表对齐</text>
  </g>

  <g>
    <rect x="48" y="216" width="120" height="44" rx="{radius}" fill="{p.card}" stroke="{stroke_card}"/>
    <text x="108" y="243" font-size="14" fill="{p.text}" text-anchor="middle">第一步</text>
    <line x1="172" y1="238" x2="206" y2="238" stroke="{p.prim}" stroke-width="2"/>
    <path d="M200 233 L208 238 L200 243 Z" fill="{p.prim}"/>
    <rect x="212" y="216" width="120" height="44" rx="{radius}" fill="{p.card}" stroke="{stroke_card}"/>
    <text x="272" y="243" font-size="14" fill="{p.text}" text-anchor="middle">第二步</text>
    <line x1="336" y1="238" x2="370" y2="238" stroke="{p.prim}" stroke-width="2"/>
    <path d="M364 233 L372 238 L364 243 Z" fill="{p.prim}"/>
    <rect x="376" y="216" width="120" height="44" rx="{radius}" fill="{p.card}" stroke="{stroke_card}"/>
    <text x="436" y="243" font-size="14" fill="{p.text}" text-anchor="middle">第三步</text>
  </g>

  <text x="48" y="330" font-size="44" font-weight="bold" fill="{p.acc}">128</text>
  <text x="128" y="330" font-size="14" fill="{p.sub}">大数字锚点（示例数字）</text>
  <text x="600" y="344" font-size="11" fill="{p.sub}" text-anchor="end">specimen · {p.id}</text>
</svg>
'''


# ───────────────────────── diagram-recipe ─────────────────────────

def sp_deepspace_layers(p: P) -> str:
    """深空分层：横向层带 + 层名左侧竖排 + 层内圆角卡（亮边 30%）+ 当前讲解模块 accent 描边
    + 层间主箭头自下而上 + 端口小圆点。"""
    edge = blend(p.prim, p.card, 0.3)
    grey = blend(p.text, p.bg, 0.35)
    bands = [  # (y顶, 层名, [模块], 哪个模块是"当前讲解")
        (70, "输出层", ["结果", "评估"], None),
        (150, "模型层", ["编码", "解码"], 1),
        (230, "数据层", ["输入 A", "输入 B", "输入 C"], None),
    ]
    s = []
    for y, name, mods, hot in bands:
        s.append(f'  <rect x="84" y="{y}" width="528" height="66" rx="10" fill="{p.card}"/>')
        # 层名竖排：rotate(-90) 绕自身中心转，文本从下往上读
        s.append(f'  <text transform="rotate(-90 68 {y+33})" x="68" y="{y+33}" font-size="12" fill="{p.sub}" text-anchor="middle">{name}</text>')
        n = len(mods)
        span = 528 / n
        for i, m in enumerate(mods):
            cx = 84 + span * (i + 0.5)
            x = cx - 52
            stroke = p.acc if hot == i else edge
            sw = 2 if hot == i else 1
            s.append(f'  <rect x="{x:.0f}" y="{y+13}" width="104" height="40" rx="8" fill="{p.bg}" stroke="{stroke}" stroke-width="{sw}"/>')
            s.append(f'  <text x="{cx:.0f}" y="{y+38}" font-size="13" fill="{p.text if hot != i else p.acc}" text-anchor="middle">{m}</text>')
            # 输入/输出端口小圆点：底边中点 + 顶边中点
            s.append(f'  <circle cx="{cx:.0f}" cy="{y+53}" r="2.5" fill="{p.prim}"/>')
            s.append(f'  <circle cx="{cx:.0f}" cy="{y+13}" r="2.5" fill="{p.prim}"/>')
    # 层间箭头（自下而上）：从下层模块顶 (y+13) → 上层层带底 (y+66)
    for x in (172, 348, 524):
        s.append(f'  <line x1="{x}" y1="243" x2="{x}" y2="222" stroke="{p.prim}" stroke-width="2"/>')
        s.append("  " + arrow_tri(x, 243, x, 216, 8, p.prim))
    for x in (260, 436):
        s.append(f'  <line x1="{x}" y1="163" x2="{x}" y2="142" stroke="{p.prim}" stroke-width="2"/>')
        s.append("  " + arrow_tri(x, 163, x, 136, 8, p.prim))
    # 层内连线灰
    s.append(f'  <line x1="312" y1="183" x2="384" y2="183" stroke="{grey}" stroke-width="1.5"/>')
    s.append("  " + arrow_tri(312, 183, 392, 183, 7, grey))
    return "\n".join(s)


def sp_editorial_flow(p: P) -> str:
    """编辑部线框流：细墨线白底方块（1.5px, 2px 圆角）+ 黑线单字重小三角 + 虚线=推断
    + 分组用底色不用框 + accent 只给当前讲解步 + 宋体节点标签。"""
    ink = p.prim
    s = []
    # 分组底色带（不用框）
    s.append(f'  <rect x="158" y="112" width="246" height="110" rx="4" fill="{p.card}"/>')
    nodes = [  # (x, y, 标签, 是否当前步)
        (40, 150, "提出问题", False),
        (170, 150, "建立方法", False),
        (300, 150, "验证", True),
        (430, 150, "结论", False),
    ]
    for x, y, label, hot in nodes:
        stroke = p.acc if hot else ink
        s.append(f'  <rect x="{x}" y="{y}" width="92" height="44" rx="2" fill="#FFFFFF" stroke="{stroke}" stroke-width="1.5"/>')
        s.append(f'  <text x="{x+46}" y="{y+27}" font-family="{p.heading}, serif" font-size="13" fill="{p.text}" text-anchor="middle">{label}</text>')
    for (x1, *_), (x2, *_) in zip(nodes, nodes[1:]):
        s.append(f'  <line x1="{x1+92}" y1="172" x2="{x2-8}" y2="172" stroke="{ink}" stroke-width="1.5"/>')
        s.append("  " + arrow_tri(x1 + 92, 172, x2, 172, 8, ink))
    # 当前步：accent 小标
    s.append(f'  <text x="346" y="140" font-size="11" fill="{p.acc}" text-anchor="middle">当前步</text>')
    # 虚线=推断/未定关系：验证 → 备选解释
    s.append(f'  <rect x="300" y="250" width="92" height="44" rx="2" fill="#FFFFFF" stroke="{ink}" stroke-width="1.5"/>')
    s.append(f'  <text x="346" y="277" font-family="{p.heading}, serif" font-size="13" fill="{p.text}" text-anchor="middle">备选解释</text>')
    s.append(f'  <line x1="346" y1="194" x2="346" y2="242" stroke="{ink}" stroke-width="1.5" stroke-dasharray="5 4"/>')
    s.append("  " + arrow_tri(346, 194, 346, 250, 8, ink))
    return "\n".join(s)


def sp_pastel_zones(p: P) -> str:
    """淡彩分层：一层一色相家族（底 5-8% / 边 25%）、层内白卡、主角层唯一鲜色 #1677FF、
    连接线永远中性灰 #96A3B5 2px 圆帽、文字蓝灰五级、零渐变零阴影零虚线。"""
    bands = [  # (底, 边, 副标题字色, 层名, [(卡名, 是否主角)])
        ("#F7F5FC", "#E0D9F0", "#6A6083", "接口层", [("入口 A", False), ("入口 B", False), ("入口 C", False)]),
        ("#EDF5FF", "#A9CCF9", "#0958D9", "核心层", [("调度", False), ("核心引擎", True), ("缓存", False)]),
        ("#FCF8F1", "#EADFCB", "#83694E", "服务层", [("服务 A", False), ("服务 B", False), ("服务 C", False)]),
        ("#F3F8F6", "#DEEBE6", "#2D6A60", "数据层", [("存储", False), ("日志", False)]),
    ]
    s = []
    # 眉题：大写字距（中文没有大写，用字距 + 600 字重表达"眉题"）
    s.append(f'  <text x="96" y="66" font-size="10" font-weight="600" letter-spacing="1.2" fill="#68768A">SYSTEM ARCHITECTURE · 示例</text>')
    y = 78
    for bgc, st, tc, name, cards in bands:
        s.append(f'  <rect x="96" y="{y}" width="464" height="50" rx="14" fill="{bgc}" stroke="{st}" stroke-width="1.5"/>')
        s.append(f'  <text x="110" y="{y+29}" font-size="12" font-weight="600" fill="{tc}">{name}</text>')
        n = len(cards)
        x0 = 176
        w = (464 - 80 - (n - 1) * 10) / n
        for i, (c, hero) in enumerate(cards):
            cx = x0 + i * (w + 10)
            if hero:
                s.append(f'  <rect x="{cx:.0f}" y="{y+9}" width="{w:.0f}" height="32" rx="8" fill="#1677FF"/>')
                s.append(f'  <text x="{cx + w/2:.0f}" y="{y+29}" font-size="12" font-weight="600" fill="#FFFFFF" text-anchor="middle">{c}</text>')
            else:
                s.append(f'  <rect x="{cx:.0f}" y="{y+9}" width="{w:.0f}" height="32" rx="8" fill="#FFFFFF" stroke="{st}" stroke-width="1"/>')
                s.append(f'  <text x="{cx + w/2:.0f}" y="{y+29}" font-size="12" font-weight="600" fill="#334358" text-anchor="middle">{c}</text>')
        y += 60
    # 层间连接线：中性灰、2px 圆帽、全部同色
    for yy in (128, 188, 248):
        for x in (300, 440):
            s.append(f'  <line x1="{x}" y1="{yy}" x2="{x}" y2="{yy-4}" stroke="#96A3B5" stroke-width="2" stroke-linecap="round"/>')
            s.append("  " + arrow_tri(x, yy, x, yy - 10, 7, "#96A3B5"))
    return "\n".join(s)


def sp_whiteboard_arrows(p: P) -> str:
    """手绘白板：短语大字无框（或极淡底色块）+ 弧线箭头单字重小三角 + 不对称自由布局
    + 红笔只给批注层（圈选/问号/划重点）+ 结构层全黑白 + 无网格无虚线。"""
    ink = p.prim
    hf = f"{p.heading}, serif"
    s = []
    # 极淡底色块只给一个词
    s.append(f'  <rect x="56" y="70" width="92" height="42" rx="6" fill="{p.card}"/>')
    words = [  # (x, y基线, 短语, 字号, 字重)
        (66, 100, "起点", 22, "normal"),
        (296, 72, "想法 A", 24, "bold"),
        (214, 212, "想法 B", 24, "bold"),
        (452, 168, "关联点", 22, "normal"),
        (474, 292, "结论", 26, "bold"),
    ]
    # 弧线箭头：(起点, 控制点, 终点)——终点是三角顶点
    arcs = [
        ((150, 96), (212, 44), (290, 62)),
        ((150, 102), (162, 170), (208, 198)),
        ((380, 70), (440, 96), (448, 148)),
        ((300, 216), (400, 262), (468, 282)),
    ]
    for (x1, y1), (cx, cy), (x2, y2) in arcs:
        s.append(f'  <path d="M{x1} {y1} Q{cx} {cy} {x2} {y2}" fill="none" stroke="{ink}" stroke-width="2" stroke-linecap="round"/>')
        s.append("  " + arrow_tri(cx, cy, x2, y2, 9, ink))
    for x, y, t, fs, fw in words:
        s.append(f'  <text x="{x}" y="{y}" font-family="{hf}" font-size="{fs}" font-weight="{fw}" fill="{ink}">{t}</text>')
    # 红笔批注层：圈选一个词 + 问号 + 划重点
    s.append(f'  <ellipse cx="490" cy="160" rx="46" ry="24" fill="none" stroke="{p.acc}" stroke-width="2"/>')
    s.append(f'  <text x="544" y="150" font-family="{hf}" font-size="26" font-weight="bold" fill="{p.acc}">?</text>')
    s.append(f'  <path d="M474 304 Q494 299 514 304 T554 304" fill="none" stroke="{p.acc}" stroke-width="2" stroke-linecap="round"/>')
    return "\n".join(s)


# ───────────────────────── motion：分镜样张 ─────────────────────────

def _frame(x, y, w, h, fill, stroke, rx=10):
    # 画框用次级文字色细边：白底上只用 card 色边几乎看不见（看图发现）
    return f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1"/>'


def sp_stagger_nodes(p: P) -> str:
    """逐节点入场的分镜：同一张小图在 3 个时刻的状态——节点按讲解顺序逐个出现，
    连线在两端节点之后；未出场的元素画成极淡，让"长出来"一眼可见。"""
    faint = 0.18
    s = []
    # 每帧里的小图：标题条 + 三节点链 + 两条连线（相对坐标）
    def mini(fx, fy, shown: set):
        o = []
        def op(k): return 1 if k in shown else faint
        o.append(f'  <g opacity="{op("title")}"><rect x="{fx+16}" y="{fy+16}" width="144" height="12" rx="3" fill="{p.prim}"/></g>')
        nodes = [("n1", 16), ("n2", 64), ("n3", 112)]
        for k, rx_ in nodes:
            o.append(f'  <g opacity="{op(k)}"><rect x="{fx+rx_}" y="{fy+60}" width="40" height="32" rx="6" fill="{p.card}" stroke="{p.prim}" stroke-width="1.5"/></g>')
        for k, x1 in (("e12", 56), ("e23", 104)):
            o.append(f'  <g opacity="{op(k)}"><line x1="{fx+x1}" y1="{fy+76}" x2="{fx+x1+8}" y2="{fy+76}" stroke="{p.prim}" stroke-width="2"/>'
                     f'<polygon points="{fx+x1+8},{fy+72} {fx+x1+15},{fy+76} {fx+x1+8},{fy+80}" fill="{p.prim}"/></g>')
        return o
    frames = [("0.0 s", "只有节点 1"), ("0.6 s", "节点 2 + 连线 1→2"), ("1.2 s", "节点 3 + 连线 2→3 + 结论条")]
    showns = [{"n1"}, {"n1", "e12", "n2"}, {"n1", "e12", "n2", "e23", "n3", "title"}]
    for i, ((t, note), shown) in enumerate(zip(frames, showns)):
        fx = 28 + i * 204
        fy = 68
        s.append(_frame(fx, fy, 176, 150, "#FFFFFF", p.sub))
        s += mini(fx, fy, shown)
        s.append(f'  <text x="{fx+88}" y="{fy+172}" font-size="11" font-weight="bold" fill="{p.text}" text-anchor="middle">{t}</text>')
        s.append(f'  <text x="{fx+88}" y="{fy+188}" font-size="10" fill="{p.sub}" text-anchor="middle">{note}</text>')
    return "\n".join(s)


def sp_timeline_reveal(p: P) -> str:
    """渐开时间轴的分镜：第 N 页 / 第 N+1 页——已有元素坐标逐字不变，只新增一个节点；
    Morph 按相同 id 配对，自动插值出"生长"。"""
    s = []
    def timeline(fx, fy, with_d):
        o = []
        o.append(f'  <line x1="{fx+20}" y1="{fy+84}" x2="{fx+250}" y2="{fy+84}" stroke="{p.prim}" stroke-width="2"/>')
        for i, (cx, lab) in enumerate([(50, "A"), (110, "B"), (170, "C")]):
            o.append(f'  <circle cx="{fx+cx}" cy="{fy+84}" r="7" fill="{p.prim}"/>')
            o.append(f'  <text x="{fx+cx}" y="{fy+68}" font-size="12" font-weight="bold" fill="{p.text}" text-anchor="middle">{lab}</text>')
        if with_d:
            o.append(f'  <circle cx="{fx+230}" cy="{fy+84}" r="7" fill="{p.acc}"/>')
            o.append(f'  <text x="{fx+230}" y="{fy+68}" font-size="12" font-weight="bold" fill="{p.acc}" text-anchor="middle">D</text>')
        return o
    for i, (title, with_d) in enumerate([("第 N 页 · 时间轴到节点 C", False), ("第 N+1 页 · 新增节点 D（坐标不变）", True)]):
        fx = 30 + i * 310
        fy = 84
        s.append(_frame(fx, fy, 270, 150, "#FFFFFF", p.sub))
        s.append(f'  <text x="{fx+135}" y="{fy+26}" font-size="11" fill="{p.sub}" text-anchor="middle">{title}</text>')
        s += timeline(fx + 0, fy + 20, with_d)
    # 中间 Morph 箭头
    s.append(f'  <line x1="306" y1="160" x2="334" y2="160" stroke="{p.acc}" stroke-width="2.5"/>')
    s.append("  " + arrow_tri(306, 160, 342, 160, 10, p.acc))
    s.append(f'  <text x="320" y="150" font-size="11" font-weight="bold" fill="{p.acc}" text-anchor="middle">Morph</text>')
    s.append(f'  <text x="320" y="182" font-size="10" fill="{p.sub}" text-anchor="middle">0.6s</text>')
    return "\n".join(s)


# ───────────────────────── page-role ─────────────────────────

def sp_data_impact(p: P) -> str:
    """数据冲击页：一页一个主数字（特大 accent）+ 单位小两档灰 + ≤3 个小卡 + 来源脚注。"""
    s = []
    s.append(f'  <text x="40" y="182" font-size="84" font-weight="bold" fill="{p.acc}" letter-spacing="-2">96.8</text>')
    s.append(f'  <text x="214" y="182" font-size="30" fill="{p.sub}">%</text>')
    s.append(f'  <text x="44" y="210" font-size="14" fill="{p.text}">关键指标达成率（示例）</text>')
    cards = [("对比上期", "+12.4 pt"), ("样本量", "n = 1,024"), ("统计口径", "本期累计")]
    for i, (k, v) in enumerate(cards):
        x = 356 + i * 100
        s.append(f'  <rect x="{x}" y="100" width="92" height="70" rx="10" fill="{p.card}"/>')
        s.append(f'  <text x="{x+46}" y="128" font-size="11" fill="{p.sub}" text-anchor="middle">{k}</text>')
        s.append(f'  <text x="{x+46}" y="152" font-size="15" font-weight="bold" fill="{p.text}" text-anchor="middle">{v}</text>')
    s.append(f'  <text x="40" y="268" font-size="10.5" fill="{p.sub}">数据来源：表格编号 / 论文出处 / 系统导出（示例）</text>')
    return "\n".join(s)


def sp_formula(p: P) -> str:
    """公式页：主公式居中放大（等宽）+ 本页正在讲的变量 accent + 下方一行白话翻译
    + 推导链小号侧栏 + 来源页脚。"""
    s = []
    s.append(f'  <text x="64" y="168" font-family="{p.mono}, monospace" font-size="34" fill="{p.text}">y = σ(<tspan font-weight="bold" fill="{p.acc}">W</tspan> · x + b)</text>')
    s.append(f'  <text x="66" y="198" font-size="13" fill="{p.sub}">白话：输入 x 经权重 W 变换并加偏置后，得到输出 y（示例）</text>')
    # 推导链侧栏：细竖线 + 小号
    s.append(f'  <line x1="452" y1="104" x2="452" y2="212" stroke="{p.card}" stroke-width="3"/>')
    s.append(f'  <text x="466" y="116" font-size="11" font-weight="bold" fill="{p.sub}">推导链</text>')
    for i, step in enumerate(["① 线性变换 W·x", "② 加偏置 + b", "③ 非线性映射 σ"]):
        s.append(f'  <text x="466" y="{142 + i*26}" font-size="12" fill="{p.text}">{step}</text>')
    s.append(f'  <text x="64" y="268" font-size="10.5" fill="{p.sub}">来源：Eq. (1) / 讲义 §1（示例）</text>')
    return "\n".join(s)


def sp_hero_number(p: P) -> str:
    """大数字锚点页：数字即版面（占 1/3–1/2 高）+ 一句 6–10 字结论（主数字的 1/6）
    + 不加框不加底色 + 其余留白。"""
    s = []
    s.append(f'  <text x="40" y="262" font-size="150" font-weight="bold" fill="{p.text}" letter-spacing="-6">×10</text>')
    s.append(f'  <text x="52" y="300" font-size="25" fill="{p.text}">一句结论放这里（示例）</text>')
    return "\n".join(s)


# ───────────────────────── narrative-flow ─────────────────────────

def sp_narrative_progress(p: P) -> str:
    """叙事流：一条故事线，5 个节拍各配一张缩略页卡 + 页码区间；封面在头、致谢/附录在尾。"""
    s = []
    y = 196
    s.append(f'  <line x1="40" y1="{y}" x2="600" y2="{y}" stroke="{p.prim}" stroke-width="2"/>')
    beats = [("指标先行", "p.2", "num"), ("里程碑", "p.3", "line"), ("技术进展", "p.4–8", "steps"),
             ("风险", "p.10", "warn"), ("下期计划", "p.11", "list")]
    for i, (name, pg, kind) in enumerate(beats):
        cx = 84 + i * 108
        s.append(f'  <circle cx="{cx}" cy="{y}" r="9" fill="{p.prim}"/>')
        s.append(f'  <text x="{cx}" y="{y+30}" font-size="11" fill="{p.sub}" text-anchor="middle">{pg}</text>')
        s.append(f'  <text x="{cx}" y="{y+52}" font-size="13" font-weight="bold" fill="{p.text}" text-anchor="middle">{name}</text>')
        # 缩略页卡
        tx, ty = cx - 28, 108
        s.append(f'  <rect x="{tx}" y="{ty}" width="56" height="46" rx="6" fill="#FFFFFF" stroke="{p.card}"/>')
        if kind == "num":
            s.append(f'  <text x="{cx}" y="{ty+32}" font-size="18" font-weight="bold" fill="{p.acc}" text-anchor="middle">X/Y</text>')
        elif kind == "line":
            s.append(f'  <line x1="{tx+8}" y1="{ty+28}" x2="{tx+48}" y2="{ty+28}" stroke="{p.prim}" stroke-width="1.5"/>')
            for dx in (12, 28, 44):
                s.append(f'  <circle cx="{tx+dx}" cy="{ty+28}" r="3" fill="{p.prim}"/>')
        elif kind == "steps":
            for k in range(3):
                s.append(f'  <rect x="{tx+8+k*14}" y="{ty+18}" width="12" height="10" rx="2" fill="{p.prim}" opacity="{1 - k*0.3:.2f}"/>')
        elif kind == "warn":
            s.append(f'  <polygon points="{cx},{ty+10} {cx+14},{ty+34} {cx-14},{ty+34}" fill="none" stroke="{p.acc}" stroke-width="1.5"/>')
            s.append(f'  <text x="{cx}" y="{ty+31}" font-size="12" font-weight="bold" fill="{p.acc}" text-anchor="middle">!</text>')
        else:
            for k in range(3):
                s.append(f'  <line x1="{tx+8}" y1="{ty+14+k*10}" x2="{tx+48}" y2="{ty+14+k*10}" stroke="{p.prim}" stroke-width="1.5" opacity="{0.9 - k*0.25:.2f}"/>')
    # 头尾
    s.append(f'  <text x="40" y="286" font-size="12" fill="{p.text}">① 封面：项目名 + 汇报期 + 一句话结论（p.1）</text>')
    s.append(f'  <text x="40" y="306" font-size="12" fill="{p.sub}">⑫ 致谢 / 附录入口（表格进附录，不进正文）（p.12–15）</text>')
    return "\n".join(s)


SPECIMENS = {
    "diagram-recipe-deepspace-layers": (sp_deepspace_layers, "层带 + 层名竖排 · 圆角卡亮边 30% · 当前讲解模块 accent 描边 · 数据流自下而上 · 端口小圆点"),
    "diagram-recipe-editorial-flow": (sp_editorial_flow, "细墨线白底方块 · 黑线单字重 + 小三角 · 虚线=推断 · 分组用底色不用框 · accent 只给当前步"),
    "diagram-recipe-pastel-zones": (sp_pastel_zones, "一层一色系 · 层内近白 · 全图仅一处鲜蓝 · 连接线永远中性灰 · 蓝灰五级文字 · 零渐变零阴影零虚线"),
    "diagram-recipe-whiteboard-arrows": (sp_whiteboard_arrows, "短语大字无框 · 弧线箭头单字重 · 不对称自由布局 · 红笔只给批注层 · 无网格无虚线"),
    "motion-stagger-nodes": (sp_stagger_nodes, "按讲解顺序长出来 · 每节点 0.3s · 间隔 0.15–0.2s · 连线在两端节点之后 · 结论条最后 · 默认关"),
    "motion-timeline-reveal": (sp_timeline_reveal, "差异即动画 · 相邻两页坐标逐字不变只新增 · 同 id 配对 · transition morph 0.6s · 禁止跳位"),
    "page-role-data-impact": (sp_data_impact, "一页一个主数字 · 单位小两档灰 · 辅数据 ≤3 卡 · 来源脚注必带 · 整表进附录"),
    "page-role-formula": (sp_formula, "一页至多两条 · 主公式居中放大 · 正在讲的变量 accent · 一行白话翻译 · 推导链小号侧栏 · 来源页脚"),
    "page-role-hero-number": (sp_hero_number, "数字占页面 1/3–1/2 高 · 黑或 accent · 结论为数字的 1/6 · 不加框不加底色 · 同页只一个锚点"),
    "narrative-flow-progress-report": (sp_narrative_progress, "指标先行 → 里程碑 → 技术进展 → 风险 → 下期计划 · 12–15 页 · 每页删掉后故事断不断"),
}


def main() -> int:
    OUT.mkdir(exist_ok=True)
    # 先把全部 frontmatter 读一遍，给借色板用
    fms = {f.stem: parse_frontmatter(f.read_text(encoding="utf-8"))
           for f in sorted(LIB.glob("*.md")) if f.name != "AESTHETICS.md"}
    n = 0
    for stem, fm in fms.items():
        typ = fm.get("type", "")
        if typ == "template":
            if not fm.get("palette.background"):
                print(f"跳过 {stem}（无色板）")
                continue
            svg = specimen_template(fm)
        elif stem in SPECIMENS:
            fn, caption = SPECIMENS[stem]
            p = P(fm, fms.get(PALETTE_OF.get(stem, ""), {}))
            svg = wrap(p, fn(p), caption)
        else:
            print(f"跳过 {stem}（type={typ!r} 暂无样张画法）")
            continue
        (OUT / f"{stem}.svg").write_text(svg, encoding="utf-8")
        print(f"✓ {stem}.svg")
        n += 1
    print(f"共生成 {n} 张样张 → library/aesthetics/previews/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
