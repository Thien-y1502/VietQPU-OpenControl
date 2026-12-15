"""VietQPU Open-Control & Physics Digital Twin Package.

Strict scientific provenance: every simulation output carries
``hardware_executed = False`` until connected to physical NV-diamond hardware.
"""

from .constants import (
    D_ZERO_FIELD_MHZ,
    D_THERMAL_COEFF_MHZ_PER_K,
    GAMMA_NV_MHZ_PER_G,
    HYPERFINE_N14_PAR_MHZ,
    NV_CRYSTAL_AXES,
)
from .lockin_dsp import LockInResult, demodulate_lockin, synthesize_noisy_photodiode_stream
from .nv_physics_twin import (
    NVParameters,
    PulseSegment,
    build_static_hamiltonian_mhz,
    compute_nv_transition_frequencies_mhz,
    simulate_cw_odmr,
    simulate_hahn_echo,
    simulate_rabi,
    simulate_ramsey,
    solve_qubit_lindblad,
)

from .qhal_v1_bridge import VietQPUQHALv1Adapter
from .rf_em_verifier import (
    compute_epi_dichroic_optical_budget,
    compute_omega_loop_inductance_nh,
    simulate_antenna_s11_sweep,
    solve_series_matching_cap_pf,
)
from .tia_spice_verifier import TIAConfig, sweep_tia_corners, verify_tia_stability_and_noise

__all__ = [
    "D_ZERO_FIELD_MHZ",
    "D_THERMAL_COEFF_MHZ_PER_K",
    "GAMMA_NV_MHZ_PER_G",
    "HYPERFINE_N14_PAR_MHZ",
    "NV_CRYSTAL_AXES",
    "LockInResult",
    "NVParameters",
    "PulseSegment",
    "TIAConfig",
    "VietQPUQHALv1Adapter",
    "build_static_hamiltonian_mhz",
    "compute_epi_dichroic_optical_budget",
    "compute_nv_transition_frequencies_mhz",
    "compute_omega_loop_inductance_nh",
    "demodulate_lockin",
    "simulate_antenna_s11_sweep",
    "simulate_cw_odmr",
    "simulate_hahn_echo",
    "simulate_rabi",
    "simulate_ramsey",
    "solve_qubit_lindblad",
    "solve_series_matching_cap_pf",
    "sweep_tia_corners",
    "synthesize_noisy_photodiode_stream",
    "verify_tia_stability_and_noise",
]
