"""Verified physical constants for the negatively charged NV- center in diamond."""

from __future__ import annotations

import numpy as np

# Ground-state ^3A_2 zero-field axial splitting at T_0 = 300 K (MHz)
D_ZERO_FIELD_MHZ: float = 2870.0
T_REF_KELVIN: float = 300.0
# Thermal shift dD/dT near room temperature (Acosta et al., PRL 2010)
D_THERMAL_COEFF_MHZ_PER_K: float = -0.0742

# NV- ground-state electron g-factor g_NV = 2.0028 -> gamma_NV = g_NV * mu_B / h
# CODATA mu_B / h = 1.39962449361 MHz/G => 2.0028 * 1.39962449361 = 2.8031679 MHz/G
G_FACTOR_NV: float = 2.0028
MU_B_OVER_H_MHZ_PER_G: float = 1.39962449361
GAMMA_NV_MHZ_PER_G: float = G_FACTOR_NV * MU_B_OVER_H_MHZ_PER_G

# Intrinsic 14N nuclear spin (I=1) axial hyperfine coupling (MHz)
HYPERFINE_N14_PAR_MHZ: float = -2.16

# Four tetrahedral <111> unit crystallographic axes in a single-crystal diamond
NV_CRYSTAL_AXES: np.ndarray = np.array(
    [
        [1.0, 1.0, 1.0],
        [1.0, -1.0, -1.0],
        [-1.0, 1.0, -1.0],
        [-1.0, -1.0, 1.0],
    ],
    dtype=np.float64,
) / np.sqrt(3.0)

# Spin-1 matrices in the {|+1>, |0>, |-1>} basis (hbar = 1)
S_Z_SPIN1: np.ndarray = np.array(
    [[1.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, -1.0]], dtype=np.complex128
)
S_X_SPIN1: np.ndarray = (1.0 / np.sqrt(2.0)) * np.array(
    [[0.0, 1.0, 0.0], [1.0, 0.0, 1.0], [0.0, 1.0, 0.0]], dtype=np.complex128
)
S_Y_SPIN1: np.ndarray = (1.0 / np.sqrt(2.0)) * np.array(
    [[0.0, -1.0j, 0.0], [1.0j, 0.0, -1.0j], [0.0, 1.0j, 0.0]], dtype=np.complex128
)

# Pauli matrices for the Zeeman-isolated 2-level qubit subspace {|0>, |1>} = {|ms=0>, |ms=-1>}
SIGMA_I: np.ndarray = np.eye(2, dtype=np.complex128)
SIGMA_X: np.ndarray = np.array([[0.0, 1.0], [1.0, 0.0]], dtype=np.complex128)
SIGMA_Y: np.ndarray = np.array([[0.0, -1.0j], [1.0j, 0.0]], dtype=np.complex128)
SIGMA_Z: np.ndarray = np.array([[1.0, 0.0], [0.0, -1.0]], dtype=np.complex128)
SIGMA_MINUS: np.ndarray = np.array([[0.0, 1.0], [0.0, 0.0]], dtype=np.complex128)
SIGMA_PLUS: np.ndarray = np.array([[0.0, 0.0], [1.0, 0.0]], dtype=np.complex128)
