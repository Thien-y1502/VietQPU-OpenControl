# VietQPU-OpenControl — System Architecture & Physical Design

**Platform:** Room-Temperature (300 K) Solid-State Nitrogen-Vacancy ($\text{NV}^-$) Diamond QPU & Quantum Magnetometer  
**Manufacturing Model:** Modular Fabless Open Hardware (PCBA + CNC/SLA Enclosure + RF Acceptance Verification)

---

## 1. Physical Qubit Core ($^3A_2$ Spin-1 Ground-State Triplet)

The negatively charged $\text{NV}^-$ defect in synthetic diamond forms an $S = 1$ electron spin triplet ($m_s \in \{+1, 0, -1\}$) governed by the exact static and microwave-driven ground-state Hamiltonian:

$$
\frac{H(t)}{h} = D(T) S_z^2 + E(S_x^2 - S_y^2) + \gamma_{\text{NV}} \mathbf{B} \cdot \mathbf{S} + \Omega_R(t)\cos(\omega_{\text{mw}} t + \phi)\,S_x
$$

- **Zero-field splitting:** $D(300\text{ K}) = 2.870\text{ GHz}$ ($\mathrm{d}D/\mathrm{d}T = -74.2\text{ kHz/K}$).
- **Electron gyromagnetic ratio:** $\gamma_{\text{NV}} = g_{\text{NV}} \mu_B / h \approx 2.8032\text{ MHz/G}$ ($g_{\text{NV}} = 2.0028$).
- **Zeeman qubit isolation:** Applying an axial bias field $B_\parallel \approx 25\text{–}100\text{ G}$ along a diamond $\langle 111 \rangle$ axis splits $|m_s = \pm 1\rangle$ cleanly ($f_\pm = D \pm \sqrt{(\gamma_{\text{NV}} B_\parallel)^2 + E^2}$), isolating the addressable two-level qubit $\{|0\rangle \equiv |m_s = 0\rangle,\; |1\rangle \equiv |m_s = -1\rangle\}$.
- **Optical initialization & readout:** Off-resonant 520 nm excitation optically polarizes the spin into $|m_s = 0\rangle$ (~80–90% at 300 K) via spin-dependent intersystem crossing, while red phonon-sideband fluorescence (637–800 nm) exhibits 1–10% (ensemble) to 20–30% (single-NV) state-dependent contrast.

---

## 2. Five-Layer Modular Stack

1. **Layer 1 — Physical Quantum Core (`hardware/cad/`, `hardware/pcb/`):** Light-tight optical & microwave enclosure (`120 x 90 x 55 mm`, Class 3B lid safety interlock), synthetic NV diamond positioned inside a 1.9 mm ID 50-Ohm Omega-loop PCB antenna (with a 4×4 mm bottom ground keepout window to prevent $B_1$ image-current cancellation), RG645 long-pass optical filter, and 1-axis NdFeB bias magnet.
2. **Layer 2 — Microwave & Photodetection Frontend:** `ADF4351`/`MAX2870` RF synthesizer (2.60–3.15 GHz), fast absorptive RF switch (`HMC241`, $<10\text{ ns}$), IQ modulator + 1–2 W PA (Stage 2), direct-modulated 520 nm diode laser driver, and `BPW34` + `OPA350UA`/`OPA380AID` single-supply low-noise TIA (`VietQPU-G1-PhotoTIA-v0.1`).
3. **Layer 3 — Real-Time Pulse Control & Software Lock-In (`firmware/rp2040_pio/`, `src/vietqpu/lockin_dsp.py`):** Deterministic 8 ns hardware pulse sequencing via Raspberry Pi Pico (`RP2040` PIO @ 125 MHz) and integer-cycle dual-phase software Lock-In demodulation at 337 Hz (rejecting 50/100 Hz room AC hum to recover weak 1–2% contrast at $>25\text{ dB}$ SNR).
4. **Layer 4 — Open Hardware Abstraction Layer (`src/vietqpu/qpu_hal.py`):** Compiles standard single-qubit OpenQASM circuits (`rx`, `ry`, `rz`, `x`, `y`, `z`, `h`, `sx`, `delay`, `measure`) into microwave pulse schedules with zero-duration **Virtual-Z** carrier-phase frame updates. Strictly tags every output `"hardware_executed": true/false`.
5. **Layer 5 — External Applications, Cloud & Quantum OS Clients:** Connects cleanly through `QPU-HAL` JSON/OpenQASM interfaces without coupling external software stacks to hardware internals.

---

## 3. Four-Stage Verification Roadmap

| Stage | Target Hardware Milestone | Falsifiable Physical GO Criterion |
| :---: | :--- | :--- |
| **Stage 0** | Exact Digital Twin, Lock-In DSP, RP2040 PIO Firmware, `QPU-HAL`, CAD & Gerbers | 100% automated `pytest` physics & Gerber DRC suite pass (`hardware_executed=false`) |
| **Stage 1** | Tabletop CW-ODMR Module (`VietQPU-Core v0.1`) | Live physical fluorescence dip at $2.870 \pm 0.005\text{ GHz}$ ($\text{SNR} \ge 10$) + linear Zeeman splitting |
| **Stage 2** | Pulsed 1-Qubit Programmable QPU & Cloud API | Physical Rabi ($\ge 3$ cycles), Ramsey ($T_2^*$), Hahn Echo ($T_2 > 5\,T_2^*$), live OpenQASM gate execution |
| **Stage 3** | Single-NV Confocal + SPAD 2–5 Qubit Entangled Register | Single-NV antibunching $g^{(2)}(0) < 0.5$, electron–nuclear CNOT, Bell-state tomography ($F > 0.80$) |
| **Stage 4** | 10–30 Qubit Multi-Node Room-Temperature Cluster | Coupled nuclear-spin register & coordinated multi-node QPU cluster over open Cloud/OS stack |
