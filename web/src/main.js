// SHIBUYA STREET GOLFER — Arcade POV Urban Golf Engine (Three.js r169)
// - Real Blender 3d-environment 40-building Shibuya 2005 city w/ 3 winding 90° holes!
// - PSX 3d-character Golfer Hero "Ren" (Crimson Blazer + Pompadour) + swappable Emerald Golfer [P]!
// - Realistic compact golf ball (R=3.2cm), tight controlled bounce (no superball!), 1:1 block scale
// - Real-time 3D dotted trajectory arc WITH building wall-carom bounce prediction!
// - Immersive Over-The-Shoulder / Ball-Chase POV Camera [C], Hit-Stop, FOV Rush & Arcade Skill Rings!
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/GLTFLoader.js';
import { StreetGolfAudio } from './audio.js';
import { ShibuyaWorldManager, HOLE_DEFS, createSkyDome } from './course.js';
import { StreetGolfHUD } from './hud.js';

// Calibrated 1:1 to real 115-158 Yard winding Shibuya city blocks!
const CLUBS = [
  { code: '1W', name: 'DRIVER',    yards: 135, speed: 36.2, loft: 14.5 },
  { code: '3W', name: 'LOW LASER', yards: 110, speed: 32.5, loft: 11.0 }, // Pierces cleanly under JR Yamanote!
  { code: '5I', name: 'PUNCH',     yards:  88, speed: 28.5, loft: 17.0 },
  { code: '7I', name: 'MID IRON',  yards:  68, speed: 24.5, loft: 27.5 },
  { code: 'PW', name: 'WEDGE',     yards:  44, speed: 19.5, loft: 42.0 },
  { code: 'PT', name: 'PUTTER',    yards:  22, speed: 12.2, loft:  0.0 },
];

const GRAVITY = 19.6;       // Crisp, weighty arcade gravity (zero floaty moon bounces!)
const BALL_R = 0.032;       // Realistic compact golf ball (3.2 cm radius — NOT a giant bowling ball!)
const CHAR_PATHS = [
  { name: 'REN (CRIMSON)', path: '../assets/golfer_ren_psx3ds/golfer_ren_psx3ds.glb' },
  { name: 'KEN (EMERALD)', path: '../assets/street_golf/golfer_shibuya_psx3ds.glb' },
];

class StreetGolferArcade {
  constructor() {
    this.audio = new StreetGolfAudio();
    this.gltfLoader = new GLTFLoader();
    this.world = new ShibuyaWorldManager(this.gltfLoader);

    this.scene = new THREE.Scene();
    this.scene.fog = new THREE.Fog(0x9ac6e8, 120, 340);
    this.scene.add(createSkyDome());

    this.camera = new THREE.PerspectiveCamera(60, window.innerWidth / window.innerHeight, 0.08, 600);
    this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    this.renderer.setSize(window.innerWidth, window.innerHeight);
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.04;
    document.getElementById('viewport').appendChild(this.renderer.domElement);

    const hemi = new THREE.HemisphereLight(0xaad6ff, 0x484d54, 0.90);
    this.scene.add(hemi);
    this.sun = new THREE.DirectionalLight(0xfff5e6, 2.0);
    this.sun.position.set(60, 110, 40);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    this.sun.shadow.camera.near = 10;
    this.sun.shadow.camera.far = 360;
    const sc = 165;
    this.sun.shadow.camera.left = -sc;
    this.sun.shadow.camera.right = sc;
    this.sun.shadow.camera.top = sc;
    this.sun.shadow.camera.bottom = -sc;
    this.sun.shadow.bias = -0.0005;
    this.scene.add(this.sun);

    this.holeData = null;
    this.holeIndex = 0;
    this.charIdx = 0;
    this.golfer = null;
    this.golferShadow = null;
    this.mixer = null;
    this.actions = {};
    this.activeAction = null;

    // Camera POV Modes: 0 = Action Over-Shoulder POV, 1 = Pure Low Ball-POV, 2 = Classic Wide Street Golfer
    this.camMode = 0;
    this.scoutMode = false;
    this.orbitOffset = new THREE.Vector2(0, 0);
    this.camShake = 0;
    this.hitStopT = 0;
    this.fovTarget = 60;

    // Visual helpers
    this.ballMesh = null;
    this.ballShadow = null;
    this.trailPoints = [];
    this.trailLine = null;
    this.arcDots = [];
    this.bounceRing = null;
    this.landingRing = null;
    this.sparks = [];

    // Gameplay State
    this.phase = 'AIM'; // 'AIM' | 'CHARGE' | 'SWING' | 'FLIGHT' | 'HOLE_OUT'
    this.clubIdx = 1;
    this.aimYaw = Math.PI;
    this.spin = new THREE.Vector2(0, 0);
    this.powerVal = 0;
    this.powerDir = 1;
    this.swingTimer = 0;
    this.pendingPower = 0.85;
    this.pendingPerfect = false;

    this.ballPos = new THREE.Vector3();
    this.ballVel = new THREE.Vector3();
    this.lastSafePos = new THREE.Vector3();
    this.shotStartPos = new THREE.Vector3();
    this.shots = 0;
    this.points = 0;
    this.combo = 1;
    this.turboEnergy = 100;
    this.turboArmed = false;
    this.elapsedSec = 0;
    this.flightSec = 0;
    this.stillSec = 0;
    this.crowdCheerT = 0;
    this.bounceSfxCd = 0;
    this.time = 0;

    this.keys = new Set();
    this.draggingOrbit = false;
    this.lastMouse = { x: 0, y: 0 };

    this.hud = new StreetGolfHUD(
      (sx, sy) => { this.spin.set(sx, sy); },
      (delta) => this._switchClub(delta),
      (idx) => this.loadHole(idx),
      () => this._cycleCamMode(),
      () => this._swapCharacter()
    );

    this._initVisuals();
    this._bindEvents();
    this._boot();
  }

  _initVisuals() {
    // Crisp realistic compact golf ball (R = 3.2 cm!) + subtle dark contact shadow dot!
    this.ballMesh = new THREE.Mesh(
      new THREE.SphereGeometry(BALL_R, 14, 10),
      new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0x303628, roughness: 0.22 })
    );
    this.ballMesh.castShadow = true;
    this.scene.add(this.ballMesh);

    const makeShadowDisc = (radius, opacity) => {
      const c = document.createElement('canvas');
      c.width = 64; c.height = 64;
      const ctx = c.getContext('2d');
      const g = ctx.createRadialGradient(32, 32, 3, 32, 32, 30);
      g.addColorStop(0, `rgba(6,8,10,${opacity})`);
      g.addColorStop(1, 'rgba(6,8,10,0)');
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, 64, 64);
      const m = new THREE.Mesh(
        new THREE.PlaneGeometry(radius * 2, radius * 2),
        new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false })
      );
      m.rotation.x = -Math.PI * 0.5;
      return m;
    };
    this.ballShadow = makeShadowDisc(0.085, 0.65);
    this.scene.add(this.ballShadow);
    this.golferShadow = makeShadowDisc(0.72, 0.58);
    this.scene.add(this.golferShadow);

    // 26 Glowing Dotted 3D Trajectory Preview Beads (shows EXACT flight arc + WALL CAROM BOUNCE!)
    const dotGeo = new THREE.SphereGeometry(0.095, 8, 6);
    for (let i = 0; i < 26; i++) {
      const m = new THREE.Mesh(
        dotGeo,
        new THREE.MeshBasicMaterial({ color: 0x4cff8c, transparent: true, opacity: 0.85, depthWrite: false })
      );
      this.scene.add(m);
      this.arcDots.push(m);
    }

    // Wall-Carom Impact Ring (lights up cyan when aiming a bank shot off a building!)
    this.bounceRing = new THREE.Mesh(
      new THREE.RingGeometry(0.28, 0.44, 18),
      new THREE.MeshBasicMaterial({ color: 0x38ecff, transparent: true, opacity: 0.90, side: THREE.DoubleSide, depthWrite: false })
    );
    this.bounceRing.visible = false;
    this.scene.add(this.bounceRing);

    // Crisp Landing Target Ring
    this.landingRing = new THREE.Mesh(
      new THREE.RingGeometry(0.32, 0.54, 24),
      new THREE.MeshBasicMaterial({ color: 0xffe440, transparent: true, opacity: 0.88, side: THREE.DoubleSide, depthWrite: false })
    );
    this.landingRing.rotation.x = -Math.PI * 0.5;
    this.scene.add(this.landingRing);

    // Luminous Flight Trail Line
    this.trailLine = new THREE.Line(
      new THREE.BufferGeometry(),
      new THREE.LineBasicMaterial({ color: 0x58ff92, transparent: true, opacity: 0.92 })
    );
    this.scene.add(this.trailLine);
  }

  async _loadCharacter(idx) {
    this.charIdx = idx % CHAR_PATHS.length;
    if (this.golfer) this.scene.remove(this.golfer);
    const info = CHAR_PATHS[this.charIdx];
    await new Promise((resolve) => {
      this.gltfLoader.load(info.path, (gltf) => {
        this.golfer = gltf.scene;
        this.golfer.traverse((o) => {
          if (o.isMesh) {
            o.castShadow = true;
            o.receiveShadow = true;
            const mats = Array.isArray(o.material) ? o.material : [o.material];
            mats.forEach((m) => {
              if (m && !(m.name || '').includes('Club')) {
                m.metalness = 0.0;
                m.roughness = Math.max(0.68, m.roughness || 0.78);
              }
            });
          }
        });
        this.scene.add(this.golfer);
        this.mixer = new THREE.AnimationMixer(this.golfer);
        this.actions = {};
        gltf.animations.forEach((clip) => {
          const k = clip.name;
          if (k.includes('Address')) this.actions.address = this.mixer.clipAction(clip);
          else if (k.includes('Backswing')) this.actions.backswing = this.mixer.clipAction(clip);
          else if (k.includes('Swing')) this.actions.swing = this.mixer.clipAction(clip);
          else if (k.includes('Putt')) this.actions.putt = this.mixer.clipAction(clip);
          else if (k.includes('Celebrate')) this.actions.celebrate = this.mixer.clipAction(clip);
        });
        ['backswing', 'swing', 'putt'].forEach((k) => {
          if (this.actions[k]) {
            this.actions[k].setLoop(THREE.LoopOnce);
            this.actions[k].clampWhenFinished = true;
          }
        });
        this.activeAction = null;
        this._playAnim('address', 1.0);
        this._syncGolferAndBall();
        resolve();
      }, undefined, () => resolve());
    });
  }

  async _boot() {
    await Promise.all([
      this.world.initCity(this.scene),
      this._loadCharacter(0),
    ]);
    this.loadHole(0);
    document.getElementById('loading').classList.add('hidden');
    this.lastTs = performance.now();
    requestAnimationFrame((ts) => this._loop(ts));
  }

  _swapCharacter() {
    this._loadCharacter(this.charIdx + 1).then(() => {
      this.audio.playTick(1.25);
      this.hud.showCallout(`GOLFER: ${CHAR_PATHS[this.charIdx].name}`, '#64ff9a', 1.4);
    });
  }

  _cycleCamMode() {
    this.camMode = (this.camMode + 1) % 3;
    const names = ['ACTION OVER-SHOULDER POV', 'LOW BALL-CAM POV', 'CLASSIC WIDE STREET GOLFER'];
    this.audio.playTick(1.15);
    this.hud.showCallout(`CAM: ${names[this.camMode]}`, '#70ecff', 1.4);
  }

  _playAnim(key, speed = 1.0) {
    const act = this.actions[key];
    if (!act) return;
    if (this.activeAction && this.activeAction !== act) this.activeAction.fadeOut(0.08);
    act.reset();
    act.setEffectiveTimeScale(speed);
    act.setEffectiveWeight(1.0);
    act.fadeIn(0.08);
    act.play();
    this.activeAction = act;
  }

  _scrubBackswing(frac) {
    const act = this.actions.backswing;
    if (!act) return;
    if (this.activeAction !== act) {
      if (this.activeAction) this.activeAction.stop();
      act.reset();
      act.play();
      act.paused = true;
      this.activeAction = act;
    }
    act.paused = true;
    act.time = Math.max(0, Math.min(1, frac)) * act.getClip().duration;
    this.mixer.update(0);
  }

  loadHole(idx) {
    this.holeIndex = ((idx % HOLE_DEFS.length) + HOLE_DEFS.length) % HOLE_DEFS.length;
    this.holeData = this.world.setupHole(this.holeIndex);
    const def = this.holeData.def;

    this.shots = 0;
    this.combo = 1;
    this.elapsedSec = 0;
    this.turboEnergy = 100;
    this.turboArmed = false;
    this.phase = 'AIM';
    this.scoutMode = false;
    this.orbitOffset.set(0, 0);
    this.aimYaw = def.initYaw;
    this.spin.set(0, 0);
    this.clubIdx = 1; // 3W Low Laser (ideal for 115-158Y winding urban streets!)

    this.ballPos.set(def.tee.x, this.world.sampleGroundY(def.tee.x, def.tee.z, def) + BALL_R, def.tee.z);
    this.ballVel.set(0, 0, 0);
    this.lastSafePos.copy(this.ballPos);
    this.trailPoints = [];
    this._updateTrail();
    this._syncGolferAndBall();
    this._playAnim('address', 1.0);
    this.hud.hideModal();
    this.hud.showCallout(`HOLE 0${def.num} · ${def.name}`, '#58ff84', 2.2);

    [0, 1, 2].forEach((n) => {
      const btn = document.getElementById(`btn-hole-${n + 1}`);
      if (btn) btn.classList.toggle('active', this.holeIndex === n);
    });
  }

  _switchClub(delta) {
    if (this.phase !== 'AIM') return;
    this.clubIdx = (this.clubIdx + delta + CLUBS.length) % CLUBS.length;
    this.audio.playTick(1.0 + this.clubIdx * 0.05);
  }

  _startCharge() {
    if (this.phase === 'FLIGHT') {
      if (this.ballVel.length() < 4.5 && this.ballPos.y < this.world.sampleGroundY(this.ballPos.x, this.ballPos.z, this.holeData.def) + 0.25) {
        this._settleBallNow();
      }
      return;
    }
    if (this.phase !== 'AIM') return;
    this.scoutMode = false;
    this.orbitOffset.set(0, 0);
    this.phase = 'CHARGE';
    this.powerVal = 0.10;
    this.powerDir = 1;
    this.audio.playTick(1.05);
  }

  _releaseCharge() {
    if (this.phase !== 'CHARGE') return;
    this.pendingPower = Math.max(0.14, Math.min(1.10, this.powerVal));
    this.pendingPerfect = (this.powerVal >= 0.86 && this.powerVal <= 1.02);
    this.phase = 'SWING';
    const isPutt = this.clubIdx === 5;
    this._playAnim(isPutt ? 'putt' : 'swing', 1.75);
    this.swingTimer = isPutt ? 0.13 : 0.12;
  }

  _fireShot() {
    const club = CLUBS[this.clubIdx];
    const isTurbo = this.turboArmed;
    if (isTurbo) {
      this.turboArmed = false;
      this.turboEnergy = Math.max(0, this.turboEnergy - 50);
      this.audio.playTurbo();
    }
    if (this.pendingPerfect) {
      this.turboEnergy = Math.min(100, this.turboEnergy + 25);
    }

    const mult = (isTurbo ? 1.14 : 1.0) * (this.pendingPerfect ? 1.03 : 1.0);
    const spd = club.speed * this.pendingPower * mult;
    const loftRad = THREE.MathUtils.degToRad(club.loft + (club.loft > 5 ? -this.spin.y * 2.2 : 0));

    const fx = Math.sin(this.aimYaw);
    const fz = Math.cos(this.aimYaw);
    this.ballVel.set(
      fx * spd * Math.cos(loftRad),
      spd * Math.sin(loftRad),
      fz * spd * Math.cos(loftRad)
    );

    this.lastSafePos.copy(this.ballPos);
    this.shotStartPos.copy(this.ballPos);
    this.shots += 1;
    this.flightSec = 0;
    this.stillSec = 0;
    this.trailPoints = [this.ballPos.clone()];
    this.phase = 'FLIGHT';

    // Juicy arcade impact feedback: brief hit-stop + camera shake + sparks + FOV rush!
    if (this.clubIdx < 5 && (this.pendingPerfect || isTurbo)) {
      this.hitStopT = 0.038;
      this.camShake = isTurbo ? 0.22 : 0.13;
      this.fovTarget = isTurbo ? 71 : 67;
      this._spawnSparks(this.ballPos, isTurbo ? 0x38ffe4 : 0xffe444);
    }

    this.audio.playSwing(club.code, this.pendingPerfect || isTurbo);
    if (isTurbo) {
      this.hud.showCallout('TURBO DRIVE!!', '#38ffe2', 1.3);
      this.crowdCheerT = 2.0;
      this.audio.playCrowdCheer(1.1);
    } else if (this.pendingPerfect) {
      this.hud.showCallout('PERFECT IMPACT!', '#58ff84', 1.15);
      this.crowdCheerT = 1.5;
      this.audio.playCrowdCheer(0.85);
    }
  }

  _spawnSparks(pos, color = 0xffe044) {
    for (let i = 0; i < 12; i++) {
      const m = new THREE.Mesh(
        new THREE.BoxGeometry(0.065, 0.065, 0.065),
        new THREE.MeshBasicMaterial({ color })
      );
      m.position.copy(pos);
      this.scene.add(m);
      this.sparks.push({
        mesh: m,
        vel: new THREE.Vector3((Math.random() - 0.5) * 8, 2 + Math.random() * 5.5, (Math.random() - 0.5) * 8),
        life: 0.42,
      });
    }
  }

  // Shared collision test used by BOTH real ball physics AND real-time 3D trajectory bounce preview!
  _collideWallsOnce(pos, vel, dryRun = false) {
    // 1. 40 Shibuya Buildings (controlled 0.52 wall carom restitution — NEVER superball!)
    for (const b of this.holeData.buildings) {
      const x0 = b.x0 - BALL_R, z0 = b.z0 - BALL_R, x1 = b.x1 + BALL_R, z1 = b.z1 + BALL_R;
      if (pos.y < b.h && pos.x > x0 && pos.x < x1 && pos.z > z0 && pos.z < z1) {
        const dx0 = Math.abs(pos.x - x0), dx1 = Math.abs(x1 - pos.x);
        const dz0 = Math.abs(pos.z - z0), dz1 = Math.abs(z1 - pos.z);
        const m = Math.min(dx0, dx1, dz0, dz1);
        let nx = 0, nz = 0;
        if (m === dx0) { pos.x = x0 - 0.02; vel.x = -Math.abs(vel.x) * 0.54; nx = -1; }
        else if (m === dx1) { pos.x = x1 + 0.02; vel.x = Math.abs(vel.x) * 0.54; nx = 1; }
        else if (m === dz0) { pos.z = z0 - 0.02; vel.z = -Math.abs(vel.z) * 0.54; nz = -1; }
        else { pos.z = z1 + 0.02; vel.z = Math.abs(vel.z) * 0.54; nz = 1; }
        vel.y *= 0.72;
        if (!dryRun) this._onCarom(b.label, 250, 0x48ecff);
        return { hit: true, pos: pos.clone(), nx, nz };
      }
    }
    // 2. Oriented 45° Street Carom Bank Boards
    for (const w of this.holeData.caromWalls) {
      if (pos.y > w.h + BALL_R) continue;
      const c = Math.cos(w.rotY), sn = Math.sin(w.rotY);
      const dx = pos.x - w.x, dz = pos.z - w.z;
      let lx = dx * c - dz * sn;
      let lz = dx * sn + dz * c;
      const hw = w.hw + BALL_R, ht = w.ht + BALL_R;
      if (Math.abs(lx) <= hw && Math.abs(lz) <= ht) {
        let vx = vel.x * c - vel.z * sn;
        let vz = vel.x * sn + vel.z * c;
        let lnx = 0, lnz = 0;
        if (Math.abs(lz) / ht >= Math.abs(lx) / hw) {
          lnz = lz >= 0 ? 1 : -1;
          lz = (ht + 0.02) * lnz;
          vz = -vz * 0.68;
        } else {
          lnx = lx >= 0 ? 1 : -1;
          lx = (hw + 0.02) * lnx;
          vx = -vx * 0.68;
        }
        pos.x = w.x + lx * c + lz * sn;
        pos.z = w.z - lx * sn + lz * c;
        vel.x = vx * c + vz * sn;
        vel.z = -vx * sn + vz * c;
        const nx = lnx * c + lnz * sn;
        const nz = -lnx * sn + lnz * c;
        if (!dryRun) this._onCarom(w.label, 350, 0xffe444);
        return { hit: true, pos: pos.clone(), nx, nz };
      }
    }
    return { hit: false };
  }

  _stepBallPhysics(dt) {
    const speedUp = (this.keys.has('ShiftLeft') || this.keys.has('ShiftRight')) ? 2.4 : 1.0;
    const effDt = dt * speedUp;
    this.flightSec += effDt;
    this.bounceSfxCd = Math.max(0, this.bounceSfxCd - dt);

    const SUBS = 8;
    const sdt = effDt / SUBS;
    const def = this.holeData.def;

    const steerIn = (this.keys.has('KeyA') || this.keys.has('ArrowLeft') ? 1 : 0) -
                    (this.keys.has('KeyD') || this.keys.has('ArrowRight') ? 1 : 0);
    const slamIn = this.keys.has('KeyS') || this.keys.has('ArrowDown');
    const skimIn = this.keys.has('KeyW') || this.keys.has('ArrowUp');

    for (let s = 0; s < SUBS; s++) {
      const prev = this.ballPos.clone();
      const gy = this.world.sampleGroundY(this.ballPos.x, this.ballPos.z, def);
      const airborne = this.ballPos.y > gy + BALL_R + 0.05;

      this.ballVel.y -= GRAVITY * sdt;
      if (airborne) {
        const hSpd = Math.hypot(this.ballVel.x, this.ballVel.z);
        if (hSpd > 0.8) {
          const fx = this.ballVel.x / hSpd, fz = this.ballVel.z / hSpd;
          const rx = -fz, rz = fx;
          const altF = Math.min(1.2, Math.max(0.35, this.ballPos.y / 6.0));
          const curveForce = (this.spin.x * 5.0) + (steerIn * -7.2);
          this.ballVel.x += (def.wind.x * 0.55 * altF + rx * curveForce) * sdt;
          this.ballVel.z += (def.wind.y * 0.55 * altF + rz * curveForce) * sdt;
        }
        if (slamIn) {
          this.ballVel.y -= 18.0 * sdt;
          this.spin.y = Math.max(-1, this.spin.y - 2.0 * sdt);
        }
        if (skimIn) {
          this.spin.y = Math.min(1, this.spin.y + 2.0 * sdt);
        }
        this.ballVel.multiplyScalar(1.0 - 0.14 * sdt);
      }

      this.ballPos.addScaledVector(this.ballVel, sdt);

      // Tight, realistic ground bounce & roll (ZERO gigantic superball bouncing!)
      const ngy = this.world.sampleGroundY(this.ballPos.x, this.ballPos.z, def);
      if (this.ballPos.y < ngy + BALL_R) {
        const surf = this.world.sampleSurface(this.ballPos.x, this.ballPos.z, def);
        this.ballPos.y = ngy + BALL_R;
        if (this.ballVel.y < -1.1) {
          // Grounded, realistic restitution: Green=0.15, Sidewalk=0.26, Asphalt=0.33!
          const rest = surf === 'GREEN' ? 0.15 : (surf === 'SIDEWALK' ? 0.26 : 0.33);
          if (this.bounceSfxCd <= 0) {
            this.audio.playBounce(surf, Math.abs(this.ballVel.y));
            this.bounceSfxCd = 0.08;
          }
          this.ballVel.y = -this.ballVel.y * rest;
          // Damp horizontal slightly on impact + apply backspin/topspin cleanly
          const hDamp = surf === 'GREEN' ? 0.72 : 0.86;
          const spMult = Math.max(0.55, Math.min(1.18, hDamp + this.spin.y * 0.20));
          this.ballVel.x *= spMult;
          this.ballVel.z *= spMult;
          this.spin.y *= 0.35;
        } else {
          this.ballVel.y = 0;
          const decel = surf === 'GREEN' ? 4.4 : 3.6;
          const hs = Math.hypot(this.ballVel.x, this.ballVel.z);
          if (hs > 0.001) {
            const ns = Math.max(0, hs - decel * sdt);
            this.ballVel.x = (this.ballVel.x / hs) * ns;
            this.ballVel.z = (this.ballVel.z / hs) * ns;
          }
        }
      }

      // Buildings & 45° Carom Walls
      this._collideWallsOnce(this.ballPos, this.ballVel, false);

      // Overhead JR Yamanote Viaduct & Shuto Expressway 3
      for (const ov of this.holeData.overheadBoxes) {
        if (this.ballPos.x > ov.x0 - BALL_R && this.ballPos.x < ov.x1 + BALL_R &&
            this.ballPos.y > ov.y0 - BALL_R && this.ballPos.y < ov.y1 + BALL_R &&
            this.ballPos.z > ov.z0 - BALL_R && this.ballPos.z < ov.z1 + BALL_R) {
          if (prev.y <= ov.y0 + 0.25) {
            this.ballPos.y = ov.y0 - 0.04;
            this.ballVel.y = -Math.abs(this.ballVel.y) * 0.48;
          } else {
            this.ballPos.x = prev.x;
            this.ballVel.x = -this.ballVel.x * 0.50;
          }
          this._onCarom(ov.label, 200, 0xffaa32);
        }
      }

      // Parked Toei Buses & Taxis (HOOONK!)
      for (const bb of this.holeData.busBoxes) {
        if (this.ballPos.y < bb.h + BALL_R &&
            this.ballPos.x > bb.x0 - BALL_R && this.ballPos.x < bb.x1 + BALL_R &&
            this.ballPos.z > bb.z0 - BALL_R && this.ballPos.z < bb.z1 + BALL_R) {
          this.ballPos.x = prev.x;
          this.ballPos.z = prev.z;
          this.ballVel.x *= -0.55;
          this.ballVel.z *= -0.55;
          this.ballVel.y = Math.max(this.ballVel.y, 2.2);
          if (this.bounceSfxCd <= 0) {
            this.audio.playBusHorn();
            this._onCarom(bb.label, 400, 0x62ff94);
          }
        }
      }

      // Arcade Floating Golden Skill Rings!
      for (const r of this.holeData.bonusRings) {
        if (!r.hit && this.ballPos.distanceTo(r.pos) <= r.radius) {
          r.hit = true;
          r.mesh.material.color.setHex(0x48ff8c);
          r.mesh.material.emissive.setHex(0x28ff78);
          this.combo = Math.min(5, this.combo + 1);
          this.points += 500 * this.combo;
          this.turboEnergy = 100;
          this.audio.playTurbo();
          this.audio.playCrowdCheer(1.1);
          this._spawnSparks(r.pos, 0xffe838);
          this.hud.showCallout(`${r.label} (x${this.combo})`, '#ffe844', 1.6);
        }
      }

      // Cup Hole Capture (forgiving arcade lip-in!)
      const dCup = Math.hypot(this.ballPos.x - def.pin.x, this.ballPos.z - def.pin.z);
      if (dCup <= 0.44 && this.ballPos.y <= def.pin.y + 0.35 && this.ballVel.length() <= 9.5) {
        this._onHoleOut();
        return;
      }

      // Safety OB
      if (this.ballPos.x < -72 || this.ballPos.x > 160 || this.ballPos.z < -138 || this.ballPos.z > 32) {
        this.shots += 1;
        this.combo = 1;
        this.ballPos.copy(this.lastSafePos);
        this.ballVel.set(0, 0, 0);
        this.hud.showCallout('OUT OF BOUNDS! (+1)', '#ff4e42', 1.6);
        this._settleBallNow(true);
        return;
      }
    }

    this.ballMesh.position.copy(this.ballPos);
    const gBall = this.world.sampleGroundY(this.ballPos.x, this.ballPos.z, def);
    this.ballShadow.position.set(this.ballPos.x, gBall + 0.015, this.ballPos.z);

    if (this.trailPoints.length === 0 || this.trailPoints[this.trailPoints.length - 1].distanceTo(this.ballPos) > 0.35) {
      this.trailPoints.push(this.ballPos.clone());
      if (this.trailPoints.length > 75) this.trailPoints.shift();
      this._updateTrail();
    }

    if (this.ballVel.length() < 0.65 && this.ballPos.y <= gBall + BALL_R + 0.05) {
      this.stillSec += effDt;
      if (this.stillSec >= 0.20 || this.flightSec > 9.5) {
        this._settleBallNow();
      }
    } else {
      this.stillSec = 0;
    }
  }

  _onCarom(label, pts, sparkHex) {
    if (this.bounceSfxCd > 0) return;
    this.bounceSfxCd = 0.14;
    this.combo = Math.min(5, this.combo + 1);
    const gained = pts * this.combo;
    this.points += gained;
    this.turboEnergy = Math.min(100, this.turboEnergy + 25);
    this.camShake = 0.12;
    this.crowdCheerT = 1.6;
    this.audio.playCarom(this.combo);
    this.audio.playCrowdCheer(0.85);
    this._spawnSparks(this.ballPos, sparkHex);
    this.hud.showCallout(`${label} +${gained} (x${this.combo})`, '#ffe844', 1.4);
  }

  _settleBallNow(wasPenalty = false) {
    const def = this.holeData.def;
    this.ballVel.set(0, 0, 0);
    this.ballPos.y = this.world.sampleGroundY(this.ballPos.x, this.ballPos.z, def) + BALL_R;
    this.phase = 'AIM';
    this.fovTarget = this.camMode === 2 ? 52 : 60;

    // Smart auto-aim toward the pin (or corner waypoint if blocked around the 90° turn!)
    const dx = def.pin.x - this.ballPos.x;
    const dz = def.pin.z - this.ballPos.z;
    this.aimYaw = Math.atan2(dx, dz);
    const distYd = Math.hypot(dx, dz) * 1.0936;
    const onGreen = this.world.sampleSurface(this.ballPos.x, this.ballPos.z, def) === 'GREEN';

    if (onGreen) {
      this.clubIdx = 5;
      if (!wasPenalty) {
        this.hud.showCallout('NICE ON! (PUTTER)', '#52ff84', 1.4);
        this.crowdCheerT = 1.8;
        this.audio.playCrowdCheer(1.0);
      }
    } else if (distYd < 42) this.clubIdx = 4;
    else if (distYd < 66) this.clubIdx = 3;
    else if (distYd < 88) this.clubIdx = 2;
    else if (distYd < 112) this.clubIdx = 1;
    else this.clubIdx = 0;

    this._syncGolferAndBall();
    this._playAnim('address', 1.0);
  }

  _onHoleOut() {
    const def = this.holeData.def;
    this.phase = 'HOLE_OUT';
    this.ballPos.set(def.pin.x, def.pin.y - 0.02, def.pin.z);
    this.ballMesh.position.copy(this.ballPos);
    this.ballVel.set(0, 0, 0);
    this.crowdCheerT = 5.0;
    this._playAnim('celebrate', 1.15);
    this.audio.playCupIn();
    this._spawnSparks(def.pin.clone().add(new THREE.Vector3(0, 0.35, 0)), 0x58ff84);

    const diff = this.shots - def.par;
    let grade = 'PAR!';
    if (this.shots === 1) grade = 'HOLE IN ONE!!';
    else if (diff <= -2) grade = 'EAGLE!!';
    else if (diff === -1) grade = 'BIRDIE!';
    else if (diff === 1) grade = 'BOGEY';
    else if (diff > 1) grade = `+${diff} OVER`;

    const speedBonus = Math.max(0, Math.round((50 - this.elapsedSec) * 30));
    this.points += speedBonus;
    const nextH = HOLE_DEFS[(this.holeIndex + 1) % HOLE_DEFS.length];
    this.hud.showModal(
      grade,
      `<div class="m-sub">${def.name} · ${this.shots} Golpes (Par ${def.par})</div>
       <div class="m-stats">Tiempo: <b>${this.elapsedSec.toFixed(1)}s</b> (+${speedBonus} Speed Bonus) · Total: <b>${this.points} PTS</b></div>
       <div class="m-hint">Pulsa <b>[ENTER]</b> para ir a HOLE 0${nextH.num} · ${nextH.name} &nbsp;|&nbsp; <b>[R]</b> Repetir</div>`
    );
  }

  _syncGolferAndBall() {
    this.ballMesh.position.copy(this.ballPos);
    const def = this.holeData ? this.holeData.def : null;
    const gb = this.world.sampleGroundY(this.ballPos.x, this.ballPos.z, def);
    this.ballShadow.position.set(this.ballPos.x, gb + 0.015, this.ballPos.z);

    if (!this.golfer) return;
    const fx = Math.sin(this.aimYaw);
    const fz = Math.cos(this.aimYaw);
    const lx = fz, lz = -fx;
    const gx = this.ballPos.x + lx * 0.56 - fx * 0.04;
    const gz = this.ballPos.z + lz * 0.56 - fz * 0.04;
    const gy = this.world.sampleGroundY(gx, gz, def);
    this.golfer.position.set(gx, gy, gz);
    this.golfer.rotation.y = this.aimYaw - Math.PI * 0.5;
    this.golfer.visible = (this.camMode !== 1) && ((this.phase !== 'FLIGHT') || (this.ballPos.distanceTo(this.golfer.position) < 40));
    this.golferShadow.position.set(gx, gy + 0.02, gz);
    this.golferShadow.visible = this.golfer.visible;
  }

  _updateTrajectoryPreview() {
    const show = (this.phase === 'AIM' || this.phase === 'CHARGE') && this.holeData;
    this.arcDots.forEach((m) => { m.visible = show; });
    this.landingRing.visible = show;
    this.bounceRing.visible = false;
    if (!show) return;

    const def = this.holeData.def;
    const club = CLUBS[this.clubIdx];
    const pwr = this.phase === 'CHARGE' ? Math.max(0.18, this.powerVal) : 0.88;
    const spd = club.speed * pwr * (this.turboArmed ? 1.14 : 1.0);
    const loftRad = THREE.MathUtils.degToRad(club.loft + (club.loft > 5 ? -this.spin.y * 2.2 : 0));
    const fx = Math.sin(this.aimYaw), fz = Math.cos(this.aimYaw);
    const rx = -fz, rz = fx;

    const p = this.ballPos.clone();
    const v = new THREE.Vector3(fx * spd * Math.cos(loftRad), spd * Math.sin(loftRad), fz * spd * Math.cos(loftRad));
    const dt = club.loft > 5 ? 0.055 : 0.04;
    let bouncedWall = false;

    for (let i = 0; i < this.arcDots.length; i++) {
      for (let sub = 0; sub < 2; sub++) {
        const sdt = dt * 0.5;
        v.y -= GRAVITY * sdt;
        const hSpd = Math.hypot(v.x, v.z);
        if (hSpd > 0.8 && p.y > this.world.sampleGroundY(p.x, p.z, def) + 0.1) {
          v.x += (def.wind.x * 0.55 + rx * this.spin.x * 5.0) * sdt;
          v.z += (def.wind.y * 0.55 + rz * this.spin.x * 5.0) * sdt;
          v.multiplyScalar(1.0 - 0.14 * sdt);
        }
        p.addScaledVector(v, sdt);

        const wallHit = this._collideWallsOnce(p, v, true);
        if (wallHit.hit && !bouncedWall) {
          bouncedWall = true;
          this.bounceRing.visible = true;
          this.bounceRing.position.copy(wallHit.pos);
          this.bounceRing.lookAt(wallHit.pos.x + wallHit.nx, wallHit.pos.y, wallHit.pos.z + wallHit.nz);
        }
        const gy = this.world.sampleGroundY(p.x, p.z, def) + BALL_R;
        if (p.y < gy) {
          p.y = gy;
          v.y = -v.y * 0.30;
          v.x *= 0.82; v.z *= 0.82;
        }
      }
      const dot = this.arcDots[i];
      dot.position.copy(p);
      // Color shifts from emerald -> cyan after a predicted wall carom!
      dot.material.color.setHex(bouncedWall ? 0x38ecff : (this.turboArmed ? 0xffd232 : 0x52ff8c));
      const sc = 1.0 - (i / this.arcDots.length) * 0.45;
      dot.scale.setScalar(sc);
    }

    const lg = this.world.sampleGroundY(p.x, p.z, def) + 0.04;
    this.landingRing.position.set(p.x, lg, p.z);
    const pulse = 1.0 + Math.sin(this.time * 7.0) * 0.14;
    this.landingRing.scale.setScalar(pulse);
  }

  _updateTrail() {
    this.trailLine.geometry.dispose();
    if (this.trailPoints.length < 2) {
      this.trailLine.geometry = new THREE.BufferGeometry();
      return;
    }
    this.trailLine.geometry = new THREE.BufferGeometry().setFromPoints(this.trailPoints);
  }

  _updateCamera(dt) {
    if (!this.holeData) return;
    const def = this.holeData.def;
    const fx = Math.sin(this.aimYaw);
    const fz = Math.cos(this.aimYaw);

    // Smooth dynamic FOV rush!
    this.camera.fov = THREE.MathUtils.lerp(this.camera.fov, this.fovTarget, Math.min(1, dt * 6.5));
    this.camera.updateProjectionMatrix();

    if (this.scoutMode) {
      const mid = this.ballPos.clone().lerp(def.pin, 0.50);
      const tgt = new THREE.Vector3(mid.x - fx * 26, 36, mid.z - fz * 26);
      this.camera.position.lerp(tgt, Math.min(1, dt * 4.5));
      this.camera.lookAt(def.pin.x, 1.5, def.pin.z);
      return;
    }

    if (this.phase === 'FLIGHT') {
      const hSpd = Math.hypot(this.ballVel.x, this.ballVel.z);
      const dx = hSpd > 1.8 ? this.ballVel.x / hSpd : fx;
      const dz = hSpd > 1.8 ? this.ballVel.z / hSpd : fz;
      // Tight, exhilarating arcade Ball-Chase POV!
      const followDist = this.camMode === 1 ? 2.4 : 4.2;
      const followH    = this.camMode === 1 ? 0.95 : 1.75;
      const desired = new THREE.Vector3(
        this.ballPos.x - dx * followDist,
        Math.max(1.1, this.ballPos.y + followH),
        this.ballPos.z - dz * followDist
      );
      this.camera.position.lerp(desired, Math.min(1, dt * 8.5));
      this.camera.lookAt(this.ballPos.x + dx * 7.0, this.ballPos.y + 0.35, this.ballPos.z + dz * 7.0);
    } else if (this.phase === 'HOLE_OUT') {
      const a = this.time * 0.75;
      const desired = new THREE.Vector3(def.pin.x + Math.cos(a) * 5.8, def.pin.y + 2.8, def.pin.z + Math.sin(a) * 5.8);
      this.camera.position.lerp(desired, Math.min(1, dt * 4.0));
      this.camera.lookAt(def.pin.x, def.pin.y + 0.8, def.pin.z);
    } else {
      const yaw = this.aimYaw + this.orbitOffset.x;
      const vx = Math.sin(yaw), vz = Math.cos(yaw);
      const rx = -vz, rz = vx;
      let dist = 2.65, height = 1.26, rightOff = 0.24;
      if (this.camMode === 1) {
        // Pure Low Ball-POV right behind the ball!
        dist = 1.55; height = 0.72; rightOff = 0.0;
      } else if (this.camMode === 2) {
        // Classic PS2 Street Golfer Wide View
        dist = 3.85; height = 1.42; rightOff = 0.22;
      }
      const desired = new THREE.Vector3(
        this.ballPos.x - vx * dist + rx * rightOff,
        this.ballPos.y + height + this.orbitOffset.y * 2.0,
        this.ballPos.z - vz * dist + rz * rightOff
      );
      this.camera.position.lerp(desired, Math.min(1, dt * 10.0));
      this.camera.lookAt(
        this.ballPos.x + vx * 16.0 - rx * 0.12,
        this.ballPos.y + (this.camMode === 1 ? 0.95 : 1.38),
        this.ballPos.z + vz * 16.0 - rz * 0.12
      );
    }

    // Subtle arcade impact camera shake
    if (this.camShake > 0.005) {
      this.camera.position.x += (Math.random() - 0.5) * this.camShake;
      this.camera.position.y += (Math.random() - 0.5) * this.camShake;
      this.camShake = Math.max(0, this.camShake - dt * 1.4);
    }
  }

  _updateLivingWorld(dt) {
    if (this.crowdCheerT > 0) this.crowdCheerT = Math.max(0, this.crowdCheerT - dt);
    if (this.world.blimp) {
      this.world.blimp.position.x = 18 + Math.sin(this.time * 0.08) * 32;
      this.world.blimp.position.y = 48 + Math.sin(this.time * 0.55) * 1.4;
    }
    if (this.world.flagstick && this.holeData) {
      const wAng = Math.atan2(this.holeData.def.wind.x, this.holeData.def.wind.y);
      this.world.flagstick.rotation.y = wAng + Math.sin(this.time * 7.5) * 0.16;
    }
    // Spin golden arcade bonus rings!
    if (this.holeData) {
      for (const r of this.holeData.bonusRings) {
        r.mesh.position.y = r.pos.y + Math.sin(this.time * 3.2) * 0.18;
      }
    }
    // Cheering spectators
    const cheer = this.crowdCheerT > 0;
    for (const c of this.world.crowdNodes) {
      c.mesh.position.y = c.baseY + (cheer ? Math.abs(Math.sin(this.time * 11 + c.phase)) * 0.22 : Math.sin(this.time * 2.6 + c.phase) * 0.02);
    }
    // Impact sparks
    for (let i = this.sparks.length - 1; i >= 0; i--) {
      const sp = this.sparks[i];
      sp.life -= dt;
      sp.vel.y -= 18 * dt;
      sp.mesh.position.addScaledVector(sp.vel, dt);
      sp.mesh.scale.setScalar(Math.max(0.01, sp.life * 2.2));
      if (sp.life <= 0) {
        this.scene.remove(sp.mesh);
        this.sparks.splice(i, 1);
      }
    }
  }

  _loop(ts) {
    const rawDt = Math.min(0.05, (ts - this.lastTs) / 1000);
    this.lastTs = ts;
    if (this.hitStopT > 0) {
      this.hitStopT -= rawDt;
      this.renderer.render(this.scene, this.camera);
      requestAnimationFrame((t) => this._loop(t));
      return;
    }
    const dt = rawDt;
    this.time += dt;
    if (this.phase !== 'HOLE_OUT') this.elapsedSec += dt;
    if (this.mixer && this.phase !== 'CHARGE') this.mixer.update(dt);

    if (this.phase === 'AIM') {
      const turn = (this.keys.has('KeyA') || this.keys.has('ArrowLeft') ? 1 : 0) -
                   (this.keys.has('KeyD') || this.keys.has('ArrowRight') ? 1 : 0);
      const fine = (this.keys.has('ShiftLeft') || this.keys.has('ShiftRight')) ? 0.35 : 1.0;
      if (turn !== 0) {
        this.aimYaw += turn * 1.45 * fine * dt;
        this._syncGolferAndBall();
      }
      const spX = (this.keys.has('KeyL') ? 1 : 0) - (this.keys.has('KeyJ') ? 1 : 0);
      const spY = (this.keys.has('KeyI') ? 1 : 0) - (this.keys.has('KeyK') ? 1 : 0);
      if (spX !== 0 || spY !== 0) {
        this.spin.x += spX * 1.8 * dt;
        this.spin.y += spY * 1.8 * dt;
        if (this.spin.length() > 1) this.spin.normalize();
      }
    } else if (this.phase === 'CHARGE') {
      const spd = this.turboArmed ? 1.55 : 1.30;
      this.powerVal += this.powerDir * spd * dt;
      if (this.powerVal >= 1.10) { this.powerVal = 1.10; this.powerDir = -1; }
      else if (this.powerVal <= 0.10) { this.powerVal = 0.10; this.powerDir = 1; }
      this._scrubBackswing(Math.min(1.0, this.powerVal / 1.02));
    } else if (this.phase === 'SWING') {
      this.swingTimer -= dt;
      if (this.swingTimer <= 0) this._fireShot();
    } else if (this.phase === 'FLIGHT') {
      this._stepBallPhysics(dt);
    }

    this._updateLivingWorld(dt);
    this._updateTrajectoryPreview();
    this._updateCamera(dt);

    if (this.holeData) {
      const def = this.holeData.def;
      const restM = Math.hypot(this.ballPos.x - def.pin.x, this.ballPos.z - def.pin.z);
      const flightM = Math.hypot(this.ballPos.x - this.shotStartPos.x, this.ballPos.z - this.shotStartPos.z);
      const windAng = Math.atan2(def.wind.x, def.wind.y) - this.aimYaw;
      this.hud.update(dt, {
        holeInfo: def,
        totalRelPar: this.shots - def.par,
        shots: this.shots,
        elapsedSec: this.elapsedSec,
        points: this.points,
        combo: this.combo,
        elevYd: Math.max(0, (def.pin.y - this.ballPos.y) * 1.0936),
        lie: this.world.sampleSurface(this.ballPos.x, this.ballPos.z, def),
        restYd: restM * 1.0936,
        flightYd: flightM * 1.0936,
        inFlight: this.phase === 'FLIGHT',
        windSpeed: def.wind.length(),
        windRelRad: windAng,
        club: CLUBS[this.clubIdx],
        turboEnergy: Math.round(this.turboEnergy),
        turboArmed: this.turboArmed,
        powerVal: this.phase === 'CHARGE' ? this.powerVal : 0,
        phase: this.phase,
        spin: this.spin,
        buildings: this.holeData.buildings,
        routePts: def.routePts,
        ballPos: this.ballPos,
        pinPos: def.pin,
        aimYaw: this.aimYaw,
      });
    }

    this.renderer.render(this.scene, this.camera);
    requestAnimationFrame((t) => this._loop(t));
  }

  _bindEvents() {
    window.addEventListener('resize', () => {
      this.camera.aspect = window.innerWidth / window.innerHeight;
      this.camera.updateProjectionMatrix();
      this.renderer.setSize(window.innerWidth, window.innerHeight);
    });

    window.addEventListener('keydown', (e) => {
      if (['Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Tab'].includes(e.code)) e.preventDefault();
      if (e.repeat) return;
      this.keys.add(e.code);

      if (e.code === 'Space') this._startCharge();
      else if (e.code === 'KeyQ') this._switchClub(-1);
      else if (e.code === 'KeyE') this._switchClub(+1);
      else if (e.code === 'KeyC') this._cycleCamMode();
      else if (e.code === 'KeyP') this._swapCharacter();
      else if (e.code === 'KeyT' && this.phase === 'AIM') {
        if (this.turboEnergy >= 50) {
          this.turboArmed = !this.turboArmed;
          this.audio.playTick(this.turboArmed ? 1.45 : 0.9);
        }
      } else if (e.code === 'Tab') this.scoutMode = !this.scoutMode;
      else if (e.code === 'KeyR') this.loadHole(this.holeIndex);
      else if (e.code === 'Digit1') this.loadHole(0);
      else if (e.code === 'Digit2') this.loadHole(1);
      else if (e.code === 'Digit3') this.loadHole(2);
      else if (e.code === 'KeyV') this.audio.muted = !this.audio.muted;
      else if (e.code === 'Enter' && this.phase === 'HOLE_OUT') this.loadHole(this.holeIndex + 1);
    });

    window.addEventListener('keyup', (e) => {
      this.keys.delete(e.code);
      if (e.code === 'Space') this._releaseCharge();
    });

    const el = this.renderer.domElement;
    el.addEventListener('contextmenu', (e) => e.preventDefault());
    el.addEventListener('pointerdown', (e) => {
      this.lastMouse = { x: e.clientX, y: e.clientY };
      if (e.button === 2) this.draggingOrbit = true;
      else if (e.button === 0) this._startCharge();
    });
    window.addEventListener('pointermove', (e) => {
      const dx = e.clientX - this.lastMouse.x;
      const dy = e.clientY - this.lastMouse.y;
      this.lastMouse = { x: e.clientX, y: e.clientY };
      if (this.draggingOrbit) {
        this.orbitOffset.x -= dx * 0.006;
        this.orbitOffset.y = Math.max(-0.2, Math.min(2.5, this.orbitOffset.y + dy * 0.008));
      }
    });
    window.addEventListener('pointerup', (e) => {
      if (e.button === 2) this.draggingOrbit = false;
      if (e.button === 0) this._releaseCharge();
    });
    el.addEventListener('wheel', (e) => {
      if (this.phase === 'AIM') this._switchClub(e.deltaY > 0 ? 1 : -1);
    }, { passive: true });
  }
}

window.addEventListener('DOMContentLoaded', () => {
  window.__streetGolfer = new StreetGolferArcade();
});
