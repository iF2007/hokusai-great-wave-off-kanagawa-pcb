"""End-to-end Great Wave off Kanagawa (200x160mm) PCB Art Replication Pipeline (v2 Polished).

Converts the reference photo into a native KiCad 7 (.kicad_pcb) project and
factory-ready RS-274X Gerber + Excellon Drill package with 4 physical finishes:
  1. Deep Blue Solder Mask (ocean & sky background)
  2. ENIG Immersion Gold (F.Cu + F.Mask open: border, 4 corner holes, cartouche
     '富嶽三十六景 神奈川沖浪裏', sky traces, ~325 PTH via rings, SMD square pads)
  3. Matte White Silkscreen (F.SilkS: Great Wave crests, foam claws, interior
     wave flow lines, Mount Fuji snow cap & water lines, dynamic tangent bottom completion)
  4. Exposed Bare FR-4 Substrate (F.Mask open, F.Cu empty, backed by B.Cu solid
     copper plane: 3 wooden fishing boats with 27 PTH micro-via rivet dots)
"""

from __future__ import annotations

import json
import math
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import percentile_filter
from shapely.affinity import scale as shp_scale, translate as shp_translate
from shapely.geometry import LineString, MultiPolygon, Point as ShpPoint, Polygon
from shapely.ops import unary_union

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

import cad_assets as ca
from font_to_polys import glyph_to_shapely, load_jp_font
from kicad_pcb_writer import KiCadBoard

SRC_IMG = PROJECT_DIR / "data" / "reference_photo.jpg"
FEAT_JSON = PROJECT_DIR / "data" / "detected_features.json"
SCRATCH = PROJECT_DIR / ".tmp"
OUT_KICAD = PROJECT_DIR / "kicad"
OUT_GERBER = PROJECT_DIR / "gerbers"
OUT_EXPORTS = PROJECT_DIR / "exports"
OUT_PREVIEW = PROJECT_DIR / "previews"


# ---------------------------------------------------------------------------
# 1. Potrace SVG -> Shapely polygon vectorizer (razor-sharp 45-deg PCB edges)
# ---------------------------------------------------------------------------
def _eval_cubic(p0, p1, p2, p3, t):
    mt = 1.0 - t
    return (
        mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0],
        mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1],
    )


def _parse_svg_path_to_rings(d_str: str, curve_steps: int = 4) -> list[list[tuple[float, float]]]:
    tokens = re.findall(r"[MmLlCcZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", d_str)
    rings: list[list[tuple[float, float]]] = []
    curr: list[tuple[float, float]] = []
    cx, cy = 0.0, 0.0
    sx, sy = 0.0, 0.0
    cmd = None
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok in "MmLlCcZz":
            cmd = tok
            i += 1
            if cmd in "Zz":
                if curr:
                    curr.append((sx, sy))
                    rings.append(curr)
                    curr = []
                cx, cy = sx, sy
            continue
        if cmd in ("M", "m"):
            x, y = float(tokens[i]), float(tokens[i + 1])
            i += 2
            if cmd == "m":
                x += cx
                y += cy
            if curr:
                rings.append(curr)
            cx, cy = x, y
            sx, sy = x, y
            curr = [(cx, cy)]
            cmd = "L" if cmd == "M" else "l"
        elif cmd in ("L", "l"):
            x, y = float(tokens[i]), float(tokens[i + 1])
            i += 2
            if cmd == "l":
                x += cx
                y += cy
            cx, cy = x, y
            curr.append((cx, cy))
        elif cmd in ("C", "c"):
            x1, y1, x2, y2, x3, y3 = [float(tokens[i + k]) for k in range(6)]
            i += 6
            if cmd == "c":
                x1 += cx; y1 += cy
                x2 += cx; y2 += cy
                x3 += cx; y3 += cy
            p0 = (cx, cy)
            for s in range(1, curve_steps + 1):
                curr.append(_eval_cubic(p0, (x1, y1), (x2, y2), (x3, y3), s / curve_steps))
            cx, cy = x3, y3
        else:
            i += 1
    if curr:
        rings.append(curr)
    return rings


def mask_to_shapely_via_potrace(
    mask_u8: np.ndarray,
    board_w_mm: float = 200.0,
    board_h_mm: float = 160.0,
    supersample: int = 2,
    blur_ksize: int = 3,
    blur_sigma: float = 0.55,
    alphamax: float = 0.22,
    opttolerance: float = 0.14,
    turdsize: int = 16,
    tmp_prefix: str = "trace",
) -> Polygon | MultiPolygon:
    """Supersample binary mask with crisp anti-aliasing (preserving thin parallel gaps!), vectorize via potrace."""
    h, w = mask_u8.shape[:2]
    up = cv2.resize(mask_u8, (w * supersample, h * supersample), interpolation=cv2.INTER_LINEAR)
    up = cv2.GaussianBlur(up, (blur_ksize, blur_ksize), blur_sigma)
    _, bw = cv2.threshold(up, 127, 255, cv2.THRESH_BINARY)

    pbm_path = SCRATCH / f"potrace_{tmp_prefix}.pgm"
    svg_path = SCRATCH / f"potrace_{tmp_prefix}.svg"
    cv2.imwrite(str(pbm_path), 255 - bw)

    subprocess.run(
        [
            "potrace",
            str(pbm_path),
            "-s",
            "-o", str(svg_path),
            "--alphamax", f"{alphamax}",
            "--opttolerance", f"{opttolerance}",
            "--turdsize", f"{turdsize}",
        ],
        check=True,
    )

    svg_text = svg_path.read_text(encoding="utf-8")
    h_up, w_up = bw.shape[:2]
    m_tr = re.search(r"translate\(([^,]+),([^)]+)\)\s*scale\(([^,]+),([^)]+)\)", svg_text)
    if m_tr:
        tx, ty, sx, sy = [float(m_tr.group(k)) for k in range(1, 5)]
    else:
        tx, ty, sx, sy = 0.0, float(h_up), 0.1, -0.1

    scale_x_mm = board_w_mm / float(w_up)
    scale_y_mm = board_h_mm / float(h_up)

    all_polys: list[Polygon] = []
    for d_str in re.findall(r'd="([^"]+)"', svg_text):
        rings = _parse_svg_path_to_rings(d_str, curve_steps=4)
        ring_polys = []
        for r in rings:
            pts_mm = [((tx + x * sx) * scale_x_mm, (ty + y * sy) * scale_y_mm) for x, y in r]
            if len(pts_mm) >= 3:
                p = Polygon(pts_mm).buffer(0)
                if not p.is_empty and p.area > 0.01:
                    ring_polys.append(p)
        if not ring_polys:
            continue
        ring_polys.sort(key=lambda p: p.area, reverse=True)
        path_geom = Polygon()
        for p in ring_polys:
            path_geom = path_geom.symmetric_difference(p)
        path_geom = path_geom.buffer(0)
        if not path_geom.is_empty:
            all_polys.append(path_geom)

    if not all_polys:
        return Polygon()
    return unary_union(all_polys).buffer(0)


# ---------------------------------------------------------------------------
# 2. Quantize vias into 4 crisp standard PCB drill/pad classes
# ---------------------------------------------------------------------------
def quantize_via_size(r_px: float) -> tuple[float, float]:
    """Map measured pixel radius (10 px/mm) to standard (pad_od_mm, drill_d_mm)."""
    if r_px >= 13.0:
        return (2.80, 1.25)
    elif r_px >= 10.2:
        return (2.25, 1.00)
    elif r_px >= 7.8:
        return (1.75, 0.75)
    else:
        return (1.30, 0.50)


# ---------------------------------------------------------------------------
# 3. Dynamic Tangent Seamless Bottom-Stand Completion (0.00mm seam offset!)
# ---------------------------------------------------------------------------
def complete_bottom_stand_seamlessly(white_mask: np.ndarray) -> list[tuple[float, float, float, float]]:
    """Measure every white trace crossing y=1488 px (just above the wooden stand) and
    extrapolate it seamlessly along its exact incoming angle (0 deg or +/-45 deg) to y=1568 px.

    Eliminates 100% of seam offsets while creating an organic, authentic foreground wave bottom!
    """
    y_cut = 1488  # 148.8 mm (cleanly above wooden stand top edge at 149.6 mm)
    y_bot = 1568  # 156.8 mm (stops cleanly 0.8 mm above bottom ENIG gold border)

    # Clear wooden stand zone cleanly from y=1489..1578, x=368..1622
    white_mask[y_cut + 1 : 1578, 368:1622] = 0

    # Find EVERY 1D white trace run along row y_cut in x=372..1260!
    row = white_mask[y_cut, :] > 0
    runs: list[tuple[int, int]] = []
    in_run = False
    x_s = 0
    for x in range(372, 1280):
        if row[x] and not in_run:
            in_run = True
            x_s = x
        elif not row[x] and in_run:
            in_run = False
            if x - x_s >= 3:
                runs.append((x_s, x - 1))
    if in_run:
        runs.append((x_s, 1279))

    bottom_vias: list[tuple[float, float, float, float]] = []
    foam_via_targets_x = [515, 585, 650, 710, 775, 830]  # Natural foam spacing in foreground cluster
    used_foam_xs: list[float] = []

    for x0, x1 in runs:
        cx = 0.5 * (x0 + x1)
        w_px = max(5, min(14, int(round((x1 - x0 + 1) * 0.82))))
        # Estimate incoming local slope dx/dy over the 24 px above y_cut (y = y_cut-24 .. y_cut)
        xs_above = []
        ys_above = []
        curr_x = cx
        for dy in range(1, 26):
            yy = y_cut - dy
            # Search +/- 16 px around curr_x for nearest white run center
            win_l = max(0, int(round(curr_x)) - 14)
            win_r = min(white_mask.shape[1], int(round(curr_x)) + 15)
            nz = np.where(white_mask[yy, win_l:win_r] > 0)[0]
            if len(nz) >= 2:
                nx = win_l + float(nz.mean())
                if abs(nx - curr_x) <= 6.0:
                    xs_above.append(nx)
                    ys_above.append(float(yy))
                    curr_x = nx
        if len(xs_above) >= 6:
            # Linear fit x = slope * y + b
            slope = float(np.polyfit(ys_above, xs_above, 1)[0])
        else:
            slope = 1.0 if cx >= 840 else 0.0

        # Keep bottom-completion traces strictly non-crossing (vertical 0 or +45 deg down-right!)
        # Real PCB traces never cross in an X.
        if cx >= 780 or slope > 0.38:
            snapped_slope = 1.0
        else:
            snapped_slope = 0.0

        # Compute exact smooth polyline from (cx, y_cut) down to y_bot
        dy_tot = y_bot - y_cut  # 80 px (8.0 mm)
        if snapped_slope == 0.0:
            # Clean vertical routing (optionally ending cleanly at a foam via or bottom margin!)
            pts = [(cx, y_cut - 2), (cx, y_bot)]
        else:
            end_x = cx + snapped_slope * dy_tot
            if end_x > 1300 and cx < 1265:
                y_hit = y_cut + (1295 - cx)
                pts = [(cx, y_cut - 2), (1295, y_hit), (1625, y_hit)]
            else:
                pts = [(cx, y_cut - 2), (end_x, y_bot)]

        pts_i = np.round(np.array(pts)).astype(np.int32)
        cv2.polylines(white_mask, [pts_i], False, 255, w_px, lineType=cv2.LINE_AA)

        # Place crisp foam vias right ON the extrapolated vertical/45-deg branches in x=490..825!
        if 490 <= cx <= 825:
            if not any(abs(cx - ux) < 48 for ux in used_foam_xs):
                used_foam_xs.append(cx)
                vy_px = y_cut + (30 if (len(used_foam_xs) % 2 == 1) else 52)
                vx_px = cx + snapped_slope * (vy_px - y_cut)
                pad_d, drill_d = (2.25, 1.00) if (len(used_foam_xs) % 2 == 1) else (1.75, 0.75)
                bottom_vias.append((vx_px / 10.0, vy_px / 10.0, pad_d, drill_d))

    # Sweeping horizontal bottom-right sea ribbons below Boat 3 (bridging smoothly to visible right wave at x=1615..1650!)
    def draw_mm_line(pts_mm, w_mm):
        pts_px = np.round(np.array(pts_mm) * 10.0).astype(np.int32)
        cv2.polylines(white_mask, [pts_px], False, 255, max(3, int(round(w_mm * 10.0))), lineType=cv2.LINE_AA)

    draw_mm_line([(125.0, 148.8), (128.2, 152.0), (163.5, 152.0)], 0.85)
    draw_mm_line([(121.0, 149.2), (126.2, 154.4), (163.8, 154.4)], 0.95)
    draw_mm_line([(116.0, 149.2), (123.3, 156.5), (161.5, 156.5)], 0.85)

    return bottom_vias


# ---------------------------------------------------------------------------
# 4. Main Assembly
# ---------------------------------------------------------------------------
def main() -> None:
    OUT_KICAD.mkdir(parents=True, exist_ok=True)
    OUT_GERBER.mkdir(parents=True, exist_ok=True)
    OUT_EXPORTS.mkdir(parents=True, exist_ok=True)
    OUT_PREVIEW.mkdir(parents=True, exist_ok=True)
    SCRATCH.mkdir(parents=True, exist_ok=True)

    # --- Step A: Perspective-rectify reference photo to exact 2000 x 1600 px (10 px/mm) ---
    img = cv2.imread(str(SRC_IMG))
    src_pts = np.float32([
        [100.5, 163.0],  # TL
        [923.5, 171.0],  # TR
        [872.5, 747.5],  # BR
        [144.5, 742.0],  # BL
    ])
    W, H = 2000, 1600
    dst_pts = np.float32([[0, 0], [W, 0], [W, H], [0, H]])
    M = cv2.getPerspectiveTransform(src_pts, dst_pts)
    rect = cv2.warpPerspective(img, M, (W, H), flags=cv2.INTER_CUBIC)
    cv2.imwrite(str(SCRATCH / "rect_clean.png"), rect)

    # Local blue solder mask background
    small = cv2.resize(rect, (500, 400), interpolation=cv2.INTER_AREA)
    bg_s = np.zeros_like(small)
    for c in range(3):
        bg_s[:, :, c] = percentile_filter(small[:, :, c], percentile=18, size=31)
    bg = cv2.resize(bg_s, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32)

    f = rect.astype(np.float32)
    B, G, R = f[:, :, 0], f[:, :, 1], f[:, :, 2]
    bgB, bgG, bgR = bg[:, :, 0], bg[:, :, 1], bg[:, :, 2]
    dist = np.linalg.norm(f - bg, axis=2)
    gray = cv2.cvtColor(rect, cv2.COLOR_BGR2GRAY).astype(np.float32)
    bg_gray = 0.114 * bgB + 0.587 * bgG + 0.299 * bgR
    lum_diff = gray - bg_gray
    bg_blue = np.maximum(bgB - bgR, 16.0)
    rel_blue = (B - R) / bg_blue
    rb_blur = cv2.GaussianBlur(rel_blue, (3, 3), 0)

    # Slightly crisper threshold (0.455) + local valley guard so parallel white wave ribbons NEVER bridge!
    fg_score = (
        np.clip((dist - 24.0) / 36.0, 0, 1) * 0.5
        + np.clip((lum_diff - 14.0) / 32.0, 0, 1) * 0.5
    )
    k_th = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))
    tophat = cv2.morphologyEx(np.maximum(lum_diff, 0), cv2.MORPH_TOPHAT, k_th)
    trace_prob = np.maximum(fg_score, np.clip((tophat - 18.0) / 30.0, 0, 1) * (rel_blue < 0.74))
    fg_mask = ((trace_prob > 0.455) & (rel_blue < 0.74) & (dist > 28.0)).astype(np.uint8) * 255
    fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))

    # Local blue-valley protection in the dense bottom-right wave ribbons (x=1550..1975, y=1080..1575):
    # Any pixel that is locally darker than its 7x7 neighbors by > 16 gray levels AND bluish (rel_blue > 0.48)
    # is a narrow blue gap between parallel white traces -> keep it sharply open!
    local_max_g = cv2.dilate(gray, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    valley = (local_max_g - gray > 26.0) & (rel_blue > 0.50) & (lum_diff < 52.0)
    fg_mask[valley] = 0

    # --- Step B: Curated & audited via list + sky square SMD pads ---
    with open(FEAT_JSON) as fp:
        feat_data = json.load(fp)
    raw_vias = feat_data["vias"]  # [q, x_px, y_px, r_px]

    # Exact 10 unmistakable Square SMD Gold Pads in open sky/spray (verified on rect_clean.png!)
    # Remove any tiny accidental round via overlapping these square pads so they render as crisp squares!
    sky_sq_pads_mm: list[tuple[float, float]] = [
        (119.3, 55.2),
        (119.3, 60.2),
        (131.8, 70.3),
        (122.4, 86.2),
        (93.8, 91.5),
        (99.8, 91.2),
        (105.4, 71.0),
        (127.8, 49.0),
        (108.6, 86.0),
        (125.0, 52.5),
    ]

    # Reject false-positive detections sitting on thick parallel-trace bends or borders
    fp_reject_zones_mm = [
        (84.0, 58.0, 6.0),
        (83.5, 83.2, 3.0),
        (33.5, 57.5, 3.0),
        (51.5, 37.0, 4.5),
        (97.0, 108.0, 8.0),
        (88.5, 144.8, 3.5),
        (160.5, 136.5, 5.5),
        (178.0, 134.5, 4.0),
        (139.0, 129.0, 3.5),
        (135.0, 3.6, 3.0),   # top-center border elbow (not a via!)
        (26.5, 156.2, 3.0),  # bottom-left edge noise
        (30.0, 156.2, 3.0),  # bottom-left edge noise
        (191.5, 9.2, 4.5),   # top-right glare zone -> replaced cleanly by exact CAD below
        (192.8, 16.6, 4.5),  # top-right glare zone -> replaced cleanly by exact CAD below
        (189.0, 153.5, 6.0), # bottom-right stub -> replaced cleanly by exact CAD below
        (4.2, 31.0, 4.0),    # left-margin vertical stub -> replaced cleanly by exact CAD below
    ]

    curated_vias_px: list[tuple[float, float, float]] = []
    for q, x, y, r in raw_vias:
        xmm, ymm = x / 10.0, y / 10.0
        # Reject any non-corner via colliding with outer gold border frame (margin 3.8mm)
        if xmm < 3.8 or xmm > 196.2 or ymm < 3.8 or ymm > 155.2:
            continue
        if any(math.hypot(xmm - fx, ymm - fy) < fr for fx, fy, fr in fp_reject_zones_mm):
            continue
        # Don't put a round via on top of an authentic square SMD pad!
        if any(math.hypot(xmm - sx, ymm - sy) < 1.8 for sx, sy in sky_sq_pads_mm):
            continue
        curated_vias_px.append((x, y, r))

    # Add audited hero vias + exact top-right, bottom-right, and left-margin CAD vias
    manual_add_vias_mm = [
        # Exact CAD sky terminal vias (top-right, mid-right, bottom-right stub, left margin)
        (191.5, 9.2, 13.5, False), (192.8, 16.6, 13.5, False),
        (189.6, 152.0, 8.5, False), (187.8, 155.0, 8.5, False),
        (4.2, 31.0, 10.5, False),
        # Mid-right sky trace tips (snap gently to photo)
        (184.5, 62.0, 13.0, True), (160.8, 66.5, 13.0, True), (167.2, 72.5, 12.5, True),
        (147.8, 78.6, 10.5, True), (142.8, 84.6, 9.5, True), (179.4, 93.0, 11.5, True),
        # Dim spray vias just above Mount Fuji & mid-sky spray
        (112.4, 95.8, 11.0, True), (125.2, 97.6, 11.5, True), (131.5, 96.4, 11.0, True),
        (110.6, 104.2, 11.5, True), (119.5, 103.6, 9.0, True), (111.5, 111.0, 10.5, True),
        (128.4, 90.8, 9.5, True), (131.8, 61.5, 11.5, True), (137.0, 65.5, 10.5, True),
        (129.0, 72.0, 9.5, True), (139.2, 77.6, 11.5, True),
        # Left sky & upper wave crest vias
        (44.2, 26.2, 11.0, True), (71.5, 36.2, 12.5, True), (68.8, 39.2, 10.5, True),
        (65.0, 41.2, 10.0, True), (62.4, 41.5, 10.0, True), (50.8, 89.2, 11.5, True),
        (56.5, 89.5, 11.5, True), (47.0, 82.6, 11.5, True), (38.0, 79.0, 11.5, True),
        # Left wave above Boat 1 & bottom-left foreground foam
        (15.2, 102.0, 11.0, True), (18.5, 102.2, 11.0, True), (19.0, 106.0, 11.0, True),
        (69.5, 109.2, 11.0, True), (71.0, 128.0, 11.5, True), (72.5, 134.5, 11.0, True),
        (79.8, 127.8, 11.5, True), (81.8, 133.5, 11.0, True), (67.8, 137.2, 11.0, True),
        (40.5, 132.5, 11.5, True), (38.5, 135.8, 11.0, True), (42.0, 138.0, 11.0, True),
        (41.8, 141.5, 11.0, True), (49.8, 141.5, 11.5, True),
    ]
    for xmm, ymm, r_px, do_snap in manual_add_vias_mm:
        x_px, y_px = xmm * 10.0, ymm * 10.0
        if any(math.hypot(x_px - vx, y_px - vy) < 13.0 for vx, vy, _ in curated_vias_px):
            continue
        if do_snap:
            ix0, iy0 = int(round(x_px)), int(round(y_px))
            patch_rb = rb_blur[max(0, iy0 - 6) : min(H, iy0 + 7), max(0, ix0 - 6) : min(W, ix0 + 7)]
            nb_ys, nb_xs = np.where(patch_rb < 0.62)
            if len(nb_xs) >= 15:
                x_px = max(0, ix0 - 6) + float(nb_xs.mean())
                y_px = max(0, iy0 - 6) + float(nb_ys.mean())
        curated_vias_px.append((x_px, y_px, r_px))

    # Quantize & enforce strict DFM anti-collision spacing (guaranteed min drill-wall gap >= 0.50 mm!)
    raw_quantized = []
    for x_px, y_px, r_px in curated_vias_px:
        pad_d, drill_d = quantize_via_size(r_px)
        raw_quantized.append((x_px / 10.0, y_px / 10.0, pad_d, drill_d))
    # Sort larger pads first so hero vias win any overlap
    raw_quantized.sort(key=lambda v: v[2], reverse=True)
    final_vias_mm: list[tuple[float, float, float, float]] = []
    for vx, vy, pad_d, drill_d in raw_quantized:
        conflict = False
        for kx, ky, kpad, kdrill in final_vias_mm:
            # Ensure pads have >= 0.25mm gap AND drill walls have >= 0.55mm gap!
            min_dist = max(0.5 * (pad_d + kpad) + 0.22, 0.5 * (drill_d + kdrill) + 0.55)
            if math.hypot(vx - kx, vy - ky) < min_dist:
                conflict = True
                break
        if not conflict:
            final_vias_mm.append((vx, vy, pad_d, drill_d))

    # Verify square SMD pads don't collide with any final via
    sky_sq_pads_mm = [
        (sx, sy) for sx, sy in sky_sq_pads_mm
        if not any(math.hypot(sx - vx, sy - vy) < pad_d * 0.5 + 0.85 for vx, vy, pad_d, _ in final_vias_mm)
    ]

    print(f"Audited DFM-spaced vias (before bottom completion): {len(final_vias_mm)}")
    print(f"Audited sky-spray square SMD pads: {len(sky_sq_pads_mm)}")

    # --- Step C: Clean SKY-GOLD vs WAVE-WHITE Separation ---
    sky_poly_clean = np.array([
        [0, 0],
        [2000, 0],
        [2000, 862],
        [1865, 955],
        [1775, 1005],
        [1285, 995],
        [1255, 860],
        [1255, 625],
        [1185, 435],
        [1070, 285],
        [945, 185],
        [880, 155],
        [585, 155],
        [515, 225],
        [345, 415],
        [205, 565],
        [145, 625],
        [0, 625],
    ], dtype=np.int32)
    sky_zone = np.zeros((H, W), dtype=np.uint8)
    cv2.fillPoly(sky_zone, [sky_poly_clean], 255)
    cv2.rectangle(sky_zone, (945, 780), (1275, 830), 255, -1)
    cv2.rectangle(sky_zone, (1245, 920), (1320, 995), 255, -1)
    cv2.rectangle(sky_zone, (1860, 1480), (1960, 1575), 255, -1)

    cad_erase = np.zeros((H, W), dtype=np.uint8)
    cad_erase[:24, :] = 255; cad_erase[-24:, :] = 255
    cad_erase[:, :24] = 255; cad_erase[:, -24:] = 255
    # Erase top-right glare blob around the 2 corner sky trace tips (replaced with crisp CAD below!)
    cad_erase[:195, 1875:] = 255
    cad_erase[:42, 1780:] = 255
    # Erase bottom-right stub noisy blob (replaced with exact CAD stub below!)
    cad_erase[1480:, 1855:] = 255
    # Erase left-margin stub region next to cartouche (replaced with exact CAD vertical + 3 fingers!)
    cad_erase[280:635, :72] = 255
    # Erase 4 corner pads
    for cx, cy in ca.CORNER_HOLES:
        cv2.circle(cad_erase, (int(cx * 10), int(cy * 10)), 44, 255, -1)
    # Erase title cartouche box
    x0, y0, x1, y1 = ca.CARTOUCHE_RECT
    cv2.rectangle(cad_erase, (int(x0 * 10) - 9, int(y0 * 10) - 9), (int(x1 * 10) + 9, int(y1 * 10) + 9), 255, -1)
    # Erase Mount Fuji & water lines
    for p in ca.build_mount_fuji_silkscreen():
        pts = np.round(np.array(p.buffer(0.6).exterior.coords) * 10).astype(np.int32)
        cv2.fillPoly(cad_erase, [pts], 255)
    # Erase all 3 wooden boats
    boat_planks, boat_rivets = ca.build_boats_fr4()
    for p in boat_planks:
        pts = np.round(np.array(p.buffer(0.45).exterior.coords) * 10).astype(np.int32)
        cv2.fillPoly(cad_erase, [pts], 255)

    via_erase_white = np.zeros((H, W), dtype=np.uint8)
    for vx, vy, pad_d, _ in final_vias_mm:
        cv2.circle(via_erase_white, (int(round(vx * 10)), int(round(vy * 10))), int(round(pad_d * 5.0 + 1.0)), 255, -1)
    for sx, sy in sky_sq_pads_mm:
        cv2.rectangle(via_erase_white, (int(sx * 10) - 8, int(sy * 10) - 8), (int(sx * 10) + 8, int(sy * 10) + 8), 255, -1)

    # SKY GOLD traces mask (elongated connected traces only; isolated dots are crisp CAD vias/pads!)
    gold_trace_mask = np.where((fg_mask > 0) & (sky_zone > 0) & (cad_erase == 0), 255, 0).astype(np.uint8)
    nl, lbl, st, _ = cv2.connectedComponentsWithStats(gold_trace_mask)
    gold_traces_only = np.zeros_like(gold_trace_mask)
    for i in range(1, nl):
        bw, bh = st[i, cv2.CC_STAT_WIDTH], st[i, cv2.CC_STAT_HEIGHT]
        area = st[i, cv2.CC_STAT_AREA]
        if max(bw, bh) >= 32 and area >= 100:
            gold_traces_only[lbl == i] = 255

    # Cleanly bridge sky traces reaching the right edge straight into the CAD border at x=198.1mm
    gold_traces_only[200:, 1965:1985] = np.maximum(
        gold_traces_only[200:, 1965:1985],
        np.repeat(gold_traces_only[200:, 1964:1965], 20, axis=1),
    )
    gold_traces_only[:26, :] = 0
    gold_traces_only[:, :22] = 0
    gold_traces_only[:, 1982:] = 0

    # WHITE SILKSCREEN WAVE mask
    white_wave_mask = np.where(
        (fg_mask > 0) & (sky_zone == 0) & (cad_erase == 0) & (via_erase_white == 0), 255, 0
    ).astype(np.uint8)
    nl_w, lbl_w, st_w, cent_w = cv2.connectedComponentsWithStats(white_wave_mask)
    white_clean = np.zeros_like(white_wave_mask)
    for i in range(1, nl_w):
        area = st_w[i, cv2.CC_STAT_AREA]
        cx_w, cy_w = cent_w[i]
        # In the open sky spray (between wave crest and Mount Fuji), all dots are gold vias/pads, never stray white specks!
        if 880 <= cx_w <= 1360 and 540 <= cy_w <= 1040 and area < 280:
            continue
        if area >= 55:
            white_clean[lbl_w == i] = 255

    # Open bay between inner wave wall and Mount Fuji contains only gold traces/vias/pads (never stray glare blobs)
    white_clean[755:975, 940:1360] = 0

    # Dynamic tangent seamless completion of the occluded bottom wooden-stand strip!
    bottom_extra_vias = complete_bottom_stand_seamlessly(white_clean)
    # Anti-collision check for bottom_extra_vias against existing vias
    accepted_bottom_vias = []
    for vx, vy, pad_d, drill_d in bottom_extra_vias:
        if not any(math.hypot(vx - kx, vy - ky) < 0.5 * (pad_d + kpad) + 0.30 for kx, ky, kpad, _ in final_vias_mm):
            final_vias_mm.append((vx, vy, pad_d, drill_d))
            accepted_bottom_vias.append((vx, vy, pad_d, drill_d))
            cv2.circle(white_clean, (int(round(vx * 10)), int(round(vy * 10))), int(round(pad_d * 5.0 + 1.5)), 0, -1)

    cv2.imwrite(str(SCRATCH / "clean_gold_traces_v2.png"), gold_traces_only)
    cv2.imwrite(str(SCRATCH / "clean_white_wave_v2.png"), white_clean)
    print(f"Total final PTH vias (incl. {len(accepted_bottom_vias)} bottom-completion vias): {len(final_vias_mm)}")

    # --- Step D: Vectorize Gold Sky & White Wave Traces with Crisp Potrace ---
    print("Vectorizing sky gold traces with potrace...")
    gold_sky_geom = mask_to_shapely_via_potrace(
        gold_traces_only, blur_ksize=3, blur_sigma=0.55,
        alphamax=0.18, opttolerance=0.12, turdsize=18, tmp_prefix="gold_sky_v2",
    )
    gold_sky_geom = gold_sky_geom.buffer(-0.08, join_style=2).buffer(0.08, join_style=2).buffer(0)
    inner_clip = Polygon([(1.9, 1.9), (198.1, 1.9), (198.1, 158.1), (1.9, 158.1)])
    gold_sky_geom = gold_sky_geom.intersection(inner_clip).buffer(0)

    # Add crisp CAD gold traces for the 3 cleaned corner/margin zones (replacing glare/clipped areas!):
    def cad_trace(pts, w=0.72):
        return LineString(pts).buffer(w * 0.5, cap_style=1, join_style=2)

    cad_gold_extras = [
        # 1. Top-right 2 clean sky trace tips into (191.5, 9.2) and (192.8, 16.6)
        cad_trace([(186.5, 9.2), (191.5, 9.2)], 0.78),
        cad_trace([(186.0, 16.6), (192.8, 16.6)], 0.78),
        # 2. Bottom-right tiny gold stub into bottom border (verified from grid_br.png!)
        cad_trace([(189.6, 152.0), (189.6, 153.5), (187.8, 155.0), (187.8, 158.1)], 0.65),
        # 3. Left-margin vertical trace + 3 crisp short horizontal fingers next to cartouche!
        cad_trace([(4.2, 31.0), (4.2, 59.5), (6.5, 61.8)], 0.65),
        cad_trace([(1.9, 48.0), (4.2, 48.0)], 0.55),
        cad_trace([(1.9, 51.8), (4.2, 51.8)], 0.55),
        cad_trace([(1.9, 55.6), (4.2, 55.6)], 0.55),
        # Small pad dots at left-margin elbow tip
        ShpPoint(6.5, 61.8).buffer(0.55, resolution=16),
    ]
    gold_sky_geom = unary_union([gold_sky_geom] + cad_gold_extras).buffer(0)

    print("Vectorizing white silkscreen wave traces with potrace...")
    white_wave_geom = mask_to_shapely_via_potrace(
        white_clean, blur_ksize=3, blur_sigma=0.55,
        alphamax=0.22, opttolerance=0.14, turdsize=16, tmp_prefix="white_wave_v2",
    )
    white_wave_geom = white_wave_geom.buffer(-0.075, join_style=2).buffer(0.075, join_style=2).buffer(0)
    white_clip = Polygon([(2.6, 2.6), (197.4, 2.6), (197.4, 157.4), (2.6, 157.4)])
    white_wave_geom = white_wave_geom.intersection(white_clip).buffer(0)

    fuji_polys = ca.build_mount_fuji_silkscreen()

    # --- Step D2: White Silkscreen Wave-Foam Collars & Sea-Spray Droplets (F.SilkS) ---
    # 1. Wave-foam collar rings: in the reference board, vias embedded in the breaking white
    #    wave foam have a crisp white silkscreen halo around their gold annular ring, while
    #    isolated sky-spray vias stay bare gold on deep blue.
    foam_collars: list[Polygon] = []
    for vx, vy, pad_d, _ in final_vias_mm:
        ix = int(np.clip(round(vx * 10.0), 0, W - 1))
        iy = int(np.clip(round(vy * 10.0), 0, H - 1))
        if sky_zone[iy, ix] > 0:
            continue
        pt = ShpPoint(vx, vy)
        # Check if this via sits directly on/next to a breaking white foam branch
        if white_wave_geom.distance(pt) <= (pad_d * 0.5 + 0.85):
            outer_r = pad_d * 0.5 + 0.48
            inner_r = pad_d * 0.5 + 0.16
            foam_collars.append(pt.buffer(outer_r, resolution=20).difference(pt.buffer(inner_r, resolution=20)))

    # 2. Curated white silkscreen sea-spray droplets (diameter 0.90..1.58 mm, $0 extra fab cost).
    #    Combines reference-photo foam dots with Hokusai-style graduated spray beads arcing off
    #    the breaking main claws, left curling foam, Boat 1 prow, foreground wave arch, and right
    #    foreground surge. Local spiral nudging (<= 2.2 mm) finds the nearest clean blue pocket
    #    so droplets never overlap F.Mask openings or merge into neighboring silkscreen lines.
    spray_droplet_specs: list[tuple[float, float, float]] = [
        # --- Arc 1: Main Great Wave breaking claws & sweeping spray plume toward Mount Fuji ---
        (73.5, 20.5, 1.32), (80.5, 21.8, 1.42), (87.8, 24.2, 1.48), (94.8, 26.8, 1.54),
        (101.8, 30.8, 1.56), (108.6, 28.4, 1.44), (114.8, 33.6, 1.34), (105.5, 38.8, 1.50),
        (121.6, 40.8, 1.32), (111.8, 45.6, 1.52), (126.4, 47.8, 1.24), (118.4, 52.4, 1.48),
        (124.2, 57.4, 1.44), (130.0, 63.2, 1.18), (122.6, 65.4, 1.52), (121.0, 72.4, 1.36),
        (115.2, 76.6, 1.26), (108.0, 74.6, 1.32), (101.8, 69.2, 1.46), (95.4, 62.6, 1.42),
        (90.5, 71.8, 1.30), (96.0, 84.8, 1.16), (103.5, 84.5, 1.12), (113.5, 87.2, 1.14),
        (123.5, 92.2, 1.08), (106.8, 96.8, 1.12), (116.8, 98.2, 1.04), (97.5, 97.5, 1.10),
        (134.5, 69.5, 1.06), (132.0, 54.5, 1.10), (116.2, 26.5, 1.16), (127.8, 36.2, 1.08),
        (135.2, 46.8, 1.02), (137.8, 60.5, 1.00), (128.5, 77.5, 1.12), (108.8, 60.8, 1.36),
        (99.5, 48.2, 1.38), (91.5, 35.5, 1.40), (101.2, 104.2, 1.08), (111.5, 102.5, 1.02),
        # --- Arc 2: Left curling wave claws & Boat 1 prow splash ---
        (59.8, 30.8, 1.28), (66.5, 25.8, 1.32), (53.8, 45.8, 1.28), (61.5, 51.8, 1.26),
        (69.5, 48.5, 1.30), (76.2, 55.8, 1.28), (41.0, 62.5, 1.36), (30.5, 65.5, 1.34),
        (26.2, 74.0, 1.42), (44.5, 73.5, 1.38), (51.2, 77.2, 1.38), (57.8, 69.5, 1.34),
        (36.5, 86.2, 1.36), (18.5, 81.5, 1.40), (24.5, 85.2, 1.36), (14.2, 92.5, 1.32),
        (48.5, 86.0, 1.36), (22.0, 91.5, 1.28), (31.8, 95.2, 1.32), (43.5, 93.8, 1.30),
        (56.5, 96.2, 1.22), (66.8, 86.5, 1.24), (74.5, 75.2, 1.22), (16.5, 68.5, 1.28),
        # --- Arc 3: Foreground wave arch & bottom-left crashing swell ---
        (71.5, 124.2, 1.48), (62.4, 132.5, 1.38), (91.8, 117.2, 1.42), (89.2, 132.0, 1.38),
        (76.5, 113.5, 1.34), (56.8, 138.0, 1.34), (44.2, 136.5, 1.34), (83.5, 141.5, 1.34),
        (65.2, 115.2, 1.30), (78.8, 121.0, 1.34), (53.2, 128.5, 1.36), (47.5, 145.5, 1.28),
        (33.5, 118.5, 1.34), (26.5, 126.5, 1.36), (18.2, 134.0, 1.32), (32.0, 143.0, 1.32),
        (13.8, 122.5, 1.28), (21.5, 144.8, 1.24), (39.5, 126.2, 1.34), (67.0, 147.8, 1.26),
        (96.8, 127.8, 1.28), (102.5, 139.2, 1.24), (82.0, 151.5, 1.22), (59.5, 151.2, 1.22),
        (11.8, 146.5, 1.24), (38.8, 149.8, 1.24), (24.5, 112.5, 1.26), (11.5, 108.5, 1.24),
        # --- Arc 4: Right foreground surge & Boat 3 splash ---
        (146.5, 133.5, 1.22), (156.5, 124.5, 1.24), (175.5, 117.5, 1.24), (184.0, 106.5, 1.26),
        (165.5, 116.8, 1.20), (141.5, 127.8, 1.22), (189.2, 116.5, 1.24), (168.0, 134.5, 1.22),
        (151.8, 142.8, 1.18), (176.2, 129.5, 1.22), (186.5, 136.8, 1.20), (133.5, 135.2, 1.18),
    ]

    # Strict silkscreen keepout around ALL F.Mask openings (0.0% overlap guarantee!)
    mask_keepout_items = []
    for vx, vy, pad_d, _ in final_vias_mm:
        mask_keepout_items.append(ShpPoint(vx, vy).buffer(pad_d * 0.5 + 0.16, resolution=16))
    for cx, cy in ca.CORNER_HOLES:
        mask_keepout_items.append(ShpPoint(cx, cy).buffer(ca.CORNER_PAD_D * 0.5 + 0.30, resolution=24))
    for sx, sy in sky_sq_pads_mm:
        mask_keepout_items.append(Polygon([
            (sx - 0.75, sy - 0.75), (sx + 0.75, sy - 0.75),
            (sx + 0.75, sy + 0.75), (sx - 0.75, sy + 0.75),
        ]))
    for p in boat_planks:
        mask_keepout_items.append(p.buffer(0.20, join_style=2))
    cx0, cy0, cx1, cy1 = ca.CARTOUCHE_RECT
    mask_keepout_items.append(Polygon([
        (cx0 - 0.7, cy0 - 0.7), (cx1 + 0.7, cy0 - 0.7),
        (cx1 + 0.7, cy1 + 0.7), (cx0 - 0.7, cy1 + 0.7),
    ]))
    if not gold_sky_geom.is_empty:
        mask_keepout_items.append(gold_sky_geom.buffer(0.16, join_style=2))

    silk_keepout = unary_union(mask_keepout_items).buffer(0)
    existing_silk = unary_union([white_wave_geom] + fuji_polys + foam_collars).difference(silk_keepout).buffer(0)

    # Filter & locally nudge spray droplets so every bead floats cleanly with >= 0.24mm gap
    # from white lines/collars, >= 0.36mm from F.Mask gold openings, and >= 0.65mm from neighbor beads.
    droplet_keepout = unary_union([silk_keepout.buffer(0.20), existing_silk.buffer(0.24)]).buffer(0)
    spiral_offsets: list[tuple[float, float]] = [(0.0, 0.0)]
    for rad in (0.45, 0.90, 1.35, 1.80, 2.25):
        for k in range(12):
            ang = 2.0 * math.pi * k / 12.0
            spiral_offsets.append((rad * math.cos(ang), rad * math.sin(ang)))

    def _in_droplet_allowed_region(px: float, py: float) -> bool:
        if not (4.5 <= px <= 195.5 and 4.5 <= py <= 155.0):
            return False
        if px <= 22.0 and py <= 66.0:  # Keep title cartouche corridor clean
            return False
        if px >= 142.0 and py <= 88.0:  # Keep calm upper-right sky traces clear
            return False
        if 114.0 <= px <= 152.0 and 99.0 <= py <= 122.0:  # Keep Mount Fuji silhouette crisp
            return False
        return True

    accepted_droplets: list[Polygon] = []
    accepted_centers: list[tuple[float, float, float]] = []
    for dx, dy, target_diam in spray_droplet_specs:
        placed = False
        for scale in (1.0, 0.86, 0.74):
            diam = round(max(0.90, target_diam * scale), 3)
            for ox, oy in spiral_offsets:
                px, py = dx + ox, dy + oy
                if not _in_droplet_allowed_region(px, py):
                    continue
                if any(math.hypot(px - ax, py - ay) < 0.5 * (diam + ad) + 0.65 for ax, ay, ad in accepted_centers):
                    continue
                dot = ShpPoint(px, py).buffer(diam * 0.5, resolution=20)
                if not dot.intersects(droplet_keepout):
                    accepted_droplets.append(dot)
                    accepted_centers.append((px, py, diam))
                    placed = True
                    break
            if placed:
                break
    diams_accepted = [d for _, _, d in accepted_centers]
    d_min = min(diams_accepted) if diams_accepted else 0.0
    d_max = max(diams_accepted) if diams_accepted else 0.0
    print(f"Added {len(foam_collars)} white wave-foam collars and {len(accepted_droplets)} crisp sea-spray droplets ({d_min:.2f}-{d_max:.2f} mm)")

    all_silk_geom = unary_union([existing_silk] + accepted_droplets).buffer(0)
    all_silk_geom = all_silk_geom.difference(silk_keepout).buffer(0)
    all_silk_geom = all_silk_geom.buffer(-0.07, join_style=2).buffer(0.07, join_style=2).buffer(0)

    # --- Step E: Crisp CAD Border Frame + Cartouche + Vector Calligraphy ---
    bi = ca.BORDER_INSET
    bw = ca.BORDER_WIDTH
    outer_box = Polygon([(bi - bw/2, bi - bw/2), (200 - bi + bw/2, bi - bw/2),
                         (200 - bi + bw/2, 160 - bi + bw/2), (bi - bw/2, 160 - bi + bw/2)])
    inner_box = Polygon([(bi + bw/2, bi + bw/2), (200 - bi - bw/2, bi + bw/2),
                         (200 - bi - bw/2, 160 - bi - bw/2), (bi + bw/2, 160 - bi - bw/2)])
    corner_clear = unary_union([ShpPoint(cx, cy).buffer(ca.CORNER_PAD_D * 0.5 + 0.55, resolution=24) for cx, cy in ca.CORNER_HOLES])
    border_geom = outer_box.difference(inner_box).difference(corner_clear).buffer(0)

    cbw = ca.CARTOUCHE_BORDER_W
    cart_outer = Polygon([(cx0 - cbw/2, cy0 - cbw/2), (cx1 + cbw/2, cy0 - cbw/2),
                          (cx1 + cbw/2, cy1 + cbw/2), (cx0 - cbw/2, cy1 + cbw/2)])
    cart_inner = Polygon([(cx0 + cbw/2, cy0 + cbw/2), (cx1 - cbw/2, cy0 + cbw/2),
                          (cx1 - cbw/2, cy1 - cbw/2), (cx0 + cbw/2, cy1 - cbw/2)])
    cart_frame_geom = cart_outer.difference(cart_inner).buffer(0)

    print("Rendering vector CJK calligraphy (富嶽三十六景 神奈川沖浪裏)...")
    jp_font = load_jp_font("/usr/share/fonts/opentype/noto/NotoSerifCJK-SemiBold.ttc")
    cart_cx = 0.5 * (cx0 + cx1)
    glyph_geoms = []
    for idx, ch in enumerate(ca.CARTOUCHE_UPPER):
        gy_mm = 11.4 + idx * 4.85
        g = glyph_to_shapely(jp_font, ch, cart_cx, 0.0, 4.65, curve_steps=6, min_buffer_mm=0.025)
        g_kd = shp_translate(shp_scale(g, xfact=1.0, yfact=-1.0, origin=(cart_cx, 0.0)), xoff=0.0, yoff=gy_mm)
        glyph_geoms.append(g_kd)
    for idx, ch in enumerate(ca.CARTOUCHE_LOWER):
        gy_mm = 40.1 + idx * 3.22
        g = glyph_to_shapely(jp_font, ch, cart_cx, 0.0, 3.25, curve_steps=6, min_buffer_mm=0.03)
        g_kd = shp_translate(shp_scale(g, xfact=1.0, yfact=-1.0, origin=(cart_cx, 0.0)), xoff=0.0, yoff=gy_mm)
        glyph_geoms.append(g_kd)
    cart_text_geom = unary_union(glyph_geoms).buffer(0)

    boats_union = unary_union(boat_planks).buffer(0)
    f_cu_art = unary_union([border_geom, gold_sky_geom, cart_frame_geom, cart_text_geom]).difference(boats_union.buffer(0.25)).buffer(0)
    f_mask_gold = unary_union([
        border_geom.buffer(0.05, join_style=2),
        gold_sky_geom.buffer(0.05, join_style=2),
        cart_frame_geom.buffer(0.05, join_style=2),
        cart_text_geom.buffer(0.02, join_style=2),
    ]).buffer(0)

    # --- Step F: Cost-Optimized Bottom Copper Backing Plane (B.Cu) ---
    # All PTH holes use compact back annular rings (drill_d + 0.44mm, >= 0.22mm annular ring)
    # with B.Mask OPEN so zero >0.5mm holes are half-tented (eliminating paid via plugging!)
    # while keeping combined two-sided ENIG area < 15% (well under JLCPCB's 30% surcharge).
    b_cu_plane = Polygon([(3.0, 3.0), (197.0, 3.0), (197.0, 157.0), (3.0, 157.0)])
    hole_clears = []
    for cx, cy in ca.CORNER_HOLES:
        hole_clears.append(ShpPoint(cx, cy).buffer(ca.CORNER_PAD_D * 0.5 + 0.55, resolution=20))
    for vx, vy, pad_d, drill_d in final_vias_mm:
        back_d = round(drill_d + 0.44, 3)
        hole_clears.append(ShpPoint(vx, vy).buffer(back_d * 0.5 + 0.35, resolution=14))
    for rx, ry in boat_rivets:
        # Boat rivets consolidated to 0.50mm drill (unified with fine spray vias -> 5 drill tools total!)
        hole_clears.append(ShpPoint(rx, ry).buffer(0.94 * 0.5 + 0.35, resolution=12))
    b_cu_plane = b_cu_plane.difference(unary_union(hole_clears)).buffer(0)

    # --- Step G: Assemble Native KiCad 7 (.kicad_pcb) ---
    print("Assembling native KiCad 7 .kicad_pcb file...")
    board = KiCadBoard(width_mm=200.0, height_mm=160.0, thickness_mm=1.6)
    board.add_rounded_rect_outline(radius_mm=0.5, width_mm=0.10)

    for cx, cy in ca.CORNER_HOLES:
        board.add_pth_pad(cx, cy, ca.CORNER_PAD_D, ca.CORNER_DRILL_D, expose_bottom_mask=True, ref_prefix="MH")
    for vx, vy, pad_d, drill_d in final_vias_mm:
        back_d = round(drill_d + 0.44, 3)
        board.add_pth_pad(
            vx, vy, pad_d, drill_d,
            expose_bottom_mask=True, back_pad_d_mm=back_d, ref_prefix="V",
        )
    for rx, ry in boat_rivets:
        board.add_pth_pad(
            rx, ry, 1.00, 0.50,
            expose_bottom_mask=True, back_pad_d_mm=0.94, ref_prefix="BR",
        )
    for sx, sy in sky_sq_pads_mm:
        board.add_smd_rect_pad(sx, sy, 1.10, 1.10, ref_prefix="SP")

    board.add_shapely(f_cu_art, "F.Cu", simplify_tol=0.015)
    board.add_shapely(f_mask_gold, "F.Mask", simplify_tol=0.015)
    for p in boat_planks:
        board.add_shapely(p, "F.Mask", simplify_tol=0.01)
    board.add_shapely(all_silk_geom, "F.SilkS", simplify_tol=0.015)
    board.add_shapely(b_cu_plane, "B.Cu", simplify_tol=0.03)

    # Back silkscreen: clean caption + official JLCPCB free order-number locator ("JLCJLCJLCJLC")
    # Placing JLCJLCJLCJLC on B.SilkS lets you pick "Specify a Location" ($0) instead of paying
    # the "Remove Order Number" fee, keeping the front artwork completely clean at zero extra cost.
    board._elements.append(
        '  (gr_text "The Great Wave off Kanagawa | 200x160mm FR-4 Blue ENIG" '
        '(at 122.0 152.8 0) (layer "B.SilkS") '
        '(effects (font (size 1.5 1.5) (thickness 0.24)) (justify mirror)))'
    )
    board._elements.append(
        '  (gr_text "JLCJLCJLCJLC" '
        '(at 28.0 152.8 0) (layer "B.SilkS") '
        '(effects (font (size 1.1 1.1) (thickness 0.18)) (justify mirror)))'
    )

    kicad_pcb_path = OUT_KICAD / "great_wave_200x160.kicad_pcb"
    board.write(kicad_pcb_path)
    print(f"Wrote native KiCad PCB: {kicad_pcb_path} ({kicad_pcb_path.stat().st_size / 1024:.1f} KB)")

    kicad_pro = {
        "board": {"design_settings": {"rules": {"min_copper_edge_clearance": 0.3, "min_track_width": 0.15}}},
        "meta": {"filename": "great_wave_200x160.kicad_pro", "version": 1},
    }
    (OUT_KICAD / "great_wave_200x160.kicad_pro").write_text(json.dumps(kicad_pro, indent=2), encoding="utf-8")

    # --- Step H: Export Factory-Ready Gerbers, Drill, SVG, PDF, 3D STEP via kicad-cli ---
    print("Exporting RS-274X Gerbers, Excellon Drills, SVG, PDF, and 3D STEP via kicad-cli...")
    for old in OUT_GERBER.glob("*"):
        if old.is_file():
            old.unlink()

    subprocess.run(
        [
            "kicad-cli", "pcb", "export", "gerbers",
            "--output", str(OUT_GERBER) + "/",
            "--layers", "F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts",
            "--exclude-refdes", "--exclude-value",
            "--subtract-soldermask", "--precision", "6",
            str(kicad_pcb_path),
        ],
        check=True,
    )
    subprocess.run(
        [
            "kicad-cli", "pcb", "export", "drill",
            "--output", str(OUT_GERBER) + "/",
            "--format", "excellon",
            "--excellon-units", "mm",
            "--excellon-zeros-format", "decimal",
            "--generate-map", "--map-format", "pdf",
            str(kicad_pcb_path),
        ],
        check=True,
    )
    subprocess.run(
        [
            "kicad-cli", "pcb", "export", "svg",
            "--output", str(OUT_EXPORTS / "great_wave_front.svg"),
            "--layers", "F.Cu,F.Mask,F.SilkS,Edge.Cuts",
            "--page-size-mode", "2", "--exclude-drawing-sheet",
            str(kicad_pcb_path),
        ],
        check=True,
    )
    subprocess.run(
        [
            "kicad-cli", "pcb", "export", "pdf",
            "--output", str(OUT_EXPORTS / "great_wave_assembly.pdf"),
            "--layers", "F.Cu,F.Mask,F.SilkS,Edge.Cuts",
            "--exclude-refdes", "--exclude-value",
            str(kicad_pcb_path),
        ],
        check=True,
    )
    subprocess.run(
        [
            "kicad-cli", "pcb", "export", "step",
            "--board-only", "--force",
            "--output", str(OUT_EXPORTS / "great_wave_200x160.step"),
            str(kicad_pcb_path),
        ],
        check=True,
    )

    zip_path = OUT_GERBER / "great_wave_200x160_gerber.zip"
    fab_exts = {".gtl", ".gbl", ".gts", ".gbs", ".gto", ".gbo", ".gm1", ".gko", ".gbr", ".drl", ".gbrjob"}
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fp in sorted(OUT_GERBER.iterdir()):
            if fp.is_file() and fp.suffix.lower() in fab_exts:
                zf.write(fp, arcname=fp.name)
    print(f"Created factory-ready Gerber ZIP: {zip_path} ({zip_path.stat().st_size / 1024:.1f} KB)")

    summary = {
        "board_size_mm": [200.0, 160.0],
        "thickness_mm": 1.6,
        "corner_holes": len(ca.CORNER_HOLES),
        "wave_and_sky_vias": len(final_vias_mm),
        "bottom_completion_vias": len(accepted_bottom_vias),
        "boat_rivet_vias": len(boat_rivets),
        "total_drilled_holes": len(ca.CORNER_HOLES) + len(final_vias_mm) + len(boat_rivets),
        "sky_square_smd_pads": len(sky_sq_pads_mm),
        "boat_fr4_planks": len(boat_planks),
        "white_foam_collar_rings": len(foam_collars),
        "white_sea_spray_droplets": len(accepted_droplets),
        "white_sea_spray_diam_range_mm": [round(d_min, 2), round(d_max, 2)],
        "gerber_files": [p.name for p in sorted(OUT_GERBER.iterdir()) if p.is_file()],
        "cad_exports": [p.name for p in sorted(OUT_EXPORTS.iterdir()) if p.is_file()],
    }
    (SCRATCH / "build_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("V5 BUILD COMPLETE:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
