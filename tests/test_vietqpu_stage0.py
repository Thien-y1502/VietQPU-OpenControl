"""Strict physics-invariant & fail-closed unit tests for VietQPU Stage 0."""

from __future__ import annotations

import math
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from firmware.rp2040_pio.pulse_sequencer import (
    PIO_TICK_NS,
    build_lockin_rabi_sequence,
    compile_pio_program_words,
)
from hardware.cad.vietqpu_g1_enclosure import (
    generate_omega_antenna_spec,
    hammerstad_jensen_microstrip_z0,
    solve_50ohm_trace_width_mm,
)
from vietqpu.constants import (
    D_ZERO_FIELD_MHZ,
    GAMMA_NV_MHZ_PER_G,
    NV_CRYSTAL_AXES,
    S_X_SPIN1,
    S_Y_SPIN1,
    S_Z_SPIN1,
)
from vietqpu.lockin_dsp import demodulate_lockin, synthesize_noisy_photodiode_stream
from vietqpu.nv_physics_twin import (
    NVParameters,
    PulseSegment,
    compute_nv_transition_frequencies_mhz,
    simulate_cw_odmr,
    simulate_hahn_echo,
    simulate_rabi,
    simulate_ramsey,
    solve_qubit_lindblad,
)
from vietqpu.qpu_hal import DigitalTwinDriver, HardwareCalibration, VietQPUHAL


def test_spin1_algebra_exact() -> None:
    """Verify [Sx, Sy] = i Sz and S^2 = 2*I for spin-1 matrices."""
    comm = S_X_SPIN1 @ S_Y_SPIN1 - S_Y_SPIN1 @ S_X_SPIN1
    assert np.allclose(comm, 1.0j * S_Z_SPIN1, atol=1e-12)
    s_sq = S_X_SPIN1 @ S_X_SPIN1 + S_Y_SPIN1 @ S_Y_SPIN1 + S_Z_SPIN1 @ S_Z_SPIN1
    assert np.allclose(s_sq, 2.0 * np.eye(3), atol=1e-12)


def test_zeeman_splitting_matches_exact_formula() -> None:
    """Along a single <111> axis (B_perp=0), f_pm = D +- sqrt((gamma*B)^2 + E^2)."""
    params = NVParameters(temperature_k=300.0, strain_e_mhz=2.0)
    b_mag_g = 40.0
    b_vec = b_mag_g * NV_CRYSTAL_AXES[0]
    f_minus, f_plus = compute_nv_transition_frequencies_mhz(b_vec, params=params, single_axis_index=0)[0]

    expected_split = math.sqrt((GAMMA_NV_MHZ_PER_G * b_mag_g) ** 2 + params.strain_e_mhz ** 2)
    assert math.isclose(f_minus, D_ZERO_FIELD_MHZ - expected_split, abs_tol=1e-9)
    assert math.isclose(f_plus, D_ZERO_FIELD_MHZ + expected_split, abs_tol=1e-9)


def test_cw_odmr_provenance_and_resonance_dip() -> None:
    """Verify CW-ODMR dip locates 2.870 GHz at B=0 and carries hardware_executed=False."""
    params = NVParameters(strain_e_mhz=0.0, odmr_contrast=0.08, linewidth_mhz=5.0)
    freqs = np.linspace(2820.0, 2920.0, 401)
    out = simulate_cw_odmr(freqs, b_lab_g=[0.0, 0.0, 0.0], params=params, single_axis_index=0)
    assert out["hardware_executed"] is False
    min_freq = float(freqs[int(np.argmin(out["fluorescence_norm"]))])
    assert abs(min_freq - D_ZERO_FIELD_MHZ) < 0.5


def test_rabi_pi_pulse_inversion_exact() -> None:
    """Verify ideal coherent pi-pulse (T1,T2 large, p0=1) inverts |0> -> |1> cleanly."""
    params = NVParameters(t1_us=1e6, t2_star_us=1e5, t2_echo_us=1e6, init_polarization=1.0)
    f_rabi = 10.0  # MHz => t_pi = 0.05 us = 50 ns
    rho_pi = solve_qubit_lindblad([PulseSegment(duration_us=0.05, rabi_freq_mhz=f_rabi)], params=params)
    assert np.isclose(np.real(rho_pi[1, 1]), 1.0, atol=1e-5)
    assert np.isclose(np.real(rho_pi[0, 0]), 0.0, atol=1e-5)


def test_hahn_echo_refocuses_static_bath_beyond_t2_star() -> None:
    """Verify Hahn Echo preserves coherence far beyond Ramsey T2* from first-principles bath."""
    params = NVParameters(t1_us=3000.0, t2_star_us=1.0, t2_echo_us=30.0, init_polarization=1.0)
    delay = np.array([4.0])  # 4x T2* -> Ramsey completely dephased, Echo still strongly coherent!
    ramsey = simulate_ramsey(delay, detuning_mhz=0.0, rabi_freq_mhz=25.0, params=params)
    echo = simulate_hahn_echo(delay, rabi_freq_mhz=25.0, params=params)
    # Ramsey envelope has collapsed toward 0.5 mixed population; Echo stays high (>0.85)
    assert abs(float(ramsey["p0"][0]) - 0.5) < 0.05
    assert float(echo["p0"][0]) > 0.85


def test_lockin_dsp_recovers_buried_2pct_contrast_in_50hz_hum() -> None:
    """Verify 2% ODMR contrast buried under 50 Hz mains hum & white noise is cleanly recovered."""
    stream = synthesize_noisy_photodiode_stream(
        dc_voltage_v=2.0,
        odmr_drop_fraction=0.02,
        duration_s=0.6,
        sample_rate_hz=48000.0,
        mod_freq_hz=337.0,
        mains_50hz_amp_v=0.15,
        white_noise_std_v=0.08,
        seed=7,
    )
    res = demodulate_lockin(stream, sample_rate_hz=48000.0, mod_freq_hz=337.0)
    assert abs(res.fractional_contrast - 0.02) < 0.002
    assert res.estimated_snr_db > 25.0


def test_qpu_hal_virtual_z_and_hadamard_exact() -> None:
    """Verify OpenQASM Virtual-Z frame update (ry(pi/2); rz(pi/2); rx(pi/2) -> |0>) & H*H = I."""
    params = NVParameters(t1_us=1e6, t2_star_us=1e5, t2_echo_us=1e6, init_polarization=1.0)
    cal = HardwareCalibration(rabi_freq_mhz=10.0, tick_ns=1.0)
    hal = VietQPUHAL(driver=DigitalTwinDriver(params=params, dt_us=0.001), calibration=cal)

    qasm_vz = """
    OPENQASM 2.0;
    qreg q[1];
    ry(pi/2) q[0];
    rz(pi/2) q[0];
    rx(pi/2) q[0];
    measure q[0];
    """
    res_vz = hal.run_qasm(qasm_vz, shots=1024, quantize_to_tick=False, seed=1)
    assert res_vz["hardware_executed"] is False
    # Exact quantum result: |0> with P(|0>) = 1.0
    assert res_vz["execution"]["p0_exact"] > 0.999

    qasm_hh = """
    OPENQASM 2.0;
    qreg q[1];
    h q[0];
    h q[0];
    measure q[0];
    """
    res_hh = hal.run_qasm(qasm_hh, shots=1024, quantize_to_tick=False, seed=2)
    assert res_hh["execution"]["p0_exact"] > 0.999

    qasm_h_only = """
    OPENQASM 2.0;
    qreg q[1];
    h q[0];
    measure q[0];
    """
    res_h = hal.run_qasm(qasm_h_only, shots=1024, quantize_to_tick=False, seed=3)
    assert abs(res_h["execution"]["p0_exact"] - 0.5) < 0.01


def test_rp2040_interlock_fail_closed_and_antenna_50ohm() -> None:
    """Verify RP2040 interlock refuses open lid & Omega PCB hits 50.0 Ohm."""
    with pytest.raises(PermissionError):
        build_lockin_rabi_sequence(mw_pulse_ns=48.0, lid_closed=False)

    frames = build_lockin_rabi_sequence(mw_pulse_ns=48.0, lid_closed=True)
    words = compile_pio_program_words(frames)
    assert len(words) == 8
    assert words[2]["delay_ticks"] == int(round(48.0 / PIO_TICK_NS))

    spec = generate_omega_antenna_spec()
    assert abs(spec["calculated_z0_ohms"] - 50.0) < 0.1
    w = solve_50ohm_trace_width_mm(height_mm=0.8, er=4.4, target_z0=50.0)
    assert abs(hammerstad_jensen_microstrip_z0(w, 0.8, 4.4) - 50.0) < 0.01


def test_invalid_physics_parameters_fail_closed() -> None:
    """T2 > 2*T1 must immediately raise ValueError."""
    with pytest.raises(ValueError):
        NVParameters(t1_us=10.0, t2_star_us=1.0, t2_echo_us=25.0)


def test_stage1_gerber_archives_and_smt_files_valid() -> None:
    """Verify both Stage 1 Gerber ZIPs contain valid RS-274X layers, Excellon drill, and BOM/CPL."""
    import zipfile

    pcb_dir = ROOT / "hardware" / "pcb"
    omega_zip = pcb_dir / "VietQPU_G1_OmegaAntenna_v0.1_Gerber.zip"
    tia_zip = pcb_dir / "VietQPU_G1_PhotoTIA_v0.1_Gerber.zip"
    assert omega_zip.is_file(), "Missing Omega Antenna Gerber ZIP"
    assert tia_zip.is_file(), "Missing PhotoTIA Gerber ZIP"
    assert (pcb_dir / "VietQPU_G1_PhotoTIA_v0.1_BOM.csv").is_file()
    assert (pcb_dir / "VietQPU_G1_PhotoTIA_v0.1_CPL.csv").is_file()

    required_exts = {".GTL", ".GBL", ".GTS", ".GBS", ".GTO", ".GKO", ".DRL"}
    for zpath in (omega_zip, tia_zip):
        with zipfile.ZipFile(zpath, "r") as zf:
            names = zf.namelist()
            found_exts = {Path(n).suffix.upper() for n in names}
            assert required_exts.issubset(found_exts), f"{zpath.name} missing layers: {required_exts - found_exts}"
            for name in names:
                content = zf.read(name).decode("utf-8")
                if name.endswith((".GTL", ".GBL", ".GTS", ".GBS", ".GTO", ".GTP", ".GKO")):
                    assert "%FSLAX44Y44*%" in content and "M02*" in content
                elif name.endswith(".DRL"):
                    assert "METRIC,TZ" in content and "M30" in content
    # PhotoTIA must also include top solder paste (.GTP) for SMT PCBA
    with zipfile.ZipFile(tia_zip, "r") as zf:
        assert any(n.endswith(".GTP") for n in zf.namelist())


def test_gitignore_protects_private_strategy_and_grants() -> None:
    """Verify .gitignore explicitly blocks private grant drafts and internal governance files."""
    gi_text = (ROOT / ".gitignore").read_text(encoding="utf-8")
    for sensitive in ("grants/", "AGENTS.md", "docs/02_FUNDING_LADDER_ZERO_OOP.md", "docs/03_STAGE1_RFQ_AND_BOM_HCMC.md"):
        assert sensitive in gi_text, f"Missing private protection rule in .gitignore: {sensitive}"

