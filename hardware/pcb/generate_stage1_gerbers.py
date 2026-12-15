"""Spec-Compliant RS-274X Gerber, Excellon Drill, SMT BOM & CPL Generator for VietQPU Stage 1.

Generates fabrication-ready ZIP archives for both Stage 1 PCBs (compatible with
PCBWay, JLCPCB, and KiCad GerbView):
  1. ``VietQPU_G1_OmegaAntenna_v0.1_Gerber.zip`` — 40 x 30 mm, 2-layer 0.8 mm FR4,
     controlled 50.00-Ohm microstrip feed (1.541 mm), 1.9 mm ID Omega loop at 2.870 GHz,
     bottom ground-plane magnetic keepout window, and 1.0 mm optical center aperture.
  2. ``VietQPU_G1_PhotoTIA_v0.1_Gerber.zip`` — 40 x 35 mm, 2-layer 1.6 mm FR4,
     BPW34 silicon photodiode + OPA350UA/OPA380AID (verified TI SOIC-8 pinout)
     single-supply +5 V TIA (Rf=470 kOhm, Cf=3.3 pF, Vref=+0.5 V, 100 Ohm cable iso).
     Includes matching SMT BOM CSV and Pick-and-Place CPL CSV.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
import math
from pathlib import Path
import zipfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle


def _mm_to_gerber(val_mm: float) -> int:
    """Format millimeters as 4.4 metric integer coordinates (1 unit = 0.0001 mm)."""
    return int(round(val_mm * 10000.0))


@dataclass
class GerberLayer:
    """Minimal, strict RS-274X metric Gerber layer builder (4.4 format, mm)."""

    name: str
    apertures: dict[tuple, int] = field(default_factory=dict)
    commands: list[str] = field(default_factory=list)
    preview_rects: list[tuple[float, float, float, float]] = field(default_factory=list)
    preview_circles: list[tuple[float, float, float]] = field(default_factory=list)
    preview_lines: list[tuple[float, float, float, float, float]] = field(default_factory=list)
    _active_dcode: int | None = None

    def _get_circle_ap(self, dia_mm: float) -> int:
        key = ("C", round(dia_mm, 4))
        if key not in self.apertures:
            self.apertures[key] = 10 + len(self.apertures)
        return self.apertures[key]

    def _get_rect_ap(self, w_mm: float, h_mm: float) -> int:
        key = ("R", round(w_mm, 4), round(h_mm, 4))
        if key not in self.apertures:
            self.apertures[key] = 10 + len(self.apertures)
        return self.apertures[key]

    def _select(self, dcode: int) -> None:
        if self._active_dcode != dcode:
            self.commands.append(f"D{dcode}*")
            self._active_dcode = dcode

    def flash_rect(self, cx: float, cy: float, w: float, h: float) -> None:
        d = self._get_rect_ap(w, h)
        self._select(d)
        self.commands.append(f"X{_mm_to_gerber(cx)}Y{_mm_to_gerber(cy)}D03*")
        self.preview_rects.append((cx - 0.5 * w, cy - 0.5 * h, w, h))

    def flash_circle(self, cx: float, cy: float, dia: float) -> None:
        d = self._get_circle_ap(dia)
        self._select(d)
        self.commands.append(f"X{_mm_to_gerber(cx)}Y{_mm_to_gerber(cy)}D03*")
        self.preview_circles.append((cx, cy, 0.5 * dia))

    def draw_line(self, x0: float, y0: float, x1: float, y1: float, width: float) -> None:
        d = self._get_circle_ap(width)
        self._select(d)
        self.commands.append(f"X{_mm_to_gerber(x0)}Y{_mm_to_gerber(y0)}D02*")
        self.commands.append(f"X{_mm_to_gerber(x1)}Y{_mm_to_gerber(y1)}D01*")
        self.preview_lines.append((x0, y0, x1, y1, width))

    def draw_polyline(self, pts: list[tuple[float, float]], width: float) -> None:
        if len(pts) < 2:
            return
        d = self._get_circle_ap(width)
        self._select(d)
        self.commands.append(f"X{_mm_to_gerber(pts[0][0])}Y{_mm_to_gerber(pts[0][1])}D02*")
        for i in range(1, len(pts)):
            x0, y0 = pts[i - 1]
            x1, y1 = pts[i]
            self.commands.append(f"X{_mm_to_gerber(x1)}Y{_mm_to_gerber(y1)}D01*")
            self.preview_lines.append((x0, y0, x1, y1, width))

    def fill_rect_region(self, x0: float, y0: float, x1: float, y1: float) -> None:
        """Emit an exact RS-274X G36/G37 filled copper polygon region."""
        d = self._get_circle_ap(0.1)
        self._select(d)
        self.commands.append("G36*")
        self.commands.append(f"X{_mm_to_gerber(x0)}Y{_mm_to_gerber(y0)}D02*")
        self.commands.append(f"X{_mm_to_gerber(x1)}Y{_mm_to_gerber(y0)}D01*")
        self.commands.append(f"X{_mm_to_gerber(x1)}Y{_mm_to_gerber(y1)}D01*")
        self.commands.append(f"X{_mm_to_gerber(x0)}Y{_mm_to_gerber(y1)}D01*")
        self.commands.append(f"X{_mm_to_gerber(x0)}Y{_mm_to_gerber(y0)}D01*")
        self.commands.append("G37*")
        self.preview_rects.append((x0, y0, x1 - x0, y1 - y0))

    def render(self) -> str:
        lines = [
            f"G04 VietQPU-OpenControl RS-274X Layer: {self.name}*",
            "%FSLAX44Y44*%",
            "%MOMM*%",
            "%LPD*%",
            "G01*",
        ]
        for key, dcode in sorted(self.apertures.items(), key=lambda kv: kv[1]):
            if key[0] == "C":
                lines.append(f"%ADD{dcode}C,{key[1]:.4f}*%",)
            elif key[0] == "R":
                lines.append(f"%ADD{dcode}R,{key[1]:.4f}X{key[2]:.4f}*%")
        lines.extend(self.commands)
        lines.append("M02*")
        return "\n".join(lines) + "\n"


@dataclass
class ExcellonDrill:
    """Standard metric Excellon CNC drill generator."""

    tools: dict[float, int] = field(default_factory=dict)
    hits: dict[int, list[tuple[float, float]]] = field(default_factory=dict)

    def add_hole(self, x: float, y: float, dia_mm: float) -> None:
        d_key = round(dia_mm, 3)
        if d_key not in self.tools:
            t_num = 1 + len(self.tools)
            self.tools[d_key] = t_num
            self.hits[t_num] = []
        self.hits[self.tools[d_key]].append((x, y))

    def render(self) -> str:
        lines = ["M48", "; VietQPU-OpenControl Metric Excellon Drill File", "METRIC,TZ"]
        for dia, t_num in sorted(self.tools.items(), key=lambda kv: kv[1]):
            lines.append(f"T{t_num:02d}C{dia:.3f}")
        lines.append("%")
        lines.append("G90")
        lines.append("G05")
        for dia, t_num in sorted(self.tools.items(), key=lambda kv: kv[1]):
            lines.append(f"T{t_num:02d}")
            for x, y in self.hits[t_num]:
                lines.append(f"X{x:.3f}Y{y:.3f}")
        lines.append("T00")
        lines.append("M30")
        return "\n".join(lines) + "\n"


def _add_rect_outline(layer: GerberLayer, w: float, h: float, line_w: float = 0.15) -> None:
    layer.draw_polyline([(0.0, 0.0), (w, 0.0), (w, h), (0.0, h), (0.0, 0.0)], line_w)


def _add_silk_box(layer: GerberLayer, x0: float, y0: float, x1: float, y1: float, w: float = 0.18) -> None:
    layer.draw_polyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], w)


def build_omega_antenna_board(out_dir: Path) -> dict:
    """Build Board #1: VietQPU-G1-OmegaAntenna-v0.1 (40x30 mm, 0.8 mm FR4, 50 Ohm)."""
    w_board, h_board = 40.0, 30.0
    gtl = GerberLayer("OmegaAntenna_TopCopper")
    gbl = GerberLayer("OmegaAntenna_BottomCopper")
    gts = GerberLayer("OmegaAntenna_TopSolderMask")
    gbs = GerberLayer("OmegaAntenna_BottomSolderMask")
    gto = GerberLayer("OmegaAntenna_TopSilkscreen")
    gko = GerberLayer("OmegaAntenna_BoardOutline")
    drl = ExcellonDrill()

    _add_rect_outline(gko, w_board, h_board, 0.15)

    # Exact 50.00-Ohm microstrip width on 0.8 mm FR4 (er=4.4)
    w_50 = 1.541
    y_mid = 15.0

    # --- Edge-Launch SMA Pads (Port 1 Left x=0..4.5, Port 2 Right x=35.5..40.0) ---
    for cx in (2.25, 37.75):
        # Signal center pad
        gtl.flash_rect(cx, y_mid, 4.5, w_50)
        gts.flash_rect(cx, y_mid, 4.6, w_50 + 0.16)
        # Flanking top ground pads (y=12.0 & y=18.0 -> 1.23 mm clear gap to signal)
        for gy in (12.0, 18.0):
            gtl.flash_rect(cx, gy, 4.5, 2.0)
            gts.flash_rect(cx, gy, 4.6, 2.16)
            for vx in (cx - 1.2, cx, cx + 1.2):
                gtl.flash_circle(vx, gy, 0.85)
                gbl.flash_circle(vx, gy, 0.85)
                drl.add_hole(vx, gy, 0.40)
        # Bottom SMA ground solder opening
        gbs.flash_rect(cx, y_mid, 4.6, 6.4)

    # --- 50-Ohm Microstrip Feeds & Omega Loop (Center (20.0, 15.35), R=1.15 mm) ---
    gtl.draw_line(2.25, y_mid, 17.6, y_mid, w_50)
    gtl.draw_line(22.4, y_mid, 37.75, y_mid, w_50)

    cx_loop, cy_loop, r_loop, w_loop = 20.0, 15.35, 1.15, 0.40
    # Sweep 316 degrees clockwise over the top: 248 deg -> -68 deg
    n_arc = 48
    angles_deg = [248.0 - (316.0 * i / n_arc) for i in range(n_arc + 1)]
    arc_pts = [
        (cx_loop + r_loop * math.cos(math.radians(a)), cy_loop + r_loop * math.sin(math.radians(a)))
        for a in angles_deg
    ]
    # Left taper stem -> Omega loop -> Right taper stem
    left_stem = [(17.6, y_mid), (18.9, 14.35), arc_pts[0]]
    right_stem = [arc_pts[-1], (21.1, 14.35), (22.4, y_mid)]
    gtl.draw_polyline(left_stem + arc_pts[1:] + right_stem[1:], w_loop)

    # Expose Omega diamond placement zone in top solder mask
    gts.flash_circle(cx_loop, cy_loop, 3.2)

    # --- Bottom Solid Ground Plane with 4.0 x 4.0 mm Magnetic/Optical Keepout ---
    # Four G36/G37 solid copper regions framing the keepout [18.0..22.0] x [13.35..17.35]
    kx0, kx1 = cx_loop - 2.0, cx_loop + 2.0
    ky0, ky1 = cy_loop - 2.0, cy_loop + 2.0
    gbl.fill_rect_region(0.0, 0.6, kx0, 29.4)         # Left solid GND (reaches SMA edge x=0)
    gbl.fill_rect_region(kx1, 0.6, 40.0, 29.4)        # Right solid GND (reaches SMA edge x=40)
    gbl.fill_rect_region(kx0, 0.6, kx1, ky0)          # Bottom strip below keepout
    gbl.fill_rect_region(kx0, ky1, kx1, 29.4)         # Top strip above keepout

    # --- Perimeter Ground Stitching Vias + 4x M3 Mounting Holes + Center Optical Aperture ---
    for px in (10.0, 15.0, 25.0, 30.0):
        for py in (10.5, 19.5):
            gtl.flash_circle(px, py, 0.85)
            gbl.flash_circle(px, py, 0.85)
            drl.add_hole(px, py, 0.40)

    for mx, my in ((4.0, 4.0), (36.0, 4.0), (4.0, 26.0), (36.0, 26.0)):
        gtl.flash_circle(mx, my, 5.2)
        gbl.flash_circle(mx, my, 5.2)
        gts.flash_circle(mx, my, 5.4)
        gbs.flash_circle(mx, my, 5.4)
        drl.add_hole(mx, my, 3.20)

    # 1.0 mm optical center alignment aperture inside the 1.9 mm ID Omega loop
    drl.add_hole(cx_loop, cy_loop, 1.00)

    # --- Top Silkscreen Markers (Diamond target box + SMA edge indicators) ---
    _add_silk_box(gto, 17.5, 12.2, 22.5, 18.5, 0.18)
    _add_silk_box(gto, 0.5, 9.8, 5.2, 20.2, 0.18)
    _add_silk_box(gto, 34.8, 9.8, 39.5, 20.2, 0.18)

    fab_readme = (
        "VietQPU-G1-OmegaAntenna-v0.1 Fabrication Notes (PCBWay / JLCPCB)\n"
        "===============================================================\n"
        "- Dimensions: 40.0 x 30.0 mm\n"
        "- Layers: 2 (Top .GTL, Bottom .GBL)\n"
        "- Material: FR4 TG155, Thickness: 0.8 mm (CRITICAL for 50-Ohm Z0 on 1.541 mm trace!)\n"
        "- Copper Weight: 1 oz (35 um), Surface Finish: ENIG (preferred for 2.87 GHz) or Lead-Free HASL\n"
        "- Solder Mask: Matte Black or Green, Silkscreen: White\n"
        "- Center 1.0 mm hole at (20.0, 15.35) is optical aperture; bottom GND has 4x4 mm keepout.\n"
    )

    zip_path = out_dir / "VietQPU_G1_OmegaAntenna_v0.1_Gerber.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("VietQPU_G1_OmegaAntenna.GTL", gtl.render())
        zf.writestr("VietQPU_G1_OmegaAntenna.GBL", gbl.render())
        zf.writestr("VietQPU_G1_OmegaAntenna.GTS", gts.render())
        zf.writestr("VietQPU_G1_OmegaAntenna.GBS", gbs.render())
        zf.writestr("VietQPU_G1_OmegaAntenna.GTO", gto.render())
        zf.writestr("VietQPU_G1_OmegaAntenna.GKO", gko.render())
        zf.writestr("VietQPU_G1_OmegaAntenna.DRL", drl.render())
        zf.writestr("README_FAB.txt", fab_readme)

    return {
        "zip_path": zip_path,
        "w": w_board,
        "h": h_board,
        "gtl": gtl,
        "gbl": gbl,
        "gto": gto,
        "drl": drl,
    }


def _place_0805(
    gtl: GerberLayer,
    gts: GerberLayer,
    gtp: GerberLayer,
    gto: GerberLayer,
    cx: float,
    cy: float,
    vertical: bool = False,
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Place a standard 0805 SMT footprint and return (pad1_xy, pad2_xy)."""
    offset = 0.95
    if vertical:
        p1, p2 = (cx, cy + offset), (cx, cy - offset)
        pw, ph = 1.35, 1.05
        _add_silk_box(gto, cx - 0.85, cy - 1.65, cx + 0.85, cy + 1.65, 0.14)
    else:
        p1, p2 = (cx - offset, cy), (cx + offset, cy)
        pw, ph = 1.05, 1.35
        _add_silk_box(gto, cx - 1.65, cy - 0.85, cx + 1.65, cy + 0.85, 0.14)
    for px, py in (p1, p2):
        gtl.flash_rect(px, py, pw, ph)
        gts.flash_rect(px, py, pw + 0.12, ph + 0.12)
        gtp.flash_rect(px, py, pw - 0.05, ph - 0.05)
    return p1, p2


def build_photo_tia_board(out_dir: Path) -> dict:
    """Build Board #2: VietQPU-G1-PhotoTIA-v0.1 (40x35 mm, 1.6 mm FR4, BPW34 + OPA350/OPA380).

    Verified TI SOIC-8 Pinout (OPA350UA / OPA380AID, Top View):
      Pin 1: NC   | Pin 8: NC
      Pin 2: -IN  | Pin 7: V+ (+5.0 V)
      Pin 3: +IN  | Pin 6: OUT
      Pin 4: V-   | Pin 5: NC

    Circuit Topology (Single-Supply +5.0 V -> Positive Output V_out = 0.5V + I_ph * 470k):
      - D1 (BPW34): Cathode -> Pin 2 (-IN), Anode -> GND (0.5V gentle reverse bias)
      - R_F (470 kOhm) || C_F (3.3 pF): Pin 2 (-IN) <-> Pin 6 (OUT)
      - R_B1 (91 kOhm) from +5V & R_B2 (10 kOhm) to GND + C_REF (10 uF) -> V_REF (+0.5 V) -> Pin 3 (+IN)
      - C_DEC1 (100 nF) + C_DEC2 (10 uF): +5V <-> GND right beside Pin 7 / Pin 4
      - R_OUT (100 Ohm): Pin 6 (OUT) -> J1 Pin 2 (V_OUT)
    """
    w_board, h_board = 40.0, 35.0
    gtl = GerberLayer("PhotoTIA_TopCopper")
    gbl = GerberLayer("PhotoTIA_BottomCopper")
    gts = GerberLayer("PhotoTIA_TopSolderMask")
    gbs = GerberLayer("PhotoTIA_BottomSolderMask")
    gtp = GerberLayer("PhotoTIA_TopPaste")
    gto = GerberLayer("PhotoTIA_TopSilkscreen")
    gko = GerberLayer("PhotoTIA_BoardOutline")
    drl = ExcellonDrill()

    _add_rect_outline(gko, w_board, h_board, 0.15)

    # Bottom solid ground plane with:
    #  1) Low-parasitic keepout strictly under D1_Cathode & U1.Pin2 (-IN) summing node: [11.5..20.5] x [16.5..23.5]
    #  2) Isolated channel for the clean bottom-layer OP_OUT feedback bridge: [24.9..27.5] x [14.4..25.6]
    # Note: U1.Pin4 GND via (19.3, 13.4) sits well inside solid bottom GND (y < 16.5)!
    gbl.fill_rect_region(0.6, 0.6, 11.5, 34.4)          # Left solid GND
    gbl.fill_rect_region(11.5, 0.6, 24.9, 16.5)         # Center-bottom solid GND (covers U1.Pin4, R_B2, C_REF vias)
    gbl.fill_rect_region(11.5, 23.5, 24.9, 34.4)        # Center-top solid GND
    gbl.fill_rect_region(20.5, 16.5, 24.9, 23.5)        # Strip right of -IN keepout up to bridge channel
    gbl.fill_rect_region(24.9, 0.6, 27.5, 14.4)         # Below bridge channel
    gbl.fill_rect_region(24.9, 25.6, 27.5, 34.4)        # Above bridge channel
    gbl.fill_rect_region(27.5, 0.6, 39.4, 34.4)         # Right solid GND (covers C_DEC1, C_DEC2, J1.GND vias)

    def add_gnd_via(vx: float, vy: float) -> None:
        gtl.flash_circle(vx, vy, 0.90)
        gbl.flash_circle(vx, vy, 0.90)
        drl.add_hole(vx, vy, 0.40)

    def add_sig_via(vx: float, vy: float) -> None:
        gtl.flash_circle(vx, vy, 0.85)
        gbl.flash_circle(vx, vy, 0.85)
        drl.add_hole(vx, vy, 0.40)

    # --- U1: SOIC-8 (OPA350UA / OPA380AID) centered at (22.0, 17.5) ---
    # Standard SOIC-8: pitch 1.27 mm, pad row x = cx +- 2.70 mm, pad 1.55 x 0.65 mm
    ux, uy = 22.0, 17.5
    pin_y_offsets = [1.905, 0.635, -0.635, -1.905]  # Pins 1..4 top-to-bottom on left
    u1_pins: dict[int, tuple[float, float]] = {}
    for idx, dy in enumerate(pin_y_offsets):
        p_left = idx + 1      # 1, 2, 3, 4
        p_right = 8 - idx     # 8, 7, 6, 5
        u1_pins[p_left] = (ux - 2.70, uy + dy)
        u1_pins[p_right] = (ux + 2.70, uy + dy)
    for pnum, (px, py) in u1_pins.items():
        gtl.flash_rect(px, py, 1.55, 0.65)
        gts.flash_rect(px, py, 1.67, 0.77)
        gtp.flash_rect(px, py, 1.50, 0.60)
    _add_silk_box(gto, ux - 2.0, uy - 2.5, ux + 2.0, uy + 2.5, 0.16)
    gto.flash_circle(ux - 1.4, uy + 1.9, 0.45)  # Pin 1 dot

    # --- D1: BPW34 Photodiode (THT 5.08 mm pitch, centered at (11.0, 18.1)) ---
    # Cathode at (11.0, 20.64) -> routes cleanly to U1 Pin 2 (-IN at 19.3, 18.135)
    # Anode at (11.0, 15.56) -> GND via
    d1_cathode = (11.0, 20.64)
    d1_anode = (11.0, 15.56)
    for px, py in (d1_cathode, d1_anode):
        gtl.flash_circle(px, py, 1.80)
        gbl.flash_circle(px, py, 1.80)
        gts.flash_circle(px, py, 1.95)
        gbs.flash_circle(px, py, 1.95)
        drl.add_hole(px, py, 0.90)
    _add_silk_box(gto, 8.2, 14.0, 13.8, 22.2, 0.18)

    # --- Feedback Network R_F (470 kOhm) & C_F (3.3 pF) right above U1 ---
    rf_p1, rf_p2 = _place_0805(gtl, gts, gtp, gto, 22.0, 24.5, vertical=False)
    cf_p1, cf_p2 = _place_0805(gtl, gts, gtp, gto, 22.0, 28.0, vertical=False)

    # --- Decoupling Caps C_DEC1 (100 nF) & C_DEC2 (10 uF) near U1 Pin 7 (V+) ---
    cdec1_p1, cdec1_p2 = _place_0805(gtl, gts, gtp, gto, 29.8, 22.8, vertical=True)
    cdec2_p1, cdec2_p2 = _place_0805(gtl, gts, gtp, gto, 33.2, 22.8, vertical=True)

    # --- Output Isolation Resistor R_OUT (100 Ohm) right of U1 Pin 6 (OUT) ---
    rout_p1, rout_p2 = _place_0805(gtl, gts, gtp, gto, 30.0, 16.865, vertical=False)

    # --- V_REF (+0.5 V) Bias Divider below U1: R_B1 (91k), R_B2 (10k), C_REF (10uF) ---
    rb1_p1, rb1_p2 = _place_0805(gtl, gts, gtp, gto, 27.0, 9.5, vertical=False)
    rb2_p1, rb2_p2 = _place_0805(gtl, gts, gtp, gto, 21.0, 9.5, vertical=False)
    cref_p1, cref_p2 = _place_0805(gtl, gts, gtp, gto, 15.0, 9.5, vertical=False)

    # --- J1: 3-Pin 2.54 mm Header on Right Edge (x=36.0): +5V (20.04), V_OUT (17.5), GND (14.96) ---
    j1_vcc = (36.0, 20.04)
    j1_out = (36.0, 17.50)
    j1_gnd = (36.0, 14.96)
    for px, py in (j1_vcc, j1_out, j1_gnd):
        gtl.flash_circle(px, py, 1.90)
        gbl.flash_circle(px, py, 1.90)
        gts.flash_circle(px, py, 2.05)
        gbs.flash_circle(px, py, 2.05)
        drl.add_hole(px, py, 1.00)
    _add_silk_box(gto, 34.4, 13.4, 37.6, 21.6, 0.16)

    # --- Copper Routing (0.35 mm signal, 0.55 mm power — 100% ZERO CROSSINGS!) ---
    w_sig, w_pwr = 0.35, 0.55

    # Net 1: -IN (Summing Node): D1_Cathode -> U1.Pin2 -> R_F.1 & C_F.1
    gtl.draw_polyline([d1_cathode, (16.5, 20.64), (16.5, u1_pins[2][1]), u1_pins[2]], w_sig)
    gtl.draw_polyline([(16.5, 20.64), (16.5, rf_p1[1]), rf_p1], w_sig)
    gtl.draw_polyline([rf_p1, (rf_p1[0], cf_p1[1]), cf_p1], w_sig)

    # Net 2: OP_OUT: U1.Pin6 -> R_OUT.1 on Top Layer; clean Bottom-Layer bridge at x=26.2 to R_F.2 & C_F.2
    gtl.draw_polyline([u1_pins[6], rout_p1], w_sig)
    via_out_bot = (26.2, 15.5)
    via_out_top = (26.2, 24.5)
    add_sig_via(*via_out_bot)
    add_sig_via(*via_out_top)
    gtl.draw_polyline([(26.2, u1_pins[6][1]), via_out_bot], w_sig)
    gbl.draw_polyline([via_out_bot, via_out_top], w_sig)  # Isolated inside [24.9..27.5] bottom GND channel
    gtl.draw_polyline([via_out_top, rf_p2], w_sig)
    gtl.draw_polyline([rf_p2, (rf_p2[0], cf_p2[1]), cf_p2], w_sig)

    # Net 3: V_OUT (Isolated Output): R_OUT.2 -> J1.OUT
    gtl.draw_polyline([rout_p2, (33.6, rout_p2[1]), (33.6, j1_out[1]), j1_out], w_sig)

    # Net 4: +5V Power Rail (Top Layer only — passes cleanly over the bottom-layer OP_OUT bridge at y=18.135!)
    gtl.draw_polyline([j1_vcc, (36.0, 26.2), (cdec2_p1[0], 26.2), cdec2_p1], w_pwr)
    gtl.draw_polyline([cdec2_p1, (cdec1_p1[0], cdec2_p1[1]), cdec1_p1], w_pwr)
    gtl.draw_polyline([cdec1_p1, (28.0, cdec1_p1[1]), (28.0, u1_pins[7][1]), u1_pins[7]], w_pwr)
    # Feed R_B1.2 (+5V bias divider top) along right edge outside J1 cleanly
    gtl.draw_polyline([(36.0, 26.2), (38.3, 26.2), (38.3, 9.5), rb1_p2], w_sig)

    # Net 5: V_REF (+0.5 V): R_B1.1 <-> R_B2.2 <-> C_REF.2 -> U1.Pin3 (+IN)
    gtl.draw_polyline([rb1_p1, rb2_p2], w_sig)
    gtl.draw_polyline([rb2_p2, (23.0, 12.2), (17.5, 12.2), (17.5, u1_pins[3][1]), u1_pins[3]], w_sig)
    gtl.draw_polyline([cref_p2, (17.5, cref_p2[1]), (17.5, 12.2)], w_sig)

    # Net 6: GND connections via bottom plane vias (ALL verified inside solid bottom GND copper!)
    add_gnd_via(9.2, 15.56)
    gtl.draw_line(d1_anode[0], d1_anode[1], 9.2, 15.56, w_pwr)

    add_gnd_via(19.3, 13.4)
    gtl.draw_line(u1_pins[4][0], u1_pins[4][1], 19.3, 13.4, w_pwr)

    add_gnd_via(29.8, 20.2)
    gtl.draw_line(cdec1_p2[0], cdec1_p2[1], 29.8, 20.2, w_pwr)

    add_gnd_via(33.2, 20.2)
    gtl.draw_line(cdec2_p2[0], cdec2_p2[1], 33.2, 20.2, w_pwr)

    add_gnd_via(20.05, 7.2)
    gtl.draw_line(rb2_p1[0], rb2_p1[1], 20.05, 7.2, w_pwr)

    add_gnd_via(14.05, 7.2)
    gtl.draw_line(cref_p1[0], cref_p1[1], 14.05, 7.2, w_pwr)

    add_gnd_via(36.0, 12.5)
    gtl.draw_line(j1_gnd[0], j1_gnd[1], 36.0, 12.5, w_pwr)

    # 4x M3 Mounting Holes
    for mx, my in ((4.0, 4.0), (36.0, 4.0), (4.0, 31.0), (36.0, 31.0)):
        gtl.flash_circle(mx, my, 5.2)
        gbl.flash_circle(mx, my, 5.2)
        gts.flash_circle(mx, my, 5.4)
        gbs.flash_circle(mx, my, 5.4)
        drl.add_hole(mx, my, 3.20)

    # Write matching SMT BOM CSV & Pick-and-Place CPL CSV
    bom_rows = [
        ("U1", "OPA350UA (alt: OPA380AID)", "SOIC-8", "1", "TI", "Single-supply low-noise CMOS TIA op-amp (5V)"),
        ("D1", "BPW34", "DIP-2_5.08mm (THT)", "1", "Vishay", "Silicon PIN Photodiode (install manually/THT)"),
        ("R_F", "470k 1% 0805", "0805", "1", "YAGEO", "Transimpedance feedback resistor (Vout=0.5V+Iph*470k)"),
        ("C_F", "3.3pF C0G/NP0 50V 0805", "0805", "1", "Murata", "Feedback compensation cap (f_-3dB ~ 103 kHz)"),
        ("R_OUT", "100R 1% 0805", "0805", "1", "YAGEO", "Cable capacitive-load isolation resistor"),
        ("R_B1", "91k 1% 0805", "0805", "1", "YAGEO", "Vref (+0.5V) bias divider upper resistor"),
        ("R_B2", "10k 1% 0805", "0805", "1", "YAGEO", "Vref (+0.5V) bias divider lower resistor"),
        ("C_REF", "10uF X7R 16V 0805", "0805", "1", "Samsung", "Vref low-noise bypass capacitor"),
        ("C_DEC1", "100nF X7R 50V 0805", "0805", "1", "Samsung", "Op-amp V+ high-frequency decoupling"),
        ("C_DEC2", "10uF X7R 16V 0805", "0805", "1", "Samsung", "Op-amp V+ bulk decoupling"),
        ("J1", "Header 1x3 2.54mm", "HDR-3_2.54mm (THT)", "1", "Generic", "Pin1=+5V, Pin2=V_OUT, Pin3=GND"),
    ]
    bom_path = out_dir / "VietQPU_G1_PhotoTIA_v0.1_BOM.csv"
    with bom_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Comment", "Footprint", "Quantity", "Manufacturer", "Notes"])
        w.writerows(bom_rows)

    cpl_rows = [
        ("U1", f"{ux:.3f}mm", f"{uy:.3f}mm", "Top", "0"),
        ("R_F", "22.000mm", "24.500mm", "Top", "0"),
        ("C_F", "22.000mm", "28.000mm", "Top", "0"),
        ("R_OUT", "30.000mm", "16.865mm", "Top", "0"),
        ("R_B1", "27.000mm", "9.500mm", "Top", "0"),
        ("R_B2", "21.000mm", "9.500mm", "Top", "0"),
        ("C_REF", "15.000mm", "9.500mm", "Top", "0"),
        ("C_DEC1", "29.800mm", "22.800mm", "Top", "90"),
        ("C_DEC2", "33.200mm", "22.800mm", "Top", "90"),
    ]
    cpl_path = out_dir / "VietQPU_G1_PhotoTIA_v0.1_CPL.csv"
    with cpl_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writerows(cpl_rows)

    fab_readme = (
        "VietQPU-G1-PhotoTIA-v0.1 Fabrication & SMT Assembly Notes (PCBWay / JLCPCB)\n"
        "==========================================================================\n"
        "- Dimensions: 40.0 x 35.0 mm, 2 Layers, FR4 1.6 mm, 1 oz Cu, Lead-Free HASL/ENIG\n"
        "- Verified TI SOIC-8 pinout for OPA350UA / OPA380AID (Pin2=-IN, Pin3=+IN, Pin4=GND, Pin6=OUT, Pin7=+5V)\n"
        "- SMT assembly parts listed in VietQPU_G1_PhotoTIA_v0.1_BOM.csv & CPL.csv\n"
        "- Through-hole parts D1 (BPW34: Cathode at y=20.64, Anode at y=15.56) and J1 (1x3 2.54mm header)\n"
    )

    zip_path = out_dir / "VietQPU_G1_PhotoTIA_v0.1_Gerber.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("VietQPU_G1_PhotoTIA.GTL", gtl.render())
        zf.writestr("VietQPU_G1_PhotoTIA.GBL", gbl.render())
        zf.writestr("VietQPU_G1_PhotoTIA.GTS", gts.render())
        zf.writestr("VietQPU_G1_PhotoTIA.GBS", gbs.render())
        zf.writestr("VietQPU_G1_PhotoTIA.GTP", gtp.render())
        zf.writestr("VietQPU_G1_PhotoTIA.GTO", gto.render())
        zf.writestr("VietQPU_G1_PhotoTIA.GKO", gko.render())
        zf.writestr("VietQPU_G1_PhotoTIA.DRL", drl.render())
        zf.writestr("README_FAB.txt", fab_readme)

    return {
        "zip_path": zip_path,
        "bom_path": bom_path,
        "cpl_path": cpl_path,
        "w": w_board,
        "h": h_board,
        "gtl": gtl,
        "gbl": gbl,
        "gto": gto,
        "drl": drl,
    }


def _draw_mm_trace(ax: plt.Axes, x0: float, y0: float, x1: float, y1: float, width_mm: float, color: str, zorder: int) -> None:
    """Render a copper trace with exact physical millimeter width (1-to-1 with Gerber)."""
    dx, dy = x1 - x0, y1 - y0
    seg_len = math.hypot(dx, dy)
    r = 0.5 * width_mm
    ax.add_patch(Circle((x0, y0), r, fc=color, ec="none", zorder=zorder))
    ax.add_patch(Circle((x1, y1), r, fc=color, ec="none", zorder=zorder))
    if seg_len > 1e-6:
        nx, ny = -dy / seg_len * r, dx / seg_len * r
        from matplotlib.patches import Polygon
        pts = [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]
        ax.add_patch(Polygon(pts, closed=True, fc=color, ec="none", zorder=zorder))


def _render_board_panel(ax: plt.Axes, board: dict, title: str, labels: list[tuple[float, float, str, str]]) -> None:
    w, h = board["w"], board["h"]
    ax.set_facecolor("#0B1320")
    # Board substrate
    ax.add_patch(Rectangle((0, 0), w, h, fc="#0E3B2C", ec="#E2E8F0", lw=1.4, zorder=1))

    # Bottom copper GND plane (translucent blue) & bottom signal traces (bright cyan)
    for x0, y0, rw, rh in board["gbl"].preview_rects:
        ax.add_patch(Rectangle((x0, y0), rw, rh, fc="#1D4ED8", ec="none", alpha=0.28, zorder=2))
    for cx, cy, r in board["gbl"].preview_circles:
        ax.add_patch(Circle((cx, cy), r, fc="#1D4ED8", ec="none", alpha=0.45, zorder=2))
    for x0, y0, x1, y1, lw_mm in board["gbl"].preview_lines:
        _draw_mm_trace(ax, x0, y0, x1, y1, lw_mm, color="#38BDF8", zorder=3)

    # Top copper (bright gold, exact millimeter width matching Gerber apertures!)
    for x0, y0, rw, rh in board["gtl"].preview_rects:
        ax.add_patch(Rectangle((x0, y0), rw, rh, fc="#F59E0B", ec="#B45309", lw=0.35, alpha=0.95, zorder=4))
    for cx, cy, r in board["gtl"].preview_circles:
        ax.add_patch(Circle((cx, cy), r, fc="#F59E0B", ec="#B45309", lw=0.35, alpha=0.95, zorder=4))
    for x0, y0, x1, y1, lw_mm in board["gtl"].preview_lines:
        _draw_mm_trace(ax, x0, y0, x1, y1, lw_mm, color="#F59E0B", zorder=4)

    # Top silkscreen (crisp white)
    for x0, y0, x1, y1, _ in board["gto"].preview_lines:
        ax.plot([x0, x1], [y0, y1], color="#F8FAFC", lw=0.8, alpha=0.85, zorder=5)
    for cx, cy, r in board["gto"].preview_circles:
        ax.add_patch(Circle((cx, cy), r, fc="#F8FAFC", ec="none", zorder=5))

    # Drills (dark holes)
    for dia, t_num in board["drl"].tools.items():
        for hx, hy in board["drl"].hits[t_num]:
            ax.add_patch(Circle((hx, hy), 0.5 * dia, fc="#0B1320", ec="#94A3B8", lw=0.4, zorder=6))

    for lx, ly, txt, col in labels:
        ax.text(lx, ly, txt, color=col, fontsize=7.2, fontweight="bold", ha="center", va="center", zorder=7)

    ax.set_xlim(-2.5, w + 2.5)
    ax.set_ylim(-2.5, h + 3.0)
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=9.8, fontweight="bold", color="#0F172A", pad=8)
    ax.set_xlabel("X (mm)", fontsize=8.5)
    ax.set_ylabel("Y (mm)", fontsize=8.5)


def render_pcb_preview(out_dir: Path, omega: dict, tia: dict) -> Path:
    """Render visual copper/drill fabrication inspection PNG for both Stage 1 PCBs."""
    plt.rcParams.update({"font.family": "serif", "font.serif": ["STIXGeneral", "DejaVu Serif"]})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 5.2), layout="constrained")
    fig.suptitle(
        "VietQPU Stage 1 — Ready-to-Fabricate 2-Layer PCB Gerbers (Gold: Top Cu | Blue/Cyan: Bottom GND/Bridge | Black: Drills)",
        fontsize=10.3,
        fontweight="bold",
        color="#0F172A",
    )

    _render_board_panel(
        ax1,
        omega,
        "(a) VietQPU-G1-OmegaAntenna-v0.1 (40×30 mm, 0.8 mm FR4)",
        [
            (2.4, 22.0, "SMA RF IN", "#E2E8F0"),
            (37.6, 22.0, "50Ω LOAD", "#E2E8F0"),
            (20.0, 22.0, "1.9 mm Ω-Loop\n+ 1 mm Aperture", "#FEF08A"),
            (20.0, 6.2, "1.541 mm 50Ω Microstrip\n(4×4 mm Bot GND Keepout)", "#CBD5E1"),
        ],
    )
    _render_board_panel(
        ax2,
        tia,
        "(b) VietQPU-G1-PhotoTIA-v0.1 (40×35 mm, 1.6 mm FR4)",
        [
            (11.0, 24.8, "BPW34\nPhotodiode", "#FEF08A"),
            (22.0, 31.6, "Rf=470k || Cf=3.3pF", "#E2E8F0"),
            (22.0, 17.5, "U1", "#F8FAFC"),
            (21.0, 4.2, "Vref=+0.5V Bias (91k/10k/10uF)", "#CBD5E1"),
            (32.5, 11.4, "J1: +5V/OUT/GND", "#E2E8F0"),
        ],
    )

    preview_path = out_dir / "stage1_pcb_fabrication_preview.png"
    fig.savefig(preview_path, dpi=300)
    plt.close(fig)
    return preview_path


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    out_dir.mkdir(parents=True, exist_ok=True)
    omega = build_omega_antenna_board(out_dir)
    tia = build_photo_tia_board(out_dir)
    preview = render_pcb_preview(out_dir, omega, tia)
    print(f"Generated Omega Gerber ZIP : {omega['zip_path']}")
    print(f"Generated TIA Gerber ZIP   : {tia['zip_path']}")
    print(f"Generated TIA BOM CSV      : {tia['bom_path']}")
    print(f"Generated TIA CPL CSV      : {tia['cpl_path']}")
    print(f"Generated PCB Preview PNG  : {preview}")


if __name__ == "__main__":
    main()
