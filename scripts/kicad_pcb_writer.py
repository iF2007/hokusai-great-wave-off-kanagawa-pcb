"""Native KiCad 7 (.kicad_pcb) generator for artistic multi-material PCBs.

Generates a clean, valid KiCad 7 S-expression board file supporting:
- Edge.Cuts board outline with rounded corners
- Thru-hole mounting holes and PTH vias with guaranteed exposed ENIG rings (F.Mask open)
- SMD rectangular gold pads
- Copper + Solder Mask polygons/traces (ENIG gold)
- Solder-Mask-only polygons (Exposed bare FR-4 substrate for wooden boats)
- Bottom copper backing plane with automatic clearance around all PTH holes
- Top silkscreen polygons/strokes (White silkscreen)
"""

from __future__ import annotations

import math
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence, Tuple

Point = Tuple[float, float]


def _uid() -> str:
    return str(uuid.uuid4())


def _polygon_with_holes_to_single_ring(poly) -> list[Point] | None:
    """Convert a Shapely Polygon with holes into a single simple ring via keyhole cuts.

    KiCad gr_poly supports a single closed point list; keyhole bridge cuts allow
    arbitrary holes (e.g., CJK characters like 富, 嶽, 景, 裏) inside one gr_poly
    without any polarity tricks or triangle artifacts.
    """
    from shapely.geometry import LineString
    from shapely.geometry.polygon import orient

    oriented = orient(poly, sign=1.0)
    outer = list(oriented.exterior.coords)[:-1]
    holes = [list(ring.coords)[:-1] for ring in oriented.interiors]
    if not holes:
        return outer

    holes.sort(key=lambda h: max(p[0] for p in h), reverse=True)
    curr = list(outer)
    for hole in holes:
        h_idx = max(range(len(hole)), key=lambda i: (hole[i][0], hole[i][1]))
        hp = hole[h_idx]
        candidates = sorted(
            range(len(curr)),
            key=lambda i: (curr[i][0] - hp[0]) ** 2 + (curr[i][1] - hp[1]) ** 2,
        )
        best_c_idx = None
        for c_idx in candidates[:50]:
            cp = curr[c_idx]
            if oriented.covers(LineString([hp, cp])):
                best_c_idx = c_idx
                break
        if best_c_idx is None:
            return None
        hole_rot = hole[h_idx:] + hole[:h_idx]
        curr = (
            curr[: best_c_idx + 1]
            + hole_rot
            + [hole_rot[0], curr[best_c_idx]]
            + curr[best_c_idx + 1 :]
        )
    return curr


@dataclass
class KiCadBoard:
    width_mm: float = 200.0
    height_mm: float = 160.0
    thickness_mm: float = 1.6
    _elements: list[str] = field(default_factory=list)
    _fp_counter: int = 0

    def add_rounded_rect_outline(self, radius_mm: float = 0.5, width_mm: float = 0.1) -> None:
        """Add closed Edge.Cuts outline for (0,0) -> (W,H) with optional corner radius."""
        w, h, r = self.width_mm, self.height_mm, radius_mm
        if r <= 0.01:
            pts = [(0, 0), (w, 0), (w, h), (0, h)]
            for i in range(4):
                p0, p1 = pts[i], pts[(i + 1) % 4]
                self.add_line(p0, p1, width_mm, "Edge.Cuts")
            return
        # 4 straight edges + 4 quarter-circle arcs (exact closed profile)
        edges = [
            ((r, 0), (w - r, 0)),
            ((w, r), (w, h - r)),
            ((w - r, h), (r, h)),
            ((0, h - r), (0, r)),
        ]
        for p0, p1 in edges:
            self.add_line(p0, p1, width_mm, "Edge.Cuts")
        d = r * (1.0 - math.sqrt(0.5))
        arcs = [
            ((w - r, 0), (w - d, d), (w, r)),
            ((w, h - r), (w - d, h - d), (w - r, h)),
            ((r, h), (d, h - d), (0, h - r)),
            ((0, r), (d, d), (r, 0)),
        ]
        for s, m, e in arcs:
            self._elements.append(
                f'  (gr_arc (start {s[0]:.4f} {s[1]:.4f}) (mid {m[0]:.4f} {m[1]:.4f}) '
                f'(end {e[0]:.4f} {e[1]:.4f}) (stroke (width {width_mm:.4f}) (type solid)) '
                f'(layer "Edge.Cuts") (tstamp {_uid()}))'
            )

    def add_line(self, p0: Point, p1: Point, width_mm: float, layer: str) -> None:
        if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) < 1e-4:
            return
        self._elements.append(
            f'  (gr_line (start {p0[0]:.4f} {p0[1]:.4f}) (end {p1[0]:.4f} {p1[1]:.4f}) '
            f'(stroke (width {width_mm:.4f}) (type solid)) (layer "{layer}") (tstamp {_uid()}))'
        )

    def add_polyline(self, pts: Sequence[Point], width_mm: float, layer: str) -> None:
        for i in range(len(pts) - 1):
            self.add_line(pts[i], pts[i + 1], width_mm, layer)

    def add_circle_fill(self, cx: float, cy: float, radius_mm: float, layer: str) -> None:
        self._elements.append(
            f'  (gr_circle (center {cx:.4f} {cy:.4f}) (end {cx + radius_mm:.4f} {cy:.4f}) '
            f'(stroke (width 0.0) (type solid)) (fill solid) (layer "{layer}") (tstamp {_uid()}))'
        )

    def add_rect_fill(self, x0: float, y0: float, x1: float, y1: float, layer: str) -> None:
        self._elements.append(
            f'  (gr_rect (start {x0:.4f} {y0:.4f}) (end {x1:.4f} {y1:.4f}) '
            f'(stroke (width 0.0) (type solid)) (fill solid) (layer "{layer}") (tstamp {_uid()}))'
        )

    def add_poly_ring(self, pts: Sequence[Point], layer: str) -> None:
        if len(pts) < 3:
            return
        cleaned = []
        for x, y in pts:
            if not cleaned or abs(x - cleaned[-1][0]) > 1e-4 or abs(y - cleaned[-1][1]) > 1e-4:
                cleaned.append((x, y))
        if len(cleaned) >= 2 and abs(cleaned[0][0] - cleaned[-1][0]) < 1e-4 and abs(cleaned[0][1] - cleaned[-1][1]) < 1e-4:
            cleaned.pop()
        if len(cleaned) < 3:
            return
        pts_str = " ".join(f"(xy {x:.4f} {y:.4f})" for x, y in cleaned)
        self._elements.append(
            f'  (gr_poly (pts {pts_str}) (stroke (width 0.0) (type solid)) '
            f'(fill solid) (layer "{layer}") (tstamp {_uid()}))'
        )

    def add_shapely(self, geom, layer: str, simplify_tol: float = 0.0) -> None:
        from shapely.geometry import GeometryCollection, MultiPolygon, Polygon
        from shapely.ops import triangulate

        if geom is None or geom.is_empty:
            return
        if simplify_tol > 0:
            geom = geom.simplify(simplify_tol, preserve_topology=True)
        if isinstance(geom, Polygon):
            if geom.area < 0.002:
                return
            if not geom.interiors:
                self.add_poly_ring(list(geom.exterior.coords), layer)
            else:
                ring = _polygon_with_holes_to_single_ring(geom)
                if ring is not None:
                    self.add_poly_ring(ring, layer)
                else:
                    for tri in triangulate(geom):
                        if geom.contains(tri.representative_point()):
                            self.add_poly_ring(list(tri.exterior.coords), layer)
        elif isinstance(geom, (MultiPolygon, GeometryCollection)):
            for sub in geom.geoms:
                self.add_shapely(sub, layer, simplify_tol=0.0)

    def add_pth_pad(
        self,
        cx: float,
        cy: float,
        pad_d_mm: float,
        drill_d_mm: float,
        expose_bottom_mask: bool = True,
        back_pad_d_mm: float | None = None,
        mask_margin_mm: float = 0.05,
        ref_prefix: str = "V",
    ) -> None:
        """Add a Plated Through-Hole pad with exposed ENIG top ring and cost-optimized bottom mask.

        When back_pad_d_mm < pad_d_mm, the through-hole pad uses back_pad_d_mm on *.Cu/*.Mask
        (keeping total two-sided ENIG gold area low and avoiding half-tented >0.5mm hole plugging
        surcharges), while exact full-size front rings are placed on F.Cu and F.Mask.
        """
        self._fp_counter += 1
        layers = '"*.Cu" "*.Mask"' if expose_bottom_mask else '"*.Cu" "F.Mask"'
        core_d = back_pad_d_mm if (back_pad_d_mm is not None and back_pad_d_mm < pad_d_mm) else pad_d_mm
        self._elements.append(
            f'  (footprint "GreatWave:PTH_Pad" (layer "F.Cu") (tstamp {_uid()})\n'
            f'    (at {cx:.4f} {cy:.4f})\n'
            f'    (fp_text reference "{ref_prefix}{self._fp_counter}" (at 0 0) (layer "F.Fab") hide\n'
            f'      (effects (font (size 0.5 0.5) (thickness 0.1))))\n'
            f'    (fp_text value "" (at 0 0) (layer "F.Fab") hide\n'
            f'      (effects (font (size 0.5 0.5) (thickness 0.1))))\n'
            f'    (pad "1" thru_hole circle (at 0 0) (size {core_d:.4f} {core_d:.4f}) '
            f'(drill {drill_d_mm:.4f}) (layers {layers}) '
            f'(solder_mask_margin {mask_margin_mm:.4f}) (tstamp {_uid()}))\n'
            f'  )'
        )
        if core_d < pad_d_mm:
            self.add_circle_fill(cx, cy, pad_d_mm * 0.5, "F.Cu")
            self.add_circle_fill(cx, cy, pad_d_mm * 0.5 + mask_margin_mm, "F.Mask")

    def add_smd_rect_pad(
        self,
        cx: float,
        cy: float,
        w_mm: float,
        h_mm: float,
        mask_margin_mm: float = 0.05,
        ref_prefix: str = "P",
    ) -> None:
        """Add a top-side exposed ENIG rectangular SMD pad."""
        self._fp_counter += 1
        self._elements.append(
            f'  (footprint "GreatWave:SMD_Pad" (layer "F.Cu") (tstamp {_uid()})\n'
            f'    (at {cx:.4f} {cy:.4f})\n'
            f'    (fp_text reference "{ref_prefix}{self._fp_counter}" (at 0 0) (layer "F.Fab") hide\n'
            f'      (effects (font (size 0.5 0.5) (thickness 0.1))))\n'
            f'    (fp_text value "" (at 0 0) (layer "F.Fab") hide\n'
            f'      (effects (font (size 0.5 0.5) (thickness 0.1))))\n'
            f'    (pad "1" smd rect (at 0 0) (size {w_mm:.4f} {h_mm:.4f}) '
            f'(layers "F.Cu" "F.Mask") '
            f'(solder_mask_margin {mask_margin_mm:.4f}) (tstamp {_uid()}))\n'
            f'  )'
        )

    def render(self) -> str:
        header = f"""(kicad_pcb (version 20221018) (generator great_wave_pcb)

  (general
    (thickness {self.thickness_mm:.2f})
  )

  (paper "A4")
  (title_block
    (title "The Great Wave off Kanagawa - PCB Art Replica (200x160mm)")
    (rev "1.0")
    (comment 1 "Blue Solder Mask + ENIG Immersion Gold + White Silkscreen + Bare FR-4")
  )

  (layers
    (0 "F.Cu" signal)
    (31 "B.Cu" signal)
    (32 "B.Adhes" user "B.Adhesive")
    (33 "F.Adhes" user "F.Adhesive")
    (34 "B.Paste" user)
    (35 "F.Paste" user)
    (36 "B.SilkS" user "B.Silkscreen")
    (37 "F.SilkS" user "F.Silkscreen")
    (38 "B.Mask" user)
    (39 "F.Mask" user)
    (40 "Dwgs.User" user "User.Drawings")
    (41 "Cmts.User" user "User.Comments")
    (42 "Eco1.User" user "User.Eco1")
    (43 "Eco2.User" user "User.Eco2")
    (44 "Edge.Cuts" user)
    (45 "Margin" user)
    (46 "B.CrtYd" user "B.Courtyard")
    (47 "F.CrtYd" user "F.Courtyard")
    (48 "B.Fab" user)
    (49 "F.Fab" user)
  )

  (setup
    (stackup
      (layer "F.SilkS" (type "Top Silk Screen") (color "White"))
      (layer "F.Paste" (type "Top Solder Paste"))
      (layer "F.Mask" (type "Top Solder Mask") (color "Blue") (thickness 0.01))
      (layer "F.Cu" (type "copper") (thickness 0.035))
      (layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
      (layer "B.Cu" (type "copper") (thickness 0.035))
      (layer "B.Mask" (type "Bottom Solder Mask") (color "Blue") (thickness 0.01))
      (layer "B.Paste" (type "Bottom Solder Paste"))
      (layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
      (copper_finish "ENIG")
      (dielectric_constraints no)
    )
    (pad_to_mask_clearance 0.05)
    (solder_mask_min_width 0.1)
    (pcbplotparams
      (layerselection 0x00010fc_ffffffff)
      (plot_on_all_layers_selection 0x0000000_00000000)
      (disableapertmacros false)
      (usegerberextensions true)
      (usegerberattributes true)
      (usegerberadvancedattributes true)
      (creategerberjobfile true)
      (dashed_line_dash_ratio 12.000000)
      (dashed_line_gap_ratio 3.000000)
      (svgprecision 4)
      (plotframeref false)
      (viasonmask false)
      (mode 1)
      (useauxorigin false)
      (hpglpennumber 1)
      (hpglpenspeed 20)
      (hpglpendiameter 15.000000)
      (dxfpolygonmode true)
      (dxfimperialunits true)
      (dxfusepcbnewfont true)
      (psnegative false)
      (psa4output false)
      (plotreference false)
      (plotvalue false)
      (plotinvisibletext false)
      (sketchpadsonfab false)
      (subtractmaskfromsilk true)
      (outputformat 1)
      (mirror false)
      (drillshape 0)
      (scaleselection 1)
      (outputdirectory "gerbers/")
    )
  )

  (net 0 "")
"""
        return header + "\n".join(self._elements) + "\n)\n"

    def write(self, path: Path) -> None:
        path.write_text(self.render(), encoding="utf-8")
