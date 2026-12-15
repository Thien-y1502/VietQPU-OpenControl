# VietQPU-OpenControl — Open-Architecture Room-Temperature Diamond NV-Center QPU

[![License](https://img.shields.io/badge/License-Apache--2.0%20%2F%20CERN--OHL--P-blue.svg)](LICENSE)
[![Physics](https://img.shields.io/badge/Physics-Room--Temp%20300K%20NV%20Diamond-0072B2.svg)](#why-vietqpu)
[![Status](https://img.shields.io/badge/Stage%200%20v0.2.1-Verified%20(19%2F19%20Tests%20PASS)-009E73.svg)](#quickstart-stage-0-verification)

> **Mission:** Engineer a genuinely physical, open-control, room-temperature **Nitrogen-Vacancy ($\text{NV}^-$) diamond quantum processor and quantum magnetometer** using a modular fabless hardware pipeline — starting from a sub-\$1,000 CW-ODMR tabletop enclosure (Stage 1) and scaling systematically to a **programmable 1-qubit pulsed Cloud QPU (Stage 2)**, **2–5 qubit single-NV entangled QPU (Stage 3)**, and **10–30 qubit multi-node room-temperature clusters (Stage 4)**.

---

## System Architecture (Fabless 300 K Diamond NV-Center Stack)

![VietQPU Fabless Room-Temperature Diamond NV-Center Architecture](outputs/fig2_vietqpu_architecture_schematic.png)

## Stage 0 Digital Twin & Lock-In DSP Verification

*(Strict scientific provenance: all Stage 0 simulation datasets and plots carry `"hardware_executed": false` until physical measurements from Stage 1 hardware are acquired.)*

![VietQPU Stage 0 Exact NV-Center Digital Twin & Lock-In Verification](outputs/fig1_vietqpu_stage0_physics_twin.png)

---

## Why VietQPU? (Real Quantum Physics, Zero Cryogenics)

Unlike classical microcontroller "quantum simulators" or multi-million-dollar 15 mK dilution refrigerators, **VietQPU** manipulates **real electron and nuclear spins inside synthetic diamond at ambient room temperature (300 K) and atmospheric pressure**:

1. **Physical Qubit Core:** Ground-state spin triplet ($S=1$, $m_s \in \{0, \pm 1\}$) of negatively charged $\text{NV}^-$ defects in diamond ($D = 2.870\text{ GHz}$, $\gamma_{\text{NV}} = 2.8032\text{ MHz/G}$).
2. **AOM-Free Optical Initialization & Readout:** Direct-modulated 520 nm semiconductor laser diode polarizes the electron spin into $|m_s=0\rangle$ (~80–90% at 300 K) and reads spin-dependent red fluorescence (637–800 nm) — replacing a \$2,000 Acousto-Optic Modulator in Stages 1–2.
3. **Lock-In Averaged Pulsed Readout:** Alternates microwave-on / microwave-off nanosecond pulse trains at 337 Hz so a **\$3 silicon photodiode (`BPW34`) + low-noise TIA + 24-bit software Lock-In DSP** recovers 2% quantum contrast buried under heavy 50/100 Hz mains hum to **28.5 dB SNR** — replacing a \$15,000 GHz digitizer.
4. **Deterministic 8 ns Pulse Control & Open `QPU-HAL`:** Raspberry Pi Pico (`RP2040` PIO @ 125 MHz) with hardware lid-interlock safety drives the microwave/optical timing, decoupled cleanly via an OpenQASM-to-Pulse abstraction layer (`qpu_hal.py`) supporting zero-duration **Virtual-Z** frame updates.

---

## Repository Structure

```text
VietQPU-OpenControl/
├── LICENSE                                      # Apache-2.0 (software) + CERN-OHL-P v2 (hardware)
├── README.md                                    # Project overview, visuals & quickstart
├── requirements.txt                             # Reproducible Python dependencies
├── docs/
│   ├── ARCHITECTURE.md                                      # System architecture, physics & 4-stage roadmap
│   ├── STAGE1_HARDWARE_SPEC_AND_ATP.md                      # Stage 1 v0.2.1 BOM, 8-gate ATP & Laser Safety
│   └── VIETQPU_V021_VENDOR_HANDOFF_AND_STAGE_BLUEPRINT.md    # Complete Zero-Rework Fab Spec, Math & Stage 1->4 FMEA
├── src/vietqpu/
│   ├── constants.py                                         # Verified NV-center & CODATA physical constants
│   ├── nv_physics_twin.py                                   # Exact 3D Spin-1 Hamiltonian + 4x4 Liouvillian expm solver
│   ├── lockin_dsp.py                                        # Dual-phase software Lock-In amplifier & SNR estimator
│   ├── qpu_hal.py                                           # OpenQASM-to-Pulse compiler (Virtual-Z) & Cloud/OS HAL
│   ├── qhal_v1_bridge.py                                    # Standards-compliant qosys.qhal.v1 OpenQASM 3.0 adapter
│   ├── tia_spice_verifier.py                                # 8-corner OPA350UA/OPA380AID Bode Phase Margin & noise solver
│   └── rf_em_verifier.py                                    # Exact Rosa loop inductance, 0603 Pi-Match S11 & OD8.87 optics
├── firmware/rp2040_pio/
│   └── pulse_sequencer.py                                   # Deterministic RP2040 PIO (8 ns tick) + lid interlock safety
├── hardware/
│   ├── cad/
│   │   ├── vietqpu_g1_enclosure_v021_epi_dichroic.scad       # v0.2.1 Epi-Dichroic box (136x124x62 mm, Stage 3 scalable)
│   │   └── vietqpu_v021_verified_engineering_spec.json       # Verified v0.2.1 Rosa/S11/OD8.87/coaxial alignment spec
│   └── pcb/
│       ├── generate_stage1_v021_zero_rework.py              # Reproduces v0.2.1 4L OSP Gerber, CAD, spec & proof figure
│       ├── VietQPU_G1_OmegaAntenna_v0.2.1_4L_PiMatch_OSP_Gerber.zip # 4L 1.6mm NON-MAGNETIC OSP + 0603 Pi-Match Gerber
│       ├── VietQPU_G1_PhotoTIA_v0.1_Gerber.zip               # Low-noise BPW34 + OPA350UA/OPA380AID Guard-Ring TIA PCB
│       ├── VietQPU_G1_PhotoTIA_v0.1_BOM.csv                  # SMT PCBA Bill of Materials (MPN + LCSC parts)
│       ├── VietQPU_G1_PhotoTIA_v0.1_CPL.csv                  # SMT Pick-and-Place Centroid coordinates
│       └── stage1_v021_zero_rework_verification.png         # Verified 4L Pi-Match PCB, VNA S11 & Epi-Dichroic proof
├── scripts/
│   └── run_stage0_verification.py                           # Reproduces all Stage 0 benchmarks & publication figures
├── tests/
│   ├── test_vietqpu_stage0.py                                # Physics-invariant, Gerber-integrity & fail-closed tests
│   ├── test_vietqpu_v02.py                                   # 8-corner TIA Bode stability, 4L RF & QHAL v1 tests
│   └── test_vietqpu_v021.py                                  # Rosa inductance, Pi-Match S11, OD8.87 & CAD coaxial tests
└── outputs/                                                 # Vector PDF + 300-DPI PNG figures & JSON telemetry
```

---

## Ready-to-Fabricate Stage 1 v0.2.1 Hardware ("Zero-Rework" Non-Magnetic 4L Pi-Match + Scalable Epi-Dichroic Optics)

**v0.2.1 Zero-Rework Manufacturing Freeze:**
- **Exact RF Impedance Match (`S11 = -33.2 dB @ 2.87 GHz`):** Catches the raw `-5.83 dB` Rosa loop mismatch ($L = 3.317\text{ nH}$, $X_L = +59.81\text{ }\Omega$) *before fabrication* and integrates a tunable **0603 Murata `GJM` Pi-Match** (`C_S = 0.82 pF`, `SRF = 7.61 GHz`) pulling $S_{11} \le -21.8\text{ dB}$ across the full `2.75–3.00 GHz` Zeeman sweep band on standard 4-layer `1.6 mm` FR4 (`0.375 mm` 50 $\Omega$ feed).
- **Strictly Non-Magnetic Finish:** Bans ferromagnetic ENIG Nickel plating near the diamond — specifies **OSP or Immersion Silver (ImAg)** + **Brass/Nylon M3** fasteners + **6061 Aluminum** chassis.
- **Planar Epi-Fluorescence Dichroic Optical Head (`OD 8.87`):** `567 nm LP` dichroic + `NA=0.65` normal-incidence aspheric lens + Rear Conical Beam Dump + Dielectric `LP650` OD6 (`99.85%` contrast retention, zero 45° PCB milling, exact coaxial datum `(x=65, z=32)`, external Brass M6 magnet screw `17 mm` clear of right SMA, and direct **Stage 3 Single-NV Confocal + SPAD** upgrade path!).
- **4-Bench Isolated Bring-Up (`ATP-01`–`ATP-08`):** Aligns optics first on a **$1 synthetic Ruby (`694.3 nm`) chip** (`Stage 1A`) before dropping in the NV diamond (`Stage 1B`). See full vendor spec in [`docs/VIETQPU_V021_VENDOR_HANDOFF_AND_STAGE_BLUEPRINT.md`](docs/VIETQPU_V021_VENDOR_HANDOFF_AND_STAGE_BLUEPRINT.md).

![VietQPU Stage 1 v0.2.1 Zero-Rework Fabrication Proof](hardware/pcb/stage1_v021_zero_rework_verification.png)

![VietQPU Stage 1 PCB Fabrication Preview](hardware/pcb/stage1_pcb_fabrication_preview.png)

---

## Quickstart (Stage 0 Verification)

```bash
pip install -r requirements.txt
pytest tests/ -v
python scripts/run_stage0_verification.py
python hardware/pcb/generate_stage1_v021_zero_rework.py
```

*(On Windows with the Python launcher, replace `python` / `pytest` with `py` / `py -m pytest`.)*

---

## Roadmap

- [x] **Stage 0 (`v0.2.1`, Dec 2026):** Exact Spin-1 + Liouvillian `expm` Digital Twin, Software Lock-In DSP, RP2040 PIO firmware, `qosys.qhal.v1` OpenQASM 3.0 adapter, 8-corner Bode-verified TIA, Rosa-inductance 0603 Pi-Match non-magnetic OSP 4L Gerber, scalable Epi-Dichroic CAD (`136×124×62 mm`), `19/19` automated tests, and 8-gate RF/Ruby/NV Acceptance Test Plan (`ATP-01`–`ATP-08`).
- [ ] **Stage 1A → 1B (Q1 2027):** Outsourced CW-ODMR Tabletop Box `v0.2.1` — Stage 1A synthetic Ruby (`694.3 nm`) optical proof + VNA Pi-Match (`S11 <= -15 dB`) $\to$ Stage 1B physical `2.870 GHz` NV spin resonance & linear Zeeman splitting (`2.803 MHz/G`).
- [ ] **Stage 2 (Q2 2027):** Programmable 1-Qubit Pulsed NV-QPU (Rabi, Ramsey $T_2^*$, Hahn Echo $T_2$, $SU(2)$ gates via IQ mixer + OpenQASM Cloud API + 2-qubit ESLAC $e^-$–$^{14}\text{N}$).
- [ ] **Stage 3 (H2 2027):** Single-NV Confocal + SPAD 2–5 Qubit Entangled QPU & Q1 Experimental Publication.
- [ ] **Stage 4 (2028):** 10–30 Qubit Multi-Node Room-Temperature Cluster.
