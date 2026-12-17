// Procedural PS2 Street Golfer Web Audio Synthesizer (Zero External Audio Dependencies!)
export class StreetGolfAudio {
  constructor() {
    this.ctx = null;
    this.muted = false;
  }

  _ensure() {
    if (this.muted) return null;
    if (!this.ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      this.ctx = new AC();
    }
    if (this.ctx.state === 'suspended') {
      this.ctx.resume().catch(() => {});
    }
    return this.ctx;
  }

  _noiseBuffer(ctx, duration = 0.25) {
    const len = Math.floor(ctx.sampleRate * duration);
    const buf = ctx.createBuffer(1, len, ctx.sampleRate);
    const data = buf.getChannelData(0);
    for (let i = 0; i < len; i++) data[i] = Math.random() * 2 - 1;
    return buf;
  }

  playSwing(clubCode = '1W', perfect = false) {
    const ctx = this._ensure();
    if (!ctx) return;
    const now = ctx.currentTime;

    if (clubCode === 'PT') {
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(520, now);
      osc.frequency.exponentialRampToValueAtTime(240, now + 0.08);
      g.gain.setValueAtTime(0.28, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.11);
      osc.connect(g).connect(ctx.destination);
      osc.start(now);
      osc.stop(now + 0.12);
      return;
    }

    // Metallic titanium PING + crack!
    const isWood = clubCode === '1W' || clubCode === '4W';
    const freqs = isWood ? [1680, 2760, 620] : [940, 1520, 420];
    freqs.forEach((f, idx) => {
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = idx === 0 ? 'sine' : 'triangle';
      osc.frequency.setValueAtTime(f * (perfect ? 1.07 : 1.0), now);
      osc.frequency.exponentialRampToValueAtTime(f * 0.85, now + 0.24);
      g.gain.setValueAtTime((idx === 0 ? 0.22 : 0.12) * (perfect ? 1.2 : 1.0), now);
      g.gain.exponentialRampToValueAtTime(0.001, now + (isWood ? 0.28 : 0.18));
      osc.connect(g).connect(ctx.destination);
      osc.start(now);
      osc.stop(now + 0.30);
    });

    // Crisp transient crack + air whoosh
    const nSrc = ctx.createBufferSource();
    nSrc.buffer = this._noiseBuffer(ctx, 0.16);
    const flt = ctx.createBiquadFilter();
    flt.type = 'bandpass';
    flt.frequency.setValueAtTime(isWood ? 2400 : 1800, now);
    const ng = ctx.createGain();
    ng.gain.setValueAtTime(0.32, now);
    ng.gain.exponentialRampToValueAtTime(0.001, now + 0.12);
    nSrc.connect(flt).connect(ng).connect(ctx.destination);
    nSrc.start(now);
  }

  playBounce(surface = 'ASPHALT', speed = 12) {
    const ctx = this._ensure();
    if (!ctx) return;
    const now = ctx.currentTime;
    const vol = Math.min(0.32, Math.max(0.04, speed * 0.014));

    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    if (surface === 'GREEN') {
      osc.type = 'sine';
      osc.frequency.setValueAtTime(190, now);
      osc.frequency.exponentialRampToValueAtTime(85, now + 0.07);
    } else {
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(1380 + Math.random() * 240, now);
      osc.frequency.exponentialRampToValueAtTime(520, now + 0.055);
    }
    g.gain.setValueAtTime(vol, now);
    g.gain.exponentialRampToValueAtTime(0.001, now + 0.08);
    osc.connect(g).connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.09);
  }

  playCarom(combo = 1) {
    const ctx = this._ensure();
    if (!ctx) return;
    const now = ctx.currentTime;

    // Punchy urban concrete/glass thump
    const thump = ctx.createOscillator();
    const tg = ctx.createGain();
    thump.type = 'sine';
    thump.frequency.setValueAtTime(240, now);
    thump.frequency.exponentialRampToValueAtTime(75, now + 0.12);
    tg.gain.setValueAtTime(0.30, now);
    tg.gain.exponentialRampToValueAtTime(0.001, now + 0.14);
    thump.connect(tg).connect(ctx.destination);
    thump.start(now);
    thump.stop(now + 0.15);

    // Sparkling PS2 arcade combo chime ascending with combo!
    const root = 587.33 * Math.pow(1.12246, Math.min(6, combo - 1));
    [root, root * 1.5].forEach((f, i) => {
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(f, now + i * 0.035);
      g.gain.setValueAtTime(0.16, now + i * 0.035);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.28 + i * 0.04);
      osc.connect(g).connect(ctx.destination);
      osc.start(now + i * 0.035);
      osc.stop(now + 0.34);
    });
  }

  playBusHorn() {
    const ctx = this._ensure();
    if (!ctx) return;
    const now = ctx.currentTime;
    // Metallic clank + dual-tone Tokyo Toei bus horn (G4 + B4)
    [392.0, 493.88].forEach((f) => {
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = 'sawtooth';
      const lp = ctx.createBiquadFilter();
      lp.type = 'lowpass';
      lp.frequency.setValueAtTime(1100, now);
      osc.frequency.setValueAtTime(f, now + 0.03);
      g.gain.setValueAtTime(0.001, now);
      g.gain.linearRampToValueAtTime(0.11, now + 0.06);
      g.gain.setValueAtTime(0.11, now + 0.32);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.44);
      osc.connect(lp).connect(g).connect(ctx.destination);
      osc.start(now + 0.02);
      osc.stop(now + 0.46);
    });
  }

  playTurbo() {
    const ctx = this._ensure();
    if (!ctx) return;
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = 'sawtooth';
    osc.frequency.setValueAtTime(320, now);
    osc.frequency.exponentialRampToValueAtTime(1420, now + 0.28);
    const lp = ctx.createBiquadFilter();
    lp.type = 'lowpass';
    lp.frequency.setValueAtTime(2200, now);
    g.gain.setValueAtTime(0.14, now);
    g.gain.exponentialRampToValueAtTime(0.001, now + 0.32);
    osc.connect(lp).connect(g).connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.34);
  }

  playWaterSplash() {
    const ctx = this._ensure();
    if (!ctx) return;
    const now = ctx.currentTime;
    const src = ctx.createBufferSource();
    src.buffer = this._noiseBuffer(ctx, 0.45);
    const bp = ctx.createBiquadFilter();
    bp.type = 'bandpass';
    bp.frequency.setValueAtTime(900, now);
    bp.frequency.exponentialRampToValueAtTime(260, now + 0.42);
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.30, now);
    g.gain.exponentialRampToValueAtTime(0.001, now + 0.44);
    src.connect(bp).connect(g).connect(ctx.destination);
    src.start(now);
  }

  playCrowdCheer(intensity = 1.0) {
    const ctx = this._ensure();
    if (!ctx) return;
    const now = ctx.currentTime;
    const src = ctx.createBufferSource();
    src.buffer = this._noiseBuffer(ctx, 0.9);
    const bp = ctx.createBiquadFilter();
    bp.type = 'bandpass';
    bp.frequency.setValueAtTime(1150, now);
    bp.Q.setValueAtTime(1.4, now);
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.001, now);
    g.gain.linearRampToValueAtTime(0.10 * intensity, now + 0.14);
    g.gain.exponentialRampToValueAtTime(0.001, now + 0.88);
    src.connect(bp).connect(g).connect(ctx.destination);
    src.start(now);
  }

  playCupIn() {
    const ctx = this._ensure();
    if (!ctx) return;
    const now = ctx.currentTime;
    // Cup rattle (3 crisp metallic clinks)
    [1760, 1340, 880].forEach((f, idx) => {
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(f, now + idx * 0.06);
      g.gain.setValueAtTime(0.24, now + idx * 0.06);
      g.gain.exponentialRampToValueAtTime(0.001, now + idx * 0.06 + 0.07);
      osc.connect(g).connect(ctx.destination);
      osc.start(now + idx * 0.06);
      osc.stop(now + idx * 0.06 + 0.08);
    });
    // PS2 Arcade Fanfare arpeggio!
    [523.25, 659.25, 783.99, 1046.5].forEach((f, idx) => {
      const t0 = now + 0.22 + idx * 0.095;
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(f, t0);
      g.gain.setValueAtTime(0.18, t0);
      g.gain.exponentialRampToValueAtTime(0.001, t0 + 0.42);
      osc.connect(g).connect(ctx.destination);
      osc.start(t0);
      osc.stop(t0 + 0.45);
    });
    this.playCrowdCheer(1.4);
  }

  playTick(pitch = 1.0) {
    const ctx = this._ensure();
    if (!ctx) return;
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(1180 * pitch, now);
    g.gain.setValueAtTime(0.09, now);
    g.gain.exponentialRampToValueAtTime(0.001, now + 0.045);
    osc.connect(g).connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.05);
  }
}
