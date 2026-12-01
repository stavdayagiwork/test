# Prompt: wafer die-shift analysis and interactive quiver map (v2.6)

Attached: one or more Excel workbooks `2D_AllRuns_<date>.xlsx` with die-level shift results from repeated wafer scans, and optionally the chuck CAD (`*.eprt`, SolidWorks eDrawings part). Do two things:

1. **Build** a single self-contained HTML tool (no CDN, data embedded as JSON, works offline) that shows how the 2D shift field changes over time, with an engineering view and a management view.
2. **Analyse** the data and report, with facts, assumptions and inference kept separate: is there drift, is it thermal, when does it stabilise, does the pattern relate to the chuck.

Answer in Hebrew, concise and technical, no em dashes. Ask questions only through the question interface, in English.

---

## 0. Fast path if the previous tools are available

If the repository already contains these files, reuse them instead of rebuilding:

| File | Role |
|---|---|
| `ShiftQuiver_AllRuns_focus.html` | The template (v2.6 code, chuck images embedded). Every map is built from it. |
| `build_quiver_html.py` | `python3 -I build_quiver_html.py <data.xlsx> ShiftQuiver_AllRuns_focus.html <out.html>`: reads the workbook, verifies Magnitude, embeds data (`src`, `built` stamp), keeps all code and the chuck overlay. |
| `chuck_overlay.py` | `python3 chuck_overlay.py <chuck.eprt> <outdir> map1.html ...`: renders a new chuck (top + bottom views) and injects it into existing HTML files. |

When changing the tool: edit the template only, bump `APP_VERSION` and add a line to `APP_HISTORY`, then rebuild every map from the template so all files share one code base.

---

## 1. Input format

- Sheets `ShiftX`, `ShiftY`, `Magnitude` (identical layout):
  - Row 1: `x`, `y`, then one column per scan/run label. Labels may have gaps (111 scans labelled 1 to 120) or be text (`0.2D.0`, `0.2D.0_2`).
  - Row 2: `file time`, then the timestamp of each scan as **`DD-MM HH:MM:SS`** (day first, no year). Parse it as day-month, not month-day.
  - Rows 3+: die centre `x`, `y` (µm, regular grid, pitch about 6300 µm) and the value per scan. Empty cell = missing die.
- Shift values are in µm and are **residuals after the machine's global alignment fit**: translation, scale and rotation are already removed (stated in `Run Summary`; check that the whole-wafer mean X/Y and the fitted affine terms are 0 in every scan). Consequence: uniform thermal expansion (ppm) is invisible in this data.
- Recompute `Magnitude = sqrt(X² + Y²)` and verify it (expect about 1e-16; about 5e-5 if values were rounded to 4 decimals).
- `Run Summary`, `Zone Stats`, `Zone Maps` can be ignored for the map; read `Run Summary` for context notes.
- Report in the page header: number of scans, dies, run range, time range. Check whether a new upload is byte-identical to an earlier one (hash) before rebuilding.

---

## 2. Engineering view (default tab)

### Map
- One arrow per die on a wafer outline, light die cells behind it, +Y up on screen.
- **Vector shown** (default: *Change vs first scan*): shift per scan; change vs first scan; change vs previous scan; deviation from the per-die mean.
- **Arrow colour**: magnitude (turbo); direction (hue wheel); signed X / signed Y (blue-white-red); **two colours up/down or right/left** (configurable colours, swap button, neutral band ±, optional shade-by-size).
- **Arrow length scale** slider, default **1.10×** (1× = 95th-percentile vector about 0.9 die pitch), reference arrow with value in the corner.
- **Colour range**, fixed across scans unless chosen otherwise: (a) 99th percentile of all scans × factor (default factor **0.70**), (b) maximum of all scans × factor, (c) maximum of this scan × factor, (d) manual value. Show the resulting top value next to the control.
- **Colour bar must always show the real maximum of the current scan**: an overflow triangle and "max …" plus "N dies over" when values exceed the scale, otherwise a tick at the maximum.
- **Focus threshold**: show only dies with |v| (or |dx|, |dy| following the colour basis) ≥ value; below threshold dim or hide; optional colour stretch from the threshold; count of dies above threshold.
- Tip trail over the last N scans; hover tooltip with die x/y, the vector (dx, dy, |v| in the current mode) and the raw ShiftX/ShiftY/|S|; red ring on the worst die of the scan.
- Zoom at cursor (0.5× to 40×), drag pan, +/− and Reset, double-click reset. **Large map** toggle (full width). Default map height at least 480 px.
- **View rotation** (⟲ ⟳ 90° and free angle): rotates map, dies, arrows, trails, zones and chuck together (samples stay fixed to the drawing). Labels stay upright; mouse hit-testing, zoom and pan must use the inverse rotation.

### 3D view
- Surface over the die grid, height = |v| (or the signed component for X / Y / two-colour modes), same colours and range; quads from neighbouring dies, painter's algorithm, wafer outline at z = 0, axes, z-scale bar; Mesh on/off; height-scale slider; rotate / pan / zoom / reset.

### Chuck overlay (from the `.eprt`)
- Off / **Top side (wafer side)** / **Bottom features at true positions** (x-ray from the top, NOT mirrored, so bottom features sit under the dies they affect). Opacity; option to show die cells.
- Registration default: **chuck top up as in the tool = CAD top view rotated +90° CCW, no mirror, centred on the wafer-map centre** (verified against a screenshot of the tool: lift pins at about 58°/178°/298°, hole array upper-left). Fine alignment (rotation, mirror, offset X/Y mm, Default button) in a collapsed "advanced" section. 2D only.
- Validation: overlay top and bottom renders; the three lift-pin through-holes must coincide.

### Convergence zones (checkbox)
- Circle zones that most arrows point into (optionally also zones they point out of).
- Rule per candidate point (every ½ die pitch): arrows within radius R (default 2.5 pitch) whose length ≥ 20% of p95; an arrow "points in" if within ±45° of the direction to the point; zone if ≥ 75% point in (more than ¼ elsewhere = rejected), inward arrows come from ≥ 6 of 8 directions (lower to 4 to catch line-shaped convergence), ≥ 12 arrows counted; non-max suppression; **persistence**: same-type zone within R/2 in ≥ 3 of the last 5 scans.
- Validate on synthetic fields: a planted sink and source must be found within about 1 mm; white noise must give 0 persistent zones (without persistence the raw rate was about 2.4 false zones per scan).

### Time navigation and trend
- Slider, Play/Pause, ◀ ▶, speed (scans/s), **step N scans** (Play, ◀ ▶ and ←/→ move by the step; slider stays free). Label `Scan i/N · run R · timestamp`.
- Time-series chart: Mean |v|, Max |v|, Std X, Std Y, each with a show/hide checkbox; Max on its own right axis (optional); cursor; click to jump.
- Stats panel: Mean |v| (average over dies), Max |v| (single worst die, with its x/y), Mean X/Y (signed, 0 by construction), Std X/Y; plus focus and zone counts. Explain in one line that Mean and Max are two statistics of the same |v|.
- **Trend and stability** for a chosen series: trailing least-squares slope (per hour, from timestamps) and % per hour; chart angle (scale-dependent, label it as such); state rising / falling / flat (flat if the fitted change over the window ≤ tolerance); stability = next N scans within ± tolerance of their mean; "Settled from" = first scan after which every window is stable. Tolerance default "Auto 3σ" of the scan-to-scan noise (robust MAD of differences). Criteria: band only; band + drift limit (per hour); hold to end. **Always show the net drift from the settle point to the end and warn when it exceeds the tolerance** (the N-window test cannot see drift slower than tol/(N·Δt)).

---

## 3. Management view (second tab)

- Mirrors the engineering settings read-only (same vector, colours, overlay, rotation, zones, tolerance, scan).
- Content chosen per presentation by checkboxes: status cards; plain-language summary; wafer map (option: large, full width, chart below); trend chart; tolerance band; average & largest value cards; average & largest lines in chart; time slider + Play (sticky); scan/date line; presenter note. Title, subtitle, unit label (blank by default, do not assume µm in labels unless set).
- Status: Stable / Slow drift / Not stable, or **Too few scans** when fewer than N+2 scans (no stability verdict, no settle card).
- Avoid misreadings: one shared zero-based y axis for average and largest (never a dual axis that puts 0.6 below 0.18); no % change when the first value is 0 by construction (change modes): show absolute change; "0%" not "-0%"; "From start" instead of "0 min"; with ≤ 10 scans draw dots and a dotted connector (the path between scans is not measured).
- Footer with version and data source; print / save PDF; export.

---

## 4. Export

- **Export PNG**: re-render (not a screen copy) at about 3× (max 4000 px wide) with optional info header (scan, run, time, vector, colour, scale top and basis, rotation, overlay, zones, focus) and chart, re-rendered at full export width. Footer: version, data source, export time.
- **Export animation**: MP4 (H.264 via MediaRecorder, for PowerPoint; its play bar works as the slider), WebM, or GIF (loops everywhere). Width 960 to 1920 (default 1600), scans per second, hold at end, scan range, **every N scans** (always end on the last scan), baked-in time slider bar, info header, chart. Real-time recording: the tab must stay visible.
- GIF must be sharp: render at the chosen width (no 960 cap), chart re-rendered, global 256-colour palette from about 8 frames by weighted median cut over unique colours (weight count^0.3) plus fixed key colours (white, text, slider), 6-bit lookup, unchanged pixels transparent (frame differencing), NETSCAPE loop.
- Verify outputs: ffprobe (codec, frame count, duration incl. hold), PIL for GIF frame count and a 100% crop.

---

## 5. Version label

Header pill `vX.Y.Z` with tooltip (version, date, data file, build time, history). Bump on every code change.

---

## 6. Analysis to report (per data set, and across runs)

1. **Data integrity**: counts, missing dies, Magnitude check, timestamps (DD-MM), gaps between scans, affine terms ≈ 0.
2. **Drift over time**: mean |v|, std X, std Y first vs last; linear slope per hour; first-order exponential fit `y0 + A(1 − e^(−t/τ))` with τ, R², and % settled at the end (95% at about 3τ). Compare X vs Y (anisotropy).
3. **Spatial structure of the change** (last 15 minus first 5 scans): rms dX/dY vs the noise-only expectation; fraction explained by a 3rd-order polynomial; dominant terms (e.g. y²); radial vs tangential; radial bins; angular harmonics n = 1, 2, 3, 4, 6, 12 of the radial component with a phase-scrambled null (state that spatial correlation makes that null optimistic).
4. **Noise floor**: scan-to-scan rms; single-scan difference noise; say explicitly when a "change" is at noise level (mean |v| of pure noise is positive).
5. **Chuck relation** (if CAD given): extract geometry from the mesh (groove radii and depths, radial grooves, lift pins, blind-hole array, zone boundaries); test groove-phase dependence, 12-fold (spokes) and 3-fold (lift pins) harmonics and local anomalies near pins; note the orientation assumption; conclude whether the time-varying part follows the chuck symmetry or the machine axes.
6. **Cross-run comparison**: correlation of change patterns (e.g. a "motor Y only" run vs the drift run), amplitude along the reference pattern, correlation of static fields with the start/end state of other runs; time line of the day (what ran before, what is still present).
7. **What would decide it**: data before the affine removal (scale vs time), temperature logging, longer runs (> 3τ), cold vs pre-warmed starts, wafer rotation by 90°/120°, control run with the suspected source off.

Previous findings for reference (02-11 / 16-11 / 03-11 runs): drift mainly in Y with a y²-like 2-fold pattern, τ ≈ 100 min (R² 0.97), not settled at 213 min; 16-11 run flat (shorter τ, smaller change); the "motor Y only" change reproduced the 02-11 drift pattern (r = 0.87, 85% amplitude); the later 03-11 run showed no change and the same deformed state. The time-varying pattern does not follow the chuck's axisymmetric / 12-fold / 3-fold geometry.

---

## 7. Chuck CAD (.eprt) decoding notes

- `.eprt` = zip (with a prepended header); entry `eModel` = HOOPS HSF stream, zlib-compressed after the text header (`;; HSF V19.10`).
- Each face: `swfaceid=<id>\0`, then a shell opcode `S` with sub-op `0x0E`; point count int32 at +7; points float32 xyz (metres; Y is the chuck thickness axis, top at 19.5 mm); then flag byte, int32 list length L, index width byte (8 or 16 bits); triangle strips `[n, i0..in-1]` repeated; number of entries = (L − 1)/(width/8).
- Strip winding is not consistent: do not back-face cull; draw by height (painter's order: low to high for the top view, high to low for the bottom view), shade by depth from the viewed surface; through-holes dark.

---

## 8. Quality bar

- Test every change in a headless browser (Playwright, pre-installed Chromium): zero console errors, screenshots of 2D zoomed, 3D surface and mesh, overlay, management view, exports.
- Check phone/narrow widths for horizontal overflow.
- Commit and push after each change; keep the template as the single code base and rebuild all maps from it.
