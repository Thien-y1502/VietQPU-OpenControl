"""VietQPU Deterministic Pulse Sequencer Firmware (RP2040 / Raspberry Pi Pico).

Designed to run on MicroPython (RP2040 @ 125 MHz -> 8.0 ns hardware PIO clock tick)
with a pure-Python host-side timing validator so pulse schedules and safety
interlocks can be verified offline in Stage 0 before flashing physical hardware.

Pin Map (VietQPU-Core v0.1 / v1.0):
    GP2  : LASER_MOD_TTL  (active HIGH -> 520 nm diode fast current shunt driver)
    GP3  : MW_SW_TTL      (active HIGH -> HMC241 RF switch ON)
    GP4  : LOCKIN_REF_OUT (337 Hz reference square wave for PC/ADC lock-in)
    GP5  : ADC_GATE_TTL   (boxcar/ADC readout window strobe)
    GP6  : LID_INTERLOCK  (input pull-up; LOW = lid closed & safe; HIGH = OPEN -> CUT LASER!)
    GP17 : ADF4351_LE     (SPI latch enable)
    GP18 : ADF4351_CLK    (SPI SCK)
    GP19 : ADF4351_DATA   (SPI MOSI)
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Sequence

RP2040_SYS_CLOCK_HZ: int = 125_000_000
PIO_TICK_NS: float = 1e9 / RP2040_SYS_CLOCK_HZ  # Exactly 8.0 ns per PIO clock cycle


@dataclass(frozen=True)
class HardwarePulseFrame:
    """Single deterministic hardware output state for RP2040 PIO state machine."""

    laser_on: bool
    mw_on: bool
    lockin_ref: bool
    adc_gate: bool
    duration_ns: float

    def to_pio_words(self, tick_ns: float = PIO_TICK_NS) -> tuple[int, int]:
        """Convert frame into (4-bit pin mask, integer PIO delay ticks >= 1)."""
        if self.duration_ns <= 0.0:
            raise ValueError("HardwarePulseFrame duration_ns must be > 0.")
        ticks = int(round(self.duration_ns / tick_ns))
        if ticks < 1:
            raise ValueError(
                f"Requested duration {self.duration_ns:.2f} ns is shorter than 1 PIO tick ({tick_ns:.2f} ns)."
            )
        pin_mask = (
            (1 if self.laser_on else 0)
            | ((1 if self.mw_on else 0) << 1)
            | ((1 if self.lockin_ref else 0) << 2)
            | ((1 if self.adc_gate else 0) << 3)
        )
        return pin_mask, ticks


def build_lockin_rabi_sequence(
    mw_pulse_ns: float,
    init_laser_ns: float = 3000.0,
    settle_ns: float = 500.0,
    readout_ns: float = 500.0,
    lid_closed: bool = True,
) -> list[HardwarePulseFrame]:
    """Generate a differential MW-ON / MW-OFF Rabi pulse pair for Lock-In readout.

    Fail-closed Class 3B Laser Safety: raises PermissionError if ``lid_closed`` is False.
    """
    if not lid_closed:
        raise PermissionError(
            "LASER SAFETY INTERLOCK TRIPPED: Lid is open. Refusing to arm laser pulse sequence."
        )
    if mw_pulse_ns < 0.0:
        raise ValueError("mw_pulse_ns must be non-negative.")

    frames: list[HardwarePulseFrame] = []
    # Half-cycle A (lockin_ref=True): MW ON sequence
    frames.append(HardwarePulseFrame(True, False, True, False, init_laser_ns))
    frames.append(HardwarePulseFrame(False, False, True, False, settle_ns))
    if mw_pulse_ns >= PIO_TICK_NS:
        frames.append(HardwarePulseFrame(False, True, True, False, mw_pulse_ns))
    frames.append(HardwarePulseFrame(True, False, True, True, readout_ns))

    # Half-cycle B (lockin_ref=False): Identical optical timing with MW OFF (differential reference)
    frames.append(HardwarePulseFrame(True, False, False, False, init_laser_ns))
    frames.append(HardwarePulseFrame(False, False, False, False, settle_ns))
    if mw_pulse_ns >= PIO_TICK_NS:
        frames.append(HardwarePulseFrame(False, False, False, False, mw_pulse_ns))
    frames.append(HardwarePulseFrame(True, False, False, True, readout_ns))
    return frames


def compile_pio_program_words(frames: Sequence[HardwarePulseFrame]) -> list[dict[str, int]]:
    """Serialize pulse frames into FIFO-ready (pin_mask, delay_ticks) commands."""
    compiled: list[dict[str, int]] = []
    for frame in frames:
        mask, ticks = frame.to_pio_words(PIO_TICK_NS)
        compiled.append({"pin_mask": mask, "delay_ticks": ticks})
    return compiled


# ---------------------------------------------------------------------------
# MicroPython On-Target Entrypoint (runs directly on physical Raspberry Pi Pico)
# ---------------------------------------------------------------------------
try:
    import machine  # type: ignore
    import rp2      # type: ignore
    import sys

    @rp2.asm_pio(out_init=(rp2.PIO.OUT_LOW,) * 4, out_shiftdir=rp2.PIO.SHIFT_RIGHT)
    def _vietqpu_pulse_sm():
        # Protocol per frame pushed to TX FIFO:
        #   word 0: 4-bit pin mask (GP2..GP5)
        #   word 1: (delay_ticks - 3) overhead-compensated cycle count
        wrap_target()
        pull(block)
        out(pins, 4)
        pull(block)
        mov(x, osr)
        label("delay_loop")
        jmp(x_dec, "delay_loop")
        wrap()

    def run_pico_serial_daemon() -> None:
        """USB-Serial command loop on physical RP2040 hardware."""
        interlock_pin = machine.Pin(6, machine.Pin.IN, machine.Pin.PULL_UP)
        sm = rp2.StateMachine(0, _vietqpu_pulse_sm, freq=RP2040_SYS_CLOCK_HZ, out_base=machine.Pin(2))
        sm.active(1)

        while True:
            line = sys.stdin.readline()
            if not line:
                continue
            try:
                req = json.loads(line)
                cmd = req.get("cmd", "")
                lid_closed = interlock_pin.value() == 0
                if cmd == "PING":
                    resp = {"ok": True, "device": "VietQPU-RP2040-PIO", "tick_ns": PIO_TICK_NS}
                elif cmd == "SAFETY_CHECK":
                    resp = {"ok": True, "lid_closed": lid_closed}
                elif cmd == "RUN_RABI_FRAME":
                    frames = build_lockin_rabi_sequence(
                        mw_pulse_ns=float(req["mw_pulse_ns"]),
                        lid_closed=lid_closed,
                    )
                    words = compile_pio_program_words(frames)
                    for item in words:
                        sm.put(item["pin_mask"])
                        sm.put(max(0, item["delay_ticks"] - 3))
                    resp = {"ok": True, "frames_queued": len(words)}
                else:
                    resp = {"ok": False, "error": f"Unknown command: {cmd}"}
            except Exception as exc:
                # Fail-safe: force all laser/MW outputs LOW on any error
                sm.put(0)
                sm.put(1)
                resp = {"ok": False, "error": str(exc)}
            sys.stdout.write(json.dumps(resp) + "\n")

except ImportError:
    # Running on host PC (Stage 0 offline verification) — MicroPython modules unavailable.
    pass
