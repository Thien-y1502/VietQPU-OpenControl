# VinQPU-OpenControl — Open-Architecture Room-Temperature Diamond NV-Center QPU

[![License](https://img.shields.io/badge/License-Apache--2.0%20%2F%20CERN--OHL--P-blue.svg)](LICENSE)
[![Physics](https://img.shields.io/badge/Physics-Room--Temp%20300K%20NV%20Diamond-0072B2.svg)](#why-vinqpu)
[![Status](https://img.shields.io/badge/Stage%200%20v0.2-Verified%20(15%2F15%20Tests%20PASS)-009E73.svg)](#quickstart-stage-0-verification)

> **Mission:** Engineer a genuinely physical, open-control, room-temperature **Nitrogen-Vacancy ($\text{NV}^-$) diamond quantum processor and quantum magnetometer** using a modular fabless hardware pipeline — starting from a sub-\$1,000 CW-ODMR tabletop enclosure (Stage 1) and scaling systematically to a **programmable 1-qubit pulsed Cloud QPU (Stage 2)**, **2–5 qubit single-NV entangled QPU (Stage 3)**, and **10–30 qubit multi-node room-temperature clusters (Stage 4)**.

---

## System Architecture (Fabless 300 K Diamond NV-Center Stack)

![VinQPU Fabless Room-Temperature Diamond NV-Center Architecture](outputs/fig2_vinqpu_architecture_schematic.png)

## Stage 0 Digital Twin & Lock-In DSP Verification

*(Strict scientific provenance: all Stage 0 simulation datasets and plots carry `"hardware_executed": false` until physical measurements from Stage 1 hardware are acquired.)*

![VinQPU Stage 0 Exact NV-Center Digital Twin & Lock-In Verification](outputs/fig1_vinqpu_stage0_physics_twin.png)

---

## Why VinQPU? (Real Quantum Physics, Zero Cryogenics)

Unlike classical microcontroller "quantum simulators" or multi-million-dollar 15 mK dilution refrigerators, **VinQPU** manipulates **real electron and nuclear spins inside synthetic diamond at ambient room temperature (300 K) and atmospheric pressure**:

1. **Physical Qubit Core:** Ground-state spin triplet ($S=1$, $m_s \in \{0, \pm 1\}$) of negatively charged $\text{NV}^-$ defects in diamond ($D = 2.870\text{ GHz}$, $\gamma_{\text{NV}} = 2.8032\text{ MHz/G}$).
2. **AOM-Free Optical Initialization & Readout:** Direct-modulated 520 nm semiconductor laser diode polarizes the electron spin into $|m_s=0\rangle$ (~80–90% at 300 K) and reads spin-dependent red fluorescence (637–800 nm) — replacing a \$2,000 Acousto-Optic Modulator in Stages 1–2.
3. **Lock-In Averaged Pulsed Readout:** Alternates microwave-on / microwave-off nanosecond pulse trains at 337 Hz so a **\$3 silicon photodiode (`BPW34`) + low-noise TIA + 24-bit software Lock-In DSP** recovers 2% quantum contrast buried under heavy 50/100 Hz mains hum to **28.5 dB SNR** — replacing a \$15,000 GHz digitizer.
4. **Deterministic 8 ns Pulse Control & Open `QPU-HAL`:** Raspberry Pi Pico (`RP2040` PIO @ 125 MHz) with hardware lid-interlock safety drives the microwave/optical timing, decoupled cleanly via an OpenQASM-to-Pulse abstraction layer (`qpu_hal.py`) supporting zero-duration **Virtual-Z** frame updates.

---

## Repository Structure

```text
VinQPU-OpenControl/
├── LICENSE                                      # Apache-2.0 (software) + CERN-OHL-P v2 (hardware)
├── README.md                                    # Project overview, visuals & quickstart
├── requirements.txt                             # Reproducible Python dependencies
├── docs/
│   ├── ARCHITECTURE.md                          # System architecture, physics & 4-stage roadmap
│   └── STAGE1_HARDWARE_SPEC_AND_ATP.md          # Stage 1 BOM, 7-gate Acceptance Test Plan & Laser Safety
├── src/vinqpu/
│   ├── constants.py                             # Verified NV-center & CODATA physical constants
│   ├── nv_physics_twin.py                       # Exact 3D Spin-1 Hamiltonian + 4x4 Liouvillian expm solver
│   ├── lockin_dsp.py                            # Dual-phase software Lock-In amplifier & SNR estimator
│   └── qpu_hal.py                               # OpenQASM-to-Pulse compiler (Virtual-Z) & Cloud/OS HAL
├── firmware/rp2040_pio/
│   └── pulse_sequencer.py                       # Deterministic RP2040 PIO (8 ns tick) + lid interlock safety
├── hardware/
│   ├── cad/
│   │   ├── vinqpu_g1_enclosure.py               # Parametric OpenSCAD generator + 50-Ohm solver
│   │   ├── vinqpu_g1_enclosure.scad             # Light-tight Stage 1 optical box (120 x 90 x 55 mm)
│   │   └── omega_antenna_pcb_spec.json          # Calculated 50.00-Ohm microstrip & Omega-loop spec
│   └── pcb/
│       ├── generate_stage1_gerbers.py           # Spec-compliant RS-274X Gerber + Excellon generator
│       ├── VinQPU_G1_OmegaAntenna_v0.1_Gerber.zip # Ready-to-fab 2.87 GHz 50-Ohm Omega Antenna PCB
│       ├── VinQPU_G1_PhotoTIA_v0.1_Gerber.zip   # Ready-to-fab BPW34 + OPA341 Guard-Ring TIA PCB
│       ├── VinQPU_G1_PhotoTIA_v0.1_BOM.csv      # SMT PCBA Bill of Materials (MPN + LCSC parts)
│       ├── VinQPU_G1_PhotoTIA_v0.1_CPL.csv      # SMT Pick-and-Place Centroid coordinates
│       └── stage1_pcb_fabrication_preview.png   # Verified 2-layer copper/drill inspection render
├── scripts/
│   └── run_stage0_verification.py               # Reproduces all Stage 0 benchmarks & publication figures
├── tests/
│   └── test_vinqpu_stage0.py                    # Physics-invariant, Gerber-integrity & fail-closed tests
└── outputs/                                     # Vector PDF + 300-DPI PNG figures & JSON telemetry
```

---

## Ready-to-Fabricate Stage 1 v0.2 Hardware (4L 1.6 mm 50 Ω PCB + 90° Optics + Bode-Verified TIA)

**v0.2 Zero-Defect Upgrade:** Eliminates straight-through green-laser autofluorescence via a **90° orthogonal collection enclosure + conical Beam Dump + Dielectric LP650 (OD6)**, upgrades the microwave antenna to a **standard 1.6 mm 4-layer stackup (`0.375 mm` 50 Ω feed matching standard 1.6 mm edge-launch SMAs)**, verifies `OPA350UA`/`OPA380AID` TIA **Bode Phase Margin ≥ 65°** across `C_D = 30–100 pF`, and exposes a native **`qosys.qhal.v1`** OpenQASM 3.0 protocol adapter (`src/vinqpu/qhal_v1_bridge.py`).

![VinQPU Stage 1 v0.2 4-Layer PCB & 90-Degree Optics Preview](hardware/pcb/stage1_v02_pcb_and_optics_preview.png)

![VinQPU Stage 1 PCB Fabrication Preview](hardware/pcb/stage1_pcb_fabrication_preview.png)

---

## Quickstart (Stage 0 Verification)

```bash
pip install -r requirements.txt
pytest tests/ -v
python scripts/run_stage0_verification.py
python hardware/pcb/generate_stage1_gerbers.py
```

*(On Windows with the Python launcher, replace `python` / `pytest` with `py` / `py -m pytest`.)*

---

## Roadmap

- [x] **Stage 0 (Dec 2026):** Exact Spin-1 + Liouvillian `expm` Digital Twin, Software Lock-In DSP, RP2040 PIO firmware, `QPU-HAL` OpenQASM compiler, parametric CAD enclosure, Stage 1 Gerber/BOM/CPL manufacturing packages, and 7-gate RF/optical Acceptance Test Plan (`ATP-G1`).
- [ ] **Stage 1 (Q1 2027):** Outsourced CW-ODMR Tabletop Box v0.1 — physical $2.870\text{ GHz}$ spin resonance dip & linear Zeeman splitting ($2.803\text{ MHz/G}$).
- [ ] **Stage 2 (Q2 2027):** Programmable 1-Qubit Pulsed NV-QPU (Rabi, Ramsey $T_2^*$, Hahn Echo $T_2$, $SU(2)$ gates via IQ mixer + OpenQASM Cloud API + 2-qubit ESLAC $e^-$–$^{14}\text{N}$).
- [ ] **Stage 3 (H2 2027):** Single-NV Confocal + SPAD 2–5 Qubit Entangled QPU & Q1 Experimental Publication.
- [ ] **Stage 4 (2028):** 10–30 Qubit Multi-Node Room-Temperature Cluster.
