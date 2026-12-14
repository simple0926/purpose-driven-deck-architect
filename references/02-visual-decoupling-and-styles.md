# L2: Brand / Style / Layout Decoupling, Style Packs & 3-Way Preview

Load ONLY during L2.

## 1. Three-Dimensional Orthogonal Decoupling
Never treat visual design as one rigid monolithic template. Separate three independent layers (defined in [schemas/spec_lock.schema.json](../schemas/spec_lock.schema.json)):
- **Brand**: Palette (`bg`, `surface`, `ink`, `muted`, `primary`, `accent`, `border`), font stacks, logo mark, safe margins.
- **Style**: Archetype, word-count budget, whitespace floor, tone, explicit Do/Don't rules.
- **Layout**: Independent spatial topologies (`cover_variant`, `data_variant`, `architecture_variant`).

## 2. Channel Selection (Reuse First, Zero External Dependency Baseline)
1. **Check Built-in & Personal Style Packs first**:
   ```bash
   python3 scripts/style_pack.py list
   ```
   Built-in packs (`consulting-rational`, `enterprise-editorial`, `keynote-minimal-stage`, `engineering-blueprint`) work out of the box with zero external scraping or API keys.
2. **Channel A — Existing Client/Company `.pptx` Master**:
   Reverse-engineer Brand tokens ONLY, then apply modern Style × Layout combinations without inheriting messy legacy layouts:
   ```bash
   python3 scripts/inspect_pptx_brand.py <client-master.pptx> --out brand.json
   ```
3. **Channel B — Fresh Exploration (3-Way Live Animated Preview)**:
   Never ask the user to pick a visual direction from text descriptions. Pick 3 genuinely distinct Style Packs (different background moods AND different `data_variant` / `architecture_variant` topologies) and generate an interactive preview HTML:
   ```bash
   python3 scripts/build_preview_html.py \
     --content deck-content.json \
     --packs consulting-rational,keynote-minimal-stage,engineering-blueprint \
     --out style-preview-3way.html
   ```
   *(Optional advanced plugin)*: If the user explicitly requests external moodboard scouting AND has network access plus `gallery-dl` installed, you may sample external design references purely for palette/composition inspiration—discard raw third-party images immediately, never embed scraped images into slides, and never require external scraping in the default workflow.

## 3. Anti-AI-Slop Do / Don't Checklist & Density Redlines
- **Don't**: No "4 equal-width rounded KPI cards + dark pill summary bar at bottom + decorative ALL-CAPS filler subtitles"; no white-background purple/blue glowing gradients; no centered text walls.
- **Do**: Mirror real consulting briefs, editorial publications, or engineering blueprints; use `tabular-nums` for metrics; 1 core visual focal relationship per slide.
- **Quantitative Redlines**:
  - 高密理性风 / 政企出版风: `<= 90` words/slide, whitespace `>= 30%`.
  - 极简舞台风: `<= 35` words/slide, whitespace `>= 55%` (put narrative detail into Speaker Notes).
  - 图解教学风: `<= 65` words/slide, whitespace `>= 35%`.
