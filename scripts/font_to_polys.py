"""Extract crisp vector Shapely polygons from OpenType/TrueType CJK fonts for Gerber export."""

from __future__ import annotations

import math
from typing import List, Tuple
from fontTools.ttLib import TTCollection, TTFont
from fontTools.pens.recordingPen import RecordingPen
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union


def _eval_cubic(p0, p1, p2, p3, t):
    mt = 1.0 - t
    return (
        mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0],
        mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1],
    )


def _eval_quad(p0, p1, p2, t):
    mt = 1.0 - t
    return (
        mt**2 * p0[0] + 2 * mt * t * p1[0] + t**2 * p2[0],
        mt**2 * p0[1] + 2 * mt * t * p1[1] + t**2 * p2[1],
    )


def load_jp_font(font_path: str = "/usr/share/fonts/opentype/noto/NotoSerifCJK-SemiBold.ttc") -> TTFont:
    if font_path.endswith(".ttc"):
        ttc = TTCollection(font_path)
        for f in ttc.fonts:
            # Find JP subfont (name table contains 'JP')
            names = [r.toUnicode() for r in f["name"].names if r.nameID in (1, 4, 6)]
            if any("JP" in n for n in names):
                return f
        return ttc.fonts[0]
    return TTFont(font_path)


def glyph_to_shapely(
    font: TTFont,
    char: str,
    center_x_mm: float,
    center_y_mm: float,
    size_mm: float,
    curve_steps: int = 8,
    min_buffer_mm: float = 0.0,
):
    """Convert a single character into a Shapely geometry in PCB coordinates (Y-up mm)."""
    cmap = font.getBestCmap()
    code = ord(char)
    if code not in cmap:
        raise ValueError(f"Character {char!r} not in font cmap")
    glyph_name = cmap[code]
    glyph_set = font.getGlyphSet()
    pen = RecordingPen()
    glyph_set[glyph_name].draw(pen)

    upm = float(font["head"].unitsPerEm)
    scale = size_mm / upm

    contours: list[list[tuple[float, float]]] = []
    curr: list[tuple[float, float]] = []
    start_pt = None

    for op, args in pen.value:
        if op == "moveTo":
            if curr:
                contours.append(curr)
            curr = [args[0]]
            start_pt = args[0]
        elif op == "lineTo":
            curr.append(args[0])
        elif op == "curveTo":
            p0 = curr[-1]
            # CFF can chain cubics? Usually 3 args (p1, p2, p3)
            p1, p2, p3 = args
            for i in range(1, curve_steps + 1):
                curr.append(_eval_cubic(p0, p1, p2, p3, i / curve_steps))
        elif op == "qCurveTo":
            p0 = curr[-1]
            pts = list(args)
            if pts[-1] is None:
                # TrueType closed all-offcurve contour
                pts = pts[:-1]
                p0 = ((pts[-1][0] + pts[0][0]) / 2, (pts[-1][1] + pts[0][1]) / 2)
                curr = [p0]
                pts.append(p0)
            i = 0
            while i < len(pts) - 1:
                p1 = pts[i]
                if i + 1 == len(pts) - 1:
                    p2 = pts[i + 1]
                else:
                    p2 = ((pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2)
                for s in range(1, curve_steps + 1):
                    curr.append(_eval_quad(p0, p1, p2, s / curve_steps))
                p0 = p2
                i += 1
        elif op in ("closePath", "endPath"):
            if curr and start_pt is not None:
                curr.append(start_pt)
                contours.append(curr)
            curr = []
            start_pt = None
    if curr:
        contours.append(curr)

    if not contours:
        return Polygon()

    # Compute raw bounding box to center cleanly at (center_x_mm, center_y_mm)
    all_pts = [p for c in contours for p in c]
    xs = [p[0] for p in all_pts]
    ys = [p[1] for p in all_pts]
    cx_raw = 0.5 * (min(xs) + max(xs))
    cy_raw = 0.5 * (min(ys) + max(ys))

    # Build polygons using even-odd / symmetric difference (handles both CFF and TTF winding cleanly!)
    polys = []
    for c in contours:
        scaled = [
            (center_x_mm + (x - cx_raw) * scale, center_y_mm + (y - cy_raw) * scale)
            for x, y in c
        ]
        if len(scaled) >= 3:
            p = Polygon(scaled).buffer(0)
            if not p.is_empty and p.area > 1e-6:
                polys.append(p)

    # Sort polygons from largest area to smallest; XOR combines nested contours (outer + holes + islands)
    polys.sort(key=lambda p: p.area, reverse=True)
    result = Polygon()
    for p in polys:
        result = result.symmetric_difference(p)
    result = result.buffer(0)
    if min_buffer_mm != 0.0:
        result = result.buffer(min_buffer_mm, join_style=2)
    return result


if __name__ == "__main__":
    f = load_jp_font()
    for ch in "富嶽三十六景神奈川沖浪裏":
        g = glyph_to_shapely(f, ch, 12.8, 100.0, 4.5)
        print(ch, f"area={g.area:.3f} mm^2, valid={g.is_valid}")
