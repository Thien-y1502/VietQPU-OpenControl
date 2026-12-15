"""Verification tests for VietQPU v0.2 zero-defect hardware, TIA Bode stability & QHAL v1 bridge."""

from __future__ import annotations

from pathlib import Path
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from hardware.cad.vietqpu_g1_enclosure_v02 import compute_rf_b1_link_budget, generate_v02_rf_spec
from vietqpu.qhal_v1_bridge import VietQPUQHALv1Adapter
from vietqpu.tia_spice_verifier import sweep_tia_corners


def test_tia_v02_unconditionally_stable_across_all_corners() -> None:
    """Verify OPA350UA & OPA380AID TIA Phase Margin >= 65 deg and RMS noise < 2 mV across 30..100 pF."""
    corners = sweep_tia_corners()
    assert len(corners) == 8
    for row in corners:
        assert row["atp06_stability_and_noise_pass"] is True, f"TIA corner failed: {row}"
        assert row["phase_margin_deg"] >= 65.0
        assert row["output_noise_rms_mv"] < 2.0


def test_v02_4layer_16mm_rf_spec_and_b1_budgets() -> None:
    """Verify 4L 1.6 mm FR4 prepreg gives 50.00-Ohm ~0.375 mm trace and DSRR boosts B1 > 5x."""
    spec = generate_v02_rf_spec()
    assert spec["layers"] == 4
    assert spec["total_thickness_mm"] == 1.6
    assert abs(spec["calculated_z0_ohms"] - 50.0) < 0.1
    assert 0.34 < spec["feed_microstrip_width_mm"] < 0.42

    b_cw = compute_rf_b1_link_budget(23.0, loop_radius_mm=1.15, resonator_q=1.0)
    b_dsrr = compute_rf_b1_link_budget(30.0, loop_radius_mm=1.15, resonator_q=35.0)
    assert b_cw["f_rabi_mhz"] > 0.8
    assert b_dsrr["f_rabi_mhz"] > 10.0
    assert b_dsrr["t_pi_ns"] < 50.0


def test_v02_4layer_gerber_archive_complete() -> None:
    """Verify 4-layer Omega v0.2 Gerber ZIP includes GTL, GL2, GL3, GBL, GTS, GBS, GTO, GKO, DRL."""
    zpath = ROOT / "hardware" / "pcb" / "VietQPU_G1_OmegaAntenna_v0.2_4L_1.6mm_Gerber.zip"
    assert zpath.is_file(), "Missing v0.2 4-layer Gerber ZIP"
    required = {".GTL", ".GL2", ".GL3", ".GBL", ".GTS", ".GBS", ".GTO", ".GKO", ".DRL"}
    with zipfile.ZipFile(zpath, "r") as zf:
        exts = {Path(n).suffix.upper() for n in zf.namelist()}
        assert required.issubset(exts), f"Missing 4L Gerber layers: {required - exts}"


def test_qhal_v1_openqasm3_lifecycle_and_fail_closed_gates() -> None:
    """Verify qosys.qhal.v1 manifest, OpenQASM 3.0 execution, clock separation & STALE_MANIFEST."""
    qhal = VietQPUQHALv1Adapter(calibration_ttl_s=600.0)
    m = qhal.manifest()
    assert m["abi"] == "qosys.qhal.v1"
    assert m["clock_domain"] == "CONTROLLER_MONOTONIC"
    assert m["claimed_physical_qpu"] is False
    assert m["physical_qpu_executed"] is False

    qasm3 = """
    OPENQASM 3.0;
    include "stdgates.inc";
    qubit[1] q;
    bit[1] c;
    h q[0];
    c = measure q;
    """
    res = qhal.submit(
        qasm3,
        shots=1024,
        expected_firmware_hash=m["controller_firmware_hash"],
        expected_config_hash=m["configuration_hash"],
        seed=42,
    )
    assert res["status"] == "COMPLETED"
    assert res["physical_qpu_executed"] is False
    assert res["completed_ctrl_ns"] > res["submitted_ctrl_ns"]
    assert sum(res["counts"].values()) == 1024

    polled = qhal.poll(res["job_id"])
    assert polled["status"] == "COMPLETED"
    assert qhal.release(res["job_id"])["released"] is True

    # Fail-closed hash mismatch -> REJECTED with zero counts
    bad_hash = qhal.submit(qasm3, expected_firmware_hash="deadbeef")
    assert bad_hash["status"] == "REJECTED"
    assert bad_hash["reason"] == "FIRMWARE_HASH_MISMATCH"
    assert bad_hash["counts"] == {}

    # Fail-closed stale calibration manifest -> REJECTED STALE_MANIFEST
    qhal.set_calibration_expiry(time.time() - 5.0)
    stale = qhal.submit(qasm3)
    assert stale["status"] == "REJECTED"
    assert stale["reason"] == "STALE_MANIFEST"
    assert stale["counts"] == {}
