"""Parametric CAD (OpenSCAD) & 50-Ohm Omega Antenna PCB Spec Generator for VietQPU Stage 1.

Generates:
  1. ``vietqpu_g1_enclosure.scad`` — ready to render to .STL / .STEP for HCMC 3D printing
     or CNC black-anodized aluminum machining (light-tight labyrinth rim + safety interlock
     microswitch pocket + 520 nm laser cradle + RG645 filter slot + Zeeman magnet rail).
  2. ``omega_antenna_pcb_spec.json`` — Hammerstad-Jensen calculated 50-Ohm microstrip &
     omega-loop PCB specification for PCBWay / JLCPCB fabrication.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any


def hammerstad_jensen_microstrip_z0(width_mm: float, height_mm: float, er: float = 4.4) -> float:
    """Calculate microstrip characteristic impedance Z0 (Ohms) via Hammerstad-Jensen formula."""
    if width_mm <= 0 or height_mm <= 0 or er <= 1.0:
        raise ValueError("width_mm > 0, height_mm > 0, and er > 1.0 required.")
    u = width_mm / height_mm
    if u <= 1.0:
        e_eff = 0.5 * (er + 1.0) + 0.5 * (er - 1.0) * (
            1.0 / math.sqrt(1.0 + 12.0 / u) + 0.04 * (1.0 - u) ** 2
        )
        z0 = (60.0 / math.sqrt(e_eff)) * math.log(8.0 / u + 0.25 * u)
    else:
        e_eff = 0.5 * (er + 1.0) + 0.5 * (er - 1.0) / math.sqrt(1.0 + 12.0 / u)
        z0 = (120.0 * math.pi) / (math.sqrt(e_eff) * (u + 1.393 + 0.667 * math.log(u + 1.444)))
    return z0


def solve_50ohm_trace_width_mm(height_mm: float = 0.8, er: float = 4.4, target_z0: float = 50.0) -> float:
    """Bisection solver for exact 50-Ohm microstrip trace width on FR4/Rogers substrate."""
    lo, hi = 0.05 * height_mm, 10.0 * height_mm
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if hammerstad_jensen_microstrip_z0(mid, height_mm, er) > target_z0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def generate_omega_antenna_spec() -> dict[str, Any]:
    """Produce Stage 1 Omega-Loop PCB antenna specification for PCBWay/JLCPCB."""
    substrate_h_mm = 0.8  # Standard 0.8 mm 2-layer FR4 -> compact ~1.5 mm 50-Ohm feed line
    er_fr4 = 4.4
    w_50ohm = solve_50ohm_trace_width_mm(height_mm=substrate_h_mm, er=er_fr4, target_z0=50.0)
    z0_check = hammerstad_jensen_microstrip_z0(w_50ohm, substrate_h_mm, er_fr4)
    return {
        "board_name": "VietQPU-G1-OmegaAntenna-v0.1",
        "board_size_mm": [40.0, 30.0],
        "layers": 2,
        "substrate": "FR4 TG155 (upgrade option: Rogers RO4350B for Stage 2)",
        "substrate_thickness_mm": substrate_h_mm,
        "dielectric_constant_er": er_fr4,
        "copper_weight_oz": 1.0,
        "feed_microstrip_width_mm": round(w_50ohm, 3),
        "calculated_z0_ohms": round(z0_check, 2),
        "center_freq_ghz": 2.870,
        "omega_loop_inner_diameter_mm": 1.8,
        "omega_loop_trace_width_mm": 0.4,
        "diamond_placement_zone": "Centered inside 1.8 mm Omega loop (optical through-hole 1.0 mm beneath diamond optional)",
        "connectors": "2x Edge-launch SMA Female 50-Ohm (Port 1: RF IN, Port 2: 50-Ohm 2W termination load)",
        "acceptance_criterion": "VNA S11 <= -10 dB across 2.80 - 2.95 GHz with Port 2 terminated in 50 Ohm",
    }


def generate_openscad_enclosure() -> str:
    """Return parametric OpenSCAD source for the Stage 1 light-tight ODMR optical enclosure."""
    return """// VietQPU Stage 1 — Light-Tight Optical & Microwave Enclosure (CW-ODMR v0.1)
// All units in millimeters. Print in matte black SLA/PETG or CNC black-anodized 6061 aluminum.
// SAFETY: Includes labyrinth light trap and lid interlock switch pocket for Class 3B 520nm laser.

$fn = 64;

box_l = 120;
box_w = 90;
box_h = 55;
wall  = 4;
rim_h = 4;

module main_enclosure_body() {
    difference() {
        // Outer shell
        cube([box_l, box_w, box_h]);
        // Inner optical cavity
        translate([wall, wall, wall])
            cube([box_l - 2*wall, box_w - 2*wall, box_h]);
        // Labyrinth step on top rim for light-tight lid seal
        translate([wall/2, wall/2, box_h - rim_h])
            cube([box_l - wall, box_w - wall, rim_h + 1]);
        // Left SMA RF IN bulkhead hole (center y=45, z=22)
        translate([-1, 45, 22]) rotate([0, 90, 0]) cylinder(d=6.5, h=wall+2);
        // Right SMA 50-Ohm Load bulkhead hole
        translate([box_l - wall - 1, 45, 22]) rotate([0, 90, 0]) cylinder(d=6.5, h=wall+2);
        // Rear USB / Power / TIA Shielded Cable Grommet
        translate([25, box_w - wall - 1, 18]) rotate([-90, 0, 0]) cylinder(d=10.0, h=wall+2);
        // Front M6 Threaded Rail Hole for 1-axis NdFeB Zeeman Magnet Translation
        translate([60, -1, 22]) rotate([-90, 0, 0]) cylinder(d=6.2, h=wall+2);
    }

    // Internal 520 nm Laser Module Cradle (12 mm standard brass barrel)
    translate([18, 45, wall]) difference() {
        translate([-8, -10, 0]) cube([16, 20, 26]);
        translate([-9, 0, 18]) rotate([0, 90, 0]) cylinder(d=12.3, h=18);
    }

    // Internal Center Stage Pedestal for Omega PCB Antenna (40x30 mm, diamond at z=22 mm)
    translate([40, 30, wall]) difference() {
        cube([40, 30, 14]);
        translate([4, 4, 0]) cube([32, 22, 15]); // Clearance underneath antenna
    }

    // Internal 25 mm Long-Pass Optical Filter (RG645) Slot + BPW34 TIA Bay
    translate([86, 30, wall]) difference() {
        cube([8, 30, 32]);
        translate([2, 2.5, 5]) cube([4, 25.4, 28]); // 25 mm filter slot
    }

    // Lid Safety Interlock Microswitch Pocket (cuts 520 nm laser if lid opens)
    translate([wall, wall, box_h - 18]) difference() {
        cube([16, 10, 12]);
        translate([2, 2, 2]) cube([12, 6, 11]);
    }
}

module light_tight_lid() {
    translate([0, box_w + 15, 0]) {
        union() {
            cube([box_l, box_w, 4]);
            // Mating light-trap lip
            translate([wall/2 + 0.3, wall/2 + 0.3, 4])
                difference() {
                    cube([box_l - wall - 0.6, box_w - wall - 0.6, rim_h]);
                    translate([wall/2, wall/2, -1])
                        cube([box_l - 2*wall - 0.6, box_w - 2*wall - 0.6, rim_h + 2]);
                }
        }
    }
}

main_enclosure_body();
light_tight_lid();
"""


def write_stage1_hardware_artifacts(out_dir: Path) -> tuple[Path, Path]:
    """Write OpenSCAD enclosure source and Omega PCB spec JSON to disk."""
    out_dir.mkdir(parents=True, exist_ok=True)
    scad_path = out_dir / "vietqpu_g1_enclosure.scad"
    spec_path = out_dir / "omega_antenna_pcb_spec.json"
    scad_path.write_text(generate_openscad_enclosure(), encoding="utf-8")
    spec_path.write_text(json.dumps(generate_omega_antenna_spec(), indent=2), encoding="utf-8")
    return scad_path, spec_path


if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    s_path, j_path = write_stage1_hardware_artifacts(base)
    print(f"Generated: {s_path}")
    print(f"Generated: {j_path}")
