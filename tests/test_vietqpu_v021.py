"""Verification tests for VietQPU v0.2.1 Zero-Rework RF Pi-Match, Non-Magnetic OSP PCB & Epi-Dichroic Optics."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import zipfile

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vietqpu.rf_em_verifier import (
    compute_epi_dichroic_optical_budget,
    compute_omega_loop_inductance_nh,
    simulate_antenna_s11_sweep,
    solve_series_matching_cap_pf,
)


def test_rosa_omega_loop_inductance_and_series_cap_solver() -> None:
    """Verify Rosa flat-strip inductance catches +59.8 Ohm reactance and computes safe C_S with SRF > 7 GHz."""
    l_nh = compute_omega_loop_inductance_nh(1.15, 0.40, 0.035, 0.90)
    assert 3.0 < l_nh < 3.8

    match = solve_series_matching_cap_pf(l_nh, f0_ghz=2.870, cap_esl_nh=0.55)
    assert match["x_loop_at_f0_ohm"] > 50.0
    assert 0.70 < match["c_series_exact_pf"] < 0.90
    assert match["cap_srf_ghz"] > 7.0  # Well above 2.87 GHz operating frequency

    with pytest.raises(ValueError):
        compute_omega_loop_inductance_nh(-1.0, 0.40, 0.035)


def test_pimatch_pulls_s11_from_atp04_fail_to_broadband_pass() -> None:
    """Verify unmatched Omega loop FAILS ATP-04 (S11 > -10 dB) while C_S=0.82 pF PASSES across 2.75-3.00 GHz."""
    l_nh = compute_omega_loop_inductance_nh(1.15, 0.40, 0.035, 0.90)
    freqs = np.linspace(2.50, 3.25, 301)

    raw = simulate_antenna_s11_sweep(freqs, l_nh, c_series_pf=None)
    assert raw["atp04_pass_s11_le_minus10db"] is False
    assert raw["s11_at_287_db"] > -10.0

    matched = simulate_antenna_s11_sweep(freqs, l_nh, c_series_pf=0.82)
    assert matched["atp04_pass_s11_le_minus10db"] is True
    assert matched["s11_at_287_db"] < -25.0
    assert matched["worst_s11_275_300_db"] < -15.0
    assert matched["coupled_power_at_287_pct"] > 99.5


def test_epi_dichroic_optical_budget_od8_and_stage3_scalable() -> None:
    """Verify v0.2.1 Epi-Fluorescence Dichroic achieves OD > 8 green rejection, zero saturation & Stage 3 upgrade."""
    b = compute_epi_dichroic_optical_budget()
    assert b["total_green_rejection_od"] > 8.0
    assert b["rail_saturated_5v"] is False
    assert 0.49 < b["empty_holder_tia_v"] < 0.55
    assert 1.0 < b["nv_diamond_tia_v"] < 4.0
    assert b["contrast_retention_ratio"] > 0.995
    assert b["stage3_single_nv_upgradable"] is True
    assert b["verdict"] == "PASS_OD8_LINEAR_AND_STAGE3_SCALABLE"


def test_v021_gerber_archive_non_magnetic_osp_and_cad_coaxial_spec() -> None:
    """Verify v0.2.1 4L Gerber ZIP layers, NO-ENIG/OSP fab instruction, and exact CAD coaxial alignment."""
    zpath = ROOT / "hardware" / "pcb" / "VietQPU_G1_OmegaAntenna_v0.2.1_4L_PiMatch_OSP_Gerber.zip"
    assert zpath.is_file(), "Missing v0.2.1 4L Pi-Match OSP Gerber ZIP"
    required = {".GTL", ".GL2", ".GL3", ".GBL", ".GTS", ".GBS", ".GTO", ".GKO", ".DRL"}
    with zipfile.ZipFile(zpath, "r") as zf:
        names = set(zf.namelist())
        exts = {Path(n).suffix.upper() for n in names}
        assert required.issubset(exts), f"Missing v0.2.1 Gerber layers: {required - exts}"
        assert "README_FAB.txt" in names
        fab_txt = zf.read("README_FAB.txt").decode("utf-8")
        assert "DO NOT USE ENIG" in fab_txt
        assert "OSP" in fab_txt
        assert "0.82 pF" in fab_txt

    spec_path = ROOT / "hardware" / "cad" / "vietqpu_v021_verified_engineering_spec.json"
    assert spec_path.is_file()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    # Verify diamond center on PCB (u=22.0, v=15.35) aligns EXACTLY to optical axis (x=65.0, z=32.0)
    assert abs((spec["pcb_mount_origin_mm"]["x_min"] + 22.0) - spec["optical_axis_mm"]["x"]) < 1e-6
    assert abs((spec["pcb_mount_origin_mm"]["z_min"] + 15.35) - spec["optical_axis_mm"]["z"]) < 1e-6
    # Verify magnet lead screw is strictly separated from Right SMA (y=88) by >= 15 mm
    assert spec["magnet_lead_screw_mm"]["sma_clearance_mm"] >= 15.0
