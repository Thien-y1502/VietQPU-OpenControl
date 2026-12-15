"""Small-Signal AC Stability (Bode Phase Margin) & Noise Verifier for VietQPU PhotoTIA v0.2.

Mathematically verifies that ``VietQPU-G1-PhotoTIA-v0.2`` (BPW34 + OPA350UA / OPA380AID,
Rf = 470 kOhm, Cf = 3.3 pF, Vref = +0.5 V) is unconditionally stable (Phase Margin > 65 deg)
and meets ATP-06 baseline noise (< 2 mV RMS) across photodiode capacitances C_D in [30, 100] pF
BEFORE sending the PCB to fabrication.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any

import numpy as np

K_BOLTZMANN: float = 1.380649e-23


@dataclass(frozen=True)
class TIAConfig:
    """Exact component parameters for VietQPU-G1-PhotoTIA-v0.2."""

    opamp_name: str = "OPA350UA"
    gbw_hz: float = 38.0e6            # OPA350UA: 38 MHz (OPA380AID: 90 MHz)
    a0_dc: float = 1.0e6              # 120 dB open-loop DC gain
    e_n_v_per_rthz: float = 5.0e-9    # 5 nV/sqrt(Hz) broadband input voltage noise
    i_n_a_per_rthz: float = 4.0e-15   # 4 fA/sqrt(Hz) CMOS input current noise
    c_cm_in_f: float = 5.0e-12        # Op-amp common-mode + diff input capacitance
    c_diode_f: float = 45.0e-12       # BPW34 at 0.5 V reverse bias (~45 pF; 70 pF at 0 V)
    r_feedback_ohm: float = 470.0e3   # 470 kOhm 1%
    c_feedback_f: float = 3.3e-12     # 3.3 pF C0G/NP0 compensation cap
    temp_k: float = 300.0


def verify_tia_stability_and_noise(cfg: TIAConfig | None = None) -> dict[str, Any]:
    """Evaluate exact Bode loop-gain Phase Margin, closed-loop -3 dB BW, and RMS output noise."""
    c = cfg if cfg is not None else TIAConfig()
    c_in_total = c.c_diode_f + c.c_cm_in_f

    # Frequency sweep 10 Hz -> 200 MHz (log-spaced)
    freqs = np.logspace(1.0, 8.3, 4000)
    s = 1.0j * 2.0 * np.pi * freqs

    # Dominant-pole op-amp open-loop gain A_OL(s)
    omega_p = 2.0 * np.pi * (c.gbw_hz / c.a0_dc)
    a_ol = c.a0_dc / (1.0 + s / omega_p)

    # Feedback network transfer beta(s) = Z_in / (Z_in + Z_f)
    # = (1 + s * R_f * C_f) / (1 + s * R_f * (C_f + C_in))
    beta = (1.0 + s * c.r_feedback_ohm * c.c_feedback_f) / (
        1.0 + s * c.r_feedback_ohm * (c.c_feedback_f + c_in_total)
    )

    loop_gain = a_ol * beta
    lg_mag = np.abs(loop_gain)
    lg_phase_deg = np.degrees(np.angle(loop_gain))

    # Locate unity-gain crossover |A_OL * beta| = 1
    cross_idx = int(np.argmin(np.abs(lg_mag - 1.0)))
    f_cross_hz = float(freqs[cross_idx])
    phase_margin_deg = float(180.0 + lg_phase_deg[cross_idx])

    # Closed-loop transimpedance Z_cl(s) = -R_f / (1 + s*R_f*C_f) * (LG / (1 + LG))
    z_ideal = c.r_feedback_ohm / (1.0 + s * c.r_feedback_ohm * c.c_feedback_f)
    z_cl = z_ideal * (loop_gain / (1.0 + loop_gain))
    z_mag = np.abs(z_cl)
    z_dc = float(z_mag[0])
    bw_indices = np.where(z_mag <= z_dc / math.sqrt(2.0))[0]
    f_3db_hz = float(freqs[int(bw_indices[0])]) if bw_indices.size > 0 else float(freqs[-1])
    peaking_db = float(20.0 * np.log10(float(np.max(z_mag)) / z_dc))

    # Integrated output RMS voltage noise (Johnson Rf + op-amp voltage noise gain 1/beta + current noise)
    noise_gain_mag = np.abs(1.0 / beta) * np.abs(loop_gain / (1.0 + loop_gain))
    s_v_rf = 4.0 * K_BOLTZMANN * c.temp_k * c.r_feedback_ohm / (1.0 + (2.0 * np.pi * freqs * c.r_feedback_ohm * c.c_feedback_f) ** 2)
    s_v_en = (c.e_n_v_per_rthz ** 2) * (noise_gain_mag ** 2)
    s_v_in = (c.i_n_a_per_rthz ** 2) * (z_mag ** 2)
    s_v_total = s_v_rf + s_v_en + s_v_in
    v_rms_v = float(math.sqrt(float(np.trapezoid(s_v_total, freqs))))

    stable_pass = (phase_margin_deg >= 65.0) and (peaking_db < 0.5) and (v_rms_v < 2.0e-3)
    return {
        "opamp_name": c.opamp_name,
        "c_diode_pf": round(c.c_diode_f * 1e12, 1),
        "r_feedback_kohm": round(c.r_feedback_ohm * 1e-3, 1),
        "c_feedback_pf": round(c.c_feedback_f * 1e12, 2),
        "crossover_freq_khz": round(f_cross_hz * 1e-3, 2),
        "phase_margin_deg": round(phase_margin_deg, 2),
        "closed_loop_bw_khz": round(f_3db_hz * 1e-3, 2),
        "gain_peaking_db": round(peaking_db, 4),
        "output_noise_rms_mv": round(v_rms_v * 1e3, 4),
        "atp06_stability_and_noise_pass": bool(stable_pass),
    }


def sweep_tia_corners() -> list[dict[str, Any]]:
    """Verify unconditional stability across both OPA350UA & OPA380AID and C_D = 30..100 pF."""
    rows: list[dict[str, Any]] = []
    for name, gbw, a0 in (("OPA350UA", 38.0e6, 1.0e6), ("OPA380AID", 90.0e6, 3.16e6)):
        for cd_pf in (30.0, 45.0, 70.0, 100.0):
            rows.append(
                verify_tia_stability_and_noise(
                    TIAConfig(opamp_name=name, gbw_hz=gbw, a0_dc=a0, c_diode_f=cd_pf * 1e-12)
                )
            )
    return rows
