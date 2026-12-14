#!/usr/bin/env python3
"""Manage built-in and personal Style Packs (~/.deck-architect/styles/)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
BUILTIN_DIR = SKILL_ROOT / "assets" / "style-packs"
DEFAULT_USER_STORE = Path.home() / ".deck-architect" / "styles"

REQUIRED_TOP = ("pack_id", "name", "brand", "style", "layout")
REQUIRED_BRAND = ("bg", "surface", "ink", "muted", "primary", "accent", "border", "heading_font", "body_font")
REQUIRED_LAYOUT = ("cover_variant", "data_variant", "architecture_variant")


def validate_spec(spec: dict) -> list[str]:
    errors = []
    for key in REQUIRED_TOP:
        if key not in spec:
            errors.append(f"missing top-level key: {key}")
    brand = spec.get("brand", {})
    if isinstance(brand, dict):
        for key in REQUIRED_BRAND:
            if not brand.get(key):
                errors.append(f"missing brand.{key}")
    else:
        errors.append("brand must be an object")
    layout = spec.get("layout", {})
    if isinstance(layout, dict):
        for key in REQUIRED_LAYOUT:
            if not layout.get(key):
                errors.append(f"missing layout.{key}")
    else:
        errors.append("layout must be an object")
    return errors


def load_all_packs(store: Path) -> dict[str, tuple[str, Path, dict]]:
    packs: dict[str, tuple[str, Path, dict]] = {}
    for source, folder in (("built-in", BUILTIN_DIR), ("personal", store)):
        if not folder.is_dir():
            continue
        for file in sorted(folder.glob("*.json")):
            try:
                data = json.loads(file.read_text(encoding="utf-8"))
                pid = data.get("pack_id") or file.stem
                packs[pid] = (source, file, data)
            except Exception:
                continue
    return packs


def resolve_pack(pack_ref: str, store: Path = DEFAULT_USER_STORE) -> dict:
    candidate = Path(pack_ref)
    if candidate.is_file():
        return json.loads(candidate.read_text(encoding="utf-8"))
    packs = load_all_packs(store)
    if pack_ref in packs:
        return packs[pack_ref][2]
    raise FileNotFoundError(f"Style pack not found: {pack_ref}")


def main() -> int:
    parser = argparse.ArgumentParser(description="List, inspect, save, or validate Deck Architect Style Packs.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="List available built-in and personal Style Packs")
    p_list.add_argument("--store", type=Path, default=DEFAULT_USER_STORE)

    p_show = sub.add_parser("show", help="Print a Style Pack JSON")
    p_show.add_argument("pack_id")
    p_show.add_argument("--store", type=Path, default=DEFAULT_USER_STORE)

    p_save = sub.add_parser("save", help="Save a verified spec_lock as a reusable personal Style Pack")
    p_save.add_argument("--from", dest="src", required=True, type=Path)
    p_save.add_argument("--id", dest="pack_id", required=True)
    p_save.add_argument("--name", dest="name")
    p_save.add_argument("--store", type=Path, default=DEFAULT_USER_STORE)

    p_val = sub.add_parser("validate", help="Validate a spec_lock JSON file")
    p_val.add_argument("spec", type=Path)

    args = parser.parse_args()

    if args.cmd == "list":
        packs = load_all_packs(args.store)
        for pid, (source, path, data) in sorted(packs.items()):
            print(f"{pid:26s} [{source:8s}] {data.get('name', '')} | {data.get('motion_tier', 'T1')} | {path}")
        return 0

    if args.cmd == "show":
        try:
            data = resolve_pack(args.pack_id, args.store)
        except FileNotFoundError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "save":
        if not args.src.is_file():
            print(f"ERROR: source spec not found: {args.src}", file=sys.stderr)
            return 2
        data = json.loads(args.src.read_text(encoding="utf-8"))
        data["pack_id"] = args.pack_id
        if args.name:
            data["name"] = args.name
        data["frozen_slides"] = {}
        errors = validate_spec(data)
        if errors:
            for err in errors:
                print(f"ERROR: {err}", file=sys.stderr)
            return 1
        args.store.mkdir(parents=True, exist_ok=True)
        dest = args.store / f"{args.pack_id}.json"
        dest.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"saved={dest}")
        return 0

    if args.cmd == "validate":
        if not args.spec.is_file():
            print(f"ERROR: file not found: {args.spec}", file=sys.stderr)
            return 2
        data = json.loads(args.spec.read_text(encoding="utf-8"))
        errors = validate_spec(data)
        if errors:
            for err in errors:
                print(f"ERROR: {err}", file=sys.stderr)
            print("result=failed")
            return 1
        print("result=passed")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
