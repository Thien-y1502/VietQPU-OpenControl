# VietQPU Stage 1 — Open Hardware Specification, BOM & 8-Gate Acceptance Test Plan (`v0.2.1`)

**Hardware Release:** `VietQPU-v0.2.1-ZeroRework` (Room-Temperature CW-ODMR Tabletop Module — Forward-Scalable to Stage 3 Single-NV Confocal)  
**Target Physical Verification:** Continuous-wave Optically Detected Magnetic Resonance (CW-ODMR) of negatively charged Nitrogen-Vacancy ($\text{NV}^-$) spin centers in synthetic diamond at $300\text{ K}$: zero-field resonance dip at $D = 2.870\text{ GHz}$ and linear Zeeman splitting $\Delta f = 2\gamma_{\text{NV}} B_\parallel$ ($\gamma_{\text{NV}} \approx 2.8032\text{ MHz/G}$).

> **Full Fabrication Blueprint, Exact Rosa/Pi-Match Math & Stage 1→4 FMEA:** See [`docs/VIETQPU_V021_VENDOR_HANDOFF_AND_STAGE_BLUEPRINT.md`](VIETQPU_V021_VENDOR_HANDOFF_AND_STAGE_BLUEPRINT.md).

---

## 1. Modular Fabless Bill of Materials (`BOM-G1 v0.2.1`)

| ID | Subsystem | Verified `v0.2.1` Component / Specification | Qty | Est. Cost (USD) |
| :--- | :--- | :--- | :---: | :---: |
| **BOM-01A** | Stage 1A Alignment | `2×2 mm` Synthetic Ruby ($\text{Cr}^{3+}:\text{Al}_2\text{O}_3$, `694.3 nm` R-line) — proves optical path *before* installing NV diamond | 1 | $1 – $3 |
| **BOM-01B** | Stage 1B Qubit Core | Irradiated & annealed $\text{NV}^-$ fluorescent diamond (`2×2×0.3 mm` HPHT Type-Ib plate, 1–3 ppm NV, or dense 15–100 $\mu$m microdiamonds) | 1 | $130 – $250 |
| **BOM-02** | Microwave Synth | `ADF4351` wideband PLL synthesizer board (35 MHz – 4.4 GHz, SPI + RF-Enable modulation pin, 25 MHz TCXO) | 1 | $30 – $45 |
| **BOM-03** | RF Amplification & Tuning | Broadband RF amplifier (0.1–4 GHz, `+20 to +25 dBm`) + `3 dB` SMA attenuator + `50 Ω` 2W SMA load + **Murata `GJM1885C1H` 0603 High-Q RF cap kit** (`0.68–1.2 pF`) | 1 set | $50 – $70 |
| **BOM-04** | Microwave Antenna | **`VietQPU-G1-OmegaAntenna-v0.2.1`** — **4-layer `1.6 mm` FR4** (`JLC04161H-7628`, `0.375 mm` 50 $\Omega$ feed, 0603 Pi-Match, **NON-MAGNETIC OSP or Immersion Silver — STRICTLY NO ENIG**) | 5 pcs | $5 – $35 *(Gerber ZIP included)* |
| **BOM-05** | 520 nm Excitation | Direct-emitting `520 nm` `50 mW` collimated diode (`Osram PL520` + constant-current driver with TTL modulation) | 2 | $40 – $65 |
| **BOM-06** | Epi-Dichroic Optics | **`567 nm LP` Dichroic Mirror** + **`NA=0.65` Aspheric Lens** (`Ø12.7 mm` in `Ø14 mm` focusing sleeve) + **Dielectric `LP650` OD6 filter** (zero colored-glass autofluorescence, total **`OD 8.87`** green rejection) | 1 set | $55 – $95 |
| **BOM-07** | Photodetector TIA | **`VietQPU-G1-PhotoTIA-v0.2`** SMT PCBA (`BPW34` + Bode-verified **`OPA350UA` or `OPA380AID`**, $R_f = 470\text{ k}\Omega$, $C_f = 3.3\text{ pF}$, dedicated low-noise LDO + Faraday shield) | 2 pcs | $25 – $45 *(Gerber, BOM & CPL included)* |
| **BOM-08** | Control & Readout | Raspberry Pi Pico (`RP2040` PIO 8 ns sequencer) + 24-bit ADC (`ADS1256`) or isolated 24-bit USB audio frontend for `lockin_dsp.py` | 1 set | $20 – $35 |
| **BOM-09** | Mechanical Housing | **`vietqpu_g1_enclosure_v021_epi_dichroic.scad`** (`136 × 124 × 62 mm` matte-black SLA or black-anodized **non-magnetic 6061 Aluminum**) + lid interlock switch + **Brass/Nylon M3 screws** + external Brass M6 NdFeB magnet knob (`y=105 mm`, `17 mm` clear of SMA) | 1 set | $20 – $85 |
| **BOM-10** | Laser Safety | **Certified CE/EN207 OD5+ Laser Safety Eyewear (515–532 nm)** + isolated low-noise 5V/12V DC supply | 1 set | $50 – $75 |

---

## 2. Fail-Closed 8-Gate Hardware Acceptance Test Plan (`ATP-01`–`ATP-08`)

| Gate ID | Verification Check | Required Instrument | Mandatory PASS Criterion |
| :--- | :--- | :--- | :--- |
| **ATP-01** | Power Rails & Lid Safety Interlock | Multimeter | Separate TIA LDO & system rails within `±2%`; **opening enclosure lid cuts laser rail to `0.0 V` in `< 50 ms`**. |
| **ATP-02** | Microwave Synthesizer Lock | Spectrum Analyzer / `TinySA Ultra` | Stable PLL lock across `2.60–3.15 GHz`; accuracy `±1 MHz` at `2.870 GHz`; `337 Hz` RF-Enable ON/OFF isolation `> 25 dB`. |
| **ATP-03** | RF Amplifier Output | Spectrum Analyzer + 20 dB Atten. | Output power `+20 to +25 dBm` at `2.870 GHz`, zero spurious oscillation, case temp `< 55 °C`. |
| **ATP-04** | Omega PCB Pi-Match Tuning | VNA (`LiteVNA-64` / Lab VNA) | With `C_S` tuned (`~0.82 pF`) and Port 2 in `50 Ω`: **$S_{11} \le -15\text{ dB}$ at `2.870 GHz`** and **$\le -10\text{ dB}$ across `2.75–3.00 GHz`**. |
| **ATP-05** | Excitation Rejection (Empty Holder) | Oscilloscope / Multimeter | Lid closed, laser ON, **no specimen installed**: `PhotoTIA` output stays **`< 0.60 V`** (`< 0.10 V` above `0.50 V` ref — proves `OD > 8` green blocking). |
| **ATP-06** | TIA Stability & USB Telemetry | Oscilloscope + Host PC | Zero oscillation on TIA output; baseline RMS noise **`< 2.0 mV`**; stable USB stream to `lockin_dsp.py`. |
| **ATP-07** | **Stage 1A Ruby Optical Proof** | Closed Box + `2×2 mm` Synthetic Ruby | Ruby `694.3 nm` red fluorescence drives `PhotoTIA` linearly into **`1.2–3.5 V`** (maximizes lens focus *before* opening NV diamond!). |
| **ATP-08** | **Stage 1B Quantum Spin Resonance** | Closed Box + NV Diamond | Clear CW-ODMR fluorescence dip at **`2.870 ± 0.005 GHz` (`SNR >= 10`)** splitting linearly with external Brass M6 magnet knob (`2.803 MHz/G`). |

---

## 3. Mandatory Class 3B Laser Safety Protocol

A `50 mW` `520 nm` diode laser is a **Class 3B optical hazard** capable of causing immediate, permanent retinal injury from direct or specularly reflected beams.
1. Always wear certified **OD5+ (515–532 nm)** laser safety goggles whenever power is applied outside a closed interlock.
2. Remove rings, watches, and reflective tools before any optical alignment.
3. Operate all Stage 1A Ruby checks and Stage 1B ODMR sweeps strictly with the light-tight labyrinth lid sealed and hardware interlock verified (`ATP-01`).
