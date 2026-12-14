#!/usr/bin/env python3
"""Reverse-engineer Brand tokens (colors, fonts, dimensions) from an existing client/company .pptx."""

from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path

NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}


def extract_theme_from_zip(pptx_path: Path) -> tuple[dict[str, str], dict[str, str]]:
    colors: dict[str, str] = {}
    fonts: dict[str, str] = {}
    with zipfile.ZipFile(pptx_path, "r") as zf:
        theme_files = [name for name in zf.namelist() if name.startswith("ppt/theme/theme") and name.endswith(".xml")]
        if not theme_files:
            return colors, fonts
        root = ET.fromstring(zf.read(sorted(theme_files)[0]))
        clr_scheme = root.find(".//a:clrScheme", NS)
        if clr_scheme is not None:
            for child in clr_scheme:
                tag = child.tag.split("}")[-1]
                srgb = child.find("a:srgbClr", NS)
                sys_clr = child.find("a:sysClr", NS)
                if srgb is not None and srgb.get("val"):
                    colors[tag] = f"#{srgb.get('val').upper()}"
                elif sys_clr is not None and sys_clr.get("lastClr"):
                    colors[tag] = f"#{sys_clr.get('lastClr').upper()}"

        font_scheme = root.find(".//a:fontScheme", NS)
        if font_scheme is not None:
            for kind in ("majorFont", "minorFont"):
                node = font_scheme.find(f"a:{kind}", NS)
                if node is None:
                    continue
                ea = node.find("a:ea", NS)
                latin = node.find("a:latin", NS)
                face = (ea.get("typeface") if ea is not None and ea.get("typeface") else None) or (
                    latin.get("typeface") if latin is not None and latin.get("typeface") else None
                )
                if face:
                    fonts[kind] = face
    return colors, fonts


def inspect_pptx(pptx_path: Path) -> dict:
    try:
        from pptx import Presentation  # type: ignore
    except ImportError as exc:
        raise RuntimeError("python-pptx is required (`pip install python-pptx`)") from exc

    prs = Presentation(str(pptx_path))
    width_in = round(prs.slide_width.inches, 3)
    height_in = round(prs.slide_height.inches, 3)
    aspect_ratio = round(width_in / height_in, 4) if height_in else 0.0

    used_fonts: Counter[str] = Counter()
    used_colors: Counter[str] = Counter()
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                for p in shape.text_frame.paragraphs:
                    for run in p.runs:
                        if run.font.name:
                            used_fonts[run.font.name] += 1
                        if run.font.color and run.font.color.type is not None:
                            try:
                                rgb = run.font.color.rgb
                                if rgb:
                                    used_colors[f"#{rgb}"] += 1
                            except Exception:
                                pass

    theme_colors, theme_fonts = extract_theme_from_zip(pptx_path)
    top_fonts = [name for name, _ in used_fonts.most_common(4)]
    heading_font = theme_fonts.get("majorFont") or (top_fonts[0] if top_fonts else "Microsoft YaHei")
    body_font = theme_fonts.get("minorFont") or (top_fonts[1] if len(top_fonts) > 1 else heading_font)

    return {
        "source_pptx": str(pptx_path),
        "slide_count": len(prs.slides),
        "width_in": width_in,
        "height_in": height_in,
        "aspect_ratio": aspect_ratio,
        "theme_colors": theme_colors,
        "theme_fonts": theme_fonts,
        "top_used_fonts": top_fonts,
        "top_used_colors": [c for c, _ in used_colors.most_common(6)],
        "recommended_brand_override": {
            "bg": theme_colors.get("lt1", "#FFFFFF"),
            "surface": theme_colors.get("lt2", "#F4F6F9"),
            "ink": theme_colors.get("dk1", "#182230"),
            "muted": theme_colors.get("dk2", "#526071"),
            "primary": theme_colors.get("accent1", "#16324F"),
            "accent": theme_colors.get("accent2", "#C0392B"),
            "heading_font": f"{heading_font}, Microsoft YaHei, PingFang SC, sans-serif",
            "body_font": f"{body_font}, Microsoft YaHei, PingFang SC, sans-serif",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract Brand tokens from an existing .pptx master/template.")
    parser.add_argument("pptx", type=Path, help="Input .pptx file path")
    parser.add_argument("--out", type=Path, help="Optional JSON output path")
    args = parser.parse_args()

    if not args.pptx.is_file():
        print(f"ERROR: file not found: {args.pptx}", file=sys.stderr)
        return 2

    try:
        result = inspect_pptx(args.pptx)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered + "\n", encoding="utf-8")
        print(f"brand_json={args.out}")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
