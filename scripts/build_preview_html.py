#!/usr/bin/env python3
"""Generate an interactive 3-way visual style comparison preview HTML (3 genuinely distinct topologies)."""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

from build_deck import build_html_deck
from style_pack import DEFAULT_USER_STORE, resolve_pack


def pick_preview_slides(content: dict) -> dict:
    slides = content.get("slides", [])
    chosen = []
    for target_type in ("cover", "data", "architecture"):
        match = next((s for s in slides if s.get("type") == target_type and s not in chosen), None)
        if match:
            chosen.append(match)
    for s in slides:
        if len(chosen) >= 3:
            break
        if s not in chosen:
            chosen.append(s)
    trimmed = dict(content)
    trimmed["slides"] = chosen
    return trimmed


def verify_distinct(packs: list[dict]) -> list[str]:
    warnings = []
    if len({p["brand"]["bg"].lower() for p in packs}) < min(len(packs), 2):
        warnings.append("all candidate packs share the same background color")
    if len({p["layout"]["data_variant"] for p in packs}) < len(packs):
        warnings.append("candidate packs share duplicate data_variant layouts")
    return warnings


def build_comparison_html(content: dict, packs: list[dict]) -> str:
    preview_content = pick_preview_slides(content)
    options_payload = []
    for pack in packs:
        deck_html = build_html_deck(preview_content, pack)
        options_payload.append({
            "pack_id": pack["pack_id"],
            "name": pack["name"],
            "description": pack.get("description", ""),
            "motion_tier": pack.get("motion_tier", "T1"),
            "layout": pack.get("layout", {}),
            "bg": pack["brand"]["bg"],
            "primary": pack["brand"]["primary"],
            "accent": pack["brand"]["accent"],
            "html": deck_html,
        })

    data_json = json.dumps(options_payload, ensure_ascii=False).replace("</script>", "<\\/script>")
    cards_html = "".join(
        f'<button class="pack-tab" data-idx="{i}">'
        f'<span class="swatches">'
        f'<i style="background:{html.escape(p["bg"])}"></i>'
        f'<i style="background:{html.escape(p["primary"])}"></i>'
        f'<i style="background:{html.escape(p["accent"])}"></i>'
        f'</span>'
        f'<span class="tab-title">方案 {i + 1}：{html.escape(p["name"])}</span>'
        f'<span class="tab-meta">{html.escape(p["pack_id"])} · {html.escape(p["motion_tier"])}</span>'
        f'</button>'
        for i, p in enumerate(options_payload)
    )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>3 套实景动效风格对比预览 — Purpose-Driven Deck Architect</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif;
      background: #0f172a; color: #f8fafc; height: 100vh; display: flex; flex-direction: column;
    }}
    header {{
      padding: 14px 24px; background: #111827; border-bottom: 1px solid #1f2937;
      display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap;
    }}
    .title {{ font-size: 16px; font-weight: 700; }}
    .hint {{ font-size: 12px; color: #94a3b8; }}
    .tabs {{ display: flex; gap: 10px; padding: 12px 24px; background: #111827; border-bottom: 1px solid #1f2937; flex-wrap: wrap; }}
    .pack-tab {{
      border: 1px solid #334155; background: #1e293b; color: #e2e8f0;
      padding: 10px 14px; border-radius: 8px; cursor: pointer; text-align: left;
      display: flex; flex-direction: column; gap: 4px; min-width: 240px;
    }}
    .pack-tab.active {{ border-color: #38bdf8; background: #0f2942; box-shadow: 0 0 0 1px #38bdf8; }}
    .swatches {{ display: flex; gap: 5px; margin-bottom: 2px; }}
    .swatches i {{ width: 14px; height: 14px; border-radius: 3px; border: 1px solid rgba(255,255,255,0.25); display: inline-block; }}
    .tab-title {{ font-size: 13px; font-weight: 700; }}
    .tab-meta {{ font-size: 11px; color: #94a3b8; font-family: monospace; }}
    .stage-wrap {{ flex: 1; padding: 16px 24px 20px; display: flex; flex-direction: column; gap: 10px; min-height: 0; }}
    .desc-bar {{
      display: flex; justify-content: space-between; align-items: center; gap: 12px;
      font-size: 13px; color: #cbd5e1;
    }}
    iframe {{
      flex: 1; width: 100%; border: 1px solid #334155; border-radius: 10px; background: #000;
    }}
  </style>
</head>
<body>
  <header>
    <div class="title">3 套实景动效风格对比预览（封面 + 数据页 + 架构页）</div>
    <div class="hint">点击下方方案切换完全不同的色板与空间拓扑；在画布内按 ← / → 或点击按钮预览 3 页真实动效</div>
  </header>
  <div class="tabs">{cards_html}</div>
  <div class="stage-wrap">
    <div class="desc-bar">
      <span id="pack-desc"></span>
      <span id="pack-layout" style="font-family:monospace;color:#94a3b8;"></span>
    </div>
    <iframe id="preview-frame" title="Live Deck Style Preview"></iframe>
  </div>
  <script>
    const PACKS = {data_json};
    const frame = document.getElementById('preview-frame');
    const desc = document.getElementById('pack-desc');
    const layoutInfo = document.getElementById('pack-layout');
    const tabs = [...document.querySelectorAll('.pack-tab')];

    function selectPack(idx) {{
      const p = PACKS[idx];
      tabs.forEach((t, i) => t.classList.toggle('active', i === idx));
      desc.textContent = p.description;
      layoutInfo.textContent = `cover=${{p.layout.cover_variant}} | data=${{p.layout.data_variant}} | arch=${{p.layout.architecture_variant}}`;
      frame.srcdoc = p.html;
    }}
    tabs.forEach((t) => t.addEventListener('click', () => selectPack(Number(t.dataset.idx))));
    selectPack(0);
  </script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Build 3-way live visual style comparison preview HTML.")
    parser.add_argument("--content", required=True, type=Path)
    parser.add_argument(
        "--packs",
        default="consulting-rational,keynote-minimal-stage,engineering-blueprint",
        help="Comma-separated 3 Style Pack IDs or JSON paths",
    )
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--store", type=Path, default=DEFAULT_USER_STORE)
    args = parser.parse_args()

    if not args.content.is_file():
        print(f"ERROR: content not found: {args.content}", file=sys.stderr)
        return 2

    content = json.loads(args.content.read_text(encoding="utf-8"))
    pack_refs = [p.strip() for p in args.packs.split(",") if p.strip()]
    if len(pack_refs) < 2:
        print("ERROR: provide at least 2 distinct packs", file=sys.stderr)
        return 1

    packs = [resolve_pack(ref, args.store) for ref in pack_refs]
    for warn in verify_distinct(packs):
        print(f"WARN: {warn}", file=sys.stderr)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(build_comparison_html(content, packs), encoding="utf-8")
    print(f"preview_html={args.out}")
    print(f"packs={','.join(p['pack_id'] for p in packs)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
