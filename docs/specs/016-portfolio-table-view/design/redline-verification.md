# Redline verification — slice 016-01 AC3 hand-read values vs measured redline

**Verifies:** `docs/specs/016-portfolio-table-view/slice-01-table-view-and-toggle.md` AC3 (hand-read 2026-08-31)
**Against:** `design/redline-table.md` (vellum measured redline, composed-pilot Phase 2, 2026-08-31)
**Design source:** `docs/specs/012-portfolio-manager-analytics/design/manager-dashboard-mockup.html` @ commit `7400576` (2026-08-07; file clean in worktree)
**Validator:** `validate_redline.py redline-table.md` → `redline valid — all required information present` (exit 0)

Verdicts: **CONFIRMED** (measured value matches the hand-read claim) ·
**CORRECTED** (measured value differs — measured value given) ·
**NOT-DETERMINABLE-FROM-SOURCE** (the claim cannot be measured from the design source).

## AC3 claim-by-claim

| # | AC3 hand-read claim | Measured (source CSS/markup) | Verdict |
|---|---|---|---|
| 1 | table container: full-width, `border-collapse: collapse`, background `var(--card)`, `1px solid var(--border)`, `border-radius: 12px`, `overflow: hidden` | `table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--border);border-radius:12px;overflow:hidden}` — all six values exact. "Full-width" = 100% of the centered `max-width:1180px` container. Caveat: engines generally do not round a collapsed table's own border corners, so the declared 12px radius may render square (redline §8) — the *declared* values match the claim regardless. | CONFIRMED |
| 2 | cells: left-aligned, `padding: 9px 12px`, `font-size: 13px`, row separator `1px solid var(--border)`, no separator under the last row | `th,td{text-align:left;padding:9px 12px;font-size:13px;border-bottom:1px solid var(--border)}` + `tr:last-child td{border-bottom:0}` — exact. | CONFIRMED |
| 3 | header cells: `font-size: 11px`, uppercase, `letter-spacing: .04em`, color `var(--muted)` | `th{font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted)}` — exact. (.04em at 11px = 0.44px.) | CONFIRMED |
| 4 | numeric columns (Velocity, Cost, Agent %): right-aligned, `font-variant-numeric: tabular-nums` | `td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}`; `class="num"` sits on exactly those three headers and their body cells. | CONFIRMED |
| 5 | milestone chip: `padding: 1px 7px`, `border-radius: 9px`, `font-size: 11px`, background `var(--inset)` | `.chip{display:inline-block;padding:1px 7px;border-radius:9px;font-size:11px;background:var(--inset)}` — exact. | CONFIRMED |
| 6 | progress cell: `56×6px` mini-bar (track `var(--inset)`, fill `var(--accent)`, `border-radius: 3px`) + right-aligned %-figure (~`34px` column, tabular-nums), no wrapping | `.mini-bar{width:56px;height:6px;background:var(--inset);border-radius:3px;overflow:hidden;…}` / `.mini-bar>span{…height:100%;background:var(--accent)}` / `.pct-num{display:inline-block;width:34px;text-align:right;font-variant-numeric:tabular-nums}` / `.prog{white-space:nowrap}`. The hedged "~34px" is **exactly 34px**, and it is the width of the inline-block `%`-figure span, not a table-column width. | CONFIRMED |
| 7a | status cell: RAG dot + status phrase at `font-size: 12px` in the band's semantic color — as demonstrated (warn + gray bands) | Dot `.dot{width:9px;height:9px;border-radius:50%;…}` with `.g-warn{background:var(--warn)}` / `.g-gray{background:var(--muted)}`; phrase = inline span `style="color:var(--warn|--muted);font-size:12px"`. Same custom-property palette the cards use. | CONFIRMED |
| 7b | …semantic color for the **bad** and **ok** bands ("warn/bad/ok/gray — same palette as the cards") | The palette defines `--good:#16a34a` and `--bad:#dc2626` (dark: `#4ade80` / `#f87171`), but **no** `.g-ok`/`.g-good`/`.g-bad` dot class and no ok/bad table row (or card) exists anywhere in the mockup. Only the token hexes are measurable; the ok/bad *cell styling* is pattern extrapolation from the warn/gray rows, not a measured fact. | NOT-DETERMINABLE-FROM-SOURCE |

**Tally: 7 CONFIRMED · 0 CORRECTED · 1 NOT-DETERMINABLE-FROM-SOURCE.**
No AC3 value needs replacing (DoR's "replacing the hand-read values where they
disagree" → no disagreements). Suggested AC3 touch-ups only: drop the `~` on
34px, and footnote 7b (ok/bad styling extrapolated — mockup demonstrates only
warn/gray).

## Palette resolution (measured custom-property values AC3 references)

| Custom property | Light | Dark |
|---|---|---|
| `--card` | `#ffffff` | `#1b1f27` |
| `--border` | `#e3e7ec` | `#2c333d` |
| `--muted` | `#69707b` | `#98a1af` |
| `--inset` | `#eef1f5` | `#252b34` |
| `--accent` | `#2563eb` | `#60a5fa` |
| `--warn` | `#d97706` | `#fbbf24` |
| `--bad` | `#dc2626` | `#f87171` |
| `--good` (ok band) | `#16a34a` | `#4ade80` |
| `--text` | `#171a1f` | `#e7eaef` |
| `--bg` | `#f6f7f9` | `#12151b` |

## Table-region design facts AC3 omits (a builder needs these — full detail in `redline-table.md`)

1. **Font family + line-height:** everything inherits `system-ui, sans-serif` and unitless line-height `1.5` from body (`font:14px/1.5`); nothing in the region declares its own.
2. **Header-cell weight 700 is a browser default** (header-cell markup, not declared CSS). A build not using table markup must declare it or headers render at 400.
3. **Project name is weight 700** via a `b` element inside the cell.
4. **Status phrase weight is 400** — deliberately unlike the card callout's `.status{font-weight:600}`. Copying card styles into the table would be wrong here.
5. **Dot geometry:** 9×9px, border-radius 50%, inline-block, baseline-aligned (no vertical-align declared); the dot→phrase gap is a **literal word space** (≈3–4px at 13px type, undeclared, render-dependent) — not the cards' 8px flex gap.
6. **Only `g-warn` and `g-gray` dot classes exist** (see 7b). An implementation needs classes/colors for ok (`--good`) and bad (`--bad`) that the mockup never demonstrates.
7. **Mini-bar details:** `margin-right:8px` to the %-figure; `vertical-align:middle`; fill is a left-anchored child block at `height:100%`, clipped by the track's 3px radius.
8. **`%`-figure mechanism:** an inline-block span exactly 34px wide, right-aligned — the alignment device inside the cell, not a column width.
9. **Chip details:** `display:inline-block`; label color inherits `var(--text)` (none declared); label vocabulary is `committed` / `fallback`; sits one word space after the milestone label.
10. **Cost secondary figure** ("~$N"): inline span, `color:var(--muted)`, inherits 13px — inside the right-aligned num cell.
11. **Order-note under the table** (in-region): `font-size:11px; color:var(--muted); margin-top:6px`; text "Default order = attention (worst first). …".
12. **`prog` (nowrap) applies to the Progress header cell too**, not just body cells.
13. **Section heading `h2.sec`** (excluded from the region/crop, but adjacent): `font-size:12px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); margin:22px 0 10px; border-top:1px solid var(--border); padding-top:14px` → a 10px heading→table gap. The design-eval crop (AC7 `referenceSource.selector`) should target the table + note and exclude this heading, mirroring AC1's toggle exclusion.
14. **Measured absences:** no row hover/focus/selected state, no zebra striping, no sticky header, no declared column widths (auto layout — widths are content-determined), no declared cell vertical-align.
15. **Rendering caveat:** declared `border-radius:12px` + `overflow:hidden` under `border-collapse:collapse` — most engines render the collapsed table's border corners square; score against the actual render (redline §8).
16. **Dark scheme:** the mockup ships a full `prefers-color-scheme: dark` token remap (table above); AC3 is scheme-silent. The redline's reference state is light.
