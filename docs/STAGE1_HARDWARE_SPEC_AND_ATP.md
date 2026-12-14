# VinQPU Stage 1 — Open Hardware Specification, BOM & Acceptance Test Plan (ATP-G1)

**Hardware Release:** `VinQPU-Core v0.1` (Room-Temperature CW-ODMR Tabletop Module)  
**Target Physical Verification:** Continuous-wave Optically Detected Magnetic Resonance (CW-ODMR) of negatively charged Nitrogen-Vacancy ($\text{NV}^-$) spin centers in synthetic diamond at $300\text{ K}$: zero-field resonance dip at $D = 2.870\text{ GHz}$ and linear Zeeman splitting $\Delta f = 2\gamma_{\text{NV}} B_\parallel$ ($\gamma_{\text{NV}} \approx 2.8032\text{ MHz/G}$).

---

## 1. Modular Fabless Bill of Materials (BOM-G1)

| ID | Subsystem | Standard Component / Specification | Qty | Est. Cost (USD) |
| :--- | :--- | :--- | :---: | :---: |
| **BOM-01** | Qubit Core | Irradiated & annealed $\text{NV}^-$ fluorescent diamond (microdiamonds 15–100 $\mu$m or HPHT Type-Ib single-crystal plate, 1–3 ppm NV) | 1 | $100 – $250 |
| **BOM-02** | Microwave Synth | `ADF4351` wideband PLL synthesizer board (35 MHz – 4.4 GHz, SPI + RF Enable modulation pin, 25 MHz TCXO) | 1 | $30 – $45 |
| **BOM-03** | RF Amplification | Broadband RF amplifier (0.1–4 GHz, +20 to +27 dBm output) + 3 dB SMA attenuator + 50 $\Omega$ 2W SMA load + 3x SMA coax cables | 1 set | $35 – $55 |
| **BOM-04** | Microwave Antenna | `VinQPU-G1-OmegaAntenna-v0.1` 2-layer 0.8 mm FR4 PCB (1.541 mm 50 $\Omega$ microstrip + 1.9 mm ID $\Omega$-loop + 1.0 mm optical aperture) | 5 pcs | $5 – $25 *(Fabrication Gerber included)* |
| **BOM-05** | 520 nm Excitation | Direct-emitting 520 nm semiconductor laser diode (e.g., Osram `PL520` 50 mW, collimated barrel + constant-current driver) | 2 | $40 – $65 |
| **BOM-06** | Optical Readout | Aspheric condenser lens ($f = 10\text{–}15\text{ mm}$) + RG645 / 650 nm long-pass glass filter ($\text{OD} \ge 4$ at 520 nm) | 1 set | $40 – $80 |
| **BOM-07** | Photodetector TIA | `VinQPU-G1-PhotoTIA-v0.1` SMT PCBA (`BPW34` silicon photodiode + `OPA341`/`OPA380` low-noise TIA, $R_f = 470\text{ k}\Omega$, $C_f = 3.3\text{ pF}$, guard ring) | 2 pcs | $20 – $45 *(Fabrication Gerber & BOM included)* |
| **BOM-08** | Control & Readout | Raspberry Pi Pico (`RP2040` PIO 8 ns sequencer) + 24-bit ADC (`ADS1256`) or 24-bit USB audio frontend for `lockin_dsp.py` | 1 set | $20 – $35 |
| **BOM-09** | Mechanical Housing | Light-tight matte-black enclosure (`120 x 90 x 55 mm`, OpenSCAD included) + lid safety interlock microswitch + NdFeB N52 magnet on 1-axis M6 lead screw | 1 set | $15 – $60 |
| **BOM-10** | Laser Safety | **Certified CE/EN207 OD5+ Laser Safety Eyewear (515–532 nm)** + low-noise 5V/12V linear/filtered DC supply | 1 set | $50 – $75 |

---

## 2. Fail-Closed Hardware Acceptance Test Plan (`ATP-G1`)

| Gate ID | Verification Check | Required Instrument | Mandatory PASS Criterion |
| :--- | :--- | :--- | :--- |
| **ATP-01** | Power Rails & Lid Safety Interlock | Multimeter | $3.3\text{ V} / 5\text{ V} / 12\text{ V}$ within $\pm 2\%$; **opening enclosure lid cuts laser rail to $0\text{ V}$ in $< 50\text{ ms}$**. |
| **ATP-02** | Microwave Synthesizer Lock | Spectrum Analyzer / `TinySA Ultra` | Stable PLL lock across $2.60\text{–}3.15\text{ GHz}$; accuracy $\pm 1\text{ MHz}$ at $2.870\text{ GHz}$; 337 Hz RF-Enable On/Off isolation $> 25\text{ dB}$. |
| **ATP-03** | RF Amplifier Output | Spectrum Analyzer + 20 dB Atten. | Output power $+18\text{ to }+25\text{ dBm}$ at $2.870\text{ GHz}$, zero spurious oscillation, case temp $< 55^\circ\text{C}$. |
| **ATP-04** | Omega PCB Antenna Matching | VNA (`LiteVNA-64` / Lab VNA) | Return loss **$S_{11} \le -10\text{ dB}$** across $2.80\text{–}2.95\text{ GHz}$ with Port 2 terminated in $50\text{ }\Omega$. |
| **ATP-05** | Excitation Rejection & Laser Current | Optical Meter / Oscilloscope | Diode current within datasheet rating; with **no diamond installed**, TIA output stays $< 5\%$ of saturation (proves green-light blocking). |
| **ATP-06** | TIA Stability & USB Telemetry | Oscilloscope + Host PC | Zero high-frequency oscillation on TIA output; baseline RMS noise $< 2\text{ mV}$; stable USB stream to `lockin_dsp.py`. |
| **ATP-07** | **Quantum Spin Resonance Gate** | Closed Box + NV Diamond | Clear CW-ODMR fluorescence dip at **$2.870 \pm 0.005\text{ GHz}$ ($\text{SNR} \ge 10$)** splitting linearly with NdFeB magnet position. |

---

## 3. Mandatory Class 3B Laser Safety Protocol

A 50–80 mW 520 nm diode laser is a **Class 3B optical hazard** capable of causing immediate, permanent retinal injury from direct or specularly reflected beams.
1. Always wear certified **OD5+ (515–532 nm)** laser safety goggles whenever power is applied outside a closed interlock.
2. Remove rings, watches, and reflective tools before any optical alignment.
3. Operate all ODMR frequency sweeps strictly with the light-tight labyrinth lid sealed and hardware interlock verified (`ATP-01`).
