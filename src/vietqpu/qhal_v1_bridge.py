"""Open ``qosys.qhal.v1`` Protocol Adapter for VietQPU (Zero Cross-Import Boundary).

Implements the standard open QHAL v1 lifecycle (``manifest``, ``submit``, ``poll``,
``cancel``, ``release``) with strict ``CONTROLLER_MONOTONIC`` clock separation,
fail-closed ``STALE_MANIFEST`` / hash checks, and OpenQASM 3.0 subset lowering.

Enables clean plug-in interoperation with external Quantum Operating Systems,
OpenQASM 3.0 compilers, and Zero-Trust attestation proxies without any direct
source coupling or IP contamination.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import time
import uuid
from typing import Any

from .nv_physics_twin import NVParameters
from .qpu_hal import DigitalTwinDriver, HardwareCalibration, VietQPUHAL


@dataclass
class QHALJobRecord:
    job_id: str
    status: str
    submitted_host_ns: int
    submitted_ctrl_ns: int
    result: dict[str, Any] | None = None
    reason: str | None = None


class VietQPUQHALv1Adapter:
    """Standards-compliant ``qosys.qhal.v1`` driver adapter for VietQPU."""

    ABI_VERSION: str = "qosys.qhal.v1"
    EXEC_CONTRACT: str = "qosys.exec.v1"

    def __init__(
        self,
        backend_id: str = "vietqpu.nv.v02.emu",
        calibration: HardwareCalibration | None = None,
        params: NVParameters | None = None,
        calibration_ttl_s: float = 1800.0,
    ) -> None:
        self.backend_id = backend_id
        self.backend_version = "0.2.0"
        self.hal = VietQPUHAL(
            driver=DigitalTwinDriver(params=params),
            calibration=calibration,
        )
        self._manifest_gen = 1
        self._ctrl_epoch_ns = 1_000_000_000  # Independent CONTROLLER_MONOTONIC domain
        self._health_ok = True
        self._firmware_hash = hashlib.sha256(b"vietqpu-rp2040-pio-v0.2").hexdigest()
        self._config_hash = hashlib.sha256(
            json.dumps(self.hal.calibration.__dict__, sort_keys=True).encode("utf-8")
        ).hexdigest()
        self._calibration_id = f"cal-nv300k-{int(time.time())}"
        self._calibration_valid_until = time.time() + calibration_ttl_s
        self._jobs: dict[str, QHALJobRecord] = {}

    def _next_ctrl_tick_ns(self, advance_ns: int = 50_000) -> int:
        if advance_ns <= 0:
            raise ValueError("CONTROLLER_MONOTONIC clock cannot regress.")
        self._ctrl_epoch_ns += advance_ns
        return self._ctrl_epoch_ns

    def set_calibration_expiry(self, unix_timestamp_s: float) -> None:
        """Adjust calibration validity window (used for drift recalibration & fail-closed tests)."""
        self._calibration_valid_until = float(unix_timestamp_s)
        self._manifest_gen += 1

    def set_health(self, ok: bool) -> None:
        self._health_ok = bool(ok)

    def manifest(self) -> dict[str, Any]:
        """Return ``qosys.qhal.v1`` compliant device manifest."""
        return {
            "abi": self.ABI_VERSION,
            "exec_contract": self.EXEC_CONTRACT,
            "backend_id": self.backend_id,
            "backend_version": self.backend_version,
            "claimed_evidence_class": "CONTROLLER_EMULATION",
            "evidence_source": "CONTROLLER_EMULATION_TRACE",
            "claimed_physical_qpu": False,
            "physical_qpu_executed": False,
            "manifest_generation": self._manifest_gen,
            "max_qubits": 1,
            "operations": ["H", "X", "Y", "Z", "RX", "RY", "RZ", "MEASURE_ALL"],
            "mid_circuit_measurement": False,
            "clock_domain": "CONTROLLER_MONOTONIC",
            "controller_time_ns": self._next_ctrl_tick_ns(1_000),
            "calibration_id": self._calibration_id,
            "calibration_valid_until": self._calibration_valid_until,
            "controller_firmware_hash": self._firmware_hash,
            "configuration_hash": self._config_hash,
            "health": "NOMINAL" if self._health_ok else "DEGRADED",
            "observables_supported": ["I", "X", "Y", "Z"],
        }

    def submit(
        self,
        qasm_source: str,
        shots: int = 1024,
        expected_firmware_hash: str | None = None,
        expected_config_hash: str | None = None,
        seed: int | None = None,
    ) -> dict[str, Any]:
        """Submit OpenQASM 2.0/3.0 single-qubit program with fail-closed pre-execution checks."""
        host_now_ns = time.monotonic_ns()
        ctrl_now_ns = self._next_ctrl_tick_ns(10_000)
        job_id = f"vq_{uuid.uuid4().hex[:12]}"

        # Fail-closed Check 1: Health gate
        if not self._health_ok:
            rec = QHALJobRecord(job_id, "REJECTED", host_now_ns, ctrl_now_ns, reason="CONTROLLER_DEGRADED")
            self._jobs[job_id] = rec
            return {"job_id": job_id, "status": "REJECTED", "reason": "CONTROLLER_DEGRADED", "counts": {}, "physical_qpu_executed": False}

        # Fail-closed Check 2: Stale calibration manifest gate
        if time.time() > self._calibration_valid_until:
            rec = QHALJobRecord(job_id, "REJECTED", host_now_ns, ctrl_now_ns, reason="STALE_MANIFEST")
            self._jobs[job_id] = rec
            return {"job_id": job_id, "status": "REJECTED", "reason": "STALE_MANIFEST", "counts": {}, "physical_qpu_executed": False}

        # Fail-closed Check 3: Firmware / configuration hash integrity
        if expected_firmware_hash is not None and expected_firmware_hash != self._firmware_hash:
            rec = QHALJobRecord(job_id, "REJECTED", host_now_ns, ctrl_now_ns, reason="FIRMWARE_HASH_MISMATCH")
            self._jobs[job_id] = rec
            return {"job_id": job_id, "status": "REJECTED", "reason": "FIRMWARE_HASH_MISMATCH", "counts": {}, "physical_qpu_executed": False}
        if expected_config_hash is not None and expected_config_hash != self._config_hash:
            rec = QHALJobRecord(job_id, "REJECTED", host_now_ns, ctrl_now_ns, reason="CONFIG_HASH_MISMATCH")
            self._jobs[job_id] = rec
            return {"job_id": job_id, "status": "REJECTED", "reason": "CONFIG_HASH_MISMATCH", "counts": {}, "physical_qpu_executed": False}

        # Execute via VietQPUHAL (strictly tagged physical_qpu_executed=False in emulation mode)
        hal_out = self.hal.run_qasm(qasm_source, shots=shots, seed=seed)
        done_ctrl_ns = self._next_ctrl_tick_ns(int(max(1000.0, hal_out["total_mw_duration_ns"] * shots)))
        req_sha = hashlib.sha256(qasm_source.encode("utf-8")).hexdigest()
        counts = hal_out["execution"]["counts"]
        counts_sha = hashlib.sha256(json.dumps(counts, sort_keys=True).encode("utf-8")).hexdigest()

        result_payload = {
            "abi": self.ABI_VERSION,
            "job_id": job_id,
            "status": "COMPLETED",
            "backend_id": self.backend_id,
            "calibration_id": self._calibration_id,
            "claimed_evidence_class": "CONTROLLER_EMULATION",
            "evidence_source": "CONTROLLER_EMULATION_TRACE",
            "physical_qpu_executed": False,
            "hardware_executed": False,
            "service_clock_domain": "HOST_MONOTONIC",
            "device_clock_domain": "CONTROLLER_MONOTONIC",
            "submitted_host_ns": host_now_ns,
            "submitted_ctrl_ns": ctrl_now_ns,
            "completed_ctrl_ns": done_ctrl_ns,
            "measured_latency_ns": done_ctrl_ns - ctrl_now_ns,
            "request_sha256": req_sha,
            "counts_sha256": counts_sha,
            "counts": counts,
            "p0_exact": hal_out["execution"]["p0_exact"],
            "total_mw_duration_ns": hal_out["total_mw_duration_ns"],
        }
        self._jobs[job_id] = QHALJobRecord(job_id, "COMPLETED", host_now_ns, ctrl_now_ns, result=result_payload)
        return result_payload

    def poll(self, job_id: str) -> dict[str, Any]:
        if job_id not in self._jobs:
            raise KeyError(f"Unknown QHAL job_id: {job_id}")
        rec = self._jobs[job_id]
        if rec.result is not None:
            return rec.result
        return {"job_id": rec.job_id, "status": rec.status, "reason": rec.reason, "physical_qpu_executed": False}

    def cancel(self, job_id: str) -> dict[str, Any]:
        if job_id not in self._jobs:
            raise KeyError(f"Unknown QHAL job_id: {job_id}")
        rec = self._jobs[job_id]
        if rec.status not in ("COMPLETED", "REJECTED"):
            rec.status = "CANCELLED"
        return {"job_id": job_id, "status": rec.status, "physical_qpu_executed": False}

    def release(self, job_id: str) -> dict[str, Any]:
        if job_id not in self._jobs:
            raise KeyError(f"Unknown QHAL job_id: {job_id}")
        self._jobs.pop(job_id)
        return {"job_id": job_id, "released": True}
