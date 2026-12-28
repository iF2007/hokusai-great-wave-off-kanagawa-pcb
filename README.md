English | [简体中文](README.zh-CN.md)

# Hokusai's Great Wave off Kanagawa PCB art (200 x 160 mm)

[![License: CC BY-NC-SA 4.0 + PolyForm NC](https://img.shields.io/badge/License-CC%20BY--NC--SA%204.0%20%2B%20PolyForm%20NC-d97706.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/iF2007/hokusai-great-wave-off-kanagawa-pcb?label=Release)](https://github.com/iF2007/hokusai-great-wave-off-kanagawa-pcb/releases)
[![KiCad](https://img.shields.io/badge/KiCad-7.0-314CB0.svg)](kicad/great_wave_200x160.kicad_pcb)
[![Stackup](https://img.shields.io/badge/PCB-2--Layer%20FR--4%20Blue%20ENIG-1f5a7a.svg)](gerbers/great_wave_200x160_gerber.zip)
[![Surcharges](https://img.shields.io/badge/JLCPCB%20Extra%20Fees-None-2ea043.svg)](VERIFICATION_REPORT.md)
[![GitHub Stars](https://img.shields.io/github/stars/iF2007/hokusai-great-wave-off-kanagawa-pcb?style=social)](https://github.com/iF2007/hokusai-great-wave-off-kanagawa-pcb/stargazers)

An open-hardware, 2-layer FR-4 decorative circuit board modeled after Katsushika Hokusai's woodblock print *The Great Wave off Kanagawa* from *Thirty-six Views of Mount Fuji* (富嶽三十六景 神奈川沖浪裏). This project is inspired by [this X post by @wiwiiowow](https://x.com/wiwiiowow/status/2136913265804648509). The board holds zero electronic components and requires no soldering. Four physical PCB layers create the full artwork: deep Prussian blue solder mask, ENIG immersion gold, white silkscreen, and exposed bare FR-4 fiberglass.

The repository includes a native KiCad 7 project (importable into Altium Designer and EasyEDA), a factory-ready RS-274X Gerber and Excellon drill ZIP, a 3D STEP model, a full CAM and cost audit in [VERIFICATION_REPORT.md](VERIFICATION_REPORT.md), and the Python pipeline that rebuilds every output file from the reference photo and feature data.

![Desktop 3D render of the Great Wave PCB](previews/preview_3d_desktop_mockup.png)

## Quick start: order in 60 seconds

1. Download [`gerbers/great_wave_200x160_gerber.zip`](gerbers/great_wave_200x160_gerber.zip) (or grab it from [Releases](https://github.com/iF2007/hokusai-great-wave-off-kanagawa-pcb/releases)).
2. Upload the ZIP to JLCPCB, PCBWay, or any standard RS-274X fabricator.
3. Choose 2 layers, `1.6 mm` FR-4, `1 oz` copper, Blue solder mask, White silkscreen, ENIG (`1U"`), Untented vias, and "Specify a Location" for the order number (`$0` on JLCPCB using the back-side `JLCJLCJLCJLC` marker).
4. Place the finished board in any standard 2 mm slotted wood desktop stand.

## Visual previews

### Front and back renders generated from exported Gerbers via gerbv

Every preview below is rendered at 300 DPI from the actual exported RS-274X Gerber and Excellon drill files via `gerbv 2.10.0`.

| Front (blue solder mask and ENIG gold) | Back (solid copper backing, open PTH rings, free order-number locator) |
| :---: | :---: |
| ![Front ENIG render](previews/preview_front_enig_blue.png) | ![Back render](previews/preview_back_blue.png) |

### Reference comparison and close-up inspection

![Full board side-by-side comparison](previews/preview_comparison_side_by_side.png)
![Four-zone close-up comparison](previews/preview_detail_comparison.png)

### Independent gerbv CAM check and low-cost silver HASL preview

| Multi-layer gerbv CAM check (all 334 drills visible) | Same Gerber ordered with lead-free HASL finish |
| :---: | :---: |
| ![gerbv CAM view](previews/gerbv_cam_inspection.png) | ![HASL silver render](previews/preview_front_hasl_silver.png) |

## Four-material layer stackup

Standard 2-layer FR-4 manufacturing produces all four colors on the front side:

| Visual region | PCB layers | Physical appearance |
| :--- | :--- | :--- |
| Ocean and sky background | Closed `F.Mask` with empty `F.Cu` | Deep Prussian blue solder mask |
| Outer border, title cartouche (`富嶽三十六景 神奈川沖浪裏`), sky traces, 334 plated through-hole rings, and 8 square pads | `F.Cu` copper with open `F.Mask` and ENIG finish | Reflective pale gold (or bright silver when ordered with lead-free HASL) |
| Wave crests, 181 foam collar rings, 94 graduated sea-spray droplets (0.98 to 1.56 mm), Mount Fuji snow cap, and completed bottom waves | `F.SilkS` white ink with 0.0% overlap over `F.Mask` openings | Matte opaque white |
| Three wooden fishing boats and oarsmen | Open `F.Mask` with empty `F.Cu`, backed by a 91.58% solid `B.Cu` plane | Warm brown fiberglass backed by solid copper, accented with 27 gold-plated 0.50 mm rivets |

## Cost optimization review

Every cost reduction below preserves the exact front-side appearance. All values come from the exported Gerbers audited against published JLCPCB 2-layer pricing rules.

| Cost trigger | Audit result in this board | How the design avoids the fee |
| :--- | :--- | :--- |
| ENIG gold area surcharge (billed when top plus bottom exposed gold exceeds 30% on a 200% two-sided scale) | 12.14% combined (11.03% front plus 1.11% back) | Back pads shrink to compact annular rings (`drill + 0.44 mm`, 0.22 mm ring width) while front rings keep full artistic diameter. The board stays 17.86 percentage points below the 30% surcharge threshold. |
| Paid resin or epoxy via plugging for half-tented holes larger than 0.50 mm | 0 half-tented holes (100.0% of all 334 drills have open `B.Mask` pads) | Solder mask cannot reliably tent holes above 0.50 mm on one side without risking ink bleed or CAM holds. Opening compact `B.Mask` rings on the back eliminates via-plugging fees and leaves the front unchanged. |
| Remove order number fee ($1.50 to $2.00 per order) | `JLCJLCJLCJLC` placed on `B.SilkS` at `(28.0, 152.8) mm` with 0.0% mask overlap | Selecting "Specify a Location" places the factory batch code on the back for $0 and keeps the front artwork clear. |
| Small drill or multi-pass drill tooling charges | 5 standard metric tools (`0.50, 0.75, 1.00, 1.25, 3.20 mm`), 100% single-pass PTH | Consolidating boat rivets from 0.45 mm to 0.50 mm reduces tool count to 5 and keeps minimum drill size well above the 0.30 mm surcharge floor. |
| High hole density fee (exceeding 150,000 holes per square meter) | 10,437.5 holes per square meter (334 holes across 0.032 square meters) | Density is 14 times below the surcharge ceiling. Minimum hole wall spacing is 1.003 mm. |
| Large board fee (above 650 square centimeters or 600 mm length) | 320.0 square centimeters (`200 x 160 mm`) | Board area is less than half the large-board surcharge limit. |
| Internal routing, slot, or V-cut fees | Zero internal slots, zero V-cuts, single outer CNC profile (`R0.5 mm` corners) | One standard rectangular milling pass cuts the perimeter with no extra tooling charge. |
| Why 2-layer cannot drop to 1-layer | 2 layers kept intentionally | Single-sided FR-4 lacks plated through-hole barrels and triggers special-process pricing with blue ENIG. Dropping `B.Cu` also removes the warm copper backing behind the bare FR-4 boats and increases board warp at `200 x 160 mm`. |

Additional savings at checkout with zero front visual change:

- Choose `1.6 mm` board thickness instead of `2.0 mm` and pair with a standard 2 mm slotted wood desktop stand.
- Choose `1 oz` copper weight and `1U"` ENIG gold thickness instead of `2U"`.
- Order as a single PCB instead of a panelized array.
- Skip optional paid flying-probe electrical testing if the fabricator offers an opt-out, because the board contains zero electrical nets.
- If you want a lower-cost silver variant using the exact same Gerber archive, switch the copper finish from ENIG to lead-free HASL.

## Ordering parameters

Upload [`gerbers/great_wave_200x160_gerber.zip`](gerbers/great_wave_200x160_gerber.zip) to JLCPCB, PCBWay, or any standard RS-274X PCB fabricator and select these options:

| Setting | Reference match (lowest cost for blue and gold) | Lower-cost silver option |
| :--- | :--- | :--- |
| Base material | FR-4 | FR-4 |
| Layers | 2 | 2 |
| Dimensions | `200.0 x 160.0 mm` (auto-detected) | `200.0 x 160.0 mm` |
| Thickness | `1.6 mm` | `1.6 mm` |
| Copper weight | `1 oz` | `1 oz` |
| Solder mask color | Blue | Blue |
| Silkscreen color | White | White |
| Copper finish | ENIG (`1U"`) | Lead-free HASL |
| Via covering | Untented (all 334 drills are open PTH pads on both sides) | Untented |
| Order number placement | Specify a Location (`$0`, uses `JLCJLCJLCJLC` on `B.SilkS`) | Specify a Location (`$0`) |
| Confirm production file | Optional | Optional |

## EDA compatibility (KiCad, Altium Designer, EasyEDA)

- KiCad 7 or KiCad 8: open [`kicad/great_wave_200x160.kicad_pro`](kicad/great_wave_200x160.kicad_pro) directly.
- Altium Designer: open the Import Wizard under the File menu, select KiCad Design Files, and load [`kicad/great_wave_200x160.kicad_pcb`](kicad/great_wave_200x160.kicad_pcb), or import the RS-274X Gerbers directly into CAMtastic.
- EasyEDA Pro (立创EDA 专业版): import [`kicad/great_wave_200x160.kicad_pcb`](kicad/great_wave_200x160.kicad_pcb) via the built-in KiCad importer.

## Repository layout

```text
.
├── LICENSE                                    # Non-commercial dual license and commercial terms
├── LICENSES/
│   ├── CC-BY-NC-SA-4.0.txt                    # Full CC BY-NC-SA 4.0 text (hardware and assets)
│   └── PolyForm-Noncommercial-1.0.0.txt       # Full PolyForm Noncommercial 1.0.0 text (scripts)
├── README.md                                  # English guide and cost review (default)
├── README.zh-CN.md                            # Simplified Chinese guide and cost review
├── VERIFICATION_REPORT.md                     # Full KiCad, gerbv, DFM, and cost audit
├── gerbers/
│   ├── great_wave_200x160_gerber.zip          # Ready-to-order Gerber and drill package
│   ├── great_wave_200x160-F_Cu.gtl            # Top copper
│   ├── great_wave_200x160-B_Cu.gbl            # Bottom copper backing plane (91.58%)
│   ├── great_wave_200x160-F_Mask.gts          # Top solder mask openings (gold and bare FR-4 boats)
│   ├── great_wave_200x160-B_Mask.gbs          # Bottom solder mask openings (compact PTH rings)
│   ├── great_wave_200x160-F_Silkscreen.gto    # Top white silkscreen (waves, collars, spray, Fuji)
│   ├── great_wave_200x160-B_Silkscreen.gbo    # Bottom caption and JLCJLCJLCJLC locator
│   ├── great_wave_200x160-Edge_Cuts.gm1       # Closed 200 x 160 mm outline (R0.5 mm corners)
│   ├── great_wave_200x160.drl                 # Excellon 2 metric drill file (5 tools, 334 holes)
│   ├── great_wave_200x160-drl_map.pdf         # Drill distribution map
│   └── great_wave_200x160-job.gbrjob          # Gerber X2 job metadata
├── kicad/
│   ├── great_wave_200x160.kicad_pro           # KiCad 7 project
│   └── great_wave_200x160.kicad_pcb           # Native KiCad 7 PCB (importable into Altium or EasyEDA)
├── exports/
│   ├── great_wave_200x160.step                # 3D STEP solid model (1.6 mm thick, 334 holes)
│   ├── great_wave_front.svg                   # Front multi-layer SVG preview
│   └── great_wave_assembly.pdf                # 1:1 fabrication drawing
├── previews/                                  # gerbv renders, comparisons, social card, metrics JSON
├── data/                                      # Reference photo and audited feature coordinates
└── scripts/                                   # Reproducible Python build and verification pipeline
```

## Reproducing the build locally

Install `kicad`, `gerbv`, `potrace`, and `fonts-noto-cjk-extra` on Ubuntu or Debian, then run:

```bash
pip install -r scripts/requirements.txt
python3 scripts/build_great_wave.py
python3 scripts/verify_and_render.py
```

## Community and license

If you fabricate this board for personal use, open an issue with a photo of your finished piece or wooden stand.

This repository is licensed strictly for non-commercial use (see [LICENSE](LICENSE)):

- Hardware designs, KiCad files, Gerber outputs, 3D STEP model, renders, and documentation: [CC BY-NC-SA 4.0](LICENSES/CC-BY-NC-SA-4.0.txt). You may fabricate for personal non-commercial use and share modified versions with attribution under the same non-commercial share-alike license.
- Build and verification Python scripts in `scripts/`: [PolyForm Noncommercial 1.0.0](LICENSES/PolyForm-Noncommercial-1.0.0.txt).
- Commercial use (including selling fabricated boards, paid fulfillment, or commercial promotional distribution) is prohibited without a separate paid commercial license or written authorization. Contact [@iF2007](https://github.com/iF2007) via [GitHub Issues](https://github.com/iF2007/hokusai-great-wave-off-kanagawa-pcb/issues) for commercial licensing.
