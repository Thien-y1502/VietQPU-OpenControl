"""VietQPU Hardware Abstraction Layer (QPU-HAL) & OpenQASM-to-Pulse Compiler.

Clean open boundary decoupling external Cloud/OS/Algorithm stacks from
low-level microwave pulse control and physical NV-diamond hardware.
Supports exact Virtual-Z frame tracking so Rz gates consume zero coherence time.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import re
from typing import Any, Protocol, Sequence

import numpy as np

from .constants import SIGMA_X, SIGMA_Y, SIGMA_Z
from .nv_physics_twin import NVParameters, PulseSegment, solve_qubit_lindblad


@dataclass(frozen=True)
class GateOp:
    """Single-qubit logical gate operation."""

    name: str
    angle_rad: float = 0.0
    duration_us: float = 0.0


@dataclass(frozen=True)
class HardwareCalibration:
    """Calibrated single-qubit NV microwave parameters."""

    qubit_freq_mhz: float = 2785.9      # Example f_- at B_z = 30 G
    rabi_freq_mhz: float = 10.0         # 50 ns pi-pulse (10 MHz Rabi)
    init_laser_us: float = 3.0
    settle_us: float = 0.5
    readout_laser_us: float = 0.5
    tick_ns: float = 8.0                # RP2040 PIO 125 MHz tick resolution


class QPUDriver(Protocol):
    """Pluggable backend interface (Digital Twin in Stage 0 -> RP2040/FPGA in Stage 1-2)."""

    hardware_executed: bool
    backend_name: str

    def execute_pulses(
        self,
        pulse_schedule: Sequence[PulseSegment],
        shots: int,
        seed: int | None = None,
    ) -> dict[str, Any]:
        ...


class DigitalTwinDriver:
    """Exact Lindblad Digital Twin backend (Stage 0 verification)."""

    hardware_executed: bool = False
    backend_name: str = "vietqpu_lindblad_twin_v0"

    def __init__(self, params: NVParameters | None = None, dt_us: float = 0.002) -> None:
        self.params = params if params is not None else NVParameters()
        self.dt_us = dt_us

    def execute_pulses(
        self,
        pulse_schedule: Sequence[PulseSegment],
        shots: int,
        seed: int | None = None,
    ) -> dict[str, Any]:
        if shots <= 0:
            raise ValueError("shots must be a positive integer.")
        rho = solve_qubit_lindblad(
            pulse_schedule,
            params=self.params,
            dt_us=self.dt_us,
            use_echo_t2=True,
        )
        p0 = float(np.clip(np.real(rho[0, 0]), 0.0, 1.0))
        p1 = float(np.clip(np.real(rho[1, 1]), 0.0, 1.0))
        bx = float(np.real(np.trace(rho @ SIGMA_X)))
        by = float(np.real(np.trace(rho @ SIGMA_Y)))
        bz = float(np.real(np.trace(rho @ SIGMA_Z)))

        rng = np.random.default_rng(seed)
        n_zeros = int(rng.binomial(shots, p0))
        n_ones = shots - n_zeros
        return {
            "hardware_executed": False,
            "backend_name": self.backend_name,
            "p0_exact": p0,
            "p1_exact": p1,
            "bloch_vector": [bx, by, bz],
            "counts": {"0": n_zeros, "1": n_ones},
            "shots": int(shots),
        }


def _wrap_angle_positive(angle_rad: float) -> float:
    """Wrap rotation angle into [0, 2*pi) for physical positive-duration pulses."""
    wrapped = float(angle_rad % (2.0 * np.pi))
    if np.isclose(wrapped, 2.0 * np.pi, atol=1e-12):
        return 0.0
    return wrapped


def compile_gates_to_pulses(
    gates: Sequence[GateOp],
    cal: HardwareCalibration,
    quantize_to_tick: bool = True,
) -> list[PulseSegment]:
    """Compile logical single-qubit gates into rotating-frame microwave pulses.

    Implements exact Virtual-Z frame tracking:
        U_after * Rz(phi) = Rz(phi) * [Rz(-phi) * U_after * Rz(phi)]
    Since Rz(phi) commutes with Z-basis measurement, every Rz(phi) shifts the
    phase of subsequent X/Y pulses by -phi with zero hardware duration.
    """
    pulses: list[PulseSegment] = []
    frame_z_rad = 0.0

    def emit_xy_rotation(theta_rad: float, axis_phase_rad: float) -> None:
        # Handle negative angles by flipping axis phase by pi so duration stays minimal & positive
        if theta_rad < 0.0:
            theta = -theta_rad
            axis = axis_phase_rad + np.pi
        else:
            theta = theta_rad
            axis = axis_phase_rad
        theta = _wrap_angle_positive(theta)
        if theta > np.pi:
            # Take shortest path on Bloch sphere: R_axis(2pi - d) == -R_{-axis}(d)
            theta = 2.0 * np.pi - theta
            axis += np.pi
        if theta < 1e-12:
            return
        dur_us = theta / (2.0 * np.pi * cal.rabi_freq_mhz)
        if quantize_to_tick and cal.tick_ns > 0.0:
            ticks = max(1, int(round((dur_us * 1000.0) / cal.tick_ns)))
            dur_us = (ticks * cal.tick_ns) / 1000.0
        pulses.append(
            PulseSegment(
                duration_us=dur_us,
                rabi_freq_mhz=cal.rabi_freq_mhz,
                phase_rad=float((axis - frame_z_rad) % (2.0 * np.pi)),
                detuning_mhz=0.0,
            )
        )

    for op in gates:
        name = op.name.lower().strip()
        if name == "id":
            continue
        elif name == "rz":
            frame_z_rad += op.angle_rad
        elif name == "z":
            frame_z_rad += np.pi
        elif name == "s":
            frame_z_rad += 0.5 * np.pi
        elif name == "sdg":
            frame_z_rad -= 0.5 * np.pi
        elif name == "t":
            frame_z_rad += 0.25 * np.pi
        elif name == "rx":
            emit_xy_rotation(op.angle_rad, 0.0)
        elif name == "ry":
            emit_xy_rotation(op.angle_rad, 0.5 * np.pi)
        elif name == "x":
            emit_xy_rotation(np.pi, 0.0)
        elif name == "y":
            emit_xy_rotation(np.pi, 0.5 * np.pi)
        elif name == "sx":
            emit_xy_rotation(0.5 * np.pi, 0.0)
        elif name == "h":
            # Exact identity up to global phase -i: H = Ry(pi/2) @ Rz(pi)
            frame_z_rad += np.pi
            emit_xy_rotation(0.5 * np.pi, 0.5 * np.pi)
        elif name == "delay":
            if op.duration_us < 0.0:
                raise ValueError("delay duration_us must be non-negative.")
            pulses.append(PulseSegment(duration_us=op.duration_us, rabi_freq_mhz=0.0))
        elif name == "measure":
            break
        else:
            raise ValueError(f"Unsupported single-qubit gate in VietQPU Stage 0-2 HAL: '{op.name}'")

    return pulses


_ANGLE_EXPR_RE = re.compile(r"^[0-9eE.+\-*/()\spi]+$")


def _parse_qasm_angle(expr: str) -> float:
    cleaned = expr.strip()
    if not _ANGLE_EXPR_RE.match(cleaned):
        raise ValueError(f"Unsafe or unsupported QASM angle expression: '{expr}'")
    return float(eval(cleaned, {"__builtins__": {}}, {"pi": float(np.pi)}))


def parse_openqasm_1q(qasm_source: str) -> list[GateOp]:
    """Parse a clean single-qubit OpenQASM 2.0/3.0 subset into GateOp objects."""
    ops: list[GateOp] = []
    for raw_line in qasm_source.splitlines():
        line = raw_line.split("//", 1)[0].strip()
        if not line or line.startswith(("OPENQASM", "include", "qreg", "creg", "qubit", "bit")):
            continue
        if line.endswith(";"):
            line = line[:-1].strip()
        if line.startswith("measure") or "= measure " in line:
            ops.append(GateOp(name="measure"))
            continue
        match_param = re.match(r"^([a-zA-Z]+)\(([^)]+)\)\s+\S+$", line)
        if match_param:
            gname, expr = match_param.group(1).lower(), match_param.group(2)
            val = _parse_qasm_angle(expr)
            if gname == "delay":
                ops.append(GateOp(name="delay", duration_us=val))
            else:
                ops.append(GateOp(name=gname, angle_rad=val))
            continue
        match_plain = re.match(r"^([a-zA-Z]+)\s+\S+$", line)
        if match_plain:
            ops.append(GateOp(name=match_plain.group(1).lower()))
            continue
        raise ValueError(f"Cannot parse OpenQASM statement: '{raw_line}'")
    return ops


class VietQPUHAL:
    """Unified Cloud/OS Hardware Abstraction Interface for VietQPU."""

    def __init__(
        self,
        driver: QPUDriver | None = None,
        calibration: HardwareCalibration | None = None,
    ) -> None:
        self.driver: QPUDriver = driver if driver is not None else DigitalTwinDriver()
        self.calibration = calibration if calibration is not None else HardwareCalibration()

    def run_qasm(
        self,
        qasm_source: str,
        shots: int = 2048,
        quantize_to_tick: bool = True,
        seed: int | None = None,
    ) -> dict[str, Any]:
        """Compile and execute a single-qubit OpenQASM program via the configured backend."""
        ops = parse_openqasm_1q(qasm_source)
        pulses = compile_gates_to_pulses(ops, self.calibration, quantize_to_tick=quantize_to_tick)
        result = self.driver.execute_pulses(pulses, shots=shots, seed=seed)
        total_mw_ns = sum(p.duration_us * 1000.0 for p in pulses)
        return {
            "schema_version": "vietqpu-hal-v0.1",
            "hardware_executed": bool(result["hardware_executed"]),
            "backend_name": str(result["backend_name"]),
            "calibration": asdict(self.calibration),
            "compiled_pulses": [asdict(p) for p in pulses],
            "total_mw_duration_ns": float(total_mw_ns),
            "execution": result,
        }
