"""VinQPU Open-Control & Physics Digital Twin Package.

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

from .qhal_v1_bridge import VinQPUQHALv1Adapter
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
    "VinQPUQHALv1Adapter",
    "build_static_hamiltonian_mhz",
    "compute_nv_transition_frequencies_mhz",
    "demodulate_lockin",
    "simulate_cw_odmr",
    "simulate_hahn_echo",
    "simulate_rabi",
    "simulate_ramsey",
    "solve_qubit_lindblad",
    "sweep_tia_corners",
    "synthesize_noisy_photodiode_stream",
    "verify_tia_stability_and_noise",
]
