"""Digital Dual-Phase Software Lock-In Amplifier for Low-Cost ODMR Readout.

Enables a $3 silicon photodiode + 24-bit audio/ADC frontend to recover 1-5%
ODMR and pulsed-Rabi fluorescence contrast buried below strong 50 Hz Vietnam
AC power-line interference and room-temperature electronic noise.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class LockInResult:
    """Output of a single frequency/delay dwell window lock-in demodulation."""

    in_phase_x: float
    quadrature_y: float
    amplitude_r: float
    phase_rad: float
    dc_mean: float
    fractional_contrast: float
    estimated_snr_db: float
    n_cycles_integrated: int


def demodulate_lockin(
    samples: np.ndarray,
    sample_rate_hz: float,
    mod_freq_hz: float,
    ref_phase_rad: float = 0.0,
) -> LockInResult:
    """Perform exact integer-cycle dual-phase lock-in demodulation.

    Truncates the buffer to an exact integer number of modulation periods so
    DC offset and orthogonal harmonics cancel cleanly, and estimates noise floor
    from adjacent off-modulation sideband bins for unbiased SNR reporting.
    """
    y = np.asarray(samples, dtype=np.float64)
    if y.ndim != 1 or y.size < 32:
        raise ValueError("samples must be a 1D array with at least 32 points.")
    if sample_rate_hz <= 2.0 * mod_freq_hz or mod_freq_hz <= 0.0:
        raise ValueError("Nyquist violation: require sample_rate_hz > 2 * mod_freq_hz > 0.")

    samples_per_cycle = sample_rate_hz / mod_freq_hz
    n_cycles = int(np.floor(y.size / samples_per_cycle))
    if n_cycles < 4:
        raise ValueError(f"Need at least 4 full modulation cycles, got {n_cycles}.")

    n_used = int(round(n_cycles * samples_per_cycle))
    y_trim = y[:n_used]
    t = np.arange(n_used, dtype=np.float64) / sample_rate_hz
    dc_mean = float(np.mean(y_trim))
    y_ac = y_trim - dc_mean

    # Square-wave MW modulation fundamental Fourier amplitude is (2/pi)*Delta_V_pp:
    # Multiplying by 2*cos and 2*sin recovers the fundamental tone amplitude A_1.
    omega = 2.0 * np.pi * mod_freq_hz
    ref_i = 2.0 * np.cos(omega * t + ref_phase_rad)
    ref_q = 2.0 * np.sin(omega * t + ref_phase_rad)

    x_val = float(np.mean(y_ac * ref_i))
    y_val = float(np.mean(y_ac * ref_q))
    amp_r = float(np.hypot(x_val, y_val))
    phase = float(np.arctan2(y_val, x_val))

    # Convert fundamental amplitude back to peak-to-peak square-wave fluorescence drop:
    # For square wave switching between V0 and V0*(1 - c):
    #   H = c * V0,  V_dc = V0 - H/2  =>  V0 = V_dc + H/2,  c = H / (V_dc + H/2).
    pp_signal = 0.5 * np.pi * amp_r
    v_high_est = abs(dc_mean) + 0.5 * pp_signal
    fractional_contrast = float(pp_signal / v_high_est) if v_high_est > 1e-12 else 0.0

    # Estimate local noise amplitude at nearby off-carrier frequencies via FFT
    fft_mag = (2.0 / n_used) * np.abs(np.fft.rfft(y_ac))
    fft_freqs = np.fft.rfftfreq(n_used, d=1.0 / sample_rate_hz)
    # Exclude carrier +-15 Hz and 50 Hz mains harmonics
    mask = (np.abs(fft_freqs - mod_freq_hz) > 15.0) & (np.abs(fft_freqs - mod_freq_hz) < 120.0)
    for mains_harm in (50.0, 100.0, 150.0, 200.0, 250.0, 300.0, 350.0, 400.0, 450.0):
        mask &= np.abs(fft_freqs - mains_harm) > 5.0
    if not np.any(mask):
        raise RuntimeError("Insufficient sideband FFT bins for unbiased SNR estimation.")
    noise_rms = float(np.sqrt(np.mean(fft_mag[mask] ** 2)))
    snr_db = float(20.0 * np.log10(max(amp_r, 1e-15) / max(noise_rms, 1e-15)))

    return LockInResult(
        in_phase_x=x_val,
        quadrature_y=y_val,
        amplitude_r=amp_r,
        phase_rad=phase,
        dc_mean=dc_mean,
        fractional_contrast=fractional_contrast,
        estimated_snr_db=snr_db,
        n_cycles_integrated=n_cycles,
    )


def synthesize_noisy_photodiode_stream(
    dc_voltage_v: float,
    odmr_drop_fraction: float,
    duration_s: float = 0.5,
    sample_rate_hz: float = 48000.0,
    mod_freq_hz: float = 337.0,
    mains_50hz_amp_v: float = 0.12,
    white_noise_std_v: float = 0.08,
    drift_v_per_s: float = 0.04,
    seed: int = 42,
) -> np.ndarray:
    """Synthesize a harsh room-desk photodiode voltage stream with 50 Hz hum and drift.

    MW ON (half-cycle): fluorescence drops by ``odmr_drop_fraction * dc_voltage_v``.
    MW OFF (half-cycle): fluorescence stays at ``dc_voltage_v``.
    """
    n_samples = int(round(duration_s * sample_rate_hz))
    t = np.arange(n_samples, dtype=np.float64) / sample_rate_hz
    rng = np.random.default_rng(seed)

    # Square wave in {0, 1} at mod_freq_hz (in-phase with cos > 0 -> MW OFF, cos < 0 -> MW ON)
    mw_on = (np.cos(2.0 * np.pi * mod_freq_hz * t) < 0.0).astype(np.float64)
    signal = dc_voltage_v * (1.0 - odmr_drop_fraction * mw_on)

    # Realistic Vietnam room interference: 50 Hz + 100 Hz (fluorescent/LED lighting) + drift + white noise
    hum = mains_50hz_amp_v * np.sin(2.0 * np.pi * 50.0 * t + 0.7) + 0.45 * mains_50hz_amp_v * np.sin(
        2.0 * np.pi * 100.0 * t + 1.3
    )
    drift = drift_v_per_s * (t - 0.5 * duration_s)
    noise = rng.normal(0.0, white_noise_std_v, size=n_samples)
    return signal + hum + drift + noise
