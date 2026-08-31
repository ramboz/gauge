<!--
MEASURED REDLINE — vellum composed-pilot Phase 2 (jig R-001).
Region redline of ONE region (not a full screen): the "▤ Table view" section of
the gauge manager-dashboard mockup. Authored directly in the resolved §0–§7
shape of vellum's redline-schema.md (the cascade form is an authoring
convenience for multi-view designs; a single region needs none).

Measured-facts doctrine (vellum ADR-0008): every value below was read from the
design source's CSS/markup or derived by stated computed reasoning. Values
determinable only by rendering are flagged, never guessed. No value is invented
or rounded.
-->

# Redline — Manager dashboard · region `table-view` · state `normal` (light scheme)

## 0. Meta
- **Screen / state:** Manager dashboard · `table-view` region · normal (light scheme; dark-scheme token values recorded in §2)
- **Source design:** `docs/specs/012-portfolio-manager-analytics/design/manager-dashboard-mockup.html` (single static HTML file, gauge repo; no in-file version stamp — git stamp: commit `7400576`, 2026-08-07, file clean in worktree at measurement time)
- **Author + date:** Claude (vellum build-to-redline, composed-pilot Phase 2), 2026-08-31
- **Reference render:** `refs/portfolio-table.png` — PROPOSED, not yet captured; see §6
- **Region bounds:** the sole `table` element in the document plus the order-note `div` immediately after it. The preceding `h2.sec` section heading is **excluded** from the region (per the pilot instruction and slice 016-01 AC1's crop precedent); its measured style is recorded in `redline-verification.md` for the crop decision.

## 1. Reference frame
- **Frame size:** 1180 × ≈290 au (width = the region's reference width; height **hugs content** — computed estimate ≈268 au table + 6 au gap + ≈16.5 au note line; exact height is render-dependent: line-box rounding and collapsed-border arithmetic. Not a guess — a flagged estimate.)
- **Reference density:** 1.0 — au grid = CSS px at 1× (the mockup is plain HTML/CSS; no export scale involved)
- **Which axis is load-bearing:** width
- **Fixed vs scales, screen-level default:** all paddings, gaps, typography and component sizes FIXED; the table's outer width SCALES (100% of its container). Reference width 1180 au = the page container's max-width; below it the table tracks the container 1:1.
- **Safe-area / inset assumptions:** none inside the region. Page context outside the region (not part of it): body padding 22 au on all sides; the region sits in a centered container of max-width 1180 au.

## 2. Color tokens
Token names are the mockup's own CSS custom-property names (measured, not minted).
Light scheme (`:root`) — the reference state:

| Token | Hex | Role | Project token (skill fills) |
|---|---|---|---|
| `bg` | `#f6f7f9` | page background (context only — not painted inside the region) | |
| `card` | `#ffffff` | table background | |
| `inset` | `#eef1f5` | chip background; mini-bar track | |
| `text` | `#171a1f` | default cell text (inherited) | |
| `muted` | `#69707b` | header-cell text; gray-band dot + status phrase; cost secondary figure; order-note | |
| `border` | `#e3e7ec` | table outer border; row separators | |
| `accent` | `#2563eb` | mini-bar fill | |
| `good` | `#16a34a` | RAG ok band — token defined in the palette but **unused by any element in this region** (see §8) | |
| `warn` | `#d97706` | warn-band dot + status phrase | |
| `bad` | `#dc2626` | RAG bad band — token defined in the palette but **unused by any element in this region** (see §8) | |

Dark scheme (measured from the mockup's `prefers-color-scheme: dark` media query — same token names, remapped; recorded as fact, the reference render is light):

| Token | Dark hex |
|---|---|
| `bg` | `#12151b` |
| `card` | `#1b1f27` |
| `inset` | `#252b34` |
| `text` | `#e7eaef` |
| `muted` | `#98a1af` |
| `border` | `#2c333d` |
| `accent` | `#60a5fa` |
| `good` | `#4ade80` |
| `warn` | `#fbbf24` |
| `bad` | `#f87171` |

## 3. Elements
Rows are the design's repeating **patterns** (one row per pattern, not per data
row — the mockup's data is explicitly fabricated/illustrative). Column order,
left to right: Status · Project · Active milestone / fallback · Progress ·
Velocity 90d · Cost (out tok) · Agent %.

| id | type | size (au) | fixed/scales | position (sentence) | notes |
|---|---|---|---|---|---|
| `data-table` | table | `fill × hug` | w SCALES (100% of container; 1180 au at reference), h hug | top element of the region; spans the container full-width; sits 10 au below the section heading outside the region (the heading's bottom margin) | border 1 au solid `border`; `border-collapse: collapse`; corner radius 12 au with overflow hidden (see §8 rendering caveat); background `card` |
| `header-row` | row | `fill × hug` (≈34.5 au, render-dependent) | FIXED | first row inside `data-table`, at its top edge; separated from the first body row by its cells' 1 au bottom border (`border`) | 7 header cells; labels: Status, Project, Active milestone / fallback, Progress, Velocity 90d, Cost (out tok), Agent % |
| `header-cell` | cell (×7) | `hug × hug` | FIXED | inside `header-row`, in the column order above; column widths are auto (content-determined — render-dependent, none declared) | padding 9 au top/bottom, 12 au left/right; text left-aligned except the three `num` columns (right) and `prog` (nowrap); §4 `header-label` |
| `body-row` | row (×6) | `fill × hug` (≈37.5 au advance + 1 au separator, render-dependent) | FIXED | stacked below `header-row` with no extra gap; each row separated from the next by a 1 au solid `border` bottom border on its cells; the **last** row has no bottom border (separator suppressed) | worst-first order is a data concern (slice AC4), not geometry |
| `status-cell` | cell | `hug` | FIXED | column 1 of a `body-row`; padding 9 au / 12 au as all cells | contains `status-dot` then `status-phrase`; the gap between them is a literal word space in 13 au type (≈3–4 au — render/font-dependent, not a declared gap) |
| `status-dot` | shape | `9 × 9` | FIXED | inline at the start of `status-cell`, baseline-aligned (no vertical-align declared) | §5; fill per RAG band: `warn` band → `warn`, gray band → `muted`; no ok/bad dot class exists in the source (§8) |
| `status-phrase` | text | `hug` | FIXED | inline after `status-dot`, one word space to its left | §4; phrases shown: "slightly behind", "stale · 25d", "idle · shipped", "top spend · no goal", "healthy · no deadline", "early · no deadline" |
| `project-cell` | cell | `hug` | FIXED | column 2; padding as all cells | project name wrapped in a `b` element → weight 700 (§4 `project-name`) |
| `milestone-cell` | cell | `hug` | FIXED | column 3; padding as all cells | milestone label in plain cell type (§4 `cell-text`), then `chip` one word space after it |
| `chip` | badge | `hug × hug` | FIXED | inline after the milestone label, one word space to its left, same line | inline-block; padding 1 au top/bottom, 7 au left/right; corner radius 9 au; background `inset`; label text: "committed" or "fallback" (§4 `chip-label`) |
| `progress-cell` | cell | `hug` | FIXED | column 4; padding as all cells; white-space nowrap (class `prog`, also on its header cell) | contains `mini-bar` then `pct-num`; never wraps |
| `mini-bar` | bar | `56 × 6` | FIXED | inline in `progress-cell`, vertically middle-aligned to the text line; 8 au margin on its right to `pct-num` | §5 |
| `pct-num` | text | `34 × hug` | FIXED | inline after `mini-bar`, 8 au to its right; text right-aligned inside its own 34 au inline-block box | §4; tabular numerals |
| `num-cell` | cell (×3: Velocity 90d, Cost, Agent %) | `hug` | FIXED | columns 5–7; padding as all cells; text right-aligned | tabular numerals (font-variant-numeric); Cost cell holds the token figure (§4 `cell-text`) plus `cost-secondary` after a word space |
| `cost-secondary` | text | `hug` | FIXED | inline after the Cost figure, one word space to its left | §4; the "~$N" approximation figure, muted |
| `order-note` | text | `fill × hug` | FIXED | 6 au below `data-table` bottom edge (its own top margin), left-aligned at the region's left edge | §4; text: "Default order = attention (worst first). A real build lets the manager re-rank by cost, velocity, progress, or staleness." |

## 4. Text elements
Font family is **inherited** from the page: `system-ui, sans-serif` (body sets
`font: 14px/1.5 system-ui, sans-serif`); no element in the region declares its
own family. Line-height is the inherited unitless 1.5 throughout (nothing in
the region overrides it). Sizes below in au (= px at 1×).

| id | font family | weight (numeric) | size (au) | line-height | letter-spacing (au) | color token | align |
|---|---|---|---|---|---|---|---|
| `header-label` | system-ui (inherited) | `700` — **not declared**: the browser default for header cells, left un-overridden (§8) | `11` | `1.5` | `0.44` (declared `.04em` at 11 au) | `muted` | left; `num` columns right |
| `cell-text` (default td) | system-ui (inherited) | `400` | `13` | `1.5` | `0` | `text` | left; `num` columns right |
| `project-name` | system-ui (inherited) | `700` (via `b` element) | `13` | `1.5` | `0` | `text` | left |
| `status-phrase` | system-ui (inherited) | `400` (no weight declared — unlike the cards' callout status at 600; §8) | `12` | `1.5` | `0` | `warn` (warn band) / `muted` (gray band) | left |
| `chip-label` | system-ui (inherited) | `400` | `11` | `1.5` | `0` | `text` (inherited — none declared on the chip) | center of chip (single word; no align declared) |
| `pct-num` | system-ui (inherited) | `400` | `13` | `1.5` | `0` | `text` | right (inside its 34 au box); tabular numerals |
| `cost-secondary` | system-ui (inherited) | `400` | `13` | `1.5` | `0` | `muted` | right (inside the `num` cell) |
| `order-note` | system-ui (inherited) | `400` | `11` | `1.5` | `0` | `muted` | left |

Header labels are uppercase via `text-transform: uppercase` (source text is
mixed-case). Numeric cells (`pct-num`, the three `num` columns) declare
`font-variant-numeric: tabular-nums`.

## 5. Marks, rings, arcs, shapes
No rings or arcs. Two non-text marks:

| id | geometry | fill / colors | notes |
|---|---|---|---|
| `status-dot` | circle: 9 au × 9 au box, corner radius 50% | solid fill, no stroke: `warn` (warn band) or `muted` (gray band) | inline-block, baseline-aligned; classes in source: `g-warn`, `g-gray` — these are the **only** dot classes defined; no ok/bad dot class or example exists (§8) |
| `mini-bar` | rounded rect track: 56 au wide × 6 au high, corner radius 3 au (fully rounded ends), overflow hidden | track `inset`; fill = left-anchored child block, height 100% of track, width = data %, color `accent`, clipped to the track's radius | fill widths in the mockup are illustrative data (85/82/100/40/93/17%) |

## 6. Reference render
- **Path:** `refs/portfolio-table.png` — **PROPOSED; does not exist yet.** The design source is the HTML file itself; no raster render ships with it.
- **How to produce it (so 1 au = 1 px holds):** render the mockup HTML in a browser at a viewport ≥ 1224 CSS px wide (1180 au container + 22 au body padding each side), device-pixel-ratio 1 (1×), light color-scheme, and crop to the region bounds: the `table` element plus the order-note `div` below it (include the 6 au gap between them). Unframed — no page background beyond the region bounds.
- Slice 016-01 AC7 assigns capture to servo design-eval via `referenceSource.selector` in Phase 3; that capture, cropped as above, **is** this reference render — commit it at the path named here.

## 7. Per-target unit mapping
This project (gauge dashboard) ships **web only**; Android/iOS rows are n/a.

- **Web (px/rem):** 1 au → 1 px at reference container width 1180. SCALES value: the table width → `100%` of its container (container: centered, `max-width: 1180px`). Text sizes if rem is preferred: 13 au → 0.8125 rem, 12 au → 0.75 rem, 11 au → 0.6875 rem (au/16).
- **Android (dp/sp):** n/a — not a shipped target.
- **iOS (pt):** n/a — not a shipped target.
- **Rounding rule:** none needed — every declared value is a whole px except the derived 0.44 au header letter-spacing (declared as `.04em`; prefer declaring the em value) and the inherited 1.5 line-height (13 au type → 19.5 au line box; let the browser round). Keep all 1 au borders exactly 1 px.

---

## 8. Measured absences & rendering caveats (region facts a builder needs)
Measured absences — true of the source, recorded deliberately:
- **No hover, focus, selected, or zebra-stripe styling** on rows/cells — no such rule exists in the source.
- **No sticky header, no declared column widths** (auto table layout; column widths are content-determined and therefore render-dependent), **no cell vertical-align declared** (browser default applies; all cells are single-line at reference width, so it is moot).
- **No ok/bad RAG dot class**: only `g-warn` and `g-gray` exist. The `good` and `bad` palette tokens are defined (§2) but nothing in this region — or the whole file — uses them for a dot or status phrase. An ok/bad row's styling is pattern extrapolation, not a measured fact.
- **Dot-to-phrase and label-to-chip gaps are literal word spaces**, not declared gaps — their exact width (≈3–4 au at 13 au type) is font/render-dependent.

Rendering caveats (declared CSS whose rendered result differs or may differ):
- **Corner radius under border-collapse:** the table declares `border-collapse: collapse` together with corner radius 12 au + overflow hidden. Major engines do not round a collapsed table's own border corners; the declared intent (12 au rounded, clipped) may render with square border corners. Recorded as declared; score against the actual render.
- **Header weight 700** comes from the browser's default header-cell styling, not the mockup's CSS — a builder not using table markup must declare it explicitly.
- **Estimated heights** (≈34.5 au header row, ≈37.5 au body row, ≈268 au table, ≈290 au region) are computed from 1.5 line boxes + 9 au vertical paddings + 1 au borders; exact values are render-dependent.
