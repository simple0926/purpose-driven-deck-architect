# v1.0.0 Release Notes

一句话总结：**把原本只有 1 份长文本方法论的 PPT Skill，彻底补齐了 5 个确定性工程脚本、4 套零外网开箱风格包、双轨真生成（离线 `1920×1080` HTML + Windows/WPS 原生可编辑 `.pptx`）与渲染后自动质检闭环，正式达到开源可落地水准。**

---

## 为什么做 v1.0.0 大重构？

早期的单文件版本在汇报方法论上非常扎实（两轮动机深挖、6 大量化骨架、三维解耦、冻结页、双轨交付），但落地时存在四个明显短板：
1. **承诺很满但工具链为空**：要求逆向解析甲方母版、做 3 套动效预览、产原生可编辑 `.pptx`、做渲染后质检和风格库沉淀，却没有任何脚本和 Schema 支撑；
2. **首轮摩擦过重**：不管用户是不是已经贴好了完整材料，都强制先过两轮 9 个问题；
3. **高危外部依赖无降级**：默认强依赖 `gallery-dl` 抓 Pinterest 和外部生图/生视频工具，在大多数本地沙箱里根本跑不通；
4. **质检停留在口头**：没有机械检查 1920×1080 溢出、原生可编辑性和冻结页是否被误改。

v1.0.0 把上述短板全部用真代码填平。

---

## v1.0.0 核心亮点（What's New）

1. **5 个开箱即用的确定性脚本**
   - `scripts/inspect_pptx_brand.py`：直接从公司/甲方 `.pptx` 的主题 XML 里提取色板、字体和画布比例，只锁品牌基因不抄旧排版。
   - `scripts/style_pack.py`：正式定义 `spec_lock` 校验规范与个人风格库存储路径（`~/.deck-architect/styles/`），一键 `list / show / save / validate`。
   - `scripts/build_preview_html.py`：自动生成零依赖 3 套实景动效对比预览页，且校验候选方案在底色与版式拓扑上真正区隔。
   - `scripts/build_deck.py`：一份 `deck-content.json` + `spec-lock.json` 同步编译出**单文件离线 `1920×1080` HTML（含 `S` 键演讲者备注与控时）**和 **Windows/WPS 100% 原生可编辑 `.pptx`（含真实原生图表、原生表格、矢量架构层与逐页备注）**，并支持 `--freeze` 锁定已确认页面指纹。
   - `scripts/qa_deck.py`：自动执行三重门禁——SHA-256 冻结页防篡改校验、`.pptx` 原生可编辑与备注完整性校验、Playwright `1920×1080` 逐页防溢出检查并导出 PNG 帧。
2. **4 套内置去 AI 味风格包 + 媒体能力自动降级**
   - 内置 `consulting-rational`（高密理性咨询风）、`enterprise-editorial`（政企稳重出版风）、`keynote-minimal-stage`（极简舞台发布会风）、`engineering-blueprint`（工程架构蓝图风），零外网、零 API Key 开箱即用；Pinterest 采风与 T3 视频底片降级为显式可选高级能力。
3. **3 档工作深度 + 渐进披露架构**
   - 新增 `Quick / Standard / Executive` 三档模式与 L0 快速预填机制；主 `SKILL.md` 瘦身至 ~70 行，3 份 `references/` 按阶段懒加载。
4. **完整端到端双轨样例与自动化测试**
   - 附带 `examples/cloud-migration-review/`（5 页云迁移上线预审全套成品：`style-preview-3way.html`、`deck.html`、`deck.pptx`、5 张 `1920×1080` QA 渲染帧）及 `tests/test_scripts.py` 全链路回归测试。
