"""Hand-verified millimeter CAD geometries for hero elements of The Great Wave PCB Art.

All coordinates are in KiCad PCB mm (origin top-left (0, 0), X right 0..200, Y down 0..160),
verified directly against the perspective-rectified 10 px/mm reference grids.
"""

from __future__ import annotations

from typing import List, Tuple
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union

BOARD_W = 200.0
BOARD_H = 160.0

# 1. Four symmetric M3 corner mounting holes (ENIG gold rings + PTH drill)
CORNER_HOLES = [
    (4.0, 4.0),
    (196.0, 4.0),
    (4.0, 156.0),
    (196.0, 156.0),
]
CORNER_DRILL_D = 3.2
CORNER_PAD_D = 6.2

# 2. Outer ENIG gold border frame inset from board edges
BORDER_INSET = 1.9
BORDER_WIDTH = 0.85

# 3. Title cartouche (top-left ENIG gold frame + vertical Noto Serif CJK JP calligraphy)
# Measured from cartouche_zoom.png: x=7.3..18.2 mm, y=7.3..59.2 mm
CARTOUCHE_RECT = (7.3, 7.3, 18.2, 59.2)  # (x0, y0, x1, y1)
CARTOUCHE_BORDER_W = 0.85
# Authentic complete Hokusai title (upper 6 chars larger, lower 6 chars slightly smaller)
CARTOUCHE_UPPER = "富嶽三十六景"
CARTOUCHE_LOWER = "神奈川沖浪裏"


def build_mount_fuji_silkscreen() -> list[Polygon]:
    """Exact crisp vector polygons for Mount Fuji snow cap & water reflection lines (F.SilkS).

    Measured directly from mmgrid_fuji.png (x=115..151 mm, y=100..122 mm).
    """
    polys: list[Polygon] = []

    # Helper to build crisp stroked segments with flat/chamfered ends
    def seg_poly(pts: list[tuple[float, float]], w: float) -> Polygon:
        return LineString(pts).buffer(w * 0.5, cap_style=2, join_style=2)

    # Summit horizontal cap bar: y=100.4, x=131.6..134.1
    polys.append(seg_poly([(131.4, 100.5), (134.3, 100.5)], 0.95))

    # 7 snow-ridge fingers radiating down from summit to y=113.0:
    # 1. Far-left slope (slightly concave with subtle stepped snow edge like original!)
    polys.append(Polygon([
        (131.5, 100.2), (132.2, 100.8),
        (124.5, 107.6), (123.7, 109.1), (122.4, 109.3), (116.5, 113.1),
        (114.8, 113.1), (115.0, 112.4), (121.8, 107.8), (123.5, 106.7),
    ]))
    # 2. Mid-left snow finger
    polys.append(Polygon([
        (132.0, 100.8), (132.4, 101.4),
        (124.2, 111.5), (122.9, 113.0), (122.1, 112.8), (123.4, 110.2), (126.5, 106.6),
    ]))
    # 3. Inner-left snow finger (wider upper shoulder, tapering down)
    polys.append(Polygon([
        (132.2, 101.4), (132.4, 102.2), (132.1, 106.8), (130.8, 107.8),
        (127.6, 113.0), (126.7, 112.8), (128.4, 109.2), (129.8, 105.6),
    ]))
    # 4. Center vertical snow spine
    polys.append(Polygon([
        (132.4, 100.6), (133.4, 100.6),
        (133.5, 108.5), (133.2, 113.0), (132.5, 113.0), (132.3, 108.5),
    ]))
    # 5. Inner-right snow finger (wider shoulder on top-right)
    polys.append(Polygon([
        (133.6, 101.4), (134.2, 102.2), (135.8, 105.8), (136.6, 109.3),
        (138.1, 112.8), (137.3, 113.0), (134.9, 107.8), (133.7, 106.8),
    ]))
    # 6. Mid-right snow finger
    polys.append(Polygon([
        (133.7, 100.8), (134.4, 101.2), (139.0, 106.8),
        (143.0, 112.7), (142.2, 113.0), (138.0, 108.2), (134.2, 102.4),
    ]))
    # 7. Far-right slope
    polys.append(Polygon([
        (133.9, 100.2), (134.6, 100.2),
        (140.5, 106.3), (143.8, 108.6), (144.6, 109.8), (148.5, 112.9),
        (146.5, 112.9), (143.0, 109.7), (140.5, 107.8), (133.7, 100.8),
    ]))

    # Horizontal water reflection lines below Mount Fuji (crisp uniform silkscreen!)
    water_lines = [
        ((118.5, 115.6), (151.3, 115.6), 0.72),
        ((124.2, 117.3), (146.6, 117.3), 0.72),
        ((128.0, 119.0), (146.4, 119.0), 0.72),
        # Left two short water dashes
        ((110.8, 119.5), (115.2, 119.5), 0.70),
        ((113.5, 121.8), (120.5, 121.8), 0.72),
    ]
    for p0, p1, w in water_lines:
        polys.append(seg_poly([p0, p1], w))

    # Merge touching Fuji peak polygons cleanly
    merged = unary_union([p.buffer(0) for p in polys])
    if merged.geom_type == "Polygon":
        return [merged]
    return list(merged.geoms)


def build_boats_fr4() -> tuple[list[Polygon], list[tuple[float, float]]]:
    """Exact crisp bare-FR4 polygons (F.Mask open, F.Cu empty) for all 3 fishing boats + rivet dots.

    Returns (fr4_polygons, boat_rivet_centers_mm).
    Measured directly from mmgrid_boat1.png, mmgrid_boat2.png, mmgrid_boat3.png.
    """
    planks: list[Polygon] = []

    # --- BOAT 1 (Left boat diving into the Great Wave, x=10..51, y=82..116.5) ---
    # Upper split prow planks
    planks.append(Polygon([
        (10.5, 83.4), (11.3, 83.2), (17.2, 91.8), (20.2, 97.6), (19.0, 97.6), (15.0, 92.8),
    ]))
    planks.append(Polygon([
        (11.7, 83.0), (12.8, 83.0), (21.5, 92.5), (21.0, 93.3), (16.5, 89.2),
    ]))
    # Mid prow step segments (y=93.8..97.6)
    planks.append(Polygon([
        (18.5, 93.8), (22.6, 93.8), (22.6, 97.6), (20.8, 97.6),
    ]))
    planks.append(Polygon([
        (23.3, 94.3), (26.3, 97.6), (23.3, 97.6),
    ]))
    # Row 1 planks (y=98.3..103.8)
    planks.append(Polygon([
        (19.5, 98.3), (27.6, 98.3), (27.6, 103.8), (24.7, 103.8),
    ]))
    planks.append(Polygon([
        (28.3, 99.6), (30.8, 101.2), (30.8, 103.8), (28.3, 103.8),
    ]))
    planks.append(Polygon([
        (31.5, 101.1), (37.8, 103.8), (31.5, 103.8),
    ]))
    # Row 2 planks (y=104.6..109.1)
    planks.append(Polygon([
        (25.4, 104.6), (38.0, 104.6), (38.0, 109.1), (29.4, 109.1),
    ]))
    planks.append(Polygon([
        (38.7, 104.6), (42.7, 104.6), (42.7, 109.1), (38.7, 109.1),
    ]))
    planks.append(Polygon([
        (43.4, 105.5), (50.6, 108.6), (49.8, 109.1), (43.4, 109.1),
    ]))
    # Row 3 broad hull plank (y=110.0..113.8)
    planks.append(Polygon([
        (30.2, 110.0), (49.2, 110.0), (45.7, 113.8), (33.5, 113.8),
    ]))
    # Bottom keel strip (y=114.6..116.1)
    planks.append(Polygon([
        (34.3, 114.6), (44.8, 114.6), (43.8, 116.0), (35.0, 116.0),
    ]))

    # --- BOAT 2 (Right boat below Mount Fuji, x=106..186.5, y=95.5..122.4) ---
    # Left sweeping stern/bow
    planks.append(Polygon([
        (106.5, 113.2), (107.8, 113.2), (118.2, 117.4), (129.0, 122.3),
        (122.3, 122.3), (115.2, 118.2),
    ]))
    # Horizontal lower keel under Mt Fuji water lines
    planks.append(Polygon([
        (129.6, 121.2), (154.5, 121.2), (153.2, 122.3), (130.6, 122.3),
    ]))
    # Right curved hull planks (separated by vertical 0.65mm blue seams!)
    planks.append(Polygon([
        (148.2, 116.8), (154.0, 116.8), (154.0, 115.5), (159.4, 113.2),
        (159.4, 117.5), (155.8, 120.5), (148.2, 120.5),
    ]))
    planks.append(Polygon([
        (160.1, 112.8), (163.8, 111.2), (163.8, 114.8), (160.1, 117.3),
    ]))
    planks.append(Polygon([
        (164.5, 110.8), (168.1, 109.2), (168.1, 112.1), (164.5, 114.4),
    ]))
    planks.append(Polygon([
        (168.8, 108.9), (172.5, 107.3), (172.5, 108.8), (168.8, 111.5),
    ]))
    # Long right sweeping prow
    planks.append(Polygon([
        (173.2, 106.8), (185.6, 95.6), (186.4, 96.3), (179.0, 104.2), (173.2, 108.8),
    ]))
    # 4 Oarsmen square heads along Boat 2 gunwale (~2.1 x 2.1 mm)
    for ox, oy in [(159.8, 112.1), (163.4, 110.3), (167.2, 108.3), (171.6, 106.3)]:
        s = 1.05
        planks.append(Polygon([
            (ox - s, oy - s), (ox + s, oy - s), (ox + s, oy + s), (ox - s, oy + s),
        ]))

    # --- BOAT 3 (Bottom foreground boat, x=91.5..175.0, y=128..150.2) ---
    # Row 1 top-left prow
    planks.append(Polygon([
        (91.5, 128.0), (93.0, 128.0), (100.0, 132.5), (100.0, 134.8), (96.5, 134.8),
    ]))
    planks.append(Polygon([
        (100.7, 132.6), (104.8, 134.8), (100.7, 134.8),
    ]))
    # Row 2 (y=135.5..139.6)
    planks.append(Polygon([
        (97.5, 135.5), (107.8, 135.5), (107.8, 139.6), (101.2, 139.6),
    ]))
    planks.append(Polygon([
        (108.5, 136.4), (118.5, 139.6), (108.5, 139.6),
    ]))
    # Row 3 broad plank (y=140.4..143.6)
    planks.append(Polygon([
        (102.0, 140.4), (126.2, 140.4), (129.4, 143.6), (105.2, 143.6),
    ]))
    # Row 4 main foreground hull (y=144.4..149.2)
    planks.append(Polygon([
        (122.0, 144.4), (144.0, 144.4), (148.4, 149.2), (126.8, 149.2),
    ]))
    # Row 5 bottom keel extending to the right (y=147.6..150.3)
    planks.append(Polygon([
        (147.2, 147.6), (168.5, 147.6), (166.2, 150.3), (148.6, 150.3),
    ]))
    # Far-right stern segment & 3 oarsman square heads on Boat 3
    planks.append(Polygon([
        (169.0, 145.0), (174.0, 143.2), (174.0, 145.0), (169.0, 146.8),
    ]))
    for ox, oy in [(165.8, 143.6), (169.3, 142.4), (172.7, 141.0)]:
        s = 0.95
        planks.append(Polygon([
            (ox - s, oy - s), (ox + s, oy - s), (ox + s, oy + s), (ox - s, oy + s),
        ]))

    # Exact bright rivet micro-via dots inside all 3 boats (measured directly from mmgrid_boat1/2/3!)
    boat_rivets: list[tuple[float, float]] = [
        # Boat 1 (13 dots)
        (22.8, 100.4), (25.6, 100.4), (25.7, 101.9), (29.5, 101.8), (33.4, 102.7),
        (30.9, 107.0), (33.6, 107.0), (36.5, 107.0), (40.8, 107.0), (45.0, 107.7),
        (35.6, 112.1), (39.4, 112.1), (43.3, 112.1),
        # Boat 2 (5 dots)
        (150.0, 119.0), (151.9, 119.0), (156.8, 117.1), (158.9, 116.1), (162.2, 114.5),
        # Boat 3 (9 dots)
        (94.5, 130.9), (98.0, 133.2),
        (102.5, 137.4), (104.5, 137.4), (106.2, 137.4),
        (128.2, 146.7), (132.4, 146.7), (137.3, 146.7), (142.0, 146.7),
    ]

    return [p.buffer(0) for p in planks], boat_rivets
