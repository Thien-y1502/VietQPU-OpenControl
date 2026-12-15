"""VietQPU Stage 0 End-to-End Verification & Publication-Grade Figure Generator.

Runs exact Lindblad Digital Twin benchmarks, software Lock-In DSP recovery,
OpenQASM QPU-HAL tests, generates Stage 1 CAD/PCB artifacts, saves full raw
JSON telemetry (strictly tagged ``hardware_executed: false``), and renders two
100% vector publication figures (PDF + 300-DPI PNG) for visual QA and grant packs.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from hardware.cad.vietqpu_g1_enclosure import write_stage1_hardware_artifacts
from vietqpu.constants import D_ZERO_FIELD_MHZ, GAMMA_NV_MHZ_PER_G, NV_CRYSTAL_AXES
from vietqpu.lockin_dsp import demodulate_lockin, synthesize_noisy_photodiode_stream
from vietqpu.nv_physics_twin import (
    NVParameters,
    simulate_cw_odmr,
    simulate_hahn_echo,
    simulate_rabi,
    simulate_ramsey,
)
from vietqpu.qpu_hal import DigitalTwinDriver, HardwareCalibration, VietQPUHAL

# Okabe-Ito colorblind-safe editorial palette
C_BLUE = "#0072B2"
C_VERMILION = "#D55E00"
C_GREEN = "#009E73"
C_PURPLE = "#CC79A7"
C_AMBER = "#E69F00"
C_SLATE = "#334155"
C_MUTED = "#64748B"
C_LIGHT_BG = "#F8FAFC"


def _apply_pub_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["STIXGeneral", "DejaVu Serif", "Times New Roman"],
            "mathtext.fontset": "stix",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.linewidth": 0.9,
            "axes.labelsize": 9.5,
            "axes.titlesize": 10.0,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.5,
            "legend.fontsize": 8.0,
            "legend.frameon": True,
            "legend.framealpha": 0.92,
            "legend.edgecolor": "#CBD5E1",
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


def plot_physics_twin_dashboard(out_dir: Path, data: dict[str, Any]) -> tuple[Path, Path]:
    """Generate 2x2 Stage 0 Digital Twin verification figure (vector PDF + 300-DPI PNG)."""
    _apply_pub_style()
    fig, axes = plt.subplots(2, 2, figsize=(10.4, 7.2), layout="constrained")
    fig.suptitle(
        "VietQPU Stage 0 — Exact NV-Center Digital Twin & Lock-In DSP Verification (Simulated, hardware_executed=false)",
        fontsize=11.0,
        fontweight="bold",
        color="#0F172A",
    )

    # Panel (a): CW-ODMR Zeeman Splitting
    ax = axes[0, 0]
    freqs = np.asarray(data["cw_odmr_b0"]["freqs_mhz"])
    f_b0 = np.asarray(data["cw_odmr_b0"]["fluorescence_norm"])
    f_b25 = np.asarray(data["cw_odmr_b25"]["fluorescence_norm"])
    ax.plot(freqs, f_b0, color=C_SLATE, ls="--", lw=1.4, label=r"$B_\parallel = 0\ \mathrm{G}$ ($D=2.870\ \mathrm{GHz}$)")
    ax.plot(freqs, f_b25, color=C_BLUE, lw=1.8, label=r"$B_\parallel = 25\ \mathrm{G}$ ($\Delta f = 140.2\ \mathrm{MHz}$)")
    ax.axvline(D_ZERO_FIELD_MHZ, color=C_MUTED, ls=":", lw=0.9)
    f_m, f_p = data["cw_odmr_b25"]["transitions_mhz"][0]
    ax.annotate(
        r"$f_- = 2.800\ \mathrm{GHz}$",
        xy=(f_m, float(np.min(f_b25))),
        xytext=(2715, 0.922),
        fontsize=8.0,
        color=C_BLUE,
        arrowprops={"arrowstyle": "->", "color": C_BLUE, "lw": 0.9},
    )
    ax.annotate(
        r"$f_+ = 2.940\ \mathrm{GHz}$",
        xy=(f_p, float(np.min(f_b25))),
        xytext=(2948, 0.922),
        fontsize=8.0,
        color=C_BLUE,
        arrowprops={"arrowstyle": "->", "color": C_BLUE, "lw": 0.9},
    )
    ax.set_title("(a) CW-ODMR Zeeman Splitting (Stage 1 GO Target)", loc="left", pad=6)
    ax.set_xlabel("Microwave Frequency (MHz)")
    ax.set_ylabel("Normalized Fluorescence")
    ax.set_ylim(0.865, 1.015)
    ax.grid(True, alpha=0.22, lw=0.6)
    ax.legend(loc="lower left")

    # Panel (b): Pulsed Rabi Oscillations
    ax = axes[0, 1]
    t_ns = np.asarray(data["rabi"]["durations_us"]) * 1000.0
    p0_rabi = np.asarray(data["rabi"]["p0"])
    ax.plot(t_ns, p0_rabi, color=C_VERMILION, lw=1.9, label=r"Lindblad $P(|m_s=0\rangle)$ ($f_R = 10\ \mathrm{MHz}$)")
    ax.axvline(25.0, color=C_GREEN, ls="--", lw=1.1, label=r"$t_{\pi/2} = 25\ \mathrm{ns}$ ($H / R_x(\pi/2)$)")
    ax.axvline(50.0, color=C_BLUE, ls=":", lw=1.2, label=r"$t_\pi = 50\ \mathrm{ns}$ ($X$ gate)")
    ax.scatter([25.0, 50.0], [float(np.interp(25.0, t_ns, p0_rabi)), float(np.interp(50.0, t_ns, p0_rabi))],
               color=[C_GREEN, C_BLUE], s=32, zorder=5)
    ax.set_title("(b) Pulsed Rabi Gate Calibration (Stage 2 Target)", loc="left", pad=6)
    ax.set_xlabel("Microwave Pulse Duration (ns)")
    ax.set_ylabel(r"Spin Population $P(|0\rangle)$")
    ax.set_ylim(0.06, 1.15)
    ax.grid(True, alpha=0.22, lw=0.6)
    ax.legend(loc="upper right", ncol=1)

    # Panel (c): Ramsey T2* vs Hahn Echo T2
    ax = axes[1, 0]
    t_ram = np.asarray(data["ramsey"]["delays_us"])
    p0_ram = np.asarray(data["ramsey"]["p0"])
    t_echo = np.asarray(data["echo"]["delays_us"])
    p0_echo = np.asarray(data["echo"]["p0"])
    ax.plot(t_ram, p0_ram, color=C_AMBER, lw=1.5, ls="-", label=r"Ramsey FID ($T_2^* = 1.2\ \mu\mathrm{s}$, unrefocused)")
    ax.plot(t_echo, p0_echo, color=C_GREEN, lw=2.0, marker="o", ms=3.5, markevery=3,
            label=r"Hahn Echo ($T_2 = 35\ \mu\mathrm{s}$, static-bath refocused)")
    ax.axhline(0.5, color=C_MUTED, ls=":", lw=0.9)
    ax.set_title("(c) Static-Bath Refocusing: Ramsey vs. Hahn Echo", loc="left", pad=6)
    ax.set_xlabel(r"Total Free Evolution Delay $\tau$ ($\mu$s)")
    ax.set_ylabel(r"Recovered Population $P(|0\rangle)$")
    ax.set_xlim(0.0, 12.0)
    ax.set_ylim(0.10, 0.94)
    ax.grid(True, alpha=0.22, lw=0.6)
    ax.legend(loc="lower right")

    # Panel (d): Software Lock-In DSP Spectrum under 50 Hz Vietnam Mains Interference
    ax = axes[1, 1]
    fft_f = np.asarray(data["lockin_demo"]["fft_freqs_hz"])
    fft_db = np.asarray(data["lockin_demo"]["fft_db"])
    ax.plot(fft_f, fft_db, color=C_SLATE, lw=0.9, alpha=0.85)
    ax.axvline(50.0, color=C_VERMILION, ls="--", lw=1.0, alpha=0.8)
    ax.axvline(100.0, color=C_VERMILION, ls=":", lw=0.9, alpha=0.7)
    ax.axvline(337.0, color=C_BLUE, ls="--", lw=1.3)
    snr_val = data["lockin_demo"]["estimated_snr_db"]
    c_rec = data["lockin_demo"]["recovered_contrast_pct"]
    ax.annotate(
        "50/100 Hz VN\nmains hum",
        xy=(50.0, float(np.max(fft_db[(fft_f > 45) & (fft_f < 55)]))),
        xytext=(108.0, -23.0),
        fontsize=8.0,
        color=C_VERMILION,
        arrowprops={"arrowstyle": "->", "color": C_VERMILION, "lw": 0.9},
    )
    ax.annotate(
        f"337 Hz ODMR Lock-In\nContrast = {c_rec:.2f}% (true 2.00%)\nSNR = {snr_val:.1f} dB",
        xy=(337.0, float(np.max(fft_db[(fft_f > 332) & (fft_f < 342)]))),
        xytext=(368.0, -34.0),
        fontsize=8.0,
        color=C_BLUE,
        bbox={"boxstyle": "round,pad=0.3", "fc": "#EFF6FF", "ec": C_BLUE, "lw": 0.8},
        arrowprops={"arrowstyle": "->", "color": C_BLUE, "lw": 1.0},
    )
    ax.set_title("(d) Software Lock-In DSP Rejecting 50 Hz Room Interference", loc="left", pad=6)
    ax.set_xlabel("Photodiode Baseband Frequency (Hz)")
    ax.set_ylabel("Amplitude Spectrum (dBV)")
    ax.set_xlim(0.0, 560.0)
    ax.set_ylim(-100.0, -10.0)
    ax.grid(True, alpha=0.22, lw=0.6)

    pdf_path = out_dir / "fig1_vietqpu_stage0_physics_twin.pdf"
    png_path = out_dir / "fig1_vietqpu_stage0_physics_twin.png"
    fig.savefig(pdf_path)
    fig.savefig(png_path, dpi=300)
    plt.close(fig)
    return pdf_path, png_path


def _draw_ortho_arrow(ax: plt.Axes, pts: list[tuple[float, float]], color: str = C_SLATE, lw: float = 1.4, ls: str = "-") -> None:
    """Draw strictly orthogonal (--|) connector with arrowhead on final segment."""
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    if len(pts) > 2:
        ax.plot(xs[:-1], ys[:-1], color=color, lw=lw, ls=ls, solid_capstyle="round")
    ax.annotate(
        "",
        xy=pts[-1],
        xytext=pts[-2],
        arrowprops={"arrowstyle": "-|>,head_length=0.55,head_width=0.3", "color": color, "lw": lw, "ls": ls},
    )


def plot_architecture_schematic(out_dir: Path) -> tuple[Path, Path]:
    """Generate Graphic-Rich Domain-Glyph System Architecture schematic (Conceptual, 100% Vector)."""
    _apply_pub_style()
    fig, ax = plt.subplots(figsize=(11.2, 6.2), layout="constrained")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 58)
    ax.axis("off")

    ax.text(
        50, 55.6,
        "VietQPU — Fabless Room-Temperature Diamond NV-Center QPU Architecture (Conceptual)",
        ha="center", va="center", fontsize=12.0, fontweight="bold", color="#0F172A",
    )
    ax.text(
        50, 53.0,
        "4 Outsourced Hardware Packages (Bucket A/B)  |  Strict Open QPU-HAL Firewall  |  Zero Cryogenics (300 K)",
        ha="center", va="center", fontsize=8.8, color=C_MUTED,
    )

    # --- LEFT ZONE: Physical Light-Tight Optical & Microwave Core (Packages 1, 2, 4) ---
    core_bg = FancyBboxPatch((2.5, 4.5), 42.5, 45.5, boxstyle="round,pad=0.8", fc="#F8FAFC", ec=C_SLATE, lw=1.4)
    ax.add_patch(core_bg)
    ax.text(23.75, 48.2, "LIGHT-TIGHT OPTICAL & MW ENCLOSURE (300 K)", ha="center", va="center",
            fontsize=9.0, fontweight="bold", color=C_SLATE)

    # 520 nm Laser Glyph
    laser_box = FancyBboxPatch((5.0, 35.5), 14.5, 8.5, boxstyle="round,pad=0.4", fc="#ECFDF5", ec=C_GREEN, lw=1.3)
    ax.add_patch(laser_box)
    ax.text(12.25, 41.3, "520 nm Diode", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#065F46")
    ax.text(12.25, 38.0, "Direct Shunt\n(<15 ns, Lid Safe)", ha="center", va="center", fontsize=7.5, color="#065F46")

    # Green laser beam (orthogonal line)
    _draw_ortho_arrow(ax, [(19.5, 39.8), (27.2, 39.8)], color=C_GREEN, lw=2.2)
    ax.text(23.4, 41.4, "520 nm", ha="center", fontsize=7.5, color=C_GREEN, fontweight="bold")

    # Diamond NV Crystal + Omega Antenna Glyph
    dia_box = FancyBboxPatch((27.5, 32.5), 15.0, 13.0, boxstyle="round,pad=0.4", fc="#EFF6FF", ec=C_BLUE, lw=1.5)
    ax.add_patch(dia_box)
    # Diamond polygon glyph
    diamond_poly = Polygon([[35.0, 43.2], [38.2, 39.8], [35.0, 36.4], [31.8, 39.8]],
                           closed=True, fc="#DBEAFE", ec=C_BLUE, lw=1.3)
    ax.add_patch(diamond_poly)
    # NV spin arrow inside diamond
    ax.annotate("", xy=(35.0, 41.7), xytext=(35.0, 37.9),
                arrowprops={"arrowstyle": "->", "color": C_VERMILION, "lw": 1.6})
    ax.scatter([35.0], [39.8], color=C_VERMILION, s=26, zorder=6)
    ax.text(35.0, 34.4, r"$\mathrm{NV}^-$ Diamond + $\Omega$ PCB" + "\n" + r"2.870 GHz  |  $B_0$ Magnet",
            ha="center", va="center", fontsize=7.6, fontweight="bold", color="#1E3A8A")

    # Red fluorescence downward beam through Dichroic 567 nm + Dielectric LP650 OD6 filter to BPW34 TIA
    _draw_ortho_arrow(ax, [(35.0, 32.5), (35.0, 26.8)], color=C_VERMILION, lw=2.2)
    # Dichroic + Dielectric LP650 Optical Filter bar glyph (OD 8.87 green rejection)
    filt = Rectangle((28.0, 24.4), 14.0, 2.2, fc="#FEE2E2", ec=C_VERMILION, lw=1.2)
    ax.add_patch(filt)
    ax.text(35.0, 25.5, "567 Dichroic + LP650 (OD8.87)", ha="center", va="center", fontsize=6.6, color="#991B1B", fontweight="bold")
    _draw_ortho_arrow(ax, [(35.0, 24.4), (35.0, 19.6)], color=C_VERMILION, lw=2.0)

    # Photodiode TIA Box
    tia_box = FancyBboxPatch((26.8, 9.2), 16.4, 10.0, boxstyle="round,pad=0.4", fc="#FFF7ED", ec=C_VERMILION, lw=1.3)
    ax.add_patch(tia_box)
    # Small triangle op-amp glyph
    opamp = Polygon([[28.6, 15.8], [28.6, 12.2], [31.8, 14.0]], closed=True, fc="white", ec=C_VERMILION, lw=1.1)
    ax.add_patch(opamp)
    ax.text(37.2, 15.3, "BPW34 + TIA", ha="center", va="center", fontsize=8.2, fontweight="bold", color="#9A3412")
    ax.text(35.0, 11.2, "Photocurrent → Voltage", ha="center", va="center", fontsize=7.4, color="#9A3412")

    # Microwave Chain Box (Bottom Left inside/attached)
    mw_box = FancyBboxPatch((5.0, 9.2), 17.5, 17.0, boxstyle="round,pad=0.4", fc="#FAF5FF", ec=C_PURPLE, lw=1.3)
    ax.add_patch(mw_box)
    ax.text(13.75, 24.0, "2.87 GHz RF Chain", ha="center", va="center", fontsize=8.4, fontweight="bold", color="#6B21A8")
    ax.text(13.75, 19.8, "ADF4351 Synth\n+ HMC241 (<10 ns)\n+ IQ Mixer + 1W PA", ha="center", va="center",
            fontsize=7.5, color="#581C87")
    # Mini sine wave glyph inside MW box (cleanly separated above caption)
    xs_w = np.linspace(7.5, 20.0, 60)
    ys_w = 13.8 + 1.4 * np.sin(2.0 * np.pi * (xs_w - 7.5) / 3.1)
    ax.plot(xs_w, ys_w, color=C_PURPLE, lw=1.3)
    ax.text(13.75, 10.4, r"50 $\Omega$ Coax SMA", ha="center", fontsize=7.2, color="#6B21A8")

    # Orthogonal RF arrow from MW Chain to Diamond Omega Antenna
    _draw_ortho_arrow(ax, [(22.5, 22.0), (24.8, 22.0), (24.8, 36.2), (27.5, 36.2)], color=C_PURPLE, lw=1.6)

    # --- CENTER ZONE: Real-Time Control & Signal Recovery (Open Layer) ---
    ctrl_bg = FancyBboxPatch((49.0, 4.5), 24.5, 45.5, boxstyle="round,pad=0.8", fc="#FFFFFF", ec=C_BLUE, lw=1.4)
    ax.add_patch(ctrl_bg)
    ax.text(61.25, 48.2, "OPEN CONTROL & DSP STACK", ha="center", va="center",
            fontsize=9.0, fontweight="bold", color=C_BLUE)

    # RP2040 / FPGA Pulse Sequencer
    pio_box = FancyBboxPatch((51.2, 31.0), 20.1, 14.2, boxstyle="round,pad=0.4", fc="#EFF6FF", ec=C_BLUE, lw=1.3)
    ax.add_patch(pio_box)
    ax.text(61.25, 43.0, "RP2040 PIO / FPGA", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#1E3A8A")
    ax.text(61.25, 39.8, "8 ns Deterministic Pulses", ha="center", va="center", fontsize=7.5, color="#1E3A8A")
    # Mini digital pulse timing waveform glyph
    px = [53.2, 55.0, 55.0, 58.2, 58.2, 60.5, 60.5, 63.0, 63.0, 69.0]
    py = [34.0, 34.0, 37.0, 37.0, 34.0, 34.0, 37.0, 37.0, 34.0, 34.0]
    ax.plot(px, py, color=C_BLUE, lw=1.5)
    ax.text(61.25, 32.3, "Laser Init  →  MW τ  →  Read", ha="center", fontsize=7.1, color=C_SLATE)

    # Software Lock-In DSP
    dsp_box = FancyBboxPatch((51.2, 9.2), 20.1, 16.5, boxstyle="round,pad=0.4", fc="#FFFBEB", ec=C_AMBER, lw=1.3)
    ax.add_patch(dsp_box)
    ax.text(61.25, 23.6, "Software Lock-In DSP", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#92400E")
    ax.text(61.25, 20.1, "24-bit ADC  |  337 Hz I/Q\nRejects 50 Hz Mains Hum", ha="center", va="center",
            fontsize=7.4, color="#92400E")
    # Mini Lorentzian dip glyph
    lx = np.linspace(53.5, 69.0, 60)
    ly = 15.2 - 3.2 / (1.0 + ((lx - 61.25) / 1.5) ** 2)
    ax.plot(lx, ly, color=C_AMBER, lw=1.6)
    ax.text(61.25, 10.6, "Recovers 1–5% ODMR Dip", ha="center", fontsize=7.1, color="#92400E")

    # Orthogonal control arrows: RP2040 -> Laser & MW, TIA -> Lock-In DSP
    _draw_ortho_arrow(ax, [(51.2, 41.5), (46.8, 41.5), (46.8, 45.8), (12.25, 45.8), (12.25, 44.2)], color=C_GREEN, lw=1.3, ls="--")
    _draw_ortho_arrow(ax, [(51.2, 34.5), (46.3, 34.5), (46.3, 6.2), (13.75, 6.2), (13.75, 9.0)], color=C_PURPLE, lw=1.3, ls="--")
    _draw_ortho_arrow(ax, [(43.2, 14.2), (51.0, 14.2)], color=C_VERMILION, lw=1.6)
    ax.text(48.6, 15.6, "Analog", ha="center", fontsize=7.0, color=C_VERMILION,
            bbox={"boxstyle": "square,pad=0.1", "fc": "white", "ec": "none"})

    # --- IP FIREWALL LINE ---
    ax.plot([75.8, 75.8], [4.5, 49.8], color=C_VERMILION, ls=(0, (4, 3)), lw=1.6)
    ax.text(75.8, 51.3, "IP FIREWALL", ha="center", va="center", fontsize=7.6, fontweight="bold", color=C_VERMILION)

    # --- RIGHT ZONE: QPU-HAL, Bloch Sphere & External Cloud/OS ---
    hal_bg = FancyBboxPatch((78.0, 4.5), 19.8, 45.5, boxstyle="round,pad=0.8", fc="#F1F5F9", ec=C_SLATE, lw=1.4)
    ax.add_patch(hal_bg)
    ax.text(87.9, 48.2, "QPU-HAL & CLOUD/OS", ha="center", va="center",
            fontsize=8.8, fontweight="bold", color=C_SLATE)

    # OpenQASM Compiler + Virtual-Z box
    qasm_box = FancyBboxPatch((80.0, 31.0), 15.8, 14.2, boxstyle="round,pad=0.4", fc="white", ec=C_SLATE, lw=1.2)
    ax.add_patch(qasm_box)
    ax.text(87.9, 43.0, "OpenQASM HAL", ha="center", va="center", fontsize=8.3, fontweight="bold", color=C_SLATE)
    ax.text(87.9, 39.2, "Rx, Ry, H, X, Y\n+ Zero-Time Virtual-Z", ha="center", va="center", fontsize=7.4, color=C_SLATE)
    # Mini circuit glyph (strict zorder: wire behind filled boxes behind labels!)
    ax.plot([81.6, 94.2], [34.2, 34.2], color=C_SLATE, lw=1.1, zorder=3)
    for gx, glbl in [(84.0, "H"), (88.0, "Rz"), (91.8, "M")]:
        gb = Rectangle((gx - 1.35, 32.8), 2.7, 2.8, fc="#E2E8F0", ec=C_SLATE, lw=0.9, zorder=4)
        ax.add_patch(gb)
        ax.text(gx, 34.2, glbl, ha="center", va="center", fontsize=7.2, fontweight="bold", color=C_SLATE, zorder=5)

    # Bloch sphere glyph + External Cloud / OS
    bloch_box = FancyBboxPatch((80.0, 9.2), 15.8, 16.5, boxstyle="round,pad=0.4", fc="white", ec=C_BLUE, lw=1.2)
    ax.add_patch(bloch_box)
    ax.text(87.9, 23.6, "Quantum OS / Cloud", ha="center", va="center", fontsize=8.2, fontweight="bold", color=C_BLUE)
    # Bloch sphere circle + equator + state arrow
    bc = Circle((87.9, 16.5), radius=3.8, fc="#EFF6FF", ec=C_BLUE, lw=1.1)
    ax.add_patch(bc)
    th = np.linspace(0, 2 * np.pi, 60)
    ax.plot(87.9 + 3.8 * np.cos(th), 16.5 + 1.1 * np.sin(th), color=C_BLUE, ls=":", lw=0.9)
    ax.annotate("", xy=(89.9, 19.2), xytext=(87.9, 16.5),
                arrowprops={"arrowstyle": "->", "color": C_VERMILION, "lw": 1.6})
    ax.text(87.9, 21.1, r"$|0\rangle$", ha="center", fontsize=7.3, color=C_SLATE)
    ax.text(87.9, 11.4, r"$|1\rangle$  (REST / JSON)", ha="center", fontsize=7.1, color=C_SLATE)

    # Bidirectional orthogonal arrows across HAL firewall
    _draw_ortho_arrow(ax, [(80.0, 38.0), (71.5, 38.0)], color=C_BLUE, lw=1.5)
    _draw_ortho_arrow(ax, [(71.3, 17.5), (79.8, 17.5)], color=C_AMBER, lw=1.5)
    _draw_ortho_arrow(ax, [(87.9, 25.7), (87.9, 30.8)], color=C_SLATE, lw=1.3)

    pdf_path = out_dir / "fig2_vietqpu_architecture_schematic.pdf"
    png_path = out_dir / "fig2_vietqpu_architecture_schematic.png"
    fig.savefig(pdf_path)
    fig.savefig(png_path, dpi=300)
    plt.close(fig)
    return pdf_path, png_path


def main() -> None:
    out_dir = ROOT / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Generate Stage 1 CAD & PCB artifacts
    cad_dir = ROOT / "hardware" / "cad"
    scad_path, pcb_spec_path = write_stage1_hardware_artifacts(cad_dir)

    # 2. Run Digital Twin physics simulations
    params = NVParameters(
        temperature_k=300.0,
        strain_e_mhz=1.5,
        t1_us=3000.0,
        t2_star_us=1.2,
        t2_echo_us=35.0,
        odmr_contrast=0.06,
        linewidth_mhz=6.0,
        init_polarization=0.88,
    )
    freqs = np.linspace(2710.0, 3030.0, 641)
    cw_b0 = simulate_cw_odmr(freqs, b_lab_g=[0.0, 0.0, 0.0], params=params, single_axis_index=0)
    b25_vec = (25.0 * NV_CRYSTAL_AXES[0]).tolist()
    cw_b25 = simulate_cw_odmr(freqs, b_lab_g=b25_vec, params=params, single_axis_index=0)

    rabi = simulate_rabi(np.linspace(0.0, 0.30, 121), rabi_freq_mhz=10.0, params=params)
    ramsey = simulate_ramsey(np.linspace(0.0, 12.0, 181), detuning_mhz=1.2, rabi_freq_mhz=25.0, params=params)
    echo = simulate_hahn_echo(np.linspace(0.0, 12.0, 31), rabi_freq_mhz=25.0, params=params)

    # 3. Run Software Lock-In DSP verification under harsh 50 Hz Vietnam room noise
    fs = 48000.0
    stream = synthesize_noisy_photodiode_stream(
        dc_voltage_v=2.0,
        odmr_drop_fraction=0.02,
        duration_s=0.6,
        sample_rate_hz=fs,
        mod_freq_hz=337.0,
        mains_50hz_amp_v=0.15,
        white_noise_std_v=0.08,
        seed=42,
    )
    lockin_res = demodulate_lockin(stream, sample_rate_hz=fs, mod_freq_hz=337.0)
    y_ac = stream - np.mean(stream)
    fft_freqs = np.fft.rfftfreq(y_ac.size, d=1.0 / fs)
    fft_amp = (2.0 / y_ac.size) * np.abs(np.fft.rfft(y_ac))
    fft_db = 20.0 * np.log10(np.maximum(fft_amp, 1e-12))
    keep = fft_freqs <= 600.0

    # 4. Run QPU-HAL OpenQASM benchmarks
    cal = HardwareCalibration(rabi_freq_mhz=10.0, tick_ns=8.0)
    hal = VietQPUHAL(driver=DigitalTwinDriver(params=params, dt_us=0.002), calibration=cal)
    hal_hadamard = hal.run_qasm("OPENQASM 2.0;\nqreg q[1];\nh q[0];\nmeasure q[0];\n", shots=4096, seed=10)
    hal_virtual_z = hal.run_qasm(
        "OPENQASM 2.0;\nqreg q[1];\nry(pi/2) q[0];\nrz(pi/2) q[0];\nrx(pi/2) q[0];\nmeasure q[0];\n",
        shots=4096,
        seed=11,
    )

    plot_data = {
        "cw_odmr_b0": cw_b0,
        "cw_odmr_b25": cw_b25,
        "rabi": rabi,
        "ramsey": ramsey,
        "echo": echo,
        "lockin_demo": {
            "fft_freqs_hz": fft_freqs[keep],
            "fft_db": fft_db[keep],
            "estimated_snr_db": lockin_res.estimated_snr_db,
            "recovered_contrast_pct": 100.0 * lockin_res.fractional_contrast,
        },
    }

    fig1_pdf, fig1_png = plot_physics_twin_dashboard(out_dir, plot_data)
    fig2_pdf, fig2_png = plot_architecture_schematic(out_dir)

    def _rel(p: Path) -> str:
        return p.resolve().relative_to(ROOT.resolve()).as_posix()

    report = {
        "project": "VietQPU",
        "stage": "Stage 0 Verification",
        "hardware_executed": False,
        "constants": {
            "d_zero_field_mhz": D_ZERO_FIELD_MHZ,
            "gamma_nv_mhz_per_g": GAMMA_NV_MHZ_PER_G,
        },
        "stage1_cad_scad": _rel(scad_path),
        "stage1_pcb_spec": _rel(pcb_spec_path),
        "zeeman_b25_transitions_mhz": cw_b25["transitions_mhz"][0],
        "rabi_pi_pulse_ns": rabi["pi_pulse_us"] * 1000.0,
        "ramsey_p0_at_4us": float(np.interp(4.0, ramsey["delays_us"], ramsey["p0"])),
        "echo_p0_at_4us": float(np.interp(4.0, echo["delays_us"], echo["p0"])),
        "lockin_true_contrast_pct": 2.0,
        "lockin_recovered_contrast_pct": round(100.0 * lockin_res.fractional_contrast, 4),
        "lockin_snr_db": round(lockin_res.estimated_snr_db, 2),
        "hal_hadamard_p0": round(hal_hadamard["execution"]["p0_exact"], 4),
        "hal_virtual_z_return_p0": round(hal_virtual_z["execution"]["p0_exact"], 4),
        "figures": {
            "physics_twin_pdf": _rel(fig1_pdf),
            "physics_twin_png": _rel(fig1_png),
            "architecture_pdf": _rel(fig2_pdf),
            "architecture_png": _rel(fig2_png),
        },
    }
    report_path = out_dir / "stage0_verification_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
