---
name: purpose-driven-deck-architect
description: Build purpose-driven, anti-AI-slop presentation decks with dual-track delivery: a zero-dependency 1920x1080 offline HTML presentation AND a 100% native editable Windows/WPS .pptx (with native charts, tables, vector shapes, and timed speaker notes). Enforces content lock before styling, Brand/Style/Layout decoupling, 3-way live visual previews, frozen-slide protection, and Post-Render QA. 面向汇报、评审、投标、发布会与项目复盘的去 AI 味演示文稿架构与双轨交付（离线 HTML + Windows/WPS 原生可编辑 PPTX）。Do NOT use for plain Word/PDF text documents, single-page social posters, or quick chat bullet summaries.
---

# Purpose-Driven Deck Architect

Start from the real business goal and audience decision—not generic slide templates. Lock narrative structure and real content before styling, decouple `Brand / Style / Layout`, compare 3 live animated previews, protect confirmed slides via SHA-256 freeze, and deliver both offline `1920x1080` HTML and 100% native editable `.pptx` backed by Post-Render QA.

## Choose Depth Mode First (Eliminate Unnecessary Friction)

| Mode | When to use | Discovery & Visual Flow |
|---|---|---|
| **Quick** | User already pasted a complete outline/doc or explicitly asks for speed | Auto-infer L0 answers into a 1-screen confirmation card -> lock `deck-content.json` -> pick 1 built-in Style Pack -> build & QA |
| **Standard** (default) | Everyday project review, proposal, launch, or retrospective | Fast-Track L0 prefill (or short 2-round funnel if starting from scratch) -> L1 Content Lock -> 3-way live HTML preview (`build_preview_html.py`) -> dual-track build & QA |
| **Executive** | High-stakes board/client bid or brand-template upgrade | Full L0 2-round funnel -> L1 Content Lock -> reverse-engineer client `.pptx` brand (`inspect_pptx_brand.py`) -> 3-way preview -> iterative freeze -> dual-track build, QA & Style Pack archival |

## Stage Sequence & Lazy Loading

Load ONLY the reference file for the active stage:

1. **L0–L1 (Discovery, 6 Narrative Skeletons & Content Lock)** -> Read [references/01-discovery-and-skeletons.md](references/01-discovery-and-skeletons.md).
   - **Hard Gate**: Never enter visual design before the user confirms the page-by-page outline, real data points, and Assertion-Evidence action titles (`deck-content.json` matching [schemas/deck_content.schema.json](schemas/deck_content.schema.json)).
2. **L2 (Brand / Style / Layout Decoupling & 3-Way Live Preview)** -> Read [references/02-visual-decoupling-and-styles.md](references/02-visual-decoupling-and-styles.md).
   - Check available built-in and personal Style Packs first (`python3 scripts/style_pack.py list`).
   - If the user supplies a company/client `.pptx`, extract Brand tokens ONLY (`python3 scripts/inspect_pptx_brand.py <master.pptx> --out brand.json`)—never copy ugly legacy layouts.
   - Generate 3 genuinely distinct live previews (`python3 scripts/build_preview_html.py --content deck-content.json --packs <p1,p2,p3> --out style-preview.html`) instead of describing styles in text.
3. **L3–L4 (Motion Tier, Dual-Track Build, Frozen-Slide QA & Style Pack Archival)** -> Read [references/03-motion-delivery-and-qa.md](references/03-motion-delivery-and-qa.md).
   - Compile both deliverables from a single source of truth (`python3 scripts/build_deck.py --content deck-content.json --spec spec-lock.json --html-out deck.html --pptx-out deck.pptx`).
   - Freeze confirmed slides (`--freeze S01,S02`) so later revisions cannot silently mutate approved pages.
   - Run mandatory Post-Render QA (`python3 scripts/qa_deck.py --content deck-content.json --spec spec-lock.json --html deck.html --pptx deck.pptx --frames-dir qa-frames`) and visually inspect rendered PNG frames before handoff.
   - Save user-approved new specs into the personal Style Pack library (`python3 scripts/style_pack.py save --from spec-lock.json --id <name>`).

## Media Capability Auto-Degradation

Never block delivery on missing external tools:
- **T3 (Video Loop Backdrop)**: Use only if the runtime provides a video generator and the scene demands ambient motion; never fake motion with CSS `scale()` on static JPEGs.
- **T2 (Layered Motion / Custom Visuals)**: Use native SVG/layered motion or optional image generation if available.
- **T1 (Default Universal Baseline)**: High-craft typography, native editable PowerPoint charts/tables/vector topologies, and crisp CSS/SVG data growth motion—works 100% offline with zero external API keys or scrapers.
