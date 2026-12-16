#!/usr/bin/env python3
"""
Synthesize realistic Nagoya City Bus (NS-355, Inline-6 Turbo Diesel) Audio Assets
=================================================================================
Generates 7 mono 44.1 kHz 16-bit PCM WAV files in assets/audio/bus_nagoya/
for Godot 4 AudioStreamPlayer3D spatialization + dynamic RPM/gear/load blending,
plus a 13-second dynamic drive cycle preview (bus_nagoya_drive_preview.wav).

Physical modeling DSP (pure NumPy + FFT circular filtering -> 100% click-free loops):
  1. bus_diesel_idle_loop.wav   — 650 RPM inline-6 diesel chug + injector clatter + fan
  2. bus_diesel_load_loop.wav   — 1450 RPM heavy diesel torque pull + exhaust bark
  3. bus_turbo_trans_loop.wav   — Japanese city bus gearbox planetary whine + turbo spool
  4. bus_tire_road_loop.wav     — Heavy radial bus tires rolling on urban asphalt
  5. bus_air_brake_stop.wav     — Pneumatic air brake vent (PSHHH!) + leveling puff
  6. bus_door_air_open.wav      — Pneumatic folding door hiss + restrained Nagoya chime
  7. bus_door_close_depart.wav  — Soft departure alert + door seal + brake release psst
"""

import os
import wave
import numpy as np

SR = 44100
REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
OUT_DIR = os.path.join(REPO, "assets", "audio", "bus_nagoya")
os.makedirs(OUT_DIR, exist_ok=True)


def save_wav_mono(path: str, samples: np.ndarray, peak: float = 0.88) -> None:
    x = np.asarray(samples, dtype=np.float64)
    x = x - np.mean(x)
    m = np.max(np.abs(x))
    if m > 1e-9:
        x = x * (peak / m)
    pcm = np.clip(np.round(x * 32767.0), -32768, 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    rms = float(np.sqrt(np.mean((pcm / 32768.0) ** 2)))
    print(f"  [WAV] {os.path.basename(path):30s}  {len(pcm)/SR:5.2f}s  RMS={rms:.3f}")


def fft_eq(x: np.ndarray, gain_fn) -> np.ndarray:
    """Zero-phase circular FFT filter (preserves exact loop periodicity)."""
    n = len(x)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    spec = np.fft.rfft(x)
    gains = gain_fn(freqs)
    gains[0] = 0.0  # kill DC
    return np.fft.irfft(spec * gains, n=n)


def bandpass_gain(freqs: np.ndarray, f_lo: float, f_hi: float, order: float = 2.0) -> np.ndarray:
    f = np.maximum(freqs, 1e-3)
    hp = 1.0 / np.sqrt(1.0 + (f_lo / f) ** (2.0 * order))
    lp = 1.0 / np.sqrt(1.0 + (f / f_hi) ** (2.0 * order))
    return hp * lp


def resonant_peak(freqs: np.ndarray, fc: float, q: float, gain_db: float) -> np.ndarray:
    """Smooth resonant formant boost in linear magnitude."""
    f = np.maximum(freqs, 1e-3)
    bw = fc / max(q, 0.2)
    bell = np.exp(-0.5 * ((f - fc) / bw) ** 2)
    lin = 10.0 ** (gain_db / 20.0)
    return 1.0 + (lin - 1.0) * bell


def make_pinkish_noise(n: int, rng: np.random.Generator, beta: float = 1.0) -> np.ndarray:
    """Periodic 1/f^beta noise (inherently seamless loop)."""
    white = rng.standard_normal(n)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    spec = np.fft.rfft(white)
    scale = np.ones_like(freqs)
    scale[1:] = (freqs[1:] / 100.0) ** (-0.5 * beta)
    scale[0] = 0.0
    out = np.fft.irfft(spec * scale, n=n)
    return out / (np.std(out) + 1e-9)


def synth_inline6_diesel(duration_target: float, rpm: float, load_amt: float, seed: int) -> np.ndarray:
    """
    Physically modeled 4-stroke inline-6 heavy diesel engine (Isuzu 6HK1 / Fuso 6M60 style).
    - 3 cylinder firings per revolution -> 6 distinct cylinders per 2 revolutions (full 4-stroke cycle).
    - Exact integer number of 6-cylinder cycles -> 100% seamless loop with zero boundary click!
    """
    rng = np.random.default_rng(seed)
    f_fire_nom = (rpm / 60.0) * 3.0       # firing frequency (Hz)
    f_cycle_nom = f_fire_nom / 6.0        # full 6-cylinder 4-stroke cycle (Hz)
    n_cycles = max(4, int(round(duration_target * f_cycle_nom)))
    dur = n_cycles / f_cycle_nom
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Very subtle organic governor speed micro-wandering (periodic over whole loop!)
    wobble_cycles = 2
    phase_mod = (
        0.0022 * np.sin(2.0 * np.pi * wobble_cycles * t / dur)
        + 0.0014 * np.cos(2.0 * np.pi * (wobble_cycles + 3) * t / dur + 0.7)
    )
    # Periodic firing phase
    n_firings = n_cycles * 6

    # Cylinder-to-cylinder compression/injector signature (firing order 1-5-3-6-2-4)
    cyl_amp = np.array([1.04, 0.93, 1.02, 0.96, 1.07, 0.91], dtype=np.float64)
    cyl_knock = np.array([1.10, 0.86, 1.02, 0.92, 1.15, 0.88], dtype=np.float64)

    # 1. Combustion pressure pulse train (steep rise + exponential exhaust decay)
    pulse_exhaust = np.zeros(n, dtype=np.float64)
    pulse_knock = np.zeros(n, dtype=np.float64)
    period_samp = n / float(n_firings)

    # Pulse template lengths
    exh_len = int(min(period_samp * 1.45, SR * 0.055))
    exh_t = np.arange(exh_len, dtype=np.float64) / SR
    tau_rise = 0.0016 if load_amt > 0.5 else 0.0022
    tau_fall = 0.0095 if load_amt > 0.5 else 0.0135
    exh_shape = (1.0 - np.exp(-exh_t / tau_rise)) * np.exp(-exh_t / tau_fall)
    exh_shape -= np.mean(exh_shape)

    knk_len = int(SR * 0.010)
    knk_t = np.arange(knk_len, dtype=np.float64) / SR
    knk_env = np.exp(-knk_t / 0.0018) * (1.0 - np.exp(-knk_t / 0.00025))

    for k in range(n_firings):
        ci = k % 6
        jitter = rng.uniform(-0.0005, 0.0005) * SR
        idx0 = int(round(k * period_samp + jitter + phase_mod[int(k * period_samp) % n] * period_samp)) % n
        amp = cyl_amp[ci] * rng.uniform(0.94, 1.06)
        # Circularly add exhaust pulse
        idxs = (idx0 + np.arange(exh_len)) % n
        pulse_exhaust[idxs] += amp * exh_shape

        # High-pressure diesel fuel injection knock burst (pitched micro-ring + noise)
        k_amp = cyl_knock[ci] * rng.uniform(0.85, 1.18)
        k_noise = rng.standard_normal(knk_len) * 0.55 + np.sin(2.0 * np.pi * (1750.0 + rng.uniform(-180, 180)) * knk_t) * 0.45
        k_idxs = (idx0 + np.arange(knk_len)) % n
        pulse_knock[k_idxs] += k_amp * knk_env * k_noise

    # 2. Warm low-order exhaust body & crankshaft rumble (NO harsh upper buzz!)
    base_phase = 2.0 * np.pi * (n_firings * t / dur + 0.12 * phase_mod)
    sub_phase = 2.0 * np.pi * (n_cycles * t / dur)
    harmonics = (
        0.72 * np.sin(base_phase)                                    # Deep firing fundamental (1x)
        + 0.42 * np.sin(2.0 * base_phase + 0.35)                     # 2nd harmonic (warm chest)
        + (0.18 + 0.14 * load_amt) * np.sin(3.0 * base_phase + 1.1)  # 3rd harmonic (heavy diesel throat)
        + (0.07 + 0.08 * load_amt) * np.sin(4.0 * base_phase + 0.4)  # 4th harmonic (restrained)
        + 0.40 * np.sin(3.0 * sub_phase + 0.5)                       # 1/2 firing order (crankshaft)
        + 0.28 * np.sin(2.0 * sub_phase + 1.4)                       # 1/3 firing order (bus chassis throb)
        + 0.18 * np.sin(1.0 * sub_phase + 0.2)                       # Full 4-stroke cycle breathing
    )

    # 2b. REAL exhaust gas turbulence modulated by cylinder pressure pulses!
    # Real diesel exhaust isn't a pure oscillator: it's hot air rushing through a heavy muffler.
    pulse_env = np.clip(pulse_exhaust / (np.max(np.abs(pulse_exhaust)) + 1e-9), -1.0, 1.0)
    gas_noise = make_pinkish_noise(n, rng, beta=1.35)
    gas_exhaust = gas_noise * (0.55 + 0.45 * np.maximum(0.0, pulse_env))

    # Gentle linear blend + soft warm analog saturation (ZERO harsh clipping!)
    p_norm = pulse_exhaust / (np.std(pulse_exhaust) + 1e-9)
    h_norm = harmonics / (np.std(harmonics) + 1e-9)
    g_norm = gas_exhaust / (np.std(gas_exhaust) + 1e-9)
    exhaust_raw = p_norm * (0.48 + 0.16 * load_amt) + h_norm * 0.44 + g_norm * (0.46 + 0.22 * load_amt)
    exhaust_sat = np.tanh(exhaust_raw * (0.68 + 0.18 * load_amt))

    # Shape exhaust through heavy Japanese city-bus muffler + rear engine bay cavity
    def exhaust_eq(f):
        lp_cut = 540.0 if load_amt < 0.5 else 980.0
        g = bandpass_gain(f, 26.0, lp_cut, order=2.6)
        g *= resonant_peak(f, 62.0 if load_amt < 0.5 else 98.0, 1.2, 6.5)    # heavy bus sub-chest
        g *= resonant_peak(f, 138.0 if load_amt < 0.5 else 210.0, 1.7, 3.8)  # warm muffler bark
        g *= resonant_peak(f, 340.0, 2.0, 2.0 if load_amt > 0.5 else 0.4)    # restrained throat
        return g

    exhaust_shaped = fft_eq(exhaust_sat, exhaust_eq)
    exhaust_shaped /= (np.std(exhaust_shaped) + 1e-9)

    # Shape diesel injection clatter (subtle woody cast-iron knock around 850 - 2200 Hz)
    knock_shaped = fft_eq(
        pulse_knock,
        lambda f: bandpass_gain(f, 750.0, 2350.0, order=2.2)
        * resonant_peak(f, 1350.0, 1.8, 3.2),
    )
    knock_shaped /= (np.std(knock_shaped) + 1e-9)

    # 3. Cooling fan & intake air rush (softly modulated at firing rate)
    air_noise = make_pinkish_noise(n, rng, beta=1.30)
    air_shaped = fft_eq(air_noise, lambda f: bandpass_gain(f, 140.0, 1650.0, order=1.8))
    air_shaped *= (0.88 + 0.12 * np.sin(base_phase))
    air_shaped /= (np.std(air_shaped) + 1e-9)

    # 4. Subtle turbocharger airflow spool under load (mostly air, faint whistle)
    turbo = np.zeros(n, dtype=np.float64)
    if load_amt > 0.5:
        n_t = int(round(2050.0 * dur))
        t_whistle = np.sin(2.0 * np.pi * n_t * t / dur)
        t_air = fft_eq(make_pinkish_noise(n, rng, beta=0.75), lambda f: bandpass_gain(f, 1450.0, 3400.0, order=2.6))
        t_air /= (np.std(t_air) + 1e-9)
        turbo = (0.20 * t_whistle + 0.80 * t_air) * 0.048

    # Mix layers cleanly (deep, heavy, organic diesel — zero chainsaw buzz!)
    knock_gain = 0.14 if load_amt < 0.5 else 0.11
    air_gain = 0.18 if load_amt < 0.5 else 0.24
    mix = exhaust_shaped * 0.86 + knock_shaped * knock_gain + air_shaped * air_gain + turbo
    return np.tanh(mix * 0.82)


def synth_turbo_trans_loop(duration: float = 4.0, seed: int = 303) -> np.ndarray:
    """Signature Japanese city bus gearbox planetary hum + soft turbo airflow."""
    rng = np.random.default_rng(seed)
    n = int(round(duration * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Soft mechanical gear mesh (dominated by resonant filtered air/mesh noise, subtle tonal core)
    k1 = int(round(390.0 * duration))
    k2 = int(round(780.0 * duration))
    kt = int(round(2180.0 * duration))

    am = 1.0 + 0.08 * np.sin(2.0 * np.pi * int(round(11.0 * duration)) * t / duration)
    gear_tone = (
        0.52 * np.sin(2.0 * np.pi * k1 * t / duration)
        + 0.20 * np.sin(2.0 * np.pi * k2 * t / duration + 0.4)
    ) * am
    turbo_tone = 0.14 * np.sin(2.0 * np.pi * kt * t / duration)

    air = make_pinkish_noise(n, rng, beta=1.0)
    air_bp = fft_eq(
        air,
        lambda f: bandpass_gain(f, 320.0, 2900.0, order=2.2)
        * resonant_peak(f, 390.0, 3.2, 6.0)
        * resonant_peak(f, 780.0, 3.5, 4.5)
        * resonant_peak(f, 2180.0, 4.0, 3.0),
    )
    air_bp /= (np.std(air_bp) + 1e-9)

    mix = gear_tone * 0.24 + turbo_tone * 0.12 + air_bp * 0.72
    return fft_eq(mix, lambda f: bandpass_gain(f, 220.0, 3400.0, order=2.0))


def synth_tire_road_loop(duration: float = 4.0, seed: int = 404) -> np.ndarray:
    """Heavy radial bus tire rolling hum + asphalt cavity rumble."""
    rng = np.random.default_rng(seed)
    n = int(round(duration * SR))
    t = np.arange(n, dtype=np.float64) / SR

    rumble = make_pinkish_noise(n, rng, beta=1.65)
    rumble = fft_eq(
        rumble,
        lambda f: bandpass_gain(f, 34.0, 950.0, order=1.8)
        * resonant_peak(f, 78.0, 1.5, 5.0)
        * resonant_peak(f, 235.0, 1.6, 3.5),
    )
    # Subtle tread cadence modulation (tire rotation ~3.2 Hz at cruise)
    tread_mod = 1.0 + 0.08 * np.sin(2.0 * np.pi * int(round(3.5 * duration)) * t / duration)
    tread_hiss = make_pinkish_noise(n, rng, beta=0.95)
    tread_hiss = fft_eq(tread_hiss, lambda f: bandpass_gain(f, 450.0, 2600.0, order=2.0))

    mix = (rumble / (np.std(rumble) + 1e-9)) * 0.78 * tread_mod + (tread_hiss / (np.std(tread_hiss) + 1e-9)) * 0.24
    return mix


def synth_air_brake_stop(seed: int = 505) -> np.ndarray:
    """Iconic Japanese city bus pneumatic air brake release (PSHHHH-tsss!) + valve clunk."""
    rng = np.random.default_rng(seed)
    dur = 1.20
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # 1. Metallic air-valve mechanical click at t=0.01s
    click_t = np.maximum(0.0, t - 0.01)
    click_env = np.where(t >= 0.01, np.exp(-click_t / 0.012), 0.0)
    click = click_env * (
        0.55 * np.sin(2.0 * np.pi * 240.0 * click_t)
        + 0.35 * np.sin(2.0 * np.pi * 620.0 * click_t)
        + 0.30 * rng.standard_normal(n)
    )

    # 2. Primary high-pressure compressed-air vent burst (0.015s -> 0.70s)
    w = rng.standard_normal(n)
    hiss_hi = fft_eq(w, lambda f: bandpass_gain(f, 2200.0, 9200.0, order=2.0) * resonant_peak(f, 4600.0, 1.6, 4.0))
    hiss_mid = fft_eq(w, lambda f: bandpass_gain(f, 950.0, 3400.0, order=2.0) * resonant_peak(f, 1800.0, 1.8, 3.0))
    hiss_hi /= (np.std(hiss_hi) + 1e-9)
    hiss_mid /= (np.std(hiss_mid) + 1e-9)

    b1_t = np.maximum(0.0, t - 0.015)
    env_hi = np.where(t >= 0.015, (1.0 - np.exp(-b1_t / 0.008)) * np.exp(-b1_t / 0.145), 0.0)
    env_mid = np.where(t >= 0.015, (1.0 - np.exp(-b1_t / 0.016)) * np.exp(-b1_t / 0.24), 0.0)

    # 3. Secondary quick pneumatic leveling puff (0.48s -> 0.85s, classic bus air suspension)
    b2_t = np.maximum(0.0, t - 0.48)
    env_p2 = np.where(t >= 0.48, (1.0 - np.exp(-b2_t / 0.010)) * np.exp(-b2_t / 0.095), 0.0)

    sig = click * 0.42 + hiss_hi * env_hi * 0.92 + hiss_mid * env_mid * 0.58 + hiss_hi * env_p2 * 0.36
    # Smooth fade-out tail
    fade = np.clip((dur - t) / 0.08, 0.0, 1.0)
    return np.tanh(sig * 1.1) * fade


def synth_door_air_open(seed: int = 606) -> np.ndarray:
    """Pneumatic bus door open hiss + mechanical slide + soft Nagoya stop arrival chime."""
    rng = np.random.default_rng(seed)
    dur = 1.45
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Pneumatic cylinder slide hiss (0.04s -> 0.65s)
    w = rng.standard_normal(n)
    air = fft_eq(w, lambda f: bandpass_gain(f, 1400.0, 6200.0, order=2.0) * resonant_peak(f, 2900.0, 1.8, 3.0))
    air /= (np.std(air) + 1e-9)
    a_t = np.maximum(0.0, t - 0.04)
    a_env = np.where(t >= 0.04, (1.0 - np.exp(-a_t / 0.025)) * np.exp(-a_t / 0.21), 0.0)

    # Soft mechanical rubber thud when door hits open stop (0.58s)
    th_t = np.maximum(0.0, t - 0.58)
    thud = np.where(t >= 0.58, np.exp(-th_t / 0.022) * np.sin(2.0 * np.pi * 115.0 * th_t), 0.0)

    # Restrained Japanese municipal bus arrival chime (warm electric bell E5 -> C5)
    def bell_note(t_arr: np.ndarray, t0: float, freq: float, decay: float) -> np.ndarray:
        dt = np.maximum(0.0, t_arr - t0)
        env = np.where(t_arr >= t0, (1.0 - np.exp(-dt / 0.008)) * np.exp(-dt / decay), 0.0)
        return env * (
            0.72 * np.sin(2.0 * np.pi * freq * dt)
            + 0.22 * np.sin(2.0 * np.pi * freq * 2.0 * dt) * np.exp(-dt / (decay * 0.5))
            + 0.06 * np.sin(2.0 * np.pi * freq * 3.0 * dt) * np.exp(-dt / (decay * 0.3))
        )

    chime = bell_note(t, 0.16, 659.25, 0.30) + bell_note(t, 0.44, 523.25, 0.42)
    sig = air * a_env * 0.52 + thud * 0.35 + chime * 0.32
    fade = np.clip((dur - t) / 0.08, 0.0, 1.0)
    return sig * fade


def synth_door_close_depart(seed: int = 707) -> np.ndarray:
    """Polite Japanese departure beep + door pneumatic close + parking brake release psst."""
    rng = np.random.default_rng(seed)
    dur = 1.40
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Soft two-pulse Japanese bus door-closing alert (440 Hz warm sine)
    beep = np.zeros(n, dtype=np.float64)
    for t0 in (0.04, 0.26):
        dt = t - t0
        m = (dt >= 0.0) & (dt <= 0.14)
        env = np.where(m, np.sin(np.pi * np.clip(dt / 0.14, 0.0, 1.0)) ** 0.5, 0.0)
        beep += env * (0.80 * np.sin(2.0 * np.pi * 493.88 * np.maximum(0.0, dt)) + 0.18 * np.sin(2.0 * np.pi * 987.77 * np.maximum(0.0, dt)))

    # Door air close hiss (0.38s -> 0.90s) + rubber seal thump at 0.86s
    w = rng.standard_normal(n)
    air = fft_eq(w, lambda f: bandpass_gain(f, 1200.0, 5600.0, order=2.0))
    air /= (np.std(air) + 1e-9)
    a_t = np.maximum(0.0, t - 0.38)
    a_env = np.where(t >= 0.38, (1.0 - np.exp(-a_t / 0.03)) * np.exp(-a_t / 0.19), 0.0)

    th_t = np.maximum(0.0, t - 0.86)
    thump = np.where(t >= 0.86, np.exp(-th_t / 0.025) * np.sin(2.0 * np.pi * 96.0 * th_t), 0.0)

    # Quick pneumatic brake release puff right before pulling away (1.02s)
    p_t = np.maximum(0.0, t - 1.02)
    p_env = np.where(t >= 1.02, (1.0 - np.exp(-p_t / 0.008)) * np.exp(-p_t / 0.075), 0.0)
    air_hi = fft_eq(w, lambda f: bandpass_gain(f, 2400.0, 8800.0, order=2.0))
    air_hi /= (np.std(air_hi) + 1e-9)

    sig = beep * 0.22 + air * a_env * 0.45 + thump * 0.48 + air_hi * p_env * 0.65
    fade = np.clip((dur - t) / 0.07, 0.0, 1.0)
    return sig * fade


def resample_pitch_stream(loop: np.ndarray, pitch_curve: np.ndarray) -> np.ndarray:
    """Sample-accurate variable-pitch playback of a seamless loop."""
    phase = np.cumsum(pitch_curve)
    idx = np.mod(phase, len(loop))
    i0 = np.floor(idx).astype(np.int64)
    i1 = (i0 + 1) % len(loop)
    frac = idx - i0
    return loop[i0] * (1.0 - frac) + loop[i1] * frac


def render_drive_preview(idle, load, trans, tire, brake, d_open, d_close) -> np.ndarray:
    """
    Render a 13.5-second preview matching our exact Godot Bus #1 cycle:
      0.0-1.6s: Idle at bus stop -> departure door close + brake release
      1.6-7.6s: Accelerate 0 -> 8.2 m/s across 3 automatic gears (1->2->3)
      7.6-10.4s: Decelerate smoothly into next stop (engine braking + downshift)
      10.4-13.5s: Full stop -> Air brake PSHHH! -> Door open + chime -> Idle
    """
    dur = 13.5
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Speed trajectory (m/s)
    spd = np.zeros(n, dtype=np.float64)
    for i, ti in enumerate(t):
        if ti < 1.6:
            spd[i] = 0.0
        elif ti < 7.6:
            u = (ti - 1.6) / 6.0
            spd[i] = 8.2 * (1.0 - np.exp(-u * 2.6)) / (1.0 - np.exp(-2.6))
        elif ti < 10.4:
            u = (ti - 7.6) / 2.8
            spd[i] = 8.2 * (1.0 - u) ** 1.35
        else:
            spd[i] = 0.0

    # Simulate exact 3-gear RPM & throttle curves (same math as godot/bus_engine_audio.gd!)
    rpm = np.full(n, 650.0, dtype=np.float64)
    throttle = np.zeros(n, dtype=np.float64)
    gear = 1
    shift_timer = 0.0
    cur_rpm = 650.0
    cur_thr = 0.0
    dt = 1.0 / SR
    accel = np.gradient(spd, dt)

    for i in range(n):
        v = spd[i]
        a = accel[i]
        if shift_timer > 0.0:
            shift_timer -= dt
        # Gear shift logic with hysteresis
        if gear == 1 and v > 3.1:
            gear = 2; shift_timer = 0.26
        elif gear == 2 and v > 5.8:
            gear = 3; shift_timer = 0.26
        elif gear == 3 and v < 4.5:
            gear = 2
        elif gear == 2 and v < 2.0:
            gear = 1

        ratios = (0.0, 415.0, 235.0, 155.0)
        base_rpm = 650.0 + v * ratios[gear]
        # Torque converter slip on takeoff
        slip = 260.0 * max(0.0, a) * (1.0 - min(1.0, v / 4.0))
        tgt_rpm = np.clip(base_rpm + slip, 640.0, 2150.0)
        tgt_thr = np.clip(0.18 + 0.55 * max(0.0, a) + 0.03 * v, 0.0, 1.0) if v > 0.05 else 0.0
        if a < -0.5:
            tgt_thr = 0.08  # engine braking
        if shift_timer > 0.0:
            tgt_thr *= 0.25  # realistic torque dip during gear change!

        rate = 4.5 if tgt_rpm > cur_rpm else 6.0
        cur_rpm += (tgt_rpm - cur_rpm) * min(1.0, dt * rate)
        cur_thr += (tgt_thr - cur_thr) * min(1.0, dt * 6.5)
        rpm[i] = cur_rpm
        throttle[i] = cur_thr

    # Resample engine, transmission & tire loops
    s_idle = resample_pitch_stream(idle, np.clip(rpm / 650.0, 0.85, 2.2))
    s_load = resample_pitch_stream(load, np.clip(rpm / 1450.0, 0.52, 1.65))
    s_trans = resample_pitch_stream(trans, np.clip(0.45 + spd * 0.14, 0.45, 1.85))
    s_tire = resample_pitch_stream(tire, np.clip(0.65 + spd * 0.06, 0.65, 1.30))

    load_blend = np.clip((rpm - 720.0) / 750.0, 0.0, 1.0) * (0.45 + 0.55 * throttle)
    idle_gain = (1.0 - 0.62 * load_blend) * 0.56
    load_gain = load_blend * (0.62 + 0.34 * throttle)
    trans_gain = np.clip(spd / 7.5, 0.0, 1.0) * (0.14 + 0.12 * throttle)
    tire_gain = np.clip(spd / 8.2, 0.0, 1.0) ** 1.3 * 0.34

    mix = s_idle * idle_gain + s_load * load_gain + s_trans * trans_gain + s_tire * tire_gain

    # Overlay one-shot pneumatic events at exact timestamps
    def overlay(buf, oneshot, t_sec, gain):
        i0 = int(round(t_sec * SR))
        i1 = min(len(buf), i0 + len(oneshot))
        if i1 > i0:
            buf[i0:i1] += oneshot[: i1 - i0] * gain

    overlay(mix, d_close, 0.25, 0.65)
    overlay(mix, brake, 10.35, 0.82)
    overlay(mix, d_open, 10.95, 0.72)

    # Gentle fade in/out
    mix *= np.clip(t / 0.15, 0.0, 1.0) * np.clip((dur - t) / 0.25, 0.0, 1.0)
    return np.tanh(mix * 1.05)


if __name__ == "__main__":
    print("Synthesizing Nagoya City Bus NS-355 Diesel Audio Assets...")
    idle = synth_inline6_diesel(6.0, rpm=650.0, load_amt=0.10, seed=101)
    load = synth_inline6_diesel(4.0, rpm=1450.0, load_amt=0.92, seed=202)
    trans = synth_turbo_trans_loop(4.0, seed=303)
    tire = synth_tire_road_loop(4.0, seed=404)
    brake = synth_air_brake_stop(seed=505)
    d_open = synth_door_air_open(seed=606)
    d_close = synth_door_close_depart(seed=707)

    save_wav_mono(os.path.join(OUT_DIR, "bus_diesel_idle_loop.wav"), idle, peak=0.86)
    save_wav_mono(os.path.join(OUT_DIR, "bus_diesel_load_loop.wav"), load, peak=0.88)
    save_wav_mono(os.path.join(OUT_DIR, "bus_turbo_trans_loop.wav"), trans, peak=0.72)
    save_wav_mono(os.path.join(OUT_DIR, "bus_tire_road_loop.wav"), tire, peak=0.76)
    save_wav_mono(os.path.join(OUT_DIR, "bus_air_brake_stop.wav"), brake, peak=0.88)
    save_wav_mono(os.path.join(OUT_DIR, "bus_door_air_open.wav"), d_open, peak=0.82)
    save_wav_mono(os.path.join(OUT_DIR, "bus_door_close_depart.wav"), d_close, peak=0.82)

    preview = render_drive_preview(idle, load, trans, tire, brake, d_open, d_close)
    save_wav_mono(os.path.join(OUT_DIR, "bus_nagoya_drive_preview.wav"), preview, peak=0.90)
    print("ALL BUS AUDIO ASSETS GENERATED ->", OUT_DIR)
