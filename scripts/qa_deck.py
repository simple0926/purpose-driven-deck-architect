#!/usr/bin/env python3
"""Post-Render QA gate for dual-track HTML + PPTX decks and frozen-slide protection."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path


def slide_fingerprint(slide: dict) -> str:
    canonical = json.dumps(slide, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def check_frozen_slides(content: dict, spec: dict) -> list[str]:
    errors = []
    frozen = spec.get("frozen_slides") or {}
    if not frozen:
        return errors
    by_id = {slide["id"]: slide for slide in content.get("slides", [])}
    for sid, expected_hash in frozen.items():
        if sid not in by_id:
            errors.append(f"frozen slide {sid} was deleted from deck content")
            continue
        actual = slide_fingerprint(by_id[sid])
        if actual != expected_hash:
            errors.append(
                f"frozen slide {sid} was modified (expected hash {expected_hash}, got {actual}); "
                "confirmed slides must remain immutable"
            )
    return errors


def check_pptx(pptx_path: Path, content: dict) -> tuple[list[str], dict]:
    errors = []
    try:
        from pptx import Presentation  # type: ignore
    except ImportError:
        return ["python-pptx not installed; cannot verify PPTX editability"], {}

    prs = Presentation(str(pptx_path))
    slides_data = content.get("slides", [])
    stats = {
        "pptx_slides": len(prs.slides),
        "native_charts": 0,
        "native_tables": 0,
        "slides_with_notes": 0,
    }

    ratio = prs.slide_width.inches / prs.slide_height.inches if prs.slide_height.inches else 0
    if abs(ratio - (16 / 9)) > 0.05:
        errors.append(f"PPTX aspect ratio is {ratio:.2f}, expected 16:9 (1.78)")

    if len(prs.slides) != len(slides_data):
        errors.append(f"PPTX slide count ({len(prs.slides)}) != content JSON slide count ({len(slides_data)})")

    for idx, slide in enumerate(prs.slides):
        text_shapes = 0
        has_chart = False
        has_table = False
        for shape in slide.shapes:
            if shape.has_text_frame and shape.text_frame.text.strip():
                text_shapes += 1
            if shape.has_chart:
                has_chart = True
                stats["native_charts"] += 1
            if shape.has_table:
                has_table = True
                stats["native_tables"] += 1

        if text_shapes == 0:
            errors.append(f"PPTX slide {idx + 1} has 0 native editable text shapes (possible flattened image slide)")

        notes = ""
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = slide.notes_slide.notes_text_frame.text.strip()
        if notes:
            stats["slides_with_notes"] += 1
        else:
            errors.append(f"PPTX slide {idx + 1} is missing speaker notes")

        if idx < len(slides_data):
            spec_slide = slides_data[idx]
            if spec_slide.get("chart") and not has_chart:
                errors.append(f"PPTX slide {idx + 1} ({spec_slide['id']}) defines chart data but lacks a native PowerPoint chart")
            if spec_slide.get("table") and not has_table:
                errors.append(f"PPTX slide {idx + 1} ({spec_slide['id']}) defines table data but lacks a native PowerPoint table")

    return errors, stats


def check_html_and_render_frames(html_path: Path, expected_slides: int, frames_dir: Path | None) -> tuple[list[str], dict]:
    errors = []
    text = html_path.read_text(encoding="utf-8")
    stats = {"html_bytes": len(text.encode("utf-8")), "rendered_frames": 0}

    for match in re.finditer(r"""(?:src|href)\s*=\s*['"]((?:https?:)?//[^'"]+)['"]""", text, re.I):
        errors.append(f"HTML contains external dependency: {match.group(1)}")
    for match in re.finditer(r"url\(\s*['\"]?((?:https?:)?//[^)'\"\s]+)", text, re.I):
        errors.append(f"HTML CSS contains external URL: {match.group(1)}")

    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ImportError:
        stats["visual_render"] = "skipped (playwright not installed)"
        return errors, stats

    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 1920, "height": 1080})
            page.goto(html_path.resolve().as_uri(), wait_until="load")
            page.wait_for_timeout(300)

            total = page.evaluate("() => document.querySelectorAll('.slide').length")
            if total != expected_slides:
                errors.append(f"HTML slide count ({total}) != expected ({expected_slides})")

            if frames_dir:
                frames_dir.mkdir(parents=True, exist_ok=True)

            for i in range(total):
                page.evaluate("(idx) => window.__goToSlide && window.__goToSlide(idx)", i)
                page.wait_for_timeout(650)
                overflow = page.evaluate(
                    """() => {
                        const active = document.querySelector('.slide.active');
                        if (!active) return { missing: true };
                        const stageRect = active.getBoundingClientRect();
                        const clipIssues = [];
                        if (active.scrollHeight > active.clientHeight + 2) {
                            clipIssues.push(`slide scrollHeight ${active.scrollHeight} > clientHeight ${active.clientHeight}`);
                        }
                        if (active.scrollWidth > active.clientWidth + 2) {
                            clipIssues.push(`slide scrollWidth ${active.scrollWidth} > clientWidth ${active.clientWidth}`);
                        }
                        return { missing: false, clipIssues };
                    }"""
                )
                if overflow.get("missing"):
                    errors.append(f"HTML slide {i + 1} failed to activate")
                elif overflow.get("clipIssues"):
                    errors.append(f"HTML slide {i + 1} overflow detected: {'; '.join(overflow['clipIssues'])}")

                if frames_dir:
                    frame_path = frames_dir / f"slide-{i + 1:02d}.png"
                    page.screenshot(path=str(frame_path))
                    stats["rendered_frames"] += 1
        finally:
            browser.close()

    stats["visual_render"] = "playwright-1920x1080"
    return errors, stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Post-Render QA on HTML/PPTX deck deliverables.")
    parser.add_argument("--content", required=True, type=Path)
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--html", type=Path)
    parser.add_argument("--pptx", type=Path)
    parser.add_argument("--frames-dir", type=Path, help="Optional directory to save 1920x1080 PNG QA frames")
    args = parser.parse_args()

    if not args.content.is_file() or not args.spec.is_file():
        print("ERROR: --content and --spec must exist", file=sys.stderr)
        return 2

    content = json.loads(args.content.read_text(encoding="utf-8"))
    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    errors: list[str] = []
    summary: dict = {"slides": len(content.get("slides", []))}

    errors.extend(check_frozen_slides(content, spec))

    if args.pptx:
        if not args.pptx.is_file():
            errors.append(f"PPTX not found: {args.pptx}")
        else:
            pptx_errors, pptx_stats = check_pptx(args.pptx, content)
            errors.extend(pptx_errors)
            summary.update(pptx_stats)

    if args.html:
        if not args.html.is_file():
            errors.append(f"HTML not found: {args.html}")
        else:
            html_errors, html_stats = check_html_and_render_frames(
                args.html, len(content.get("slides", [])), args.frames_dir
            )
            errors.extend(html_errors)
            summary.update(html_stats)

    for k, v in summary.items():
        print(f"{k}={v}")

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        print("result=failed")
        return 1

    print("result=passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
