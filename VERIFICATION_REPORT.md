# Verification, DFM, and cost audit report

This report records the CAM parsing, design-for-manufacturing (DFM) checks, fabrication cost audit, and visual comparison for `great_wave_200x160` (`200.0 x 160.0 mm`, 2-layer FR-4, blue solder mask, ENIG finish, white silkscreen). Machine-readable metrics are stored in [previews/verification_metrics.json](previews/verification_metrics.json).

## 1. Verification toolchain

| Tool | Version | Checks performed |
| :--- | :--- | :--- |
| KiCad (`kicad-cli` and `pcbnew`) | `7.0.11` | Native `.kicad_pcb` parsing, RS-274X Gerber export with `--subtract-soldermask`, Excellon 2 metric drill export, and 3D STEP solid generation |
| gerbv | `2.10.0` | Independent CAM parsing of all 8 Gerber and drill layers at 300 DPI (`2362 x 1889 px`), syntax and aperture validation, and coordinate origin check |
| Custom DFM and cost auditor | [scripts/verify_and_render.py](scripts/verify_and_render.py) | Board dimensions, drill sizes, hole wall spacing, copper-to-edge clearance, silkscreen overlap on both sides, two-sided ENIG area, hole density, and back-side order-number locator check |
| Visual comparison | `scikit-image` and manual inspection | Structural F1 and grayscale SSIM between the perspective-rectified reference photo and the `gerbv`-rendered front image outside the wooden stand area |

## 2. KiCad and gerbv CAM parsing

- `pcbnew.LoadBoard("kicad/great_wave_200x160.kicad_pcb")` passed with 0 errors and 0 warnings.
- The board bounding box measures `200.100 x 160.100 mm`, matching the `200.000 x 160.000 mm` outline plus the `0.100 mm` `Edge.Cuts` line width.
- The board contains `342` footprints (4 corner M3 pads, 303 wave and sky vias, 27 boat rivet pads, and 8 square SMD pads) and `1183` drawing elements.
- `kicad-cli pcb export step` generated [exports/great_wave_200x160.step](exports/great_wave_200x160.step) at `1.600 mm` thickness with 28 outline vertices and all 334 through-holes cut.
- `gerbv 2.10.0` parsed all 8 exported manufacturing files with 0 errors and exact bounds `X = [0.000, 200.000] mm` and `Y = [-160.000, 0.000] mm`.

| Manufacturing file | Purpose | 300 DPI coverage | Parse status |
| :--- | :--- | :---: | :---: |
| `great_wave_200x160-F_Cu.gtl` | Top copper (border, calligraphy, sky traces, pads) | 11.92% | PASS |
| `great_wave_200x160-B_Cu.gbl` | Bottom copper backing plane for bare FR-4 boats and warp balance | 91.58% | PASS |
| `great_wave_200x160-F_Mask.gts` | Top solder mask openings (ENIG regions and bare FR-4 boats) | 15.61% | PASS |
| `great_wave_200x160-B_Mask.gbs` | Bottom solder mask openings (compact rings on all 334 PTH drills) | 2.33% | PASS |
| `great_wave_200x160-F_Silkscreen.gto` | Top white silkscreen (waves, 181 foam collars, 94 spray droplets, Mount Fuji) | 17.14% | PASS |
| `great_wave_200x160-B_Silkscreen.gbo` | Bottom caption and `JLCJLCJLCJLC` order-number locator | 0.13% | PASS |
| `great_wave_200x160-Edge_Cuts.gm1` | Closed `200.0 x 160.0 mm` outline with `R0.5 mm` corners | 0.04% | PASS |
| `great_wave_200x160.drl` | Excellon 2 plated through-hole drill file (5 tools, 334 holes) | 0.90% | PASS |

## 3. DFM compliance audit

All values are measured directly from the 300 DPI `gerbv` layer renders and the exported `.drl` file against JLCPCB standard 2-layer rules:

| Check | Measured value | Standard 2-layer requirement | Status |
| :--- | :---: | :---: | :---: |
| Board dimensions | `200.000 x 160.000 mm` | Closed outline | PASS |
| Minimum drill diameter | `0.500 mm` | At least `0.300 mm` | PASS |
| Drill tool count | 5 (`0.50, 0.75, 1.00, 1.25, 3.20 mm`) | Standard metric sizes | PASS |
| Total drilled holes | `334` (100% PTH) | Standard drilling | PASS |
| Minimum hole wall spacing | `1.003 mm` | At least `0.250 mm` | PASS |
| Minimum drill-to-edge clearance | `2.400 mm` | At least `0.500 mm` | PASS |
| Minimum copper-to-edge clearance | `0.847 mm` | At least `0.300 mm` | PASS |
| Drill-to-top-copper concentricity | `100.0%` | `100%` | PASS |
| Drills open on bottom solder mask | `100.0%` | Open for all holes of `0.50 mm` and above | PASS |
| Minimum back annular ring width | `0.220 mm` | At least `0.130 mm` | PASS |
| Front silkscreen overlap on `F.Mask` openings | `0.0%` | Under `1.0%` | PASS |
| Back silkscreen overlap on `B.Mask` openings | `0.0%` | Under `1.0%` | PASS |
| Exposed bare FR-4 boat area | `1179.57 mm²` (34 boat polygons) | Clear mask openings | PASS |

The overall DFM check sets `jlcpcb_2layer_standard_pass` to `true`.

## 4. Fabrication cost surcharge audit

This audit verifies that zero hidden board-house surcharges apply while the front visual design stays identical:

| Surcharge rule | Measured value | Surcharge threshold | Status |
| :--- | :---: | :---: | :---: |
| Combined two-sided ENIG exposed gold area | `12.14%` (`11.03%` front, `1.11%` back) | Over `30.0%` (200% scale) | Surcharge free |
| Board area | `320.0 cm²` | Over `650.0 cm²` | Surcharge free |
| Hole density | `10,437.5 holes/m²` | Over `150,000 holes/m²` | Surcharge free |
| Half-tented holes larger than `0.50 mm` | `0` | Any half-tented large hole risks via-plugging fees | Surcharge free |
| Free back-side order-number locator (`JLCJLCJLCJLC`) | Present on `B.SilkS` at `(28.0, 152.8) mm` | Avoids `$1.50` to `$2.00` removal fee | Surcharge free |
| Internal slots, cutouts, or V-cuts | `0` | Any extra slot or panelization cut | Surcharge free |

The overall cost check sets `all_fab_surcharges_avoided` to `true`.

## 5. Visual fidelity and revision log

These metrics compare the perspective-rectified reference photo against the `gerbv`-rendered front image across the visible board area outside the bottom wooden stand:

| Metric | Value |
| :--- | :---: |
| Foreground recall at `0.2 mm` tolerance | `90.90%` |
| Foreground precision at `0.2 mm` tolerance | `92.42%` |
| Foreground F1 score at `0.2 mm` tolerance | `91.66%` |
| Grayscale SSIM across unoccluded area | `0.6600` |

### Revision history

| Revision | Changes verified |
| :--- | :--- |
| Revision 2 | Replaced top-right glare artifacts with CAD traces. Rebuilt top-left title cartouche calligraphy from `NotoSerifCJK-SemiBold.ttc` outlines. Added left-margin traces next to the cartouche, fixed the bottom-right trace elbow, prevented silkscreen merging in lower-right wave lines, restored 8 square SMD sky pads, and raised minimum hole wall spacing from `0.29 mm` to over `1.00 mm`. |
| Revision 3 | Added dynamic tangent extension across the occluded bottom stand strip (`y = 148.8 mm` to `157.0 mm`) with zero trace crossings. Removed one stray white silkscreen speck in the open water region. |
| Revision 4 | Added `181` white silkscreen wave-foam collar rings and `34` sea-spray droplets with `0.0%` mask overlap. Cleared residual glare noise above Mount Fuji. Opened compact `B.Mask` rings (`drill + 0.44 mm`) on all `334` PTH holes while holding combined ENIG gold area at `12.14%`. Unified the `27` boat rivets from `0.45 mm` to `0.50 mm` (reducing drill tools from `6` to `5`). Added the `JLCJLCJLCJLC` free order-number locator on `B.SilkS` and moved the back caption clear of all drills. |
| Revision 4.1 | Fixed `preview_comparison_side_by_side.png` header bar placement so the top gold border and top M3 corner holes remain unclipped. Corrected `gerbv_cam_inspection.png` layer order so all 334 black drill holes appear centered inside their copper rings. Added `LICENSE` (MIT) and generated `previews/social_preview_1280x640.png` from the latest Gerber render. |
| Revision 5 | Upgraded standalone white silkscreen sea-spray droplets from `34` subtle dots (`0.72` to `0.95 mm`) to `94` graduated beads (`0.98` to `1.56 mm`) across all four breaking-wave arcs using spiral clearance nudging (`0.0%` mask overlap, zero added fabrication cost), and regenerated all Gerber, 3D STEP, CAM, comparison, and social preview outputs. |
| Revision 5.1 | Switched repository licensing from MIT to a strict non-commercial dual license: `CC-BY-NC-SA-4.0` for hardware designs, Gerbers, 3D models, previews, and docs, plus `PolyForm-Noncommercial-1.0.0` for `scripts/`, with commercial authorization handled via GitHub. |
