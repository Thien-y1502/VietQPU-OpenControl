# VietQPU v0.2.1 — Zero-Rework Engineering Handoff, Multi-Stage FMEA & Fabrication Blueprint

**Hardware Release:** `VietQPU-v0.2.1-ZeroRework`  
**License:** CERN-OHL-P v2 (Hardware) / Apache-2.0 (Software & Control Stack)  
**Verification Status:** `19/19` automated physics, electromagnetic, Bode-stability, Gerber, CAD-alignment, and `qosys.qhal.v1` tests **PASS** (`hardware_executed: false` until physical Stage 1B diamond measurements are recorded).

---

## 1. Executive Summary: Why v0.2.1 Eliminates First-Build Rework

First-generation low-cost NV-center builds routinely fail on five hidden physics traps that never show up in idealized schematics. Every single trap has been mathematically modeled, simulated, and eliminated **before** releasing files to PCB, CNC, or RF contractors:

| # | Red-Team Failure Mode Found in Earlier Drafts | Exact Quantitative Root Cause | Verified `v0.2.1` Hardware Fix |
| :-: | :--- | :--- | :--- |
| **1** | **Unmatched 2.87 GHz Omega Loop (`ATP-04` FAIL)** | Rosa flat-strip inductance of $R=1.15\text{ mm}$, $w=0.40\text{ mm}$ loop is $L = 3.317\text{ nH}$ ($X_L = +59.81\text{ }\Omega$ at $2.870\text{ GHz}$), causing raw $S_{11} = -5.83\text{ dB}$ (`26.1%` reflected power — FAILS $-10\text{ dB}$ gate!). | Added **0603 High-Q RF Pi-Match (`C_S`, `C_P1`, `C_P2`)** right ahead of the loop on 4L `1.6 mm` FR4. Populating $C_S = 0.82\text{ pF}$ (Murata `GJM1885C1H`, $\text{ESL}=0.55\text{ nH}$, $\text{SRF}=7.61\text{ GHz}$) pulls $S_{11} = -33.23\text{ dB}$ at $2.870\text{ GHz}$ (`99.95%` coupled) and $\le -21.80\text{ dB}$ across $2.75\text{–}3.00\text{ GHz}$. |
| **2** | **Ferromagnetic ENIG Nickel Destroys Spin Coherence** | Standard ENIG PCB plating deposits $3\text{–}6\text{ }\mu\text{m}$ of ferromagnetic Nickel directly beneath the diamond, creating static stray magnetic gradients ($\Delta B$) that broaden ODMR lines and collapse Stage 2–3 $T_2^*$. | **STRICTLY BAN ENIG.** Specify **OSP** or **Immersion Silver (ImAg)** or **Lead-Free HASL** on `OmegaAntenna v0.2.1`, and **Non-Magnetic Brass or Nylon/PEEK M3** fasteners + **6061 Aluminum** chassis within `30 mm` of the diamond. |
| **3** | **Straight-Through Green Laser & Colored Glass Autofluorescence** | Straight-through 520 nm excitation onto a colored-glass `RG645` filter produces `>6.65 V` TIA saturation (rail-clipped at `5 V`), collapsing `5.0%` ODMR contrast to `0.69%`. | **Planar Epi-Fluorescence Dichroic Optical Head** (`567 nm LP` dichroic + `NA=0.65` normal-incidence lens + Rear Conical Beam Dump + **Dielectric `LP650` OD6** zero-autofluorescence filter): achieves **`OD 8.87`** green rejection, empty-holder TIA `0.5021 V`, NV signal `1.949 V`, and **`99.85%` contrast retention**. |
| **4** | **45° Angled PCB Milling & Mechanical SMA/Magnet Clash** | Tilted 45° PCB mounting complicates CNC tolerances and shrinks effective diamond aperture; placing the Zeeman magnet screw on the same `y=88` axis as the right SMA causes physical interference. | **Flat vertical `XZ` PCB mount** (`x = 43.0..83.0 mm`, `z = 16.65..46.65 mm`) aligns the shifted loop center `(u=22.0, v=15.35)` **exact to `0.00 mm`** onto optical axis `(x=65.0, z=32.0)`. External Brass M6 Zeeman lead screw sits at `y = 105.0 mm` (**`17.0 mm` clear** of the `y = 88.0 mm` SMA load and clear of the rear beam dump). |
| **5** | **Blind Debugging With Expensive Diamond Installed** | Debugging optics, RF, and TIA simultaneously with an NV diamond makes it impossible to distinguish optical misalignment from RF mismatch or diamond quality. | **Mandatory 4-Bench Isolation + Stage 1A Synthetic Ruby (`694.3 nm`, ~$1)**: align the entire `520 nm` $\to$ dichroic $\to$ lens $\to$ `LP650` $\to$ `PhotoTIA` optical path to `>1.5 V` red fluorescence on a $1 synthetic ruby chip *before* dropping in the NV diamond for Stage 1B! |

![VietQPU v0.2.1 Zero-Rework Fabrication Proof](../hardware/pcb/stage1_v021_zero_rework_verification.png)

---

## 2. Exact Mathematical & Electromagnetic Verification Ledger

All numerical specifications below are deterministically reproduced by `src/vietqpu/rf_em_verifier.py`, `src/vietqpu/tia_spice_verifier.py`, and `hardware/pcb/generate_stage1_v021_zero_rework.py` (`hardware/cad/vietqpu_v021_verified_engineering_spec.json`):

### 2.1 Spin-1 NV-Center Ground-State Hamiltonian (Exact)
$$H / h = D(T)\left(S_z^2 - \frac{2}{3}I\right) + E\left(S_x^2 - S_y^2\right) + \gamma_{\text{NV}}\,\mathbf{B}_0 \cdot \mathbf{S}$$
- Zero-field splitting at $300\text{ K}$: $D_0 = 2870.0\text{ MHz}$, thermal shift $\mathrm{d}D/\mathrm{d}T = -0.0742\text{ MHz/K}$.
- Gyromagnetic ratio: $\gamma_{\text{NV}} = g_{\text{NV}}\mu_B / h = 2.803168\text{ MHz/G}$ ($g_{\text{NV}} = 2.0028$).
- Linear axial Zeeman splitting for field component $B_\parallel$ along a $\langle 111 \rangle$ axis: $\Delta f = f_+ - f_- = 2\gamma_{\text{NV}} B_\parallel \approx 5.6063\text{ MHz/G}$.

### 2.2 Exact Rosa Loop Inductance & 0603 Pi-Match Synthesis
For a planar circular copper loop of mean radius $R = 1.15\text{ mm}$ (`1.90 mm` ID), trace width $w = 0.40\text{ mm}$, $1\text{ oz}$ copper thickness $t = 0.035\text{ mm}$, and ground-image reduction factor $\eta_{\text{gnd}} = 0.90$ above a `4.0 × 4.0 mm` L2–L4 keepout:
$$a_{\text{eff}} = 0.2235(w + t) = 0.09722\text{ mm}, \qquad L_{\text{loop}} = \eta_{\text{gnd}}\,\mu_0 R\left[\ln\left(\frac{8R}{a_{\text{eff}}}\right) - 2\right] = 3.317\text{ nH}$$
At $f_0 = 2.870\text{ GHz}$ ($\omega_0 = 2\pi f_0$):
- Unmatched inductive reactance: $X_L = \omega_0 L_{\text{loop}} = +59.81\text{ }\Omega$ $\implies$ $S_{11}(2.87\text{ GHz}) = -5.83\text{ dB}$ (**FAILS ATP-04**).
- Including `0603` high-Q capacitor equivalent series inductance $L_{\text{ESL}} = 0.55\text{ nH}$ ($L_{\text{tot}} = 3.867\text{ nH}$):
$$C_{S,\text{exact}} = \frac{1}{\omega_0^2 (L_{\text{loop}} + L_{\text{ESL}})} = 0.795\text{ pF}, \qquad f_{\text{SRF}} = \frac{1}{2\pi\sqrt{L_{\text{ESL}} C_S}} = 7.61\text{ GHz} \gg 2.87\text{ GHz}$$
- Populating standard E24 value **`C_S = 0.82 pF`** (Murata `GJM1885C1HR82BB01D`):
  - $S_{11}(2.870\text{ GHz}) = \mathbf{-33.23\text{ dB}}$ (`99.95%` power delivered);
  - Worst-case $S_{11}$ across the full `2.75–3.00 GHz` Zeeman sweep band: **$-21.80\text{ dB}$** (`>99.3%` power delivered, huge margin over `-10 dB` ATP-04 gate).

### 2.3 Exact VNA Field-Tuning Lookup Table (Zero PCB Re-Spin)
Because real FR4 permittivity ($\varepsilon_r = 4.2\text{–}4.6$), SMA launch capacitance, and solder fillet inductance vary slightly across fab lots, the RF technician tunes the board on a VNA (`LiteVNA-64` or bench VNA) using only a single 0603 capacitor kit (`Murata GJM1885C1H` series, ±0.05 pF tolerance) — **never re-spinning the PCB**:

| Measured $S_{11}$ Dip Frequency on VNA (with `0.82 pF`) | Diagnosis | Action on `C_S` / `C_P1` / `C_P2` | Target Acceptance |
| :--- | :--- | :--- | :--- |
| Dip at `2.83–2.91 GHz` and $S_{11} \le -15\text{ dB}$ | Nominal match | Keep `C_S = 0.82 pF`, leave `C_P1, C_P2` DNP | **PASS ATP-04** |
| Dip too **high** (`> 2.95 GHz`) | Total loop inductance slightly lower than model | Step `C_S` up to `0.91 pF` or `1.0 pF` | Re-sweep until dip centers `2.87 GHz` |
| Dip too **low** (`< 2.78 GHz`) | Extra SMA/trace inductance (`+0.3–0.6 nH`) | Step `C_S` down to `0.75 pF` or `0.68 pF` | Re-sweep until dip centers `2.87 GHz` |
| Dip at `2.87 GHz` but shallow (`-8` to `-12 dB`) | Real resistance shifted away from `50 Ω` | Populate shunt trim `C_P1 = 0.1–0.3 pF` (or `C_P2`) | Pulls dip below `-15 dB` |

### 2.4 Exact Optical & Analog TIA Link Budget
- **Epi-Fluorescence Rejection (`v0.2.1`):** `50 mW @ 520 nm` $\to$ Fresnel back-reflection (~17%) $\times$ lens collection (~40%) $= 3.4\text{ mW}$ $\to$ `567 nm LP` dichroic (`2%` green bleed) $= 68\text{ }\mu\text{W}$ $\to$ Dielectric `LP650` (`OD6`) $= 68\text{ pW}$ green leak $\implies$ **Total Green Rejection `OD 8.87`**.
- **Linear TIA Window (`PhotoTIA v0.2`):** `OPA350UA` or `OPA380AID` ($R_f = 470\text{ k}\Omega$, $C_f = 3.3\text{ pF}$, $+0.50\text{ V}$ virtual reference):
  - Empty diamond holder: **`0.5021 V`** (`< 0.5%` above reference, proving zero green bleed);
  - `2 ppm` NV diamond (`6.84 µW` red onto `BPW34`, $3.078\text{ }\mu\text{A}$): **`1.949 V`** (squarely inside `0.5–4.6 V` linear range, zero saturation, **`99.85%` contrast retention**);
  - Small-signal Bode verification across all 8 corners (`OPA350UA` & `OPA380AID`, $C_D = 30\text{–}100\text{ pF}$): Phase Margin **`85.1°–89.3°`** (`>= 65°`), peaking **`0.00 dB`**, bandwidth `104–112 kHz`, output RMS noise **`0.136–0.341 mV`** (`<< 2.0 mV` ATP-06).

---

## 3. Forward-Scalability Contract (Stage 1 → Stage 4: Zero Throwaway Hardware)

Every mechanical interface, optical bay, RF connector datum, and software ABI in `VietQPU v0.2.1` is locked to carry directly into multi-qubit upgrades without discarding prior hardware:

| Stage | Physical Quantum Capability | Qubits | What Carries Over Unchanged from Previous Stage | Only New Modular Drop-In Upgrade |
| :--- | :--- | :---: | :--- | :--- |
| **Stage 1A** *(Bring-Up)* | `694.3 nm` Synthetic Ruby fluorescence + VNA RF match proof | 0 *(Optical/RF proof)* | Full `v0.2.1` chassis, laser, dichroic, `LP650`, `PhotoTIA v0.2`, `OmegaAntenna v0.2.1`, `RP2040` | $1 synthetic ruby chip (zero risk to NV diamond) |
| **Stage 1B** *(CW-ODMR)* | Physical `2.870 GHz` spin resonance + linear Zeeman splitting (`2.803 MHz/G`) | Ensemble (1Q sensing) | **100% of Stage 1A hardware** | Drop-in `2×2 mm` HPHT/CVD NV diamond plate (`1–3 ppm`) |
| **Stage 2** *(Pulsed 1Q / 2Q ESLAC)* | Rabi ($\Omega_R > 10\text{ MHz}$, $t_\pi < 50\text{ ns}$), Ramsey $T_2^*$, Hahn Echo $T_2$, $SU(2)$ gates + $^{14}\text{N}$ nuclear spin 2Q register via `qosys.qhal.v1` | **1Q → 2Q** ($e^-$ + $^{14}\text{N}$) | **100%** of optical head, `RP2040` PIO (8 ns), `PhotoTIA v0.2`, `ADF4351`, `qosys.qhal.v1` | Swap Omega PCB for **Double Split-Ring Resonator (DSRR, $Q\approx 35$, `12.8 MHz` Rabi)** on exact same `40×30 mm` 4-hole M3 mount + external I/Q mixer + fast RF switch (`HMC232` / `PE4259`) + `1 W` PA + `510 G` ESLAC magnet sleeve |
| **Stage 3** *(Single-NV Entangled QPU)* | Individual single-NV optical readout, CNOT ($e^-$–$^{13}\text{C}$ / $^{14}\text{N}$), Bell state tomography ($F > 0.85$) | **2–5Q** (1 $e^-$ + 1–4 $^{13}\text{C}/^{14}\text{N}$) | **Same Epi-Dichroic optical architecture**, DSRR PCB, I/Q microwave chain, `qosys.qhal.v1` control bus | Swap `NA=0.65` lens slot $\to$ **`NA=0.90` microscope objective** on 3-axis piezo stage; swap Detector Bay `PhotoTIA` $\to$ **`50 µm` pinhole + fiber-coupled SPAD** + ultra-pure electronic-grade CVD diamond (`<1 ppb` NV) + arbitrary waveform generator (AWG) |
| **Stage 4** *(Multi-Node Room-Temp Cluster)* | Parallel multi-register NV nodes / optical-or-dipolar linked cluster supporting quantum error correction (`Rep-3`, `[[4,2,2]]`) | **10–30Q** | Modular Stage 3 confocal head (replicated per node) + unified `qosys.qhal.v1` orchestrator | Multi-channel RF/AWG fan-out, dual/multi-head photonic interconnect (zero-phonon line / heralded entanglement) or coupled proximal NV registers (`<15 nm` dipolar pairs) |

---

## 4. Stage-by-Stage Red-Team FMEA Matrix

| Stage | Critical Risk / Failure Mode | Severity | Verified Engineering Guardrail |
| :---: | :--- | :---: | :--- |
| **1A / 1B** | Ferromagnetic Nickel in ENIG PCB or stainless-steel M3 screws pulls diamond or blurs ODMR dip | **CRITICAL** | Mandate **OSP / ImAg / LF-HASL** on Gerber `README_FAB.txt`; accept ONLY **Brass or Nylon/PEEK M3** screws and **6061 Aluminum** (non-magnetic) or **matte-black SLA** housing. |
| **1A / 1B** | Shared noisy USB 5V rail from `RP2040` injects switching ripple into `PhotoTIA` (`>10 mV` noise floor) | **HIGH** | Power `PhotoTIA v0.2` from a **dedicated low-noise linear LDO (`ADP151` / `LP5907` / `AMS1117` + LC filter, or 6V NiMH/LiFePO4 battery pack)** star-grounded to ADC reference; never feed raw USB 5V directly to `OPA350`/`OPA380`. |
| **1A / 1B** | Fluorescent UV glue / standard epoxy under diamond creates massive red background (`>10 µW`) that hides ODMR dip | **HIGH** | **ZERO UV epoxy or cyanoacrylate on the optical path.** Hold the `2×2 mm` diamond mechanically using a non-magnetic phosphor-bronze/kapton edge clip or a micro-dot of **non-fluorescent optical silicone grease** strictly outside the `1.0 mm` aperture. |
| **1A / 1B** | Class 3B 520 nm laser eye injury during alignment | **CRITICAL** | Hardware **NC lid microswitch (`ATP-01`)** cuts laser rail in `<50 ms`; certified **CE/EN207 OD5+ (515–532 nm)** goggles mandatory whenever lid is open; matte-black anodized conical Beam Dump terminates all transmitted light. |
| **1B** | Thermal drift of $D(T)$ (`-74.2 kHz/K`) + PA gain drift blurs long sweeps | **MEDIUM** | Keep laser at `20–50 mW` (not `>100 mW` boiling spot), thermal-paste PCB aluminum standoff, and use `337 Hz` integer-cycle Lock-In demodulation (`lockin_dsp.py`) rejecting 50/100 Hz mains hum and slow baseline drift. |
| **2** | Insufficient Rabi rate (`<1 MHz`) from broadband Omega loop makes pulsed $t_\pi > 500\text{ ns} \gtrsim T_2^*$ | **HIGH** | Stage 2 swaps only the `40×30 mm` antenna PCB to a **$Q\approx 35$ DSRR** (`12.8 MHz` Rabi, $t_\pi = 39\text{ ns}$ at `30 dBm`) + fast `<5 ns` RF switch (`>60 dB` isolation) to prevent microwave leakage during free precession. |
| **2** | 520 nm laser turn-off tail (`>50 ns`) optically re-pumps spin during pulsed readout | **MEDIUM** | Drive `PL520` diode above threshold with high-speed current-steering MOSFET driver (`<15 ns` fall time) and insert a `300 ns` dark waiting gap before microwave pulse train. |
| **3** | Confocal vibration (`>200 nm`) drifts laser off single NV emitter | **HIGH** | Monolithic CNC 6061 Aluminum block on passive sorbothane vibration pad + automated 3D confocal drift-tracker every `60 s`. |
| **4** | Cross-talk & timing skew across multi-node QPU heads | **HIGH** | Single `10 MHz` GPSDO/OCXO reference clock shared across all PLLs/AWGs + strict `CONTROLLER_MONOTONIC` timestamping enforced by `qosys.qhal.v1`. |

---

## 5. Complete 4-Package Fabrication Specification (Vendor Handoff)

### Package 1: `VietQPU-G1-OmegaAntenna-v0.2.1` (4-Layer RF PCB)
- **Archive:** `hardware/pcb/VietQPU_G1_OmegaAntenna_v0.2.1_4L_PiMatch_OSP_Gerber.zip` (9 layers: `GTL, GL2, GL3, GBL, GTS, GBS, GTO, GKO, DRL` + `README_FAB.txt`).
- **Dimensions & Stackup:** `40.0 × 30.0 mm`, **4 layers**, total thickness **`1.6 mm`**, standard FR4 impedance stackup (`JLC04161H-7628` or PCBWay equivalent with $h_{12} = 0.2104\text{ mm}$, $\varepsilon_r \approx 4.4$, `1 oz` outer copper $\implies$ `0.375 mm` `50.0 Ω` feed microstrip).
- **Mandatory Surface Finish:** **OSP** *(preferred)* or **Immersion Silver (ImAg)** or **Lead-Free HASL**. **DO NOT SELECT ENIG.**
- **Connectors & RF Components:**
  - `2×` Standard **`1.6 mm` Edge-Launch Brass SMA** jacks (non-magnetic brass body, gold flash over brass — no nickel/steel nut if available, keep `>15 mm` from loop);
  - `1×` `50 Ω` 2W SMA male terminator (Port 2);
  - `C_S` (0603): **Murata `GJM1885C1HR82BB01D` (`0.82 pF`, ±0.05 pF, High-Q NP0/C0G)** — order tuning kit `{0.68, 0.75, 0.82, 0.91, 1.0, 1.2} pF` (10 pcs each);
  - `C_P1`, `C_P2` (0603): **DNP by default** (order `{0.1, 0.2, 0.3} pF` Murata `GJM` only as VNA trim backup).

### Package 2: `VietQPU-G1-PhotoTIA-v0.2` (Low-Noise Photodetector PCBA)
- **Files:** `hardware/pcb/VietQPU_G1_PhotoTIA_v0.1_Gerber.zip` + `VietQPU_G1_PhotoTIA_v0.1_BOM.csv` + `VietQPU_G1_PhotoTIA_v0.1_CPL.csv`.
- **Mandatory Op-Amp Lock (v0.2 Bode-Verified):** Populate `U1` (SOIC-8) with **`OPA350UA`** or **`OPA380AID`** (TI verified pinout: `Pin2=-IN, Pin3=+IN, Pin4=GND, Pin6=OUT, Pin7=+5V`), $R_f = 470\text{ k}\Omega$ (`0603` 1% thin-film), $C_f = 3.3\text{ pF}$ (`0603` NP0/C0G), photodiode `BPW34` reverse-biased (`V_ref = +0.50 V`).
- **Shielding & Power Rule:** Mount inside a grounded aluminum/copper-tape sub-shield leaving only a `6 mm` optical entry aperture directly behind the `LP650` filter. Supply `+5 V` from a **dedicated low-noise LDO** (NOT directly from the RP2040 USB 5V pin).
- **Zero-Delay Plan-B Fallback:** The `40 × 14 mm` Hot-Swap Detector Bay also accepts an off-the-shelf pre-tested silicon photodetector module (e.g., `OPT101` or `Thorlabs PDA36A2` external fiber coupler) with zero enclosure rework.

### Package 3: `vietqpu_g1_enclosure_v021_epi_dichroic.scad` (Optical Enclosure)
- **File:** `hardware/cad/vietqpu_g1_enclosure_v021_epi_dichroic.scad` (`136 × 124 × 62 mm`, `4 mm` wall, labyrinth light-trap lid).
- **Material Options:**
  - *Prototype ($15–$25):* **Matte-black SLA resin** (spray interior with ultra-flat black optical paint such as Musou Black / Krylon Ultra-Flat Black to suppress stray scattering);
  - *Production ($55–$90):* **CNC 6061-T6 Aluminum** (strictly non-magnetic), **bead-blasted matte-black anodized** inside and out.
- **Locked Optical Datum Coordinates (Verify with Calipers ±0.15 mm):**
  - Global optical axis: **`x = 65.0 mm, z = 32.0 mm`**;
  - `520 nm` laser barrel cradle (`Ø12.3 mm`): centered `(x = 18.0, y = 52.0, z = 32.0)` aimed along `+X`;
  - `567 nm` dichroic 45° slot (`26.0 × 3.2 × 26.0 mm`): centered `(x = 65.0, y = 52.0, z = 32.0)`;
  - `NA=0.65` aspheric lens bore (`Ø14.0 mm`): centered `(x = 65.0, y = 74.0, z = 32.0)`;
  - Vertical square 4L PCB flange (`XZ` plane, `y = 88.0 mm`): PCB spans **`x = 43.0..83.0 mm`, `z = 16.65..46.65 mm`** so the Omega loop at PCB `(22.0, 15.35)` sits **dead-center on `(65.0, 32.0)`**;
  - Left SMA RF IN (`-X` wall) & Right SMA 50 Ω Load (`+X` wall): **`y = 88.0 mm, z = 31.65 mm`**;
  - External Non-Magnetic **Brass M6 Zeeman Magnet Lead Screw** (`+X` wall): **`y = 105.0 mm, z = 32.0 mm`** (`17.0 mm` clear of right SMA!).
  - Rear Conical Beam Dump: `(x = 65.0, y = 98..118, z = 32.0)`;
  - Dielectric `LP650` OD6 filter slot: `(x = 65.0, y = 32.0, z = 32.0)`;
  - Hot-Swap Detector Bay: `(x = 65.0, y = 14.0, z = 32.0)`.

### Package 4: Optics, RF Chain & Diamond Mounting Rules
- **Laser:** `520 nm` `50 mW` collimated diode (`Osram PL520` + constant-current driver, TTL modulation input wired to `RP2040` via interlock).
- **Dichroic Mirror:** `567 nm` Long-Pass Dichroic (`25.4 × 36 mm` or `Ø25 mm` cut to fit; Thorlabs `DMLP567R` or Edmund/AliExpress optical-grade `560–570 nm LP` dielectric with $R_{520} \ge 97\%$, $T_{650\text{–}800} \ge 92\%$).
- **Emission Filter:** **Dielectric-coated `LP650` (`OD >= 5–6` at `520 nm`)** — **NEVER** use cheap `RG645` colored absorption glass alone!
- **Lens:** `NA = 0.60–0.68` molded glass aspheric lens ($f \approx 8\text{–}11\text{ mm}$, `Ø12–12.7 mm` mounted in `Ø14 mm` focusing sleeve so focal distance to diamond at `y = 88` is finely adjustable by `±3 mm`).
- **Diamond Specimen:** Stage 1A uses a **`2×2 mm` synthetic Ruby (`Cr3+:Al2O3`) chip (`694.3 nm` sharp red R-line)**. Stage 1B drops in a **`2×2×0.3 mm` HPHT Type-Ib irradiated & annealed NV diamond plate (`1–3 ppm NV`)** or dense `15–100 µm` fluorescent NV microdiamond pellet held in a Kapton/non-fluorescent silicone micro-well centered over the `1.0 mm` PCB hole.

---

## 6. 4-Bench Isolated Bring-Up & 8-Gate Acceptance Test Plan (`ATP-01`–`ATP-08`)

**Golden Rule:** Never combine subsystems until each bench passes independently.

| Gate ID | Bench | Verification Test | Mandatory PASS Criterion |
| :---: | :--- | :--- | :--- |
| **ATP-01** | Bench 1 *(Power & Safety)* | Separate LDO + Hardware Lid Interlock | `3.3 V / 5.0 V / 12 V` within `±2%`; opening lid cuts laser power rail to **`0.0 V` in `< 50 ms`**. |
| **ATP-02** | Bench 2 *(RF Synth)* | `ADF4351` PLL + 337 Hz Modulation | Locks cleanly across `2.60–3.15 GHz`, accuracy `±1 MHz` at `2.870 GHz`, RF-Enable ON/OFF isolation **`> 25 dB`**. |
| **ATP-03** | Bench 2 *(RF PA)* | Broadband PA (`0.1–4 GHz`) + 20 dB Atten. | Output **`+20 to +25 dBm`** at `2.870 GHz`, zero parasitic oscillation, case temp `< 55 °C`. |
| **ATP-04** | Bench 2 *(VNA Pi-Match)* | `OmegaAntenna v0.2.1` + `C_S` on VNA | **`S11 <= -15 dB` at `2.870 GHz`** and **`<= -10 dB` across `2.75–3.00 GHz`** (Port 2 in `50 Ω`). |
| **ATP-05** | Bench 3 *(Optical Reject)* | Empty Diamond Holder + `520 nm` ON (Lid Closed!) | `PhotoTIA v0.2` output stays **`< 0.60 V`** (`< 0.10 V` above `0.50 V` ref — proves `OD > 8` green blocking & zero autofluorescence!). |
| **ATP-06** | Bench 3 *(TIA Noise)* | Oscilloscope + USB Stream to `lockin_dsp.py` | Zero oscillation on TIA output; baseline RMS noise **`< 2.0 mV`**; clean `337 Hz` lock-in capture. |
| **ATP-07** | Bench 3 *(Stage 1A Ruby)* | Drop-in `2×2 mm` **Synthetic Ruby** (`694.3 nm`) | Red fluorescence lifts `PhotoTIA` linearly into **`1.2–3.5 V`** (maximizing lens focus `y`-position BEFORE ever touching NV diamond!). |
| **ATP-08** | Bench 4 *(Stage 1B Quantum Gate)* | Drop-in **NV Diamond** + External Brass Magnet Sweep | Clear CW-ODMR dip at **`2.870 ± 0.005 GHz` (`SNR >= 10`)** that **splits symmetrically & linearly** as Brass M6 knob moves NdFeB magnet closer (`2.803 MHz/G`). |

---

## 7. Live Fault-Isolation Decision Tree (Fast Root-Cause Recovery)

| Symptom Observed | Probable Root Cause | 5-Minute Isolation Test & Exact Fix |
| :--- | :--- | :--- |
| `ATP-05` empty-holder voltage `> 1.0 V` (green bleed!) | Dichroic installed backwards (coated side facing wrong way) or colored glass filter used instead of dielectric `LP650` | Flip dichroic coated surface toward laser; verify `LP650` is mirror-like dielectric (not dark red glass); verify matte-black interior baffles & sealed lid labyrinth. |
| `ATP-07` Ruby signal stays near `0.50 V` | Lens focal plane missed diamond (`y` offset) or laser beam clipped dichroic edge | Wear **OD5+ goggles**, drop laser current to minimum threshold (`< 5 mW`), verify green spot centers dead-on ruby face, adjust `Ø14 mm` lens sleeve `±3 mm` until TIA peaks. |
| `ATP-07` PASS (bright red `>1.5 V`), `ATP-08` flat line (no 2.87 GHz dip) | (a) RF power not reaching loop; (b) `ADF4351` RF-Enable pin polarity inverted; (c) laser power too high (`>80 mW`) saturating spin re-polarization | (a) Verify `+20 dBm` at PCB input SMA on `TinySA Ultra`; (b) toggle RF-Enable manually at `2.870 GHz` vs `2.700 GHz` and observe DC TIA drop (`1–5%`); (c) dim laser to `15–30 mW` and re-sweep. |
| `ATP-08` shows dip at `2.87 GHz`, but very wide (`>40 MHz`) and weak | Ferromagnetic screw/ENIG plating near diamond OR microwave power broadening (`>+27 dBm`) | Inspect screws (replace any steel with Brass/Nylon); confirm PCB is OSP (copper/silver color, NOT gold ENIG); add `3–6 dB` SMA attenuator to sharpen linewidth to `~8–15 MHz`. |
| `50 Hz / 100 Hz` sawtooth noise swamps ODMR trace | Ground loop between laptop USB and DC power supply | Run `PhotoTIA` LDO off isolated 6V battery pack and verify `lockin_dsp.py` uses exact integer-cycle `337 Hz` modulation (`N_cycles` integer). |
