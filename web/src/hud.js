// Authentic PS2 Street Golfer Emerald Glass HUD + 2D Radar Minimap + Interactive Spin Ball
export class StreetGolfHUD {
  constructor(onSpinChange, onClubSelect, onHoleSelect) {
    this.onSpinChange = onSpinChange;
    this.onClubSelect = onClubSelect;
    this.onHoleSelect = onHoleSelect;

    this.elHoleNum = document.getElementById('hud-hole-num');
    this.elHoleMeta = document.getElementById('hud-hole-meta');
    this.elScoreRel = document.getElementById('hud-score-rel');
    this.elShotNum = document.getElementById('hud-shot-num');
    this.elTimer = document.getElementById('hud-timer');
    this.elCombo = document.getElementById('hud-combo');
    this.elRest = document.getElementById('hud-rest');
    this.elLie = document.getElementById('hud-lie');
    this.elDist = document.getElementById('hud-dist');
    this.elWind = document.getElementById('hud-wind');
    this.elWindArrow = document.getElementById('hud-wind-arrow');
    this.elClub = document.getElementById('hud-club');
    this.elTurbo = document.getElementById('hud-turbo');
    this.elPrompt = document.getElementById('hud-prompt');
    this.elCallout = document.getElementById('hud-callout');
    this.elPowerFill = document.getElementById('power-fill');
    this.elPowerNeedle = document.getElementById('power-needle');
    this.elPowerWrap = document.getElementById('power-wrap');
    this.elModal = document.getElementById('modal');
    this.elModalTitle = document.getElementById('modal-title');
    this.elModalBody = document.getElementById('modal-body');

    this.mapCanvas = document.getElementById('minimap-canvas');
    this.mapCtx = this.mapCanvas.getContext('2d');
    this.spinCanvas = document.getElementById('spin-canvas');
    this.spinCtx = this.spinCanvas.getContext('2d');

    this._calloutTimer = 0;
    this._bindInteractions();
  }

  _bindInteractions() {
    // Click or drag directly on the dimpled golf ball to set spin impact point!
    let draggingSpin = false;
    const setSpinFromEvent = (e) => {
      const r = this.spinCanvas.getBoundingClientRect();
      const nx = ((e.clientX - r.left) / r.width) * 2 - 1;
      const ny = -(((e.clientY - r.top) / r.height) * 2 - 1);
      const len = Math.hypot(nx, ny);
      const sx = len > 1 ? nx / len : nx;
      const sy = len > 1 ? ny / len : ny;
      this.onSpinChange(sx, sy);
    };
    this.spinCanvas.addEventListener('pointerdown', (e) => {
      e.stopPropagation();
      draggingSpin = true;
      setSpinFromEvent(e);
    });
    window.addEventListener('pointermove', (e) => { if (draggingSpin) setSpinFromEvent(e); });
    window.addEventListener('pointerup', () => { draggingSpin = false; });

    document.getElementById('btn-club-prev').addEventListener('click', (e) => { e.stopPropagation(); this.onClubSelect(-1); });
    document.getElementById('btn-club-next').addEventListener('click', (e) => { e.stopPropagation(); this.onClubSelect(+1); });
    document.getElementById('btn-hole-1').addEventListener('click', (e) => { e.stopPropagation(); this.onHoleSelect(0); });
    document.getElementById('btn-hole-2').addEventListener('click', (e) => { e.stopPropagation(); this.onHoleSelect(1); });
  }

  showCallout(text, color = '#ffe844', duration = 1.6) {
    this.elCallout.textContent = text;
    this.elCallout.style.color = color;
    this.elCallout.style.opacity = '1';
    this.elCallout.style.transform = 'translateX(-50%) scale(1.06)';
    this._calloutTimer = duration;
  }

  showModal(title, bodyHtml) {
    this.elModalTitle.textContent = title;
    this.elModalBody.innerHTML = bodyHtml;
    this.elModal.classList.remove('hidden');
  }

  hideModal() {
    this.elModal.classList.add('hidden');
  }

  update(dt, state) {
    if (this._calloutTimer > 0) {
      this._calloutTimer -= dt;
      if (this._calloutTimer <= 0.35) {
        this.elCallout.style.opacity = String(Math.max(0, this._calloutTimer / 0.35));
      }
      this.elCallout.style.transform = 'translateX(-50%) scale(1.0)';
    }

    const h = state.holeInfo;
    this.elHoleNum.textContent = String(h.num).padStart(2, '0');
    this.elHoleMeta.innerHTML = `${h.yards} Y<br>PAR ${h.par}`;

    const rel = state.totalRelPar;
    this.elScoreRel.textContent = rel === 0 ? '±0' : (rel > 0 ? `+${rel}` : `${rel}`);
    this.elShotNum.textContent = `${state.shots} SHOT`;

    const sec = state.elapsedSec;
    const mm = String(Math.floor(sec / 60)).padStart(2, '0');
    const ss = (sec % 60).toFixed(1).padStart(4, '0');
    this.elTimer.textContent = `TIME ${mm}:${ss}`;
    this.elCombo.textContent = `PTS ${state.points}  ·  x${state.combo}`;

    this.elLie.textContent = `${state.elevYd.toFixed(1)}Y ${state.lie}`;
    this.elRest.textContent = `REST ${state.restYd.toFixed(1)}Y`;

    if (state.inFlight) {
      this.elDist.textContent = `DISTANCE  ${state.flightYd.toFixed(1)} YARD`;
      this.elDist.style.opacity = '1';
    } else {
      this.elDist.style.opacity = '0';
    }

    this.elWind.textContent = `${state.windSpeed.toFixed(1)} m/s`;
    const windRelDeg = ((state.windRelRad * 180) / Math.PI);
    this.elWindArrow.style.transform = `rotate(${windRelDeg.toFixed(1)}deg)`;

    this.elClub.textContent = `${state.club.code}  ${state.club.yards}Y`;
    this.elTurbo.textContent = state.turboArmed ? '★ TURBO READY! ★' : `TURBO ${state.turboEnergy}% [T]`;
    this.elTurbo.classList.toggle('armed', state.turboArmed);

    // Power Bar
    const pct = Math.max(0, Math.min(100, (state.powerVal / 1.12) * 100));
    this.elPowerFill.style.width = `${pct}%`;
    this.elPowerNeedle.style.left = `${pct}%`;
    this.elPowerWrap.classList.toggle('turbo', state.turboArmed || state.powerVal > 0.96);

    if (state.phase === 'AIM') {
      this.elPrompt.textContent = 'MANTÉN [SPACE] o [CLIC] PARA CARGAR Y SUELTA  ·  [A/D] o ARRASTRAR: APUNTAR  ·  [RUEDA / Q-E]: PALO';
    } else if (state.phase === 'CHARGE') {
      this.elPrompt.textContent = '¡SUELTA EN LA ZONA DORADA PARA PERFECT + TURBO!';
    } else if (state.phase === 'FLIGHT') {
      this.elPrompt.textContent = 'EN VUELO: [A/D] CURVA  ·  [S] FRENO BACKSPIN  ·  [W] SKIM  ·  [SHIFT] 2.5x  ·  [SPACE] TIRO RÁPIDO';
    }

    this._drawMinimap(state);
    this._drawSpinBall(state.spin);
  }

  _drawSpinBall(spin) {
    const ctx = this.spinCtx;
    const w = this.spinCanvas.width;
    const h = this.spinCanvas.height;
    ctx.clearRect(0, 0, w, h);

    const cx = w * 0.5;
    const cy = h * 0.5;
    const r = Math.min(w, h) * 0.43;

    // 3D shaded dimpled PS2 golf ball!
    const g = ctx.createRadialGradient(cx - r * 0.3, cy - r * 0.3, r * 0.1, cx, cy, r);
    g.addColorStop(0.0, '#ffffff');
    g.addColorStop(0.65, '#dce2e0');
    g.addColorStop(1.0, '#86928e');
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.fill();

    // Subtle dimple pattern
    ctx.fillStyle = 'rgba(110,124,120,0.22)';
    for (let dy = -2; dy <= 2; dy++) {
      for (let dx = -2; dx <= 2; dx++) {
        if (dx * dx + dy * dy <= 5) {
          ctx.beginPath();
          ctx.arc(cx + dx * 10, cy + dy * 10, 2.2, 0, Math.PI * 2);
          ctx.fill();
        }
      }
    }

    // Crosshairs
    ctx.strokeStyle = 'rgba(40,68,54,0.45)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(cx - r + 4, cy); ctx.lineTo(cx + r - 4, cy);
    ctx.moveTo(cx, cy - r + 4); ctx.lineTo(cx, cy + r - 4);
    ctx.stroke();

    // Movable orange impact dot (exact Screenshot 2 style!)
    const dx = cx + spin.x * (r * 0.65);
    const dy = cy - spin.y * (r * 0.65);
    ctx.fillStyle = '#ff5412';
    ctx.beginPath();
    ctx.arc(dx, dy, 6.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#ffdf48';
    ctx.beginPath();
    ctx.arc(dx - 1, dy - 1, 2.4, 0, Math.PI * 2);
    ctx.fill();
  }

  _drawMinimap(state) {
    const ctx = this.mapCtx;
    const w = this.mapCanvas.width;
    const h = this.mapCanvas.height;
    ctx.clearRect(0, 0, w, h);

    // Dark emerald PS2 Street Golfer radar background
    ctx.fillStyle = 'rgba(4, 18, 10, 0.86)';
    ctx.fillRect(0, 0, w, h);

    // Map world X in [-38..+38], Z in [-124..+114] -> canvas
    const toM = (wx, wz) => [
      ((wx + 38) / 76) * w,
      ((wz + 124) / 238) * h,
    ];

    // Fairway street corridor
    const [fx0, fz0] = toM(state.holeInfo.num === 2 ? -14 : -9, -112);
    const [fx1, fz1] = toM(state.holeInfo.num === 2 ? 6.5 : 9, 108);
    ctx.fillStyle = 'rgba(48, 138, 72, 0.44)';
    ctx.fillRect(fx0, fz0, fx1 - fx0, fz1 - fz0);

    // Water canal on Hole 2
    if (state.waterZones) {
      ctx.fillStyle = 'rgba(26, 128, 196, 0.55)';
      for (const wz of state.waterZones) {
        const [a, b] = toM(wz.x0, wz.z0);
        const [c, d] = toM(wz.x1, wz.z1);
        ctx.fillRect(a, b, c - a, d - b);
      }
    }

    // City buildings
    ctx.fillStyle = 'rgba(18, 46, 28, 0.92)';
    ctx.strokeStyle = 'rgba(72, 210, 112, 0.35)';
    ctx.lineWidth = 1;
    for (const b of state.buildings) {
      const [x0, z0] = toM(b.x0, b.z0);
      const [x1, z1] = toM(b.x1, b.z1);
      ctx.fillRect(x0, z0, x1 - x0, z1 - z0);
      ctx.strokeRect(x0, z0, x1 - x0, z1 - z0);
    }

    // Green & pulsing flag pin
    const [px, pz] = toM(state.pinPos.x, state.pinPos.z);
    ctx.fillStyle = 'rgba(54, 245, 116, 0.85)';
    ctx.beginPath();
    ctx.arc(px, pz, 5.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#ffffff';
    ctx.beginPath();
    ctx.arc(px, pz, 2.0, 0, Math.PI * 2);
    ctx.fill();

    // Aim vector cone & ball 1P marker
    const [bx, bz] = toM(state.ballPos.x, state.ballPos.z);
    const rangeM = Math.min(180, state.club.yards * 0.9144);
    const [ax, az] = toM(
      state.ballPos.x + Math.sin(state.aimYaw) * rangeM,
      state.ballPos.z + Math.cos(state.aimYaw) * rangeM
    );
    ctx.strokeStyle = 'rgba(84, 232, 255, 0.85)';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(bx, bz);
    ctx.lineTo(ax, az);
    ctx.stroke();

    // Horizontal yellow 1P scanline (exact Screenshot 2 detail!)
    ctx.strokeStyle = 'rgba(255, 224, 68, 0.45)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(0, bz); ctx.lineTo(w, bz);
    ctx.stroke();

    ctx.fillStyle = '#fff040';
    ctx.beginPath();
    ctx.arc(bx, bz, 4.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#ffffff';
    ctx.beginPath();
    ctx.arc(bx, bz, 2.0, 0, Math.PI * 2);
    ctx.fill();
  }
}
