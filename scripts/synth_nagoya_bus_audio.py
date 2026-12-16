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
    Deep, heavy, low-revving 7.8L Japanese city bus inline-6 diesel (Isuzu Erga / Fuso Aero Star).
    - Warm, overlapping heavy cast-iron throb (NO sharp card-in-fan plastic flutter!).
    - Deep dark diesel tone: strong 45-180 Hz chest & muffler body, warm 180-520 Hz engine block,
      steep natural acoustic-hood rolloff above 650-800 Hz (never high-pitched or piercing!).
    - Exact integer number of 6-cylinder cycles -> 100% click-free seamless loop!
    """
    rng = np.random.default_rng(seed)
    f_fire_nom = (rpm / 60.0) * 3.0       # 3 firings/rev (520 RPM -> 26.0 Hz; 960 RPM -> 48.0 Hz)
    f_cycle_nom = f_fire_nom / 6.0        # full 6-cylinder 4-stroke cycle
    n_cycles = max(5, int(round(duration_target * f_cycle_nom)))
    dur = n_cycles / f_cycle_nom
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Subtle periodic governor micro-breathing
    phase_mod = (
        0.0028 * np.sin(2.0 * np.pi * 2.0 * t / dur)
        + 0.0018 * np.cos(2.0 * np.pi * 5.0 * t / dur + 0.7)
    )
    n_firings = n_cycles * 6
    period_samp = n / float(n_firings)

    # Gentle natural cylinder variance (subtle organic lope, NO harsh slapping spikes)
    cyl_amp = np.array([1.05, 0.96, 1.02, 0.97, 1.06, 0.94], dtype=np.float64)

    # 1. Overlapping heavy rounded cylinder pressure waves (soft 4ms rise, 16ms decay -> ZERO plastic flap!)
    pulse_exhaust = np.zeros(n, dtype=np.float64)
    exh_len = int(min(period_samp * 1.65, SR * 0.065))
    exh_t = np.arange(exh_len, dtype=np.float64) / SR
    tau_rise = 0.0032 if load_amt > 0.5 else 0.0042
    tau_fall = 0.0135 if load_amt > 0.5 else 0.0185
    exh_shape = (1.0 - np.exp(-exh_t / tau_rise)) * np.exp(-exh_t / tau_fall)
    exh_shape -= np.mean(exh_shape)

    # Soft, muffled cast-iron combustion thump inside insulated bus rear bay (NOT a crisp click!)
    pulse_block = np.zeros(n, dtype=np.float64)
    blk_len = int(SR * 0.024)
    blk_t = np.arange(blk_len, dtype=np.float64) / SR
    blk_env = (1.0 - np.exp(-blk_t / 0.0024)) * np.exp(-blk_t / 0.0075)

    for k in range(n_firings):
        ci = k % 6
        jitter = rng.uniform(-0.0006, 0.0006) * SR
        idx0 = int(round(k * period_samp + jitter + phase_mod[int(k * period_samp) % n] * period_samp)) % n

        amp = cyl_amp[ci] * rng.uniform(0.94, 1.06)
        idxs = (idx0 + np.arange(exh_len)) % n
        pulse_exhaust[idxs] += amp * exh_shape

        b_amp = cyl_amp[ci] * rng.uniform(0.88, 1.12)
        b_idxs = (idx0 + np.arange(blk_len)) % n
        pulse_block[b_idxs] += b_amp * blk_env * rng.standard_normal(blk_len)

    # 2. Deep heavy inline-6 crankshaft & muffler body harmonics (focused in 26-180 Hz!)
    base_phase = 2.0 * np.pi * (n_firings * t / dur + 0.12 * phase_mod)
    sub_phase = 2.0 * np.pi * (n_cycles * t / dur)
    low_body = (
        0.58 * np.sin(base_phase)                                    # 1x firing (26 Hz idle / 48 Hz load)
        + 0.92 * np.sin(2.0 * base_phase + 0.30)                     # 2x firing (52 Hz idle / 96 Hz load — heavy chest!)
        + (0.44 + 0.24 * load_amt) * np.sin(3.0 * base_phase + 1.0)  # 3x firing (78 Hz / 144 Hz diesel throat)
        + (0.20 + 0.16 * load_amt) * np.sin(4.0 * base_phase + 0.5)  # 4x firing (104 Hz / 192 Hz)
        + (0.08 + 0.10 * load_amt) * np.sin(5.0 * base_phase + 1.4)  # 5x firing
        + 0.34 * np.sin(3.0 * sub_phase + 0.5)                       # 1/2 firing crankshaft rumble
        + 0.26 * np.sin(2.0 * sub_phase + 1.2)                       # 1/3 firing bus chassis vibration
        + 0.20 * np.sin(8.0 * sub_phase + 0.8)                       # deep mechanical resonance
    )

    # 3. Warm continuous muffler exhaust gas turbulence (gently modulated ±22%, never choppy!)
    pulse_env = np.clip(pulse_exhaust / (np.max(np.abs(pulse_exhaust)) + 1e-9), -1.0, 1.0)
    gas_noise = make_pinkish_noise(n, rng, beta=1.45)
    gas_mod = gas_noise * (0.78 + 0.22 * np.maximum(0.0, pulse_env))

    p_norm = pulse_exhaust / (np.std(pulse_exhaust) + 1e-9)
    l_norm = low_body / (np.std(low_body) + 1e-9)
    g_norm = gas_mod / (np.std(gas_mod) + 1e-9)
    low_raw = p_norm * (0.46 + 0.16 * load_amt) + l_norm * 0.62 + g_norm * (0.64 + 0.24 * load_amt)

    def exhaust_eq(f):
        # Dark, heavy bus exhaust — steep rolloff above 340 Hz (idle) / 620 Hz (load)
        lp_cut = 340.0 if load_amt < 0.5 else 620.0
        g = bandpass_gain(f, 24.0, lp_cut, order=2.4)
        g *= resonant_peak(f, 56.0 if load_amt < 0.5 else 98.0, 1.2, 6.2)    # deep heavy bus sub-chest
        g *= resonant_peak(f, 130.0 if load_amt < 0.5 else 205.0, 1.3, 4.2)  # warm cast-iron muffler growl
        g *= resonant_peak(f, 240.0 if load_amt < 0.5 else 340.0, 1.4, 2.6)  # low-mid diesel body
        return g

    exhaust_shaped = fft_eq(low_raw, exhaust_eq)
    exhaust_shaped /= (np.std(exhaust_shaped) + 1e-9)

    # 4. Warm muffled cast-iron diesel combustion texture (160-780 Hz, dark & heavy — NO plastic slap!)
    def block_eq(f):
        lp_cut = 720.0 if load_amt < 0.5 else 960.0
        g = bandpass_gain(f, 150.0, lp_cut, order=2.8)
        g *= resonant_peak(f, 280.0, 1.5, 3.2)   # heavy iron block warmth
        g *= resonant_peak(f, 520.0, 1.8, 2.6)   # muted diesel knock (well below harsh 1-2 kHz!)
        # Tiny trace of distant mechanical valvetrain air (-18 dB, zero buzz)
        g += 0.08 * bandpass_gain(f, 750.0, 1800.0, order=2.4)
        return g

    block_shaped = fft_eq(pulse_block, block_eq)
    block_shaped /= (np.std(block_shaped) + 1e-9)

    # 5. Deep engine-bay cooling fan & intake airflow (warm brown-pink rush, NO high hiss!)
    fan_noise = make_pinkish_noise(n, rng, beta=1.55)
    fan_shaped = fft_eq(fan_noise, lambda f: bandpass_gain(f, 95.0, 950.0, order=2.2))
    fan_shaped *= (0.90 + 0.10 * np.maximum(0.0, pulse_env))
    fan_shaped /= (np.std(fan_shaped) + 1e-9)

    # Blend: overwhelmingly warm, heavy, deep diesel rumble + subtle muted iron throb
    block_gain = 0.22 if load_amt < 0.5 else 0.20
    fan_gain   = 0.24 if load_amt < 0.5 else 0.28
    mix = exhaust_shaped * 0.88 + block_shaped * block_gain + fan_shaped * fan_gain
    mix /= (np.std(mix) + 1e-9)
    return np.tanh(mix * 0.42)


def synth_turbo_trans_loop(duration: float = 4.0, seed: int = 303) -> np.ndarray:
    """Deep, understated Japanese city bus rear-axle differential & gearbox hum (NO shrill whine!)."""
    rng = np.random.default_rng(seed)
    n = int(round(duration * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Lower, warmer planetary differential tones (230 Hz / 460 Hz) + soft filtered drivetrain air
    k1 = int(round(230.0 * duration))
    k2 = int(round(460.0 * duration))

    am = 1.0 + 0.06 * np.sin(2.0 * np.pi * int(round(9.0 * duration)) * t / duration)
    gear_tone = (
        0.55 * np.sin(2.0 * np.pi * k1 * t / duration)
        + 0.18 * np.sin(2.0 * np.pi * k2 * t / duration + 0.4)
    ) * am

    air = make_pinkish_noise(n, rng, beta=1.35)
    air_bp = fft_eq(
        air,
        lambda f: bandpass_gain(f, 180.0, 1250.0, order=2.4)
        * resonant_peak(f, 230.0, 2.4, 4.5)
        * resonant_peak(f, 460.0, 2.6, 3.0),
    )
    air_bp /= (np.std(air_bp) + 1e-9)

    mix = gear_tone * 0.22 + air_bp * 0.78
    return fft_eq(mix, lambda f: bandpass_gain(f, 140.0, 1400.0, order=2.4))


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

    # Simulate authentic low-revving heavy diesel 3-gear RPM curve (520 -> 1320 RPM, never high-pitched!)
    rpm = np.full(n, 520.0, dtype=np.float64)
    throttle = np.zeros(n, dtype=np.float64)
    gear = 1
    shift_timer = 0.0
    cur_rpm = 520.0
    cur_thr = 0.0
    dt = 1.0 / SR
    accel = np.gradient(spd, dt)

    for i in range(n):
        v = spd[i]
        a = accel[i]
        if shift_timer > 0.0:
            shift_timer -= dt
        # Heavy diesel shifts early with torque (never revving shrill!)
        if gear == 1 and v > 3.1:
            gear = 2; shift_timer = 0.28
        elif gear == 2 and v > 5.8:
            gear = 3; shift_timer = 0.28
        elif gear == 3 and v < 4.5:
            gear = 2
        elif gear == 2 and v < 2.0:
            gear = 1

        ratios = (0.0, 215.0, 128.0, 84.0)
        base_rpm = 520.0 + v * ratios[gear]
        slip = 155.0 * max(0.0, a) * (1.0 - min(1.0, v / 4.2))
        tgt_rpm = np.clip(base_rpm + slip, 515.0, 1380.0)
        tgt_thr = np.clip(0.20 + 0.55 * max(0.0, a) + 0.03 * v, 0.0, 1.0) if v > 0.05 else 0.0
        if a < -0.5:
            tgt_thr = 0.08
        if shift_timer > 0.0:
            tgt_thr *= 0.24

        rate = 4.0 if tgt_rpm > cur_rpm else 5.2
        cur_rpm += (tgt_rpm - cur_rpm) * min(1.0, dt * rate)
        cur_thr += (tgt_thr - cur_thr) * min(1.0, dt * 6.0)
        rpm[i] = cur_rpm
        throttle[i] = cur_thr

    # Deep restrained pitch ranges so engine NEVER sounds sharp or high-pitched!
    s_idle = resample_pitch_stream(idle, np.clip(rpm / 520.0, 0.88, 1.55))
    s_load = resample_pitch_stream(load, np.clip(rpm / 960.0, 0.68, 1.38))
    s_trans = resample_pitch_stream(trans, np.clip(0.55 + spd * 0.085, 0.55, 1.32))
    s_tire = resample_pitch_stream(tire, np.clip(0.65 + spd * 0.055, 0.65, 1.22))

    load_blend = np.clip((rpm - 575.0) / 420.0, 0.0, 1.0) * (0.45 + 0.55 * throttle)
    idle_gain = (1.0 - 0.68 * load_blend) * 0.72
    load_gain = load_blend * (0.76 + 0.30 * throttle)
    trans_gain = np.clip(spd / 7.8, 0.0, 1.0) * (0.09 + 0.08 * throttle)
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
    print("Synthesizing Deep Heavy Nagoya City Bus NS-355 Diesel Audio Assets (520 RPM idle / 960 RPM load)...")
    idle = synth_inline6_diesel(6.0, rpm=520.0, load_amt=0.06, seed=101)
    load = synth_inline6_diesel(4.0, rpm=960.0, load_amt=0.90, seed=202)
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
