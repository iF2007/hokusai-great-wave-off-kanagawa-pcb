English | [简体中文](README.zh-CN.md)

# Hokusai's Great Wave off Kanagawa PCB art (200 x 160 mm)

This repository contains a 2-layer FR-4 decorative circuit board modeled after Katsushika Hokusai's *The Great Wave off Kanagawa* (富嶽三十六景 神奈川沖浪裏). The board carries zero electronic components. It builds four distinct physical colors out of standard PCB fabrication layers: blue solder mask, ENIG immersion gold, white silkscreen, and exposed bare FR-4 fiberglass.

The repository includes a native KiCad 7 project, a factory-ready RS-274X Gerber and Excellon drill archive, a 3D STEP model, a full CAM and cost audit in [VERIFICATION_REPORT.md](VERIFICATION_REPORT.md), and the Python scripts that rebuild every output file from the reference image.

## Visual previews

### Desktop display render (blue solder mask, ENIG gold, white silkscreen, bare FR-4)

![Desktop 3D render](previews/preview_3d_desktop_mockup.png)

### Front and back renders generated from exported Gerbers via gerbv

| Front (blue solder mask and ENIG gold) | Back (solid copper backing, open PTH rings, free order-number locator) |
| :---: | :---: |
| ![Front ENIG render](previews/preview_front_enig_blue.png) | ![Back render](previews/preview_back_blue.png) |

### Reference comparison and close-up inspection

![Full board comparison](previews/preview_comparison_side_by_side.png)
![Close-up comparison](previews/preview_detail_comparison.png)

### Independent gerbv CAM check and low-cost silver HASL preview

| Multi-layer gerbv CAM check | Same Gerber ordered with lead-free HASL finish |
| :---: | :---: |
| ![gerbv CAM view](previews/gerbv_cam_inspection.png) | ![HASL silver render](previews/preview_front_hasl_silver.png) |

## Four-material layer stackup

Standard 2-layer FR-4 manufacturing produces all four visual materials on the front side:

| Visual region | PCB layers | Physical appearance |
| :--- | :--- | :--- |
| Ocean and sky background | Closed `F.Mask` with empty `F.Cu` | Deep Prussian blue solder mask |
| Outer border, title cartouche (`富嶽三十六景 神奈川沖浪裏`), sky traces, 334 plated through-hole rings, and 8 square pads | `F.Cu` copper with open `F.Mask` and ENIG finish | Reflective pale gold (or bright silver when ordered with lead-free HASL) |
| Wave crests, 181 foam collar rings, 34 sea-spray droplets, Mount Fuji snow cap, and completed bottom waves | `F.SilkS` white ink with 0.0% overlap over `F.Mask` openings | Matte opaque white |
| Three wooden fishing boats and oarsmen | Open `F.Mask` with empty `F.Cu`, backed by a 91.58% solid `B.Cu` plane | Warm brown fiberglass backed by solid copper, accented with 27 gold-plated 0.50 mm rivets |

## Cost optimization review

Every manufacturing cost reduction below preserves the exact front-side appearance. All values come from the exported Gerbers audited against published JLCPCB 2-layer pricing rules.

| Cost trigger | Audit result in this board | How the design avoids the fee |
| :--- | :--- | :--- |
| ENIG gold area surcharge (billed when top plus bottom exposed gold exceeds 30% on a 200% two-sided scale) | 12.13% combined (11.03% front plus 1.11% back) | Back pads shrink to compact annular rings (`drill + 0.44 mm`, 0.22 mm ring width) while front rings keep full artistic diameter. The board stays 17.87 percentage points below the 30% surcharge threshold. |
| Paid resin or epoxy via plugging for half-tented holes larger than 0.50 mm | 0 half-tented holes (100.0% of all 334 drills have open `B.Mask` pads) | Solder mask cannot reliably tent holes above 0.50 mm on one side without risking ink bleed or CAM holds. Opening compact `B.Mask` rings on the back eliminates via-plugging fees and leaves the front unchanged. |
| Remove order number fee ($1.50 to $2.00 per order) | `JLCJLCJLCJLC` placed on `B.SilkS` at `(28.0, 152.8) mm` with 0.0% mask overlap | Selecting "Specify a Location" places the factory batch code on the back for $0 and keeps the front artwork clear. |
| Small drill or multi-pass drill tooling charges | 5 standard metric tools (`0.50, 0.75, 1.00, 1.25, 3.20 mm`), 100% single-pass PTH | Consolidating boat rivets from 0.45 mm to 0.50 mm reduces tool count to 5 and keeps minimum drill size well above the 0.30 mm surcharge floor. |
| High hole density fee (exceeding 150,000 holes per square meter) | 10,437.5 holes per square meter (334 holes across 0.032 square meters) | Density is 14 times below the surcharge ceiling. Minimum hole wall spacing is 1.003 mm. |
| Large board fee (above 650 square centimeters or 600 mm length) | 320.0 square centimeters (`200 x 160 mm`) | Board area is less than half the large-board surcharge limit. |
| Internal routing, slot, or V-cut fees | Zero internal slots, zero V-cuts, single outer CNC profile (`R0.5 mm` corners) | One standard rectangular milling pass cuts the perimeter with no extra tooling charge. |
| Why 2-layer cannot drop to 1-layer | 2 layers kept intentionally | Single-sided FR-4 lacks plated through-hole barrels, triggers special-process pricing when paired with blue ENIG, removes the back copper plane that gives the exposed FR-4 boats their warm brown tone, and warps more easily at `200 x 160 mm`. |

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
| Mark on PCB / Order number | Specify a Location (`$0`, uses `JLCJLCJLCJLC` on `B.SilkS`) | Specify a Location (`$0`) |
| Confirm production file | Optional | Optional |

## Repository layout

```text
.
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
│   ├── great_wave_front.svg                   # Front outline preview
│   └── great_wave_assembly.pdf                # 1:1 fabrication drawing
├── previews/                                  # gerbv renders, comparison sheets, and metrics JSON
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
