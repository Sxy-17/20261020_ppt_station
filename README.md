# patina_ppt_station

把一个文件夹交给任何能跑命令的 AI 编程助手，跟它对话，就能翻新一份旧 PPT，或者从零做一份新的。你在网页里逐页看、改、拍板，最后导出的 .pptx 里每个字、每条线都是原生可编辑对象。

叫 patina（包浆）是因为这个工作台真正在长的东西不是功能，是 `library/aesthetics/` 里那一篇篇审美 .md：你每通过一页、每认可一次美化，库就厚一篇，下一次出稿就更像你的口味。

![总览](docs/architecture-overview.svg)

## 它由什么组成

- **引擎**：[ppt-master](https://github.com/hugohe3/ppt-master)（MIT，以子模块引入，一字未改）。负责把规范化 SVG 编译成原生可编辑的 PPTX，动效也能进 PowerPoint 动画窗格。
- **工作台** `station/`：准备链（.ppt 转换、逐页截图、抽文字、诊断）、网页审核与编辑、导出封装。全部是 Python 脚本加一个 Flask 服务，没有构建链。
- **审美库** `library/aesthetics/`：模板、图形配方、动效、页面角色、叙事流，每篇一个 .md，只增不删。`previews/` 里是每篇的样张，选模板时直接看。
- **AI 的两份手册**：`SKILL.md` 是运行流程，`AGENTS.md` 是必须遵守的规矩（哪些目录不能碰、改之前先说什么、commit 前查什么）。

中间形式只有一种：规范化 SVG。你在网页上看到的那一页，就是导出的那一页。

## 能做什么，不能做什么

能做的：

- 翻新旧 .ppt / .pptx：换模板、重排版，图形页保底贴原图，有视觉输入时可以重绘。
- 网页里逐页裁决（保留原图 / 通过 / 重绘）、用自然语言提修改意见让 AI 异步处理、直接拖拽改字改色改字号，保存时自动过质量检查。
- 导出全对象可编辑的 .pptx；按页开入场动效，时长可在 PowerPoint 里改。
- 导入你自己的 pptx 当模板（配色与字体会自动提取）。
- 从论文、代码、大纲出发从零出稿（大纲确认页可用，其余在建）。

做不到或不打算做的：

- 只在装了 PowerPoint 的 Windows 上跑。旧格式转换和逐页截图走 Office COM，没有替代路径。
- 没有桌面程序，没有一键安装包。它假定你手边有一个能读文件、能跑命令的 AI 编程助手。
- 图形页重绘只信眼睛：AI 没有视觉输入时一律保留原图，不凭文字猜拓扑。

## 开始用

```bash
git clone --depth 1 --recurse-submodules --shallow-submodules https://github.com/Sxy-17/patina_ppt_station.git
cd patina_ppt_station
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt
```

已经克隆但 `ppt-master/` 是空的（报"引擎未拉取"就是这个问题）：

```bash
git submodule update --init --depth 1 ppt-master
```

然后：

1. 把要处理的 ppt / pptx 放进 `inbox/`。AI 只读这个目录，动之前会先给你一份清单。
2. 对 AI 助手说一句：读 `SKILL.md`，翻新 inbox 里的 PPT。
3. AI 会先开一个选择页（画幅、模板、页面范围、图形页策略），确认后再开工作台：左边原页截图，右边新稿。
4. 审完说"导出"，成品在 `projects/<任务名>/exports/`。

工作台也可以自己开：

```bash
.venv/Scripts/python station/server.py      # http://127.0.0.1:7610
```

快捷键：`1` 保留原图 · `2` 通过 · `3` 重绘 · `S` 星标 · `←/→` 翻页 · `Ctrl+K` 命令面板。

## 目录

```
inbox/        你投放的材料（AI 只读）
projects/     每个任务的工作区：截图、新稿、裁决记录、成品——不进 git
library/      审美库，一篇 .md 一条审美，previews/ 是样张
station/      工作台代码：prep/ 准备链、server.py 网页、export/ 导出、static/ 前端
ppt-master/   引擎，子模块，只读
docs/         设计方案、工程记录、引擎机制导览
SKILL.md      AI 的运行手册
AGENTS.md     AI 必须遵守的协作规矩
```

## 审美库怎么长

你在工作台点"通过"，或者认可一次 AI 美化，AI 应当问你一句"要不要沉淀成审美 .md"。沉淀进去的是设计决策——色板、字号阶梯、节点样式、箭头语言、禁止清单——不是页面上的内容。写库的规矩在 `library/aesthetics/AESTHETICS.md`，一页纸。

## 许可

MIT，见 `LICENSE`。引擎 ppt-master 同为 MIT。
