// Authentic PS2 Street Golfer HUD + 4-Intersection Winding Shibuya 2D Radar Minimap!
export class StreetGolfHUD {
  constructor(onSpinChange, onClubSelect, onHoleSelect, onCamCycle, onCharSwap) {
    this.onSpinChange = onSpinChange;
    this.onClubSelect = onClubSelect;
    this.onHoleSelect = onHoleSelect;
    this.onCamCycle = onCamCycle;
    this.onCharSwap = onCharSwap;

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
    let draggingSpin = false;
    const setSpinFromEvent = (e) => {
      const r = this.spinCanvas.getBoundingClientRect();
      const nx = ((e.clientX - r.left) / r.width) * 2 - 1;
      const ny = -(((e.clientY - r.top) / r.height) * 2 - 1);
      const len = Math.hypot(nx, ny);
      this.onSpinChange(len > 1 ? nx / len : nx, len > 1 ? ny / len : ny);
    };
    this.spinCanvas.addEventListener('pointerdown', (e) => { e.stopPropagation(); draggingSpin = true; setSpinFromEvent(e); });
    window.addEventListener('pointermove', (e) => { if (draggingSpin) setSpinFromEvent(e); });
    window.addEventListener('pointerup', () => { draggingSpin = false; });

    document.getElementById('btn-club-prev').addEventListener('click', (e) => { e.stopPropagation(); this.onClubSelect(-1); });
    document.getElementById('btn-club-next').addEventListener('click', (e) => { e.stopPropagation(); this.onClubSelect(+1); });
    [0, 1, 2].forEach((i) => {
      const btn = document.getElementById(`btn-hole-${i + 1}`);
      if (btn) btn.addEventListener('click', (e) => { e.stopPropagation(); this.onHoleSelect(i); });
    });
    const bc = document.getElementById('btn-cam');
    if (bc) bc.addEventListener('click', (e) => { e.stopPropagation(); this.onCamCycle(); });
    const bp = document.getElementById('btn-char');
    if (bp) bp.addEventListener('click', (e) => { e.stopPropagation(); this.onCharSwap(); });
  }

  showCallout(text, color = '#ffe844', duration = 1.5) {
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

  hideModal() { this.elModal.classList.add('hidden'); }

  update(dt, state) {
    if (this._calloutTimer > 0) {
      this._calloutTimer -= dt;
      if (this._calloutTimer <= 0.35) this.elCallout.style.opacity = String(Math.max(0, this._calloutTimer / 0.35));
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
    this.elCombo.textContent = `PTS ${state.points} · x${state.combo}`;

    this.elLie.textContent = `${state.elevYd.toFixed(1)}Y ${state.lie}`;
    this.elRest.textContent = `REST ${state.restYd.toFixed(1)}Y`;

    if (state.inFlight) {
      this.elDist.textContent = `DISTANCE  ${state.flightYd.toFixed(1)} YARD`;
      this.elDist.style.opacity = '1';
    } else {
      this.elDist.style.opacity = '0';
    }

    this.elWind.textContent = `${state.windSpeed.toFixed(1)} m/s`;
    this.elWindArrow.style.transform = `rotate(${((state.windRelRad * 180) / Math.PI).toFixed(1)}deg)`;

    this.elClub.textContent = `${state.club.code} ${state.club.yards}Y`;
    this.elTurbo.textContent = state.turboArmed ? '★ TURBO READY! ★' : `TURBO ${state.turboEnergy}% [T]`;
    this.elTurbo.classList.toggle('armed', state.turboArmed);

    const pct = Math.max(0, Math.min(100, (state.powerVal / 1.10) * 100));
    this.elPowerFill.style.width = `${pct}%`;
    this.elPowerNeedle.style.left = `${pct}%`;
    this.elPowerWrap.classList.toggle('turbo', state.turboArmed || state.powerVal > 0.94);

    if (state.phase === 'AIM') {
      this.elPrompt.textContent = 'MANTÉN [SPACE] o [CLIC] Y SUELTA  ·  [A/D] APUNTAR (VER REBOTE EN PARED!)  ·  [C] POV  ·  [P] PERSONAJE';
    } else if (state.phase === 'CHARGE') {
      this.elPrompt.textContent = '¡SUELTA CUANDO EL ARO DE CAÍDA TOQUE TU OBJETIVO (ZONA DORADA = PERFECT)!';
    } else if (state.phase === 'FLIGHT') {
      this.elPrompt.textContent = 'EN VUELO: [A/D] CURVA  ·  [S] FRENO SLAM  ·  [W] SKIM  ·  [SHIFT] 2.5x  ·  [SPACE] TIRO RÁPIDO';
    }

    this._drawMinimap(state);
    this._drawSpinBall(state.spin);
  }

  _drawSpinBall(spin) {
    const ctx = this.spinCtx;
    const w = this.spinCanvas.width, h = this.spinCanvas.height;
    ctx.clearRect(0, 0, w, h);
    const cx = w * 0.5, cy = h * 0.5, r = Math.min(w, h) * 0.43;
    const g = ctx.createRadialGradient(cx - r * 0.3, cy - r * 0.3, r * 0.1, cx, cy, r);
    g.addColorStop(0.0, '#ffffff'); g.addColorStop(0.65, '#dce2e0'); g.addColorStop(1.0, '#86928e');
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = 'rgba(40,68,54,0.45)'; ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(cx - r + 4, cy); ctx.lineTo(cx + r - 4, cy);
    ctx.moveTo(cx, cy - r + 4); ctx.lineTo(cx, cy + r - 4);
    ctx.stroke();
    const dx = cx + spin.x * (r * 0.65), dy = cy - spin.y * (r * 0.65);
    ctx.fillStyle = '#ff5412'; ctx.beginPath(); ctx.arc(dx, dy, 6.0, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#ffdf48'; ctx.beginPath(); ctx.arc(dx - 1, dy - 1, 2.3, 0, Math.PI * 2); ctx.fill();
  }

  _drawMinimap(state) {
    const ctx = this.mapCtx;
    const w = this.mapCanvas.width, h = this.mapCanvas.height;
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = 'rgba(4, 18, 10, 0.88)';
    ctx.fillRect(0, 0, w, h);

    // Full 4-intersection Shibuya city bounds: X in [-62..+148], Z in [-126..+26]
    const toM = (wx, wz) => [((wx + 62) / 210) * w, ((wz + 126) / 152) * h];

    // 4 main Tokyo avenues + Hachiko Plaza + Yokocho alley
    ctx.fillStyle = 'rgba(42, 128, 70, 0.44)';
    const rectW = (x0, z0, x1, z1) => {
      const [a, b] = toM(x0, z0); const [c, d] = toM(x1, z1);
      ctx.fillRect(a, b, c - a, d - b);
    };
    rectW(-60, -93, 146, -79); // North Scramble / Miyamasuzaka
    rectW(-60,  -7, 146,   7); // South Route 246
    rectW( -7,-124,   7,  24); // West Koen-dori
    rectW( 99,-124, 113,  24); // East Meiji-dori
    rectW( 47, -79,  55,  -7); // Shitamachi Yokocho Alley!
    rectW( 11, -75,  36, -54); // Hachiko Plaza

    // JR Yamanote Viaduct green stripe
    ctx.strokeStyle = 'rgba(130, 224, 72, 0.60)';
    ctx.lineWidth = 2.5;
    const [j0, j1] = [toM(42.5, -124), toM(42.5, 24)];
    ctx.beginPath(); ctx.moveTo(j0[0], j0[1]); ctx.lineTo(j1[0], j1[1]); ctx.stroke();

    // 40 City Buildings
    ctx.fillStyle = 'rgba(14, 38, 24, 0.94)';
    ctx.strokeStyle = 'rgba(72, 210, 112, 0.35)';
    ctx.lineWidth = 0.9;
    for (const b of state.buildings) {
      const [x0, z0] = toM(b.x0, b.z0);
      const [x1, z1] = toM(b.x1, b.z1);
      ctx.fillRect(x0, z0, x1 - x0, z1 - z0);
      ctx.strokeRect(x0, z0, x1 - x0, z1 - z0);
    }

    // Winding Hole Dogleg Route Guide (dashed gold!)
    if (state.routePts && state.routePts.length > 1) {
      ctx.strokeStyle = 'rgba(255, 228, 72, 0.72)';
      ctx.lineWidth = 2;
      ctx.setLineDash([4, 3]);
      ctx.beginPath();
      state.routePts.forEach(([rx, rz], i) => {
        const [mx, my] = toM(rx, rz);
        if (i === 0) ctx.moveTo(mx, my); else ctx.lineTo(mx, my);
      });
      ctx.stroke();
      ctx.setLineDash([]);
    }

    // Green Pin
    const [px, pz] = toM(state.pinPos.x, state.pinPos.z);
    ctx.fillStyle = '#38ff7a'; ctx.beginPath(); ctx.arc(px, pz, 5.2, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#ffffff'; ctx.beginPath(); ctx.arc(px, pz, 2.0, 0, Math.PI * 2); ctx.fill();

    // Aim Vector & Ball 1P Marker
    const [bx, bz] = toM(state.ballPos.x, state.ballPos.z);
    const rM = Math.min(120, state.club.yards * 0.9144);
    const [ax, az] = toM(state.ballPos.x + Math.sin(state.aimYaw) * rM, state.ballPos.z + Math.cos(state.aimYaw) * rM);
    ctx.strokeStyle = 'rgba(72, 236, 255, 0.92)';
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(bx, bz); ctx.lineTo(ax, az); ctx.stroke();

    ctx.fillStyle = '#fff040'; ctx.beginPath(); ctx.arc(bx, bz, 4.0, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#ffffff'; ctx.beginPath(); ctx.arc(bx, bz, 1.8, 0, Math.PI * 2); ctx.fill();
  }
}
