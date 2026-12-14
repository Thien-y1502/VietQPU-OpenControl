"""Exact NV-center Spin-1 Hamiltonian & Rotating-Frame Qubit Lindblad Digital Twin.

All outputs are strictly tagged with ``hardware_executed: False`` to enforce
scientific separation between Digital Twin simulations and physical hardware runs.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np
from scipy.linalg import expm

from .constants import (
    D_THERMAL_COEFF_MHZ_PER_K,
    D_ZERO_FIELD_MHZ,
    GAMMA_NV_MHZ_PER_G,
    NV_CRYSTAL_AXES,
    SIGMA_I,
    SIGMA_MINUS,
    SIGMA_X,
    SIGMA_Y,
    SIGMA_Z,
    S_X_SPIN1,
    S_Y_SPIN1,
    S_Z_SPIN1,
    T_REF_KELVIN,
)


@dataclass(frozen=True)
class NVParameters:
    """Physical parameters for a room-temperature NV-center ensemble or single NV."""

    temperature_k: float = 300.0
    strain_e_mhz: float = 1.5
    t1_us: float = 3000.0        # Room-temp spin-lattice relaxation (~3 ms)
    t2_star_us: float = 1.2      # Inhomogeneous dephasing time (~1.2 us for HPHT/CVD)
    t2_echo_us: float = 35.0     # Hahn-echo coherence time (~35 us ensemble / up to ms CVD)
    odmr_contrast: float = 0.06  # Optical fluorescence dip depth (6% typical ensemble)
    linewidth_mhz: float = 6.0   # CW-ODMR Lorentzian HWHM (MHz)
    init_polarization: float = 0.85  # Optical initialization fidelity into |ms=0>

    def __post_init__(self) -> None:
        if self.t1_us <= 0 or self.t2_star_us <= 0 or self.t2_echo_us <= 0:
            raise ValueError("Coherence times T1, T2*, T2 must be strictly positive.")
        if self.t2_echo_us > 2.0 * self.t1_us:
            raise ValueError("Physical violation: T2 cannot exceed 2 * T1.")
        if not (0.0 < self.odmr_contrast < 1.0):
            raise ValueError("odmr_contrast must be in (0, 1).")
        if not (0.5 <= self.init_polarization <= 1.0):
            raise ValueError("init_polarization must be in [0.5, 1.0].")

    @property
    def d_mhz(self) -> float:
        """Temperature-shifted zero-field splitting D(T) in MHz."""
        return D_ZERO_FIELD_MHZ + D_THERMAL_COEFF_MHZ_PER_K * (
            self.temperature_k - T_REF_KELVIN
        )


@dataclass(frozen=True)
class PulseSegment:
    """Piecewise-constant rotating-frame microwave control segment.

    Attributes:
        duration_us: Segment duration in microseconds (>= 0).
        rabi_freq_mhz: On-resonance Rabi oscillation frequency f_Rabi = Omega_R/(2*pi) in MHz.
        phase_rad: Microwave drive phase phi in radians (0 -> +X rotation, pi/2 -> +Y rotation).
        detuning_mhz: Carrier detuning (f_qubit - f_mw) in MHz.
    """

    duration_us: float
    rabi_freq_mhz: float = 0.0
    phase_rad: float = 0.0
    detuning_mhz: float = 0.0

    def __post_init__(self) -> None:
        if self.duration_us < 0.0:
            raise ValueError("PulseSegment duration_us must be non-negative.")
        if self.rabi_freq_mhz < 0.0:
            raise ValueError("PulseSegment rabi_freq_mhz must be non-negative.")


def build_static_hamiltonian_mhz(
    b_parallel_g: float,
    b_perp_g: float = 0.0,
    params: NVParameters | None = None,
) -> np.ndarray:
    """Construct the exact 3x3 ground-state spin-1 NV Hamiltonian H_0/h in MHz."""
    cfg = params if params is not None else NVParameters()
    h_zfs = cfg.d_mhz * (S_Z_SPIN1 @ S_Z_SPIN1)
    h_strain = cfg.strain_e_mhz * (S_X_SPIN1 @ S_X_SPIN1 - S_Y_SPIN1 @ S_Y_SPIN1)
    h_zeeman = GAMMA_NV_MHZ_PER_G * (b_parallel_g * S_Z_SPIN1 + b_perp_g * S_X_SPIN1)
    return h_zfs + h_strain + h_zeeman


def compute_nv_transition_frequencies_mhz(
    b_lab_g: Sequence[float],
    params: NVParameters | None = None,
    single_axis_index: int | None = None,
) -> list[tuple[float, float]]:
    """Compute exact (f_minus, f_plus) ODMR transitions in MHz for NV axes.

    Given a 3D laboratory field ``b_lab_g = (Bx, By, Bz)`` in Gauss, projects B
    onto each <111> crystallographic axis and diagonalizes the exact 3x3 spin-1
    Hamiltonian (preserving transverse-field second-order mixing).
    """
    b_vec = np.asarray(b_lab_g, dtype=np.float64)
    if b_vec.shape != (3,):
        raise ValueError("b_lab_g must be a 3-element vector (Bx, By, Bz) in Gauss.")

    axes = (
        NV_CRYSTAL_AXES[single_axis_index : single_axis_index + 1]
        if single_axis_index is not None
        else NV_CRYSTAL_AXES
    )
    transitions: list[tuple[float, float]] = []
    for axis in axes:
        b_par = float(np.dot(b_vec, axis))
        b_perp_vec = b_vec - b_par * axis
        b_perp = float(np.linalg.norm(b_perp_vec))
        h_mat = build_static_hamiltonian_mhz(b_par, b_perp, params=params)
        evals = np.linalg.eigvalsh(h_mat)
        # Sorted eigenvalues: evals[0] corresponds to |ms=0>-like ground level
        f_minus = float(evals[1] - evals[0])
        f_plus = float(evals[2] - evals[0])
        transitions.append((f_minus, f_plus))
    return transitions


def simulate_cw_odmr(
    freqs_mhz: np.ndarray,
    b_lab_g: Sequence[float],
    params: NVParameters | None = None,
    single_axis_index: int | None = None,
    noise_std: float = 0.0,
    seed: int | None = None,
) -> dict[str, Any]:
    """Simulate normalized CW-ODMR fluorescence spectrum S(f) in [0, 1]."""
    cfg = params if params is not None else NVParameters()
    freqs = np.asarray(freqs_mhz, dtype=np.float64)
    if freqs.ndim != 1 or freqs.size < 2:
        raise ValueError("freqs_mhz must be a 1D array with at least 2 points.")

    transitions = compute_nv_transition_frequencies_mhz(
        b_lab_g=b_lab_g, params=cfg, single_axis_index=single_axis_index
    )
    n_axes = len(transitions)
    per_line_contrast = cfg.odmr_contrast / n_axes
    gamma = cfg.linewidth_mhz

    fluorescence = np.ones_like(freqs, dtype=np.float64)
    for f_minus, f_plus in transitions:
        lor_minus = (gamma ** 2) / ((freqs - f_minus) ** 2 + gamma ** 2)
        lor_plus = (gamma ** 2) / ((freqs - f_plus) ** 2 + gamma ** 2)
        fluorescence -= per_line_contrast * (lor_minus + lor_plus)

    if noise_std > 0.0:
        rng = np.random.default_rng(seed)
        fluorescence = fluorescence + rng.normal(0.0, noise_std, size=freqs.shape)

    return {
        "hardware_executed": False,
        "experiment": "cw_odmr",
        "freqs_mhz": freqs,
        "fluorescence_norm": fluorescence,
        "b_lab_g": [float(x) for x in b_lab_g],
        "transitions_mhz": transitions,
        "d_mhz": cfg.d_mhz,
    }


def _dissipator_superop(jump_op: np.ndarray) -> np.ndarray:
    """Row-major Liouvillian superoperator for D[L](rho) = L rho L^dag - 0.5*{L^dag L, rho}."""
    ld_l = jump_op.conj().T @ jump_op
    return (
        np.kron(jump_op, jump_op.conj())
        - 0.5 * np.kron(ld_l, SIGMA_I)
        - 0.5 * np.kron(SIGMA_I, ld_l.T)
    )


_SUPEROP_T1: np.ndarray = _dissipator_superop(SIGMA_MINUS)
_SUPEROP_PHI: np.ndarray = _dissipator_superop(SIGMA_Z)


def solve_qubit_lindblad(
    pulse_sequence: Sequence[PulseSegment],
    rho0: np.ndarray | None = None,
    params: NVParameters | None = None,
    static_detuning_mhz: float = 0.0,
    dt_us: float = 0.002,
    use_echo_t2: bool = True,
) -> np.ndarray:
    """Solve the exact 2-level rotating-frame Lindblad master equation via 4x4 Liouvillian expm.

    Piecewise-constant Hamiltonian and constant Lindblad rates admit an exact
    superoperator propagator vec(rho(t + tau)) = exp(L * tau) @ vec(rho(t))
    with machine-precision accuracy (zero RK4 discretization error).

    Basis: |0> = |ms=0>, |1> = |ms=-1>.
    Hamiltonian: H_rot / hbar = (2*pi*Delta/2)*sigma_z + (2*pi*f_Rabi/2)*(cos(phi)*sigma_x + sin(phi)*sigma_y).
    """
    cfg = params if params is not None else NVParameters()
    if dt_us <= 0.0:
        raise ValueError("dt_us must be strictly positive.")

    if rho0 is None:
        p0 = cfg.init_polarization
        rho = np.array([[p0, 0.0], [0.0, 1.0 - p0]], dtype=np.complex128)
    else:
        rho = np.array(rho0, dtype=np.complex128, copy=True)
        if rho.shape != (2, 2):
            raise ValueError("rho0 must be a 2x2 density matrix.")

    gamma1 = 1.0 / cfg.t1_us
    t2_eff = cfg.t2_echo_us if use_echo_t2 else cfg.t2_star_us
    gamma_phi = max(0.0, (1.0 / t2_eff) - 0.5 * gamma1)
    l_diss = gamma1 * _SUPEROP_T1 + 0.5 * gamma_phi * _SUPEROP_PHI

    rho_vec = rho.reshape(4)
    for seg in pulse_sequence:
        if seg.duration_us == 0.0:
            continue
        delta_rad_us = 2.0 * np.pi * (seg.detuning_mhz + static_detuning_mhz)
        omega_rad_us = 2.0 * np.pi * seg.rabi_freq_mhz
        h_mat = 0.5 * delta_rad_us * SIGMA_Z + 0.5 * omega_rad_us * (
            np.cos(seg.phase_rad) * SIGMA_X + np.sin(seg.phase_rad) * SIGMA_Y
        )
        l_ham = -1.0j * (np.kron(h_mat, SIGMA_I) - np.kron(SIGMA_I, h_mat.T))
        rho_vec = expm((l_ham + l_diss) * seg.duration_us) @ rho_vec

    rho = rho_vec.reshape(2, 2)
    rho = 0.5 * (rho + rho.conj().T)
    tr = float(np.real(np.trace(rho)))
    if not np.isclose(tr, 1.0, atol=1e-9):
        raise RuntimeError(f"Lindblad integration lost trace conservation: Tr(rho)={tr:.12f}")
    return rho


def _population_to_fluorescence(p0: float, params: NVParameters) -> float:
    """Map |ms=0> spin population to normalized NV optical readout signal."""
    # P(|0>)=1 -> 1.0; P(|1>)=1 -> 1.0 - odmr_contrast
    return 1.0 - params.odmr_contrast * (1.0 - p0)


def _gaussian_bath_quadrature(sigma_f_mhz: float, n_points: int = 81) -> tuple[np.ndarray, np.ndarray]:
    """Deterministic normalized Gaussian quadrature grid over [-4.5*sigma, +4.5*sigma].

    Prevents discrete-node numerical revival artifacts at long delays tau >> T2*.
    """
    grid = np.linspace(-4.5 * sigma_f_mhz, 4.5 * sigma_f_mhz, n_points)
    weights = np.exp(-0.5 * (grid / sigma_f_mhz) ** 2)
    weights /= np.sum(weights)
    return grid, weights


def simulate_rabi(
    pulse_durations_us: np.ndarray,
    rabi_freq_mhz: float = 5.0,
    detuning_mhz: float = 0.0,
    params: NVParameters | None = None,
    n_bath_quad: int = 41,
) -> dict[str, Any]:
    """Simulate pulsed Rabi oscillations with exact quasi-static magnetic bath averaging."""
    cfg = params if params is not None else NVParameters()
    durations = np.asarray(pulse_durations_us, dtype=np.float64)

    # Quasi-static bath sigma_f in MHz such that Ramsey FID decays as exp(-(t/T2*)^2):
    # E[cos(2*pi*delta*t)] = exp(-2 * pi^2 * sigma_f^2 * t^2) => sigma_f = 1 / (sqrt(2)*pi*T2*)
    sigma_f_mhz = 1.0 / (np.sqrt(2.0) * np.pi * cfg.t2_star_us)
    detuning_samples_mhz, weights = _gaussian_bath_quadrature(sigma_f_mhz, n_points=n_bath_quad)

    p0_curve = np.zeros_like(durations, dtype=np.float64)
    for i, tau in enumerate(durations):
        p0_avg = 0.0
        for df_mhz, w in zip(detuning_samples_mhz, weights):
            rho = solve_qubit_lindblad(
                [PulseSegment(duration_us=float(tau), rabi_freq_mhz=rabi_freq_mhz, detuning_mhz=detuning_mhz)],
                params=cfg,
                static_detuning_mhz=float(df_mhz),
                use_echo_t2=True,
            )
            p0_avg += float(w) * float(np.real(rho[0, 0]))
        p0_curve[i] = p0_avg

    fluor = np.array([_population_to_fluorescence(p, cfg) for p in p0_curve])
    return {
        "hardware_executed": False,
        "experiment": "rabi",
        "durations_us": durations,
        "p0": p0_curve,
        "fluorescence_norm": fluor,
        "rabi_freq_mhz": float(rabi_freq_mhz),
        "pi_pulse_us": float(0.5 / rabi_freq_mhz),
        "pi_half_pulse_us": float(0.25 / rabi_freq_mhz),
    }


def simulate_ramsey(
    free_delays_us: np.ndarray,
    detuning_mhz: float = 2.0,
    rabi_freq_mhz: float = 20.0,
    params: NVParameters | None = None,
    n_bath_quad: int = 101,
) -> dict[str, Any]:
    """Simulate Ramsey FID (pi/2 - tau - pi/2) revealing T2* inhomogeneous dephasing."""
    cfg = params if params is not None else NVParameters()
    delays = np.asarray(free_delays_us, dtype=np.float64)
    t_pi_half = 0.25 / rabi_freq_mhz

    sigma_f_mhz = 1.0 / (np.sqrt(2.0) * np.pi * cfg.t2_star_us)
    detuning_samples_mhz, weights = _gaussian_bath_quadrature(sigma_f_mhz, n_points=n_bath_quad)

    p0_curve = np.zeros_like(delays, dtype=np.float64)
    for i, tau in enumerate(delays):
        p0_avg = 0.0
        for df_mhz, w in zip(detuning_samples_mhz, weights):
            seq = [
                PulseSegment(duration_us=t_pi_half, rabi_freq_mhz=rabi_freq_mhz, phase_rad=0.0, detuning_mhz=detuning_mhz),
                PulseSegment(duration_us=float(tau), rabi_freq_mhz=0.0, detuning_mhz=detuning_mhz),
                PulseSegment(duration_us=t_pi_half, rabi_freq_mhz=rabi_freq_mhz, phase_rad=np.pi, detuning_mhz=detuning_mhz),
            ]
            rho = solve_qubit_lindblad(seq, params=cfg, static_detuning_mhz=float(df_mhz), dt_us=0.005, use_echo_t2=True)
            p0_avg += float(w) * float(np.real(rho[0, 0]))
        p0_curve[i] = p0_avg

    fluor = np.array([_population_to_fluorescence(p, cfg) for p in p0_curve])
    return {
        "hardware_executed": False,
        "experiment": "ramsey",
        "delays_us": delays,
        "p0": p0_curve,
        "fluorescence_norm": fluor,
        "detuning_mhz": float(detuning_mhz),
        "t2_star_us": cfg.t2_star_us,
    }


def simulate_hahn_echo(
    total_delays_us: np.ndarray,
    rabi_freq_mhz: float = 20.0,
    params: NVParameters | None = None,
    n_bath_quad: int = 61,
) -> dict[str, Any]:
    """Simulate Hahn Echo (pi/2 - tau/2 - pi - tau/2 - pi/2) refocusing quasi-static noise.

    Demonstrates exact physical cancellation of static magnetic bath detuning,
    extending coherence from T2* to intrinsic T2.
    """
    cfg = params if params is not None else NVParameters()
    delays = np.asarray(total_delays_us, dtype=np.float64)
    t_pi_half = 0.25 / rabi_freq_mhz
    t_pi = 0.5 / rabi_freq_mhz

    sigma_f_mhz = 1.0 / (np.sqrt(2.0) * np.pi * cfg.t2_star_us)
    detuning_samples_mhz, weights = _gaussian_bath_quadrature(sigma_f_mhz, n_points=n_bath_quad)

    p0_curve = np.zeros_like(delays, dtype=np.float64)
    for i, tau in enumerate(delays):
        p0_avg = 0.0
        for df_mhz, w in zip(detuning_samples_mhz, weights):
            seq = [
                PulseSegment(duration_us=t_pi_half, rabi_freq_mhz=rabi_freq_mhz, phase_rad=0.0),
                PulseSegment(duration_us=0.5 * float(tau), rabi_freq_mhz=0.0),
                PulseSegment(duration_us=t_pi, rabi_freq_mhz=rabi_freq_mhz, phase_rad=0.5 * np.pi),
                PulseSegment(duration_us=0.5 * float(tau), rabi_freq_mhz=0.0),
                PulseSegment(duration_us=t_pi_half, rabi_freq_mhz=rabi_freq_mhz, phase_rad=np.pi),
            ]
            rho = solve_qubit_lindblad(seq, params=cfg, static_detuning_mhz=float(df_mhz), dt_us=0.05, use_echo_t2=True)
            p0_avg += float(w) * float(np.real(rho[0, 0]))
        p0_curve[i] = p0_avg

    fluor = np.array([_population_to_fluorescence(p, cfg) for p in p0_curve])
    return {
        "hardware_executed": False,
        "experiment": "hahn_echo",
        "delays_us": delays,
        "p0": p0_curve,
        "fluorescence_norm": fluor,
        "t2_echo_us": cfg.t2_echo_us,
        "t2_star_us": cfg.t2_star_us,
    }
