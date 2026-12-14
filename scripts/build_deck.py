#!/usr/bin/env python3
"""Dual-track compiler: deck-content.json + spec-lock.json -> offline 1920x1080 HTML + native editable .pptx."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import sys
from pathlib import Path


def esc(value: str) -> str:
    return html.escape(str(value or "").strip(), quote=True)


def slide_fingerprint(slide: dict) -> str:
    canonical = json.dumps(slide, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) == 3:
        cleaned = "".join(ch * 2 for ch in cleaned)
    return int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16)


def primary_font_name(font_stack: str) -> str:
    first = (font_stack or "Microsoft YaHei").split(",")[0].strip().strip("\"'")
    return first or "Microsoft YaHei"


def render_svg_chart(chart: dict, brand: dict) -> str:
    categories = chart.get("categories") or []
    series = chart.get("series") or []
    unit = chart.get("unit", "")
    if not categories or not series:
        return ""

    max_val = max((v for s in series for v in s.get("values", [])), default=1)
    max_val = max(max_val, 1)
    palette = [brand["muted"], brand["primary"], brand["accent"]]
    if len(series) == 2:
        palette = ["#94A3B8", brand["primary"]]
    elif len(series) == 1:
        palette = [brand["primary"]]

    width, height = 860, 420
    pad_l, pad_r, pad_t, pad_b = 72, 36, 56, 68
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    parts = [f'<svg class="chart-svg" viewBox="0 0 {width} {height}" role="img" aria-label="data chart">']
    # Legend
    lx = pad_l
    for si, s in enumerate(series):
        col = palette[si % len(palette)]
        parts.append(f'<rect x="{lx}" y="14" width="16" height="16" rx="3" fill="{col}" />')
        parts.append(
            f'<text x="{lx + 24}" y="27" fill="{brand["ink"]}" font-size="16" font-weight="600">{esc(s["name"])}</text>'
        )
        lx += 160

    # Grid lines
    for step in range(5):
        y = pad_t + plot_h - (plot_h * step / 4)
        val = round(max_val * step / 4)
        parts.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{width - pad_r}" y2="{y:.1f}" stroke="{brand["border"]}" stroke-dasharray="4 4" />')
        parts.append(
            f'<text x="{pad_l - 12}" y="{y + 5:.1f}" text-anchor="end" fill="{brand["muted"]}" font-size="14" class="tnum">{val}{esc(unit)}</text>'
        )

    group_w = plot_w / len(categories)
    bar_gap = 10
    bar_w = min(56, (group_w * 0.62 - bar_gap * (len(series) - 1)) / max(len(series), 1))

    for ci, cat in enumerate(categories):
        gx = pad_l + ci * group_w + (group_w - (bar_w * len(series) + bar_gap * (len(series) - 1))) / 2
        for si, s in enumerate(series):
            vals = s.get("values", [])
            val = vals[ci] if ci < len(vals) else 0
            bar_h = (val / max_val) * plot_h
            bx = gx + si * (bar_w + bar_gap)
            by = pad_t + plot_h - bar_h
            col = palette[si % len(palette)]
            parts.append(
                f'<rect class="bar-grow" x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" rx="4" fill="{col}" />'
            )
            parts.append(
                f'<text x="{bx + bar_w / 2:.1f}" y="{by - 10:.1f}" text-anchor="middle" fill="{brand["ink"]}" font-size="16" font-weight="700" class="tnum">{val}{esc(unit)}</text>'
            )
        cx = pad_l + ci * group_w + group_w / 2
        parts.append(
            f'<text x="{cx:.1f}" y="{height - 22}" text-anchor="middle" fill="{brand["ink"]}" font-size="17" font-weight="600">{esc(cat)}</text>'
        )

    parts.append("</svg>")
    return "".join(parts)


def render_slide_html(slide: dict, idx: int, total: int, content: dict, spec: dict) -> str:
    brand = spec["brand"]
    layout = spec["layout"]
    stype = slide.get("type", "summary")
    kicker = esc(slide.get("kicker") or f"SLIDE {idx + 1:02d}")
    title = esc(slide.get("action_title", ""))
    subtitle = esc(slide.get("subtitle", ""))
    logo = esc(brand.get("logo_text", ""))

    header_bar = (
        f'<div class="slide-topbar">'
        f'<span class="kicker">{kicker}</span>'
        f'<span class="brand-mark">{logo} · {idx + 1:02d} / {total:02d}</span>'
        f'</div>'
    )

    if stype == "cover":
        variant = layout.get("cover_variant", "editorial-left")
        meta = " · ".join(x for x in (content.get("presenter", ""), content.get("date", "")) if x)
        body = (
            f'<div class="cover-wrap cover-{esc(variant)}">'
            f'<div class="cover-accent-bar"></div>'
            f'<div class="cover-kicker">{kicker}</div>'
            f'<h1 class="cover-title">{title}</h1>'
            f'<p class="cover-sub">{subtitle}</p>'
            f'<div class="cover-meta">{esc(meta)}</div>'
            f'</div>'
        )
        return f'<section class="slide slide-cover" data-index="{idx}" data-id="{esc(slide["id"])}">{body}</section>'

    body_html = ""
    if stype == "data":
        variant = layout.get("data_variant", "chart-left-insight-right")
        chart_svg = render_svg_chart(slide.get("chart") or {}, brand)
        stat = slide.get("callout_stat") or {}
        stat_html = ""
        if stat:
            stat_html = (
                f'<div class="stat-hero">'
                f'<div class="stat-val tnum">{esc(stat.get("value", ""))}</div>'
                f'<div class="stat-label">{esc(stat.get("label", ""))}</div>'
                f'<div class="stat-delta">{esc(stat.get("delta", ""))}</div>'
                f'</div>'
            )
        ann = (slide.get("chart") or {}).get("annotations") or []
        ann_html = "".join(f'<li>{esc(a)}</li>' for a in ann)
        body_html = (
            f'<div class="data-layout data-{esc(variant)}">'
            f'<div class="data-chart-pane">{chart_svg}</div>'
            f'<div class="data-insight-pane">{stat_html}<ul class="insight-list">{ann_html}</ul></div>'
            f'</div>'
        )
    elif stype == "architecture":
        variant = layout.get("architecture_variant", "layered-stack")
        nodes = slide.get("nodes") or []
        node_cards = []
        for n in nodes:
            metric = f'<span class="node-metric tnum">{esc(n.get("metric", ""))}</span>' if n.get("metric") else ""
            node_cards.append(
                f'<div class="arch-node">'
                f'<div class="arch-layer">{esc(n.get("layer", ""))}</div>'
                f'<div class="arch-main">'
                f'<div class="arch-title">{esc(n.get("title", ""))} {metric}</div>'
                f'<div class="arch-detail">{esc(n.get("detail", ""))}</div>'
                f'</div></div>'
            )
        body_html = f'<div class="arch-layout arch-{esc(variant)}">{"".join(node_cards)}</div>'
    elif stype == "comparison":
        tbl = slide.get("table") or {}
        headers = "".join(f"<th>{esc(h)}</th>" for h in tbl.get("headers", []))
        rows = []
        for r in tbl.get("rows", []):
            tds = "".join(f"<td>{esc(c)}</td>" for c in r)
            rows.append(f"<tr>{tds}</tr>")
        body_html = (
            f'<div class="table-wrap"><table class="deck-table">'
            f'<thead><tr>{headers}</tr></thead><tbody>{"".join(rows)}</tbody>'
            f'</table></div>'
        )
    elif stype == "decision":
        asks = slide.get("asks") or slide.get("bullets") or []
        items = "".join(
            f'<div class="ask-row"><span class="ask-num tnum">0{i + 1}</span><p class="ask-text">{esc(a)}</p></div>'
            for i, a in enumerate(asks)
        )
        body_html = f'<div class="ask-list">{items}</div>'
    else:
        bullets = slide.get("bullets") or []
        items = "".join(f'<li>{esc(b)}</li>' for b in bullets)
        body_html = f'<ul class="summary-list">{items}</ul>'

    return (
        f'<section class="slide" data-index="{idx}" data-id="{esc(slide["id"])}">'
        f'{header_bar}'
        f'<h2 class="action-title">{title}</h2>'
        f'<div class="slide-body">{body_html}</div>'
        f'</section>'
    )


def build_html_deck(content: dict, spec: dict) -> str:
    brand = spec["brand"]
    slides = content.get("slides", [])
    slides_html = "".join(render_slide_html(s, i, len(slides), content, spec) for i, s in enumerate(slides))
    notes_json = json.dumps(
        [{"id": s["id"], "notes": s.get("speaker_notes", ""), "sec": s.get("duration_sec", 60)} for s in slides],
        ensure_ascii=False,
    )
    margin = int(brand.get("safe_margin_px", 72))
    is_grid = spec.get("layout", {}).get("cover_variant") == "blueprint-grid"
    grid_bg = (
        f"background-image: linear-gradient(to right, {brand['border']}33 1px, transparent 1px), "
        f"linear-gradient(to bottom, {brand['border']}33 1px, transparent 1px); background-size: 48px 48px;"
        if is_grid
        else ""
    )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(content.get("deck_title", "Presentation"))}</title>
  <style>
    :root {{
      --bg: {brand["bg"]};
      --surface: {brand["surface"]};
      --ink: {brand["ink"]};
      --muted: {brand["muted"]};
      --primary: {brand["primary"]};
      --accent: {brand["accent"]};
      --border: {brand["border"]};
      --head-font: {brand["heading_font"]};
      --body-font: {brand["body_font"]};
      --mono-font: {brand.get("mono_font", "monospace")};
      --pad: {margin}px;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{
      margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden;
      background: #0b0d12;
      font-family: var(--body-font);
      color: var(--ink);
    }}
    .viewport {{
      width: 100vw; height: 100vh; display: flex; align-items: center; justify-content: center;
      position: relative; overflow: hidden;
    }}
    .stage {{
      width: 1920px; height: 1080px; position: relative; overflow: hidden;
      background: var(--bg); {grid_bg}
      transform-origin: center center;
      box-shadow: 0 24px 80px rgba(0, 0, 0, 0.5);
    }}
    .slide {{
      position: absolute; inset: 0; padding: var(--pad);
      display: flex; flex-direction: column;
      opacity: 0; pointer-events: none; transform: translateY(14px);
      transition: opacity 0.36s ease, transform 0.36s ease;
      overflow: hidden;
    }}
    .slide.active {{ opacity: 1; pointer-events: auto; transform: translateY(0); }}
    .tnum {{ font-variant-numeric: tabular-nums; }}
    .slide-topbar {{
      display: flex; justify-content: space-between; align-items: center;
      font-family: var(--mono-font); font-size: 18px; letter-spacing: 1.5px;
      color: var(--muted); text-transform: uppercase;
      padding-bottom: 18px; border-bottom: 1.5px solid var(--border);
    }}
    .kicker {{ color: var(--accent); font-weight: 700; }}
    .action-title {{
      font-family: var(--head-font); font-size: 46px; line-height: 1.24; font-weight: 700;
      color: var(--ink); margin: 28px 0 32px 0; max-width: 1680px;
    }}
    .slide-body {{ flex: 1; display: flex; flex-direction: column; justify-content: center; min-height: 0; }}
    /* Cover variants */
    .slide-cover {{ justify-content: center; }}
    .cover-wrap {{ max-width: 1520px; }}
    .cover-center-stage {{ margin: 0 auto; text-align: center; }}
    .cover-center-stage .cover-accent-bar {{ margin: 0 auto 36px; width: 120px; }}
    .cover-split-band {{ border-left: 14px solid var(--primary); padding-left: 56px; }}
    .cover-accent-bar {{ width: 96px; height: 8px; background: var(--accent); margin-bottom: 32px; }}
    .cover-kicker {{ font-family: var(--mono-font); font-size: 20px; letter-spacing: 2.5px; color: var(--accent); font-weight: 700; margin-bottom: 24px; }}
    .cover-title {{ font-family: var(--head-font); font-size: 72px; line-height: 1.18; margin: 0 0 28px 0; color: var(--ink); }}
    .cover-sub {{ font-size: 30px; line-height: 1.5; color: var(--muted); margin: 0 0 48px 0; max-width: 1320px; }}
    .cover-meta {{ font-size: 22px; color: var(--muted); font-family: var(--mono-font); }}
    /* Data layouts */
    .data-layout {{ display: grid; gap: 48px; align-items: center; height: 100%; }}
    .data-chart-left-insight-right {{ grid-template-columns: 1.35fr 0.95fr; }}
    .data-big-number-spotlight {{ grid-template-columns: 1fr 1.2fr; }}
    .data-big-number-spotlight .data-insight-pane {{ order: -1; }}
    .data-chart-top-strip-bottom {{ grid-template-columns: 1fr; gap: 28px; }}
    .data-dual-column-matrix {{ grid-template-columns: 1.25fr 1fr; }}
    .data-chart-pane {{
      background: var(--surface); border: 1.5px solid var(--border); border-radius: 10px;
      padding: 28px 24px;
    }}
    .chart-svg {{ width: 100%; height: auto; display: block; }}
    .slide.active .bar-grow {{
      transform-origin: bottom; animation: barRise 0.55s cubic-bezier(0.22, 1, 0.36, 1) both;
    }}
    @keyframes barRise {{ from {{ opacity: 0.2; transform: scaleY(0.15); }} to {{ opacity: 1; transform: scaleY(1); }} }}
    .stat-hero {{
      border-left: 6px solid var(--accent); padding: 8px 0 8px 28px; margin-bottom: 32px;
    }}
    .stat-val {{ font-size: 86px; font-weight: 800; line-height: 1; color: var(--primary); }}
    .stat-label {{ font-size: 24px; font-weight: 600; color: var(--ink); margin-top: 10px; }}
    .stat-delta {{ font-size: 22px; font-weight: 700; color: var(--accent); margin-top: 6px; }}
    .insight-list {{ margin: 0; padding-left: 24px; font-size: 24px; line-height: 1.55; color: var(--ink); }}
    .insight-list li {{ margin-bottom: 18px; }}
    /* Architecture layouts */
    .arch-layout {{ display: grid; gap: 28px; }}
    .arch-layered-stack {{ grid-template-columns: 1fr; }}
    .arch-horizontal-pipeline {{ grid-template-columns: repeat(3, 1fr); align-items: stretch; }}
    .arch-two-lane-swim {{ grid-template-columns: repeat(3, 1fr); }}
    .arch-node {{
      background: var(--surface); border: 1.5px solid var(--border); border-top: 6px solid var(--primary);
      border-radius: 8px; padding: 30px 32px; display: flex; flex-direction: column; gap: 12px;
    }}
    .arch-layered-stack .arch-node {{
      border-top: 1.5px solid var(--border); border-left: 8px solid var(--primary);
      flex-direction: row; align-items: center; gap: 36px;
    }}
    .arch-layer {{ font-family: var(--mono-font); font-size: 20px; font-weight: 700; color: var(--accent); min-width: 180px; }}
    .arch-title {{ font-size: 30px; font-weight: 700; color: var(--ink); display: flex; align-items: center; gap: 16px; flex-wrap: wrap; }}
    .node-metric {{ font-size: 18px; background: var(--primary); color: #fff; padding: 4px 12px; border-radius: 4px; }}
    .arch-detail {{ font-size: 23px; color: var(--muted); line-height: 1.5; margin-top: 8px; }}
    /* Comparison table */
    .table-wrap {{ width: 100%; }}
    .deck-table {{ width: 100%; border-collapse: collapse; background: var(--surface); font-size: 24px; }}
    .deck-table th {{
      background: var(--primary); color: #FFFFFF; text-align: left;
      padding: 22px 26px; font-weight: 700; border: 1.5px solid var(--primary);
    }}
    .deck-table td {{
      padding: 24px 26px; border: 1.5px solid var(--border); color: var(--ink); line-height: 1.45;
    }}
    /* Decision asks */
    .ask-list {{ display: flex; flex-direction: column; gap: 26px; }}
    .ask-row {{
      display: flex; align-items: flex-start; gap: 28px;
      background: var(--surface); border: 1.5px solid var(--border); border-left: 8px solid var(--accent);
      padding: 28px 34px; border-radius: 6px;
    }}
    .ask-num {{ font-family: var(--mono-font); font-size: 38px; font-weight: 800; color: var(--accent); line-height: 1.1; }}
    .ask-text {{ margin: 0; font-size: 28px; line-height: 1.45; color: var(--ink); font-weight: 600; }}
    .summary-list {{ font-size: 28px; line-height: 1.65; padding-left: 32px; }}
    /* Controls & Speaker Notes */
    .hud {{
      position: fixed; right: 20px; bottom: 16px; display: flex; gap: 8px; z-index: 30;
      background: rgba(17, 24, 39, 0.82); padding: 8px 12px; border-radius: 999px; color: #fff; font-size: 13px;
      align-items: center;
    }}
    .hud button {{
      border: 1px solid rgba(255,255,255,0.25); background: transparent; color: #fff;
      padding: 4px 10px; border-radius: 999px; cursor: pointer; font-size: 12px;
    }}
    .notes-drawer {{
      position: fixed; left: 20px; right: 20px; bottom: 64px; z-index: 30;
      background: rgba(15, 23, 42, 0.95); color: #f8fafc; border-radius: 10px;
      padding: 16px 22px; font-size: 15px; line-height: 1.55; display: none;
      border: 1px solid rgba(255,255,255,0.18);
    }}
    .notes-drawer.open {{ display: block; }}
  </style>
</head>
<body>
  <div class="viewport">
    <div class="stage" id="stage">{slides_html}</div>
  </div>
  <div class="notes-drawer" id="notes-drawer"></div>
  <div class="hud">
    <button id="prev-btn">← 上一页</button>
    <span id="counter" class="tnum">1 / {len(slides)}</span>
    <button id="next-btn">下一页 →</button>
    <button id="notes-btn">备注 (S)</button>
  </div>
  <script>
    const NOTES = {notes_json};
    const slides = [...document.querySelectorAll('.slide')];
    const stage = document.getElementById('stage');
    const counter = document.getElementById('counter');
    const drawer = document.getElementById('notes-drawer');
    let current = 0;

    function fitStage() {{
      const scale = Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
      stage.style.transform = `scale(${{scale}})`;
    }}
    function goTo(idx) {{
      current = Math.max(0, Math.min(slides.length - 1, idx));
      slides.forEach((s, i) => s.classList.toggle('active', i === current));
      counter.textContent = `${{current + 1}} / ${{slides.length}}`;
      const n = NOTES[current] || {{}};
      drawer.innerHTML = `<strong>演讲者备注 [${{n.id || ''}} · 建议控时 ${{n.sec || 60}}s]：</strong>${{n.notes || '（无）'}}`;
    }}
    window.__goToSlide = goTo;
    document.getElementById('prev-btn').onclick = () => goTo(current - 1);
    document.getElementById('next-btn').onclick = () => goTo(current + 1);
    document.getElementById('notes-btn').onclick = () => drawer.classList.toggle('open');
    window.addEventListener('keydown', (e) => {{
      if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') goTo(current + 1);
      else if (e.key === 'ArrowLeft' || e.key === 'PageUp') goTo(current - 1);
      else if (e.key.toLowerCase() === 's') drawer.classList.toggle('open');
    }});
    window.addEventListener('resize', fitStage);
    fitStage();
    goTo(0);
  </script>
</body>
</html>
"""


def build_pptx_deck(content: dict, spec: dict, out_path: Path) -> None:
    try:
        from pptx import Presentation  # type: ignore
        from pptx.chart.data import CategoryChartData  # type: ignore
        from pptx.dml.color import RGBColor  # type: ignore
        from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION  # type: ignore
        from pptx.enum.shapes import MSO_SHAPE  # type: ignore
        from pptx.util import Inches, Pt  # type: ignore
    except ImportError as exc:
        raise RuntimeError("python-pptx is required to build .pptx (`pip install python-pptx`)") from exc

    brand = spec["brand"]
    c_bg = RGBColor(*hex_to_rgb(brand["bg"]))
    c_surface = RGBColor(*hex_to_rgb(brand["surface"]))
    c_ink = RGBColor(*hex_to_rgb(brand["ink"]))
    c_muted = RGBColor(*hex_to_rgb(brand["muted"]))
    c_primary = RGBColor(*hex_to_rgb(brand["primary"]))
    c_accent = RGBColor(*hex_to_rgb(brand["accent"]))
    c_border = RGBColor(*hex_to_rgb(brand["border"]))
    c_white = RGBColor(255, 255, 255)

    head_font = primary_font_name(brand["heading_font"])
    body_font = primary_font_name(brand["body_font"])

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]
    slides_data = content.get("slides", [])

    def set_bg(slide):
        bg = slide.background
        fill = bg.fill
        fill.solid()
        fill.fore_color.rgb = c_bg

    def add_textbox(slide, left, top, width, height, text, size=18, bold=False, color=c_ink, font_name=body_font):
        tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        run = p.add_run()
        run.text = str(text or "")
        run.font.name = font_name
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        return tb

    for idx, sdata in enumerate(slides_data):
        slide = prs.slides.add_slide(blank_layout)
        set_bg(slide)
        stype = sdata.get("type", "summary")

        # Write native speaker notes with timing
        notes_text = f"[建议控时: {sdata.get('duration_sec', 60)}s]\n{sdata.get('speaker_notes', '')}"
        slide.notes_slide.notes_text_frame.text = notes_text

        if stype == "cover":
            bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.85), Inches(1.55), Inches(0.9), Inches(0.09))
            bar.fill.solid()
            bar.fill.fore_color.rgb = c_accent
            bar.line.fill.background()

            add_textbox(slide, 0.85, 1.85, 11.5, 0.4, sdata.get("kicker", "EXECUTIVE BRIEF"), size=13, bold=True, color=c_accent)
            add_textbox(slide, 0.85, 2.35, 11.6, 1.9, sdata.get("action_title", ""), size=36, bold=True, color=c_ink, font_name=head_font)
            add_textbox(slide, 0.85, 4.45, 10.8, 1.1, sdata.get("subtitle", ""), size=19, bold=False, color=c_muted)
            meta = " · ".join(x for x in (content.get("presenter", ""), content.get("date", "")) if x)
            add_textbox(slide, 0.85, 6.25, 10.0, 0.4, meta, size=14, color=c_muted)
            continue

        # Standard topbar + Action Title
        add_textbox(slide, 0.7, 0.42, 7.5, 0.35, sdata.get("kicker", f"SLIDE {idx + 1:02d}"), size=11, bold=True, color=c_accent)
        add_textbox(
            slide, 8.6, 0.42, 4.0, 0.35,
            f"{brand.get('logo_text', '')} · {idx + 1:02d} / {len(slides_data):02d}",
            size=11, color=c_muted
        )
        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(0.82), Inches(11.93), Inches(0.02))
        line.fill.solid()
        line.fill.fore_color.rgb = c_border
        line.line.fill.background()

        add_textbox(slide, 0.7, 0.98, 11.93, 1.05, sdata.get("action_title", ""), size=24, bold=True, color=c_ink, font_name=head_font)

        if stype == "data" and sdata.get("chart"):
            chart_spec = sdata["chart"]
            chart_data = CategoryChartData()
            chart_data.categories = chart_spec.get("categories", [])
            for ser in chart_spec.get("series", []):
                chart_data.add_series(ser["name"], ser["values"])
            ctype = XL_CHART_TYPE.BAR_CLUSTERED if chart_spec.get("kind") == "bar" else XL_CHART_TYPE.COLUMN_CLUSTERED
            chart_shape = slide.shapes.add_chart(ctype, Inches(0.7), Inches(2.2), Inches(7.3), Inches(4.5), chart_data)
            chart = chart_shape.chart
            chart.has_legend = True
            chart.legend.position = XL_LEGEND_POSITION.TOP
            chart.legend.include_in_layout = False
            palette = [c_muted, c_primary, c_accent] if len(chart_spec.get("series", [])) > 1 else [c_primary]
            for si, ser in enumerate(chart.series):
                ser.format.fill.solid()
                ser.format.fill.fore_color.rgb = palette[si % len(palette)]

            stat = sdata.get("callout_stat") or {}
            if stat:
                accent_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(8.35), Inches(2.25), Inches(0.08), Inches(1.55))
                accent_bar.fill.solid()
                accent_bar.fill.fore_color.rgb = c_accent
                accent_bar.line.fill.background()
                add_textbox(slide, 8.6, 2.15, 4.0, 0.85, stat.get("value", ""), size=44, bold=True, color=c_primary, font_name=head_font)
                add_textbox(slide, 8.6, 3.05, 4.0, 0.4, stat.get("label", ""), size=15, bold=True, color=c_ink)
                add_textbox(slide, 8.6, 3.45, 4.0, 0.4, stat.get("delta", ""), size=14, bold=True, color=c_accent)

            ann_lines = "\n".join(f"• {a}" for a in chart_spec.get("annotations", []))
            add_textbox(slide, 8.35, 4.15, 4.25, 2.5, ann_lines, size=14, color=c_ink)

        elif stype == "architecture":
            nodes = sdata.get("nodes") or []
            top = 2.2
            step_h = 1.48 if len(nodes) <= 3 else 1.15
            for node in nodes:
                card = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(top), Inches(11.93), Inches(step_h - 0.18))
                card.fill.solid()
                card.fill.fore_color.rgb = c_surface
                card.line.color.rgb = c_border

                stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(top), Inches(0.12), Inches(step_h - 0.18))
                stripe.fill.solid()
                stripe.fill.fore_color.rgb = c_primary
                stripe.line.fill.background()

                add_textbox(slide, 1.0, top + 0.18, 2.1, 0.5, node.get("layer", ""), size=13, bold=True, color=c_accent)
                heading = node.get("title", "") + (f"  [{node['metric']}]" if node.get("metric") else "")
                add_textbox(slide, 3.2, top + 0.14, 9.1, 0.42, heading, size=17, bold=True, color=c_ink, font_name=head_font)
                add_textbox(slide, 3.2, top + 0.58, 9.1, 0.6, node.get("detail", ""), size=14, color=c_muted)
                top += step_h

        elif stype == "comparison" and sdata.get("table"):
            tbl_data = sdata["table"]
            headers = tbl_data.get("headers", [])
            rows = tbl_data.get("rows", [])
            tshape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(0.7), Inches(2.2), Inches(11.93), Inches(4.5))
            table = tshape.table
            for ci, h in enumerate(headers):
                cell = table.cell(0, ci)
                cell.fill.solid()
                cell.fill.fore_color.rgb = c_primary
                p = cell.text_frame.paragraphs[0]
                run = p.add_run()
                run.text = str(h)
                run.font.name = head_font
                run.font.size = Pt(14)
                run.font.bold = True
                run.font.color.rgb = c_white
            for ri, row in enumerate(rows, start=1):
                for ci, val in enumerate(row):
                    cell = table.cell(ri, ci)
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = c_surface if ri % 2 == 1 else c_bg
                    p = cell.text_frame.paragraphs[0]
                    run = p.add_run()
                    run.text = str(val)
                    run.font.name = body_font
                    run.font.size = Pt(13)
                    run.font.color.rgb = c_ink

        elif stype == "decision":
            asks = sdata.get("asks") or sdata.get("bullets") or []
            top = 2.25
            for ai, ask in enumerate(asks, start=1):
                card = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(top), Inches(11.93), Inches(1.25))
                card.fill.solid()
                card.fill.fore_color.rgb = c_surface
                card.line.color.rgb = c_border
                stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(top), Inches(0.12), Inches(1.25))
                stripe.fill.solid()
                stripe.fill.fore_color.rgb = c_accent
                stripe.line.fill.background()
                add_textbox(slide, 1.0, top + 0.28, 0.8, 0.6, f"0{ai}", size=24, bold=True, color=c_accent, font_name=head_font)
                add_textbox(slide, 1.9, top + 0.28, 10.4, 0.8, ask, size=17, bold=True, color=c_ink)
                top += 1.48

        else:
            bullets = "\n".join(f"• {b}" for b in sdata.get("bullets", []))
            add_textbox(slide, 0.7, 2.25, 11.9, 4.5, bullets, size=18, color=c_ink)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_path))


def main() -> int:
    parser = argparse.ArgumentParser(description="Build dual-track offline HTML and native editable PPTX deck.")
    parser.add_argument("--content", required=True, type=Path, help="Path to deck-content.json")
    parser.add_argument("--spec", required=True, type=Path, help="Path to spec-lock.json")
    parser.add_argument("--html-out", type=Path, help="Output path for single-file 1920x1080 offline HTML")
    parser.add_argument("--pptx-out", type=Path, help="Output path for native editable .pptx")
    parser.add_argument("--freeze", help="Comma-separated slide IDs to freeze in spec-lock.json (e.g. S01,S02)")
    args = parser.parse_args()

    if not args.content.is_file() or not args.spec.is_file():
        print("ERROR: --content and --spec must exist", file=sys.stderr)
        return 2
    if not args.html_out and not args.pptx_out:
        parser.error("Provide at least one of --html-out or --pptx-out")

    content = json.loads(args.content.read_text(encoding="utf-8"))
    spec = json.loads(args.spec.read_text(encoding="utf-8"))

    if args.freeze:
        freeze_ids = [item.strip() for item in args.freeze.split(",") if item.strip()]
        by_id = {s["id"]: s for s in content.get("slides", [])}
        frozen = spec.setdefault("frozen_slides", {})
        for sid in freeze_ids:
            if sid not in by_id:
                print(f"ERROR: cannot freeze unknown slide ID: {sid}", file=sys.stderr)
                return 1
            frozen[sid] = slide_fingerprint(by_id[sid])
        args.spec.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"frozen={','.join(freeze_ids)}")

    if args.html_out:
        args.html_out.parent.mkdir(parents=True, exist_ok=True)
        args.html_out.write_text(build_html_deck(content, spec), encoding="utf-8")
        print(f"html={args.html_out}")

    if args.pptx_out:
        build_pptx_deck(content, spec, args.pptx_out)
        print(f"pptx={args.pptx_out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
