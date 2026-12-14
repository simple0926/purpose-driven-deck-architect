# purpose-driven-deck-architect (v1.0.0)

一套**以汇报目标和业务结果为出发点、彻底去“AI 卡片味”**的演示文稿架构与双轨交付 Skill。  
一份结构化内容，直接同时产出两份成品：
1. **单文件离线 `1920×1080` HTML 演示版**：双击就能播、丝滑数据生长动效、按 `S` 键展开逐页演讲者备注与控时；
2. **Windows / WPS 100% 原生可编辑 `.pptx`**：真实原生柱状图、原生表格、原生矢量架构层与逐页备注，**绝不把文字压成死图**，老板和同事拿到就能直接改字改数。

> **一句话讲清它解决什么问题**：  
> 平时让 AI 做 PPT，要么吐出一堆千篇一律的“4 个圆角 KPI 卡片 + 紫蓝渐变 + 6 行空洞小圆点”，要么生成一堆死图片根本没法在 PowerPoint/WPS 里二次编辑，或者改第 5 页时把前面确认好的第 1、2 页悄悄改乱了。  
> 这个 Skill 用**先锁内容再选风格 + 3 套完全不同拓扑的实景对比预览 + 已确认页面 SHA-256 冻结锁 + 渲染后自动防溢出质检**，让 AI 做的 PPT 真正能上台讲、能发出去二次编辑。

支持 **Claude Code、OpenAI Codex、Cursor、Antigravity** 等所有支持 `SKILL.md` 的跨平台工具。

## 实测成品预览（内置样例 `1920×1080` 渲染帧）

| 封面页（倒金字塔结论先行） | 核心数据页（断言-证据标题 + 图表注释） | 架构页（分层拓扑 + 关键指标） |
| :---: | :---: | :---: |
| ![封面页](examples/cloud-migration-review/qa-frames/slide-01.png) | ![数据页](examples/cloud-migration-review/qa-frames/slide-02.png) | ![架构页](examples/cloud-migration-review/qa-frames/slide-03.png) |

---

## 它到底好在哪？

1. **快慢自由切换，不再一上来审问你 9 个问题（3 种深度档位）**  
   - 已经丢进来一份文档或大纲？自动走 **Quick / 快速预填通道**：AI 先帮你把汇报背景、受众、目标自动填成一张一屏确认卡，你点头就能推进。
   - 从零开始憋重要汇报？走 **Standard / Executive 模式**：用两轮短平快提问对齐动机与我方筹码，再按 6 套量化叙事骨架（倒金字塔 `4+N`、痛点映射 `7+N` 等）锁死页数与逐页结论句标题。
2. **先看 3 套完全不同的实景动效预览，再拍板选风格**  
   内置 **4 套开箱即用的去 AI 味风格包**（高密理性咨询风 / 政企稳重出版风 / 极简舞台发布会风 / 工程架构蓝图风），**不依赖外部爬虫或付费生图 API 就能直接跑通**。  
   选风格前直接生成 `style-preview-3way.html` 交互对比页，让你在浏览器里亲手切 3 套色板与空间结构完全不同的真实动效，看中哪套再锁死。
3. **接到甲方 `.pptx` 模板？只抽品牌基因，不抄丑排版**  
   内置 `inspect_pptx_brand.py`：自动从公司或甲方给的旧 `.pptx` 里提取主题色、字体族与 16:9 尺寸参数，套上全新的现代版式，既符合品牌规范又彻底摆脱土味排版。
4. **改稿绝不误伤已定稿页面（SHA-256 冻结锁）**  
   确认过的页面用 `--freeze S01,S02` 写入指纹锁，后面扩页或改稿只要不小心动了已冻结页面的一字一数，`qa_deck.py` 质检脚本立刻报红拦截。
5. **真渲染后质检 + 个人风格库永久沉淀**  
   - `qa_deck.py` 自动检查 `.pptx` 原生可编辑性（原生图表、原生表格、逐页演讲者备注）+ 用无头浏览器在 `1920×1080` 下逐页检查有没有文字溢出/滚动条并导出 PNG 帧做视觉复核。
   - 交付满意的风格一键存进 `~/.deck-architect/styles/`，下次做同类型 PPT 直接复用，越做越快。

---

## 怎么安装？（30 秒搞定）

把整个 `purpose-driven-deck-architect` 文件夹放进你常用工具的 skills 目录（确保 `SKILL.md` 在第一层）：

- **Claude Code**：`~/.claude/skills/purpose-driven-deck-architect`（或项目 `.claude/skills/`）
- **OpenAI Codex**：`~/.codex/skills/purpose-driven-deck-architect`
- **Cursor / Antigravity / 其他工具**：放入对应全局或工作区 `skills/` 目录

可选 Python 依赖（用来生成原生 `.pptx` 与运行 `1920×1080` 截图质检）：

```bash
pip install python-pptx playwright
playwright install chromium
```

---

## 怎么用？

装好后直接说人话就行：

- **拿着现成材料快速出稿（Quick / Standard）**：  
  > 用 `purpose-driven-deck-architect` 把这份上线预审材料做成 5 页汇报 PPT：先给我一屏大纲和结论句标题确认，再出 3 套风格预览让我选，最后交付离线 HTML + 原生可编辑 PPTX。
- **基于公司/甲方现有模板升级排版（Executive）**：  
  > 用 `purpose-driven-deck-architect` 先提取这份 `company-master.pptx` 的品牌色和字体，不要照搬旧版式，按政企稳重风重新生成双轨演示稿。

---

## 10 秒体验内置完整样例

仓库自带完整样例 [`examples/cloud-migration-review/`](examples/cloud-migration-review/)（核心订单系统云迁移上线前预审，5 页，含原生柱状图、原生对比表、分层拓扑与逐页演讲者备注）：

```bash
# 1. 查看内置与个人风格包列表
python3 scripts/style_pack.py list

# 2. 生成 3 套完全不同拓扑的实景对比预览页（浏览器打开即可切换体验）
python3 scripts/build_preview_html.py \
  --content examples/cloud-migration-review/deck-content.json \
  --packs consulting-rational,keynote-minimal-stage,engineering-blueprint \
  --out examples/cloud-migration-review/style-preview-3way.html

# 3. 一键生成双轨成品（1920x1080 离线 HTML + 原生可编辑 .pptx）并冻结 S01,S02
python3 scripts/build_deck.py \
  --content examples/cloud-migration-review/deck-content.json \
  --spec examples/cloud-migration-review/spec-lock.json \
  --html-out examples/cloud-migration-review/deck.html \
  --pptx-out examples/cloud-migration-review/deck.pptx \
  --freeze S01,S02

# 4. 跑完整渲染后质检（冻结页防篡改 + PPTX 原生可编辑校验 + 1920x1080 溢出检查与出图）
python3 scripts/qa_deck.py \
  --content examples/cloud-migration-review/deck-content.json \
  --spec examples/cloud-migration-review/spec-lock.json \
  --html examples/cloud-migration-review/deck.html \
  --pptx examples/cloud-migration-review/deck.pptx \
  --frames-dir examples/cloud-migration-review/qa-frames

# 5. 跑全量自动化测试
python3 -m unittest discover -s tests -v
```

---

## 目录结构

```text
purpose-driven-deck-architect/
├── SKILL.md                           # 主路由说明书（3 档深度 + 懒加载 + 媒体能力自动降级）
├── references/                        # 3 份按阶段懒加载的方法论与执行指南
├── schemas/                           # spec_lock 与 deck_content 的 JSON Schema 契约
├── assets/style-packs/                # 4 套零外网依赖、开箱即用的去 AI 味风格包
├── scripts/
│   ├── inspect_pptx_brand.py          # 甲方 .pptx 母版主题色与字体逆向提取
│   ├── style_pack.py                  # 风格包管理与个人风格库持久化（~/.deck-architect/styles/）
│   ├── build_preview_html.py          # 3 套实景动效对比预览页生成
│   ├── build_deck.py                  # 单源双轨编译器（离线 1920x1080 HTML + 原生可编辑 PPTX）
│   └── qa_deck.py                     # 冻结页校验 + PPTX 可编辑校验 + 1920x1080 溢出检查与出图
├── examples/cloud-migration-review/   # 完整端到端双轨样例（含实测 HTML / PPTX / 5 张 QA 渲染帧）
├── tests/test_scripts.py              # 自动化回归测试套件
└── agents/openai.yaml                 # Codex 展示配置（可选）
```

## 许可

[MIT](LICENSE)
