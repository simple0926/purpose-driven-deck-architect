# L3–L4: Motion Tiers, Dual-Track Delivery, Frozen Slides & Post-Render QA

Load ONLY during L3–L4.

## 1. T1 / T2 / T3 Motion & Media Boundaries
- **T1 (Restrained Data Motion — default for review, bid, decision)**: Smooth bar/column growth, metric highlight, clean transitions; zero distracting 3D spin.
- **T2 (Layered Interactive / Topology Reveal — tech architecture, training)**: Clear multi-layer diagrams, sequential reveal, native vector shapes; never paste flat unreadable screenshots.
- **T3 (Ambient Video Loop MP4 — optional for launch/stage when video tool is available)**: 16:9 silent looping backdrop with 40%–50% quiet negative space overlaid with 100% native editable text. Never fake motion with CSS `scale()` on static photos.

## 2. Dual-Track Single-Source Compilation
Once `deck-content.json` and `spec-lock.json` are locked, generate both deliverables together:
```bash
python3 scripts/build_deck.py \
  --content deck-content.json \
  --spec spec-lock.json \
  --html-out deck.html \
  --pptx-out deck.pptx
```
- **Track A (`deck.html`)**: Zero external CDN/font links, fixed `1920x1080` stage uniformly scaled to any screen, keyboard arrows (`←`/`→`/`Space`), and `S` key Speaker Notes drawer with per-slide duration.
- **Track B (`deck.pptx`)**: 16:9 widescreen native editable PowerPoint/WPS file—every title, bullet, table, chart (`XL_CHART_TYPE`), architecture node, and speaker note is a real native editable object (zero text baked into images).

## 3. Frozen-Slide Immutability (`--freeze`)
Whenever the user confirms specific slides (e.g., `S01,S02`), lock their SHA-256 content hashes into `spec-lock.json`:
```bash
python3 scripts/build_deck.py \
  --content deck-content.json \
  --spec spec-lock.json \
  --html-out deck.html \
  --pptx-out deck.pptx \
  --freeze S01,S02
```
Future edits MUST NOT touch frozen slides; `qa_deck.py` hard-fails if any frozen slide changes by even 1 character.

## 4. Mandatory Post-Render QA & Style Pack Archival
1. Run the deterministic QA gate before declaring completion:
   ```bash
   python3 scripts/qa_deck.py \
     --content deck-content.json \
     --spec spec-lock.json \
     --html deck.html \
     --pptx deck.pptx \
     --frames-dir qa-frames
   ```
   Verifies:
   - Zero mutations on frozen slides,
   - PPTX 16:9 aspect ratio, native editable text on every slide, native charts/tables where declared, and non-empty timed Speaker Notes on every slide,
   - HTML zero external dependencies and zero `1920x1080` viewport overflow/scrollbars,
   - Exports `qa-frames/slide-01.png` ... for visual inspection (read the PNG frames to confirm typography, contrast, and spacing!).
2. **Archive Verified Style Pack**: After the user approves a newly customized `spec-lock.json`, save it to `~/.deck-architect/styles/` for instant reuse next time:
   ```bash
   python3 scripts/style_pack.py save --from spec-lock.json --id <pack-name>
   ```
