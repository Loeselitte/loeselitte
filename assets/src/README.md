# Source

## Repository layout

| Path | What it is |
| --- | --- |
| `README.md` | The GitHub profile: banner, ink-wash version, language links |
| `docs/` | The page with the colour switch and language picker, published with GitHub Pages at <https://loeselitte.github.io/loeselitte/> |
| `docs/index.html`, `style.css`, `app.js` | Banner, colour switch (青綠 / 水墨), EN/FR/DE picker |
| `docs/assets/` | Generated SVGs and the favicon: `banner.svg` / `banner-ink.svg` (French, the default and the README's), `banner-en*.svg`, `banner-de*.svg` |
| `assets/src/build_banner.py` | Generator of the banner SVGs |
| `assets/fonts/` | Font sources and their licence (SIL OFL 1.1) |

## Rebuilding the banners

```bash
pip install fonttools
python3 assets/src/build_banner.py
```

What to edit in `build_banner.py`:

| To change | Edit |
| --- | --- |
| Typed sentences per language, pauses, edits, speed | `BANNER_TEXT`, `script()` |
| Colours | `PALETTES` |
| Text size / position | `FONT_SIZE`, `TEXT_X`, `BASELINE` |
| Landscape (peaks, temple, pine, boat, birds, mist, water) | `build()` |

The SVGs are self-contained and animated with CSS (no JavaScript, no external
requests), because GitHub shows README images through its image proxy. Viewers who
ask for reduced motion see still images.

## Editing the page

The button labels and the banner descriptions for screen readers live in `I18N`
at the top of `docs/app.js`.

© Lieselotte Hsiang-Mei Hsu, CC BY-NC-SA 4.0 (see `../../LICENSE`). Font: SIL Open
Font License 1.1 (`../fonts/OFL-PlayfairDisplay.txt`).
