// SHIBUYA STREET GOLFER — Fast-Paced Dynamic Three.js Browser Game
// Inspired by PS2 Street Golfer (Polygon Magic, 2002) with crisp real-time dynamic flow!
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/GLTFLoader.js';
import { StreetGolfAudio } from './audio.js';
import { StreetCourseBuilder, createSkyDome } from './course.js';
import { StreetGolfHUD } from './hud.js';

const CLUBS = [
  { code: '1W', name: 'DRIVER',    yards: 235, speed: 46.5, loft: 14.5 },
  { code: '4W', name: 'FAIRWAY',   yards: 200, speed: 41.8, loft: 16.5 },
  { code: '5I', name: 'LOW PUNCH', yards: 155, speed: 36.8, loft: 10.5 }, // Pierces cleanly under JR Yamanote!
  { code: '7I', name: 'MID IRON',  yards: 125, speed: 32.0, loft: 26.0 },
  { code: 'AW', name: 'APPROACH',  yards:  88, speed: 26.2, loft: 38.0 },
  { code: 'PT', name: 'PUTTER',    yards:  32, speed: 15.5, loft:  0.0 },
];

const GRAVITY = 12.2; // Crisp, responsive arcade golf gravity (less floaty wait!)
const BALL_R = 0.075;

class StreetGolferGame {
  constructor() {
    this.audio = new StreetGolfAudio();
    this.gltfLoader = new GLTFLoader();
    this.builder = new StreetCourseBuilder(this.gltfLoader);

    this.scene = new THREE.Scene();
    this.scene.fog = new THREE.Fog(0x98c6ea, 145, 390);
    this.scene.add(createSkyDome());

    this.camera = new THREE.PerspectiveCamera(52, window.innerWidth / window.innerHeight, 0.1, 600);
    this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    this.renderer.setSize(window.innerWidth, window.innerHeight);
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.06;
    document.getElementById('viewport').appendChild(this.renderer.domElement);

    // Bright Tokyo Afternoon Sun + Crisp Sky Hemisphere Light!
    const hemi = new THREE.HemisphereLight(0xaad6ff, 0x484d52, 0.92);
    this.scene.add(hemi);
    this.sun = new THREE.DirectionalLight(0xfff6e8, 2.05);
    this.sun.position.set(55, 95, 45);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    this.sun.shadow.camera.near = 10;
    this.sun.shadow.camera.far = 340;
    const sc = 140;
    this.sun.shadow.camera.left = -sc;
    this.sun.shadow.camera.right = sc;
    this.sun.shadow.camera.top = sc;
    this.sun.shadow.camera.bottom = -sc;
    this.sun.shadow.bias = -0.0005;
    this.scene.add(this.sun);

    this.course = null;
    this.holeIndex = 0;
    this.holeScores = [0, 0];

    // Golfer Hero + Skeleton Animations
    this.golfer = null;
    this.golferShadow = null;
    this.mixer = null;
    this.actions = {};
    this.activeAction = null;

    // Golf Ball + Trail + Floating PS2 Aim Chevrons + Landing Ring
    this.ballMesh = null;
    this.trailPoints = [];
    this.trailLine = null;
    this.aimChevrons = [];
    this.landingRing = null;
    this.sparks = [];

    // Game State (FAST-FLOW DYNAMIC LOOP!)
    this.phase = 'AIM'; // 'AIM' | 'CHARGE' | 'SWING' | 'FLIGHT' | 'HOLE_OUT'
    this.clubIdx = 1;   // Start on iconic 4W 200Y!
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

    // Input & Camera Orbit
    this.keys = new Set();
    this.scoutMode = false;
    this.orbitOffset = new THREE.Vector2(0, 0);
    this.draggingOrbit = false;
    this.draggingAim = false;
    this.lastMouse = { x: 0, y: 0 };

    this.hud = new StreetGolfHUD(
      (sx, sy) => { this.spin.set(sx, sy); },
      (delta) => this._switchClub(delta),
      (idx) => this.loadHole(idx)
    );

    this._initVisualHelpers();
    this._bindEvents();
    this._boot();
  }

  _initVisualHelpers() {
    // Dimpled glowing white arcade golf ball
    this.ballMesh = new THREE.Mesh(
      new THREE.SphereGeometry(BALL_R, 14, 10),
      new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0x222620, roughness: 0.22 })
    );
    this.ballMesh.castShadow = true;
    this.scene.add(this.ballMesh);

    // Soft dark PS2 contact shadow disc right under the golfer's feet (Screenshot 2!)
    const shCanvas = document.createElement('canvas');
    shCanvas.width = 128; shCanvas.height = 128;
    const sctx = shCanvas.getContext('2d');
    const sg = sctx.createRadialGradient(64, 64, 8, 64, 64, 60);
    sg.addColorStop(0, 'rgba(8,10,12,0.62)');
    sg.addColorStop(0.65, 'rgba(8,10,12,0.30)');
    sg.addColorStop(1, 'rgba(8,10,12,0.0)');
    sctx.fillStyle = sg;
    sctx.fillRect(0, 0, 128, 128);
    const shTex = new THREE.CanvasTexture(shCanvas);
    this.golferShadow = new THREE.Mesh(
      new THREE.PlaneGeometry(1.45, 1.45),
      new THREE.MeshBasicMaterial({ map: shTex, transparent: true, depthWrite: false })
    );
    this.golferShadow.rotation.x = -Math.PI * 0.5;
    this.scene.add(this.golferShadow);

    // 5 Sleek Translucent Floating Gradient Aim Chevrons (Exact Screenshot 2 color ramp!)
    const chevColors = [0xff2e93, 0xe8243c, 0xff7888, 0xffae52, 0xffe438];
    const triShape = new THREE.Shape();
    triShape.moveTo(0, 0.28);
    triShape.lineTo(-0.24, -0.18);
    triShape.lineTo(0.24, -0.18);
    triShape.closePath();
    const triGeo = new THREE.ShapeGeometry(triShape);

    chevColors.forEach((hex, idx) => {
      const m = new THREE.Mesh(
        triGeo,
        new THREE.MeshBasicMaterial({
          color: hex, transparent: true, opacity: idx === 1 ? 0.90 : 0.78, side: THREE.DoubleSide, depthWrite: false,
        })
      );
      if (idx === 1) m.rotation.z = Math.PI; // Downward red indicator triangle right above pink base (exact Screenshot 2!)
      const sc = idx === 0 ? 1.35 : (1.0 - idx * 0.08);
      m.scale.setScalar(sc);
      this.scene.add(m);
      this.aimChevrons.push(m);
    });

    // Crisp Landing Ring on the asphalt/green
    this.landingRing = new THREE.Mesh(
      new THREE.RingGeometry(0.45, 0.72, 24),
      new THREE.MeshBasicMaterial({ color: 0x38ff82, transparent: true, opacity: 0.75, side: THREE.DoubleSide, depthWrite: false })
    );
    this.landingRing.rotation.x = -Math.PI * 0.5;
    this.scene.add(this.landingRing);

    // Glowing Dynamic Flight Trail Ribbon
    const trailGeo = new THREE.BufferGeometry();
    this.trailLine = new THREE.Line(
      trailGeo,
      new THREE.LineBasicMaterial({ color: 0x62ff94, transparent: true, opacity: 0.88 })
    );
    this.scene.add(this.trailLine);
  }

  async _boot() {
    // Load our polished rigged Shibuya Street Golfer Hero (.glb w/ 5 skeletal animations!)
    await new Promise((resolve) => {
      this.gltfLoader.load('../assets/street_golf/golfer_shibuya_psx3ds.glb', (gltf) => {
        this.golfer = gltf.scene;
        this.golfer.traverse((o) => {
          if (o.isMesh) {
            o.castShadow = true;
            o.receiveShadow = true;
          }
        });
        this.scene.add(this.golfer);
        this.mixer = new THREE.AnimationMixer(this.golfer);
        gltf.animations.forEach((clip) => {
          const k = clip.name;
          if (k.includes('Address')) this.actions.address = this.mixer.clipAction(clip);
          else if (k.includes('Backswing')) this.actions.backswing = this.mixer.clipAction(clip);
          else if (k.includes('Swing')) this.actions.swing = this.mixer.clipAction(clip);
          else if (k.includes('Putt')) this.actions.putt = this.mixer.clipAction(clip);
          else if (k.includes('Celebrate')) this.actions.celebrate = this.mixer.clipAction(clip);
        });
        if (this.actions.backswing) {
          this.actions.backswing.setLoop(THREE.LoopOnce);
          this.actions.backswing.clampWhenFinished = true;
        }
        if (this.actions.swing) {
          this.actions.swing.setLoop(THREE.LoopOnce);
          this.actions.swing.clampWhenFinished = true;
        }
        if (this.actions.putt) {
          this.actions.putt.setLoop(THREE.LoopOnce);
          this.actions.putt.clampWhenFinished = true;
        }
        resolve();
      }, undefined, () => resolve());
    });

    await this.loadHole(0);
    document.getElementById('loading').classList.add('hidden');
    this.lastTs = performance.now();
    requestAnimationFrame((ts) => this._loop(ts));
  }

  _playAnim(key, speed = 1.0) {
    const act = this.actions[key];
    if (!act) return;
    if (this.activeAction && this.activeAction !== act) {
      this.activeAction.fadeOut(0.10);
    }
    act.reset();
    act.setEffectiveTimeScale(speed);
    act.setEffectiveWeight(1.0);
    act.fadeIn(0.10);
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

  async loadHole(idx) {
    this.holeIndex = idx % 2;
    if (this.course) {
      this.scene.remove(this.course.root);
    }
    this.course = await this.builder.buildHole(this.holeIndex);
    this.scene.add(this.course.root);

    this.shots = 0;
    this.combo = 1;
    this.elapsedSec = 0;
    this.turboEnergy = 100;
    this.turboArmed = false;
    this.phase = 'AIM';
    this.scoutMode = false;
    this.orbitOffset.set(0, 0);
    this.aimYaw = this.course.initYaw;
    this.spin.set(0, 0);
    this.clubIdx = 1; // 4W 200Y!

    this.ballPos.set(this.course.teePos.x, BALL_R, this.course.teePos.z);
    this.ballVel.set(0, 0, 0);
    this.lastSafePos.copy(this.ballPos);
    this.trailPoints = [];
    this._updateTrail();
    this._syncGolferAndBall();
    this._playAnim('address', 1.0);
    this.hud.hideModal();
    this.hud.showCallout(`HOLE 0${this.course.holeInfo.num} · ${this.course.holeInfo.name}`, '#58ff84', 2.2);

    document.getElementById('btn-hole-1').classList.toggle('active', this.holeIndex === 0);
    document.getElementById('btn-hole-2').classList.toggle('active', this.holeIndex === 1);
  }

  _switchClub(delta) {
    if (this.phase !== 'AIM') return;
    this.clubIdx = (this.clubIdx + delta + CLUBS.length) % CLUBS.length;
    this.audio.playTick(1.0 + this.clubIdx * 0.05);
  }

  _startCharge() {
    if (this.phase === 'FLIGHT') {
      // DYNAMIC QUICK-SHOT! Snap-settle if ball is rolling slowly so there's ZERO boring waiting!
      if (this.ballVel.length() < 5.5 && this.ballPos.y < this._groundY(this.ballPos.x, this.ballPos.z) + 0.35) {
        this._settleBallNow();
      }
      return;
    }
    if (this.phase !== 'AIM') return;
    this.scoutMode = false;
    this.orbitOffset.set(0, 0);
    this.phase = 'CHARGE';
    this.powerVal = 0.08;
    this.powerDir = 1;
    this.audio.playTick(1.05);
  }

  _releaseCharge() {
    if (this.phase !== 'CHARGE') return;
    this.pendingPower = Math.max(0.14, Math.min(1.12, this.powerVal));
    // Releasing inside 0.88..1.04 sweet spot triggers PERFECT IMPACT + TURBO refill!
    this.pendingPerfect = (this.powerVal >= 0.88 && this.powerVal <= 1.04);
    this.phase = 'SWING';
    const isPutt = this.clubIdx === 5;
    this._playAnim(isPutt ? 'putt' : 'swing', 1.65);
    this.swingTimer = isPutt ? 0.14 : 0.13;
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

    const mult = (isTurbo ? 1.15 : 1.0) * (this.pendingPerfect ? 1.04 : 1.0);
    const spd = club.speed * this.pendingPower * mult;
    const loftRad = THREE.MathUtils.degToRad(club.loft + (club.loft > 5 ? -this.spin.y * 2.4 : 0));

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

    this.audio.playSwing(club.code, this.pendingPerfect || isTurbo);
    if (isTurbo) {
      this.hud.showCallout('TURBO DRIVE!!', '#38ffe2', 1.3);
      this.crowdCheerT = 2.0;
      this.audio.playCrowdCheer(1.1);
    } else if (this.pendingPerfect) {
      this.hud.showCallout('PERFECT SHOT!', '#58ff84', 1.2);
      this.crowdCheerT = 1.6;
      this.audio.playCrowdCheer(0.9);
    }
  }

  _groundY(x, z) {
    if (!this.course) return 0;
    const dGreen = Math.hypot(x - this.course.pinPos.x, z - this.course.pinPos.z);
    if (dGreen <= this.course.greenRadius) return 0.08;
    if (this.holeIndex === 0 && (Math.abs(x) >= 8.2)) return 0.18; // Raised Shibuya sidewalks!
    return 0.0;
  }

  _surfaceType(x, z) {
    if (!this.course) return 'ASPHALT';
    const dGreen = Math.hypot(x - this.course.pinPos.x, z - this.course.pinPos.z);
    if (dGreen <= this.course.greenRadius) return 'GREEN';
    if (this.holeIndex === 1) return 'BRICK';
    return Math.abs(x) >= 8.2 ? 'SIDEWALK' : 'ASPHALT';
  }

  _spawnSparks(pos, color = 0xffe044) {
    for (let i = 0; i < 10; i++) {
      const m = new THREE.Mesh(
        new THREE.BoxGeometry(0.09, 0.09, 0.09),
        new THREE.MeshBasicMaterial({ color })
      );
      m.position.copy(pos);
      this.scene.add(m);
      this.sparks.push({
        mesh: m,
        vel: new THREE.Vector3((Math.random() - 0.5) * 9, 2 + Math.random() * 6, (Math.random() - 0.5) * 9),
        life: 0.45,
      });
    }
  }

  _stepBallPhysics(dt) {
    // Allow 2.5x fast-forward roll when holding Shift!
    const speedUp = (this.keys.has('ShiftLeft') || this.keys.has('ShiftRight')) ? 2.4 : 1.0;
    const effDt = dt * speedUp;
    this.flightSec += effDt;
    this.bounceSfxCd = Math.max(0, this.bounceSfxCd - dt);

    const SUBS = 8;
    const sdt = effDt / SUBS;

    // Active Dynamic Mid-Air Aftertouch Controls!
    const steerIn = (this.keys.has('KeyA') || this.keys.has('ArrowLeft') ? 1 : 0) -
                    (this.keys.has('KeyD') || this.keys.has('ArrowRight') ? 1 : 0);
    const slamIn = this.keys.has('KeyS') || this.keys.has('ArrowDown');
    const skimIn = this.keys.has('KeyW') || this.keys.has('ArrowUp');

    for (let s = 0; s < SUBS; s++) {
      const prev = this.ballPos.clone();
      const gy = this._groundY(this.ballPos.x, this.ballPos.z);
      const airborne = this.ballPos.y > gy + BALL_R + 0.08;

      this.ballVel.y -= GRAVITY * sdt;
      if (airborne) {
        // Real Wind + Spin Curve + Active Mid-Air Aftertouch!
        const hSpd = Math.hypot(this.ballVel.x, this.ballVel.z);
        if (hSpd > 1.0) {
          const fx = this.ballVel.x / hSpd;
          const fz = this.ballVel.z / hSpd;
          const rx = -fz;
          const rz = fx;
          const altF = Math.min(1.3, Math.max(0.4, this.ballPos.y / 8.0));
          const curveForce = (this.spin.x * 5.2) + (steerIn * -6.5);
          this.ballVel.x += (this.course.windVec.x * 0.65 * altF + rx * curveForce) * sdt;
          this.ballVel.z += (this.course.windVec.y * 0.65 * altF + rz * curveForce) * sdt;
        }
        if (slamIn) {
          this.ballVel.y -= 14.0 * sdt; // Dynamic backspin dive onto the green!
          this.spin.y = Math.max(-1, this.spin.y - 1.5 * sdt);
        }
        if (skimIn) {
          this.spin.y = Math.min(1, this.spin.y + 1.5 * sdt);
        }
        // Subtle air drag
        const drag = 1.0 - 0.11 * sdt;
        this.ballVel.multiplyScalar(drag);
      }

      this.ballPos.addScaledVector(this.ballVel, sdt);

      // Water hazard check (Dotonbori Canal!)
      for (const wz of this.course.waterZones) {
        if (this.ballPos.x > wz.x0 && this.ballPos.x < wz.x1 &&
            this.ballPos.z > wz.z0 && this.ballPos.z < wz.z1 && this.ballPos.y < -0.4) {
          this.audio.playWaterSplash();
          this.hud.showCallout('WATER HAZARD! (+1 PENALTY)', '#44c8ff', 1.8);
          this.shots += 1;
          this.combo = 1;
          this.ballPos.copy(this.lastSafePos);
          this.ballVel.set(0, 0, 0);
          this._settleBallNow(true);
          return;
        }
      }

      // Ground / Green Surface Bounce & Crisp Street Roll
      const ngy = this._groundY(this.ballPos.x, this.ballPos.z);
      if (this.ballPos.y < ngy + BALL_R) {
        const surf = this._surfaceType(this.ballPos.x, this.ballPos.z);
        this.ballPos.y = ngy + BALL_R;
        if (this.ballVel.y < -1.2) {
          const rest = surf === 'GREEN' ? 0.28 : (surf === 'SIDEWALK' ? 0.50 : 0.62);
          if (this.bounceSfxCd <= 0) {
            this.audio.playBounce(surf, Math.abs(this.ballVel.y));
            this.bounceSfxCd = 0.08;
          }
          this.ballVel.y = -this.ballVel.y * rest;
          const spMult = Math.max(0.62, Math.min(1.24, 1.0 + this.spin.y * 0.24));
          this.ballVel.x *= spMult;
          this.ballVel.z *= spMult;
          this.spin.y *= 0.45;
        } else {
          this.ballVel.y = 0;
          const decel = surf === 'GREEN' ? 3.8 : 2.9;
          const hs = Math.hypot(this.ballVel.x, this.ballVel.z);
          if (hs > 0.001) {
            const ns = Math.max(0, hs - decel * sdt);
            this.ballVel.x = (this.ballVel.x / hs) * ns;
            this.ballVel.z = (this.ballVel.z / hs) * ns;
          }
        }
      }

      // 1. Building Wall Caroms (Zero-Tunneling AABB!)
      for (const b of this.course.buildings) {
        const x0 = b.x0 - BALL_R, z0 = b.z0 - BALL_R, x1 = b.x1 + BALL_R, z1 = b.z1 + BALL_R;
        if (this.ballPos.y < b.h && this.ballPos.x > x0 && this.ballPos.x < x1 && this.ballPos.z > z0 && this.ballPos.z < z1) {
          const dx0 = Math.abs(this.ballPos.x - x0), dx1 = Math.abs(x1 - this.ballPos.x);
          const dz0 = Math.abs(this.ballPos.z - z0), dz1 = Math.abs(z1 - this.ballPos.z);
          const m = Math.min(dx0, dx1, dz0, dz1);
          if (m === dx0) { this.ballPos.x = x0 - 0.02; this.ballVel.x = -Math.abs(this.ballVel.x) * 0.80; }
          else if (m === dx1) { this.ballPos.x = x1 + 0.02; this.ballVel.x = Math.abs(this.ballVel.x) * 0.80; }
          else if (m === dz0) { this.ballPos.z = z0 - 0.02; this.ballVel.z = -Math.abs(this.ballVel.z) * 0.80; }
          else { this.ballPos.z = z1 + 0.02; this.ballVel.z = Math.abs(this.ballVel.z) * 0.80; }
          this._onCarom(b.label, 250, 0x48e8ff);
        }
      }

      // 2. Oriented Sponsor Barricades / Backstops / Canal Rail
      for (const w of this.course.caromWalls) {
        if (this.ballPos.y > w.h + BALL_R) continue;
        const c = Math.cos(w.rotY), sn = Math.sin(w.rotY);
        const dx = this.ballPos.x - w.x, dz = this.ballPos.z - w.z;
        let lx = dx * c - dz * sn;
        let lz = dx * sn + dz * c;
        const hw = w.hw + BALL_R, ht = w.ht + BALL_R;
        if (Math.abs(lx) <= hw && Math.abs(lz) <= ht) {
          let vx = this.ballVel.x * c - this.ballVel.z * sn;
          let vz = this.ballVel.x * sn + this.ballVel.z * c;
          if (Math.abs(lz) / ht >= Math.abs(lx) / hw) {
            lz = (ht + 0.02) * (lz >= 0 ? 1 : -1);
            vz = -vz * 0.84;
          } else {
            lx = (hw + 0.02) * (lx >= 0 ? 1 : -1);
            vx = -vx * 0.84;
          }
          this.ballPos.x = w.x + lx * c + lz * sn;
          this.ballPos.z = w.z - lx * sn + lz * c;
          this.ballVel.x = vx * c + vz * sn;
          this.ballVel.z = -vx * sn + vz * c;
          this._onCarom(w.label, 200, 0xffe444);
        }
      }

      // 3. Elevated JR Yamanote Viaduct Clearance!
      for (const ov of this.course.overheadBoxes) {
        if (this.ballPos.x > ov.x0 - BALL_R && this.ballPos.x < ov.x1 + BALL_R &&
            this.ballPos.y > ov.y0 - BALL_R && this.ballPos.y < ov.y1 + BALL_R &&
            this.ballPos.z > ov.z0 - BALL_R && this.ballPos.z < ov.z1 + BALL_R) {
          if (prev.y <= ov.y0 + 0.25) {
            this.ballPos.y = ov.y0 - 0.04;
            this.ballVel.y = -Math.abs(this.ballVel.y) * 0.72;
          } else {
            this.ballPos.z = prev.z;
            this.ballVel.z = -this.ballVel.z * 0.75;
          }
          this._onCarom(ov.label, 200, 0xffaa32);
        }
      }

      // 4. Parked Toei Bus Bay Ricochet (HOOONK!)
      for (const bb of this.course.busBoxes) {
        if (this.ballPos.y < bb.h + BALL_R &&
            this.ballPos.x > bb.x0 - BALL_R && this.ballPos.x < bb.x1 + BALL_R &&
            this.ballPos.z > bb.z0 - BALL_R && this.ballPos.z < bb.z1 + BALL_R) {
          this.ballPos.x = bb.x1 + BALL_R + 0.06;
          this.ballVel.x = Math.abs(this.ballVel.x) * 0.88 + 3.0;
          this.ballVel.y = Math.max(this.ballVel.y, 2.8);
          if (this.bounceSfxCd <= 0) {
            this.audio.playBusHorn();
            this._onCarom('TOEI BUS CAROM! HOOONK!', 400, 0x62ff94);
          }
        }
      }

      // 5. Cup Hole Capture (Forgiving Arcade Capture!)
      const dCup = Math.hypot(this.ballPos.x - this.course.pinPos.x, this.ballPos.z - this.course.pinPos.z);
      if (dCup <= 0.48 && this.ballPos.y <= 0.45 && this.ballVel.length() <= 11.5) {
        this._onHoleOut();
        return;
      }

      // Safety OB
      if (Math.abs(this.ballPos.x) > 48 || this.ballPos.z > 130 || this.ballPos.z < -135) {
        this.shots += 1;
        this.combo = 1;
        this.ballPos.copy(this.lastSafePos);
        this.ballVel.set(0, 0, 0);
        this.hud.showCallout('OUT OF BOUNDS! (+1)', '#ff4e42', 1.8);
        this._settleBallNow(true);
        return;
      }
    }

    this.ballMesh.position.copy(this.ballPos);
    if (this.trailPoints.length === 0 || this.trailPoints[this.trailPoints.length - 1].distanceTo(this.ballPos) > 0.45) {
      this.trailPoints.push(this.ballPos.clone());
      if (this.trailPoints.length > 85) this.trailPoints.shift();
      this._updateTrail();
    }

    // Fast Auto-Settle (Zero sluggish crawl!)
    const gyNow = this._groundY(this.ballPos.x, this.ballPos.z);
    if (this.ballVel.length() < 0.75 && this.ballPos.y <= gyNow + BALL_R + 0.08) {
      this.stillSec += effDt;
      if (this.stillSec >= 0.22 || this.flightSec > 10.5) {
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
    this.turboEnergy = Math.min(100, this.turboEnergy + 20);
    this.crowdCheerT = 1.6;
    this.audio.playCarom(this.combo);
    this.audio.playCrowdCheer(0.8);
    this._spawnSparks(this.ballPos, sparkHex);
    this.hud.showCallout(`${label} +${gained} (x${this.combo})`, '#ffe844', 1.4);
  }

  _settleBallNow(wasPenalty = false) {
    this.ballVel.set(0, 0, 0);
    this.ballPos.y = this._groundY(this.ballPos.x, this.ballPos.z) + BALL_R;
    this.phase = 'AIM';

    // Auto-aim toward the pin & auto-pick best club for remaining yardage!
    const dx = this.course.pinPos.x - this.ballPos.x;
    const dz = this.course.pinPos.z - this.ballPos.z;
    this.aimYaw = Math.atan2(dx, dz);
    const distYd = Math.hypot(dx, dz) * 1.0936;
    const onGreen = this._surfaceType(this.ballPos.x, this.ballPos.z) === 'GREEN';

    if (onGreen) {
      this.clubIdx = 5; // Putter!
      if (!wasPenalty) {
        this.hud.showCallout('NICE ON! (PUTTER)', '#52ff84', 1.4);
        this.crowdCheerT = 1.8;
        this.audio.playCrowdCheer(1.0);
      }
    } else if (distYd < 78) this.clubIdx = 4;
    else if (distYd < 118) this.clubIdx = 3;
    else if (distYd < 155) this.clubIdx = 2;
    else if (distYd < 195) this.clubIdx = 1;
    else this.clubIdx = 0;

    this._syncGolferAndBall();
    this._playAnim('address', 1.0);
  }

  _onHoleOut() {
    this.phase = 'HOLE_OUT';
    this.ballPos.set(this.course.pinPos.x, 0.02, this.course.pinPos.z);
    this.ballMesh.position.copy(this.ballPos);
    this.ballVel.set(0, 0, 0);
    this.holeScores[this.holeIndex] = this.shots;
    this.crowdCheerT = 5.0;
    this._playAnim('celebrate', 1.1);
    this.audio.playCupIn();
    this._spawnSparks(this.course.pinPos.clone().add(new THREE.Vector3(0, 0.4, 0)), 0x58ff84);

    const par = this.course.holeInfo.par;
    const diff = this.shots - par;
    let grade = 'PAR!';
    if (this.shots === 1) grade = 'HOLE IN ONE!!';
    else if (diff <= -2) grade = 'EAGLE!!';
    else if (diff === -1) grade = 'BIRDIE!';
    else if (diff === 1) grade = 'BOGEY';
    else if (diff > 1) grade = `+${diff} OVER`;

    const speedBonus = Math.max(0, Math.round((60 - this.elapsedSec) * 25));
    this.points += speedBonus;
    const nextIdx = (this.holeIndex + 1) % 2;
    const nextName = nextIdx === 1 ? 'HOLE 02 · DOTONBORI NEON CANAL' : 'HOLE 01 · SHIBUYA PARK ST.';
    this.hud.showModal(
      grade,
      `<div class="m-sub">${this.course.holeInfo.name} · ${this.shots} Golpes (Par ${par})</div>
       <div class="m-stats">Tiempo: <b>${this.elapsedSec.toFixed(1)}s</b> (+${speedBonus} Speed Bonus) · Total: <b>${this.points} PTS</b></div>
       <div class="m-hint">Pulsa <b>[ENTER]</b> para ir a ${nextName} &nbsp;|&nbsp; <b>[R]</b> Repetir</div>`
    );
  }

  _syncGolferAndBall() {
    this.ballMesh.position.copy(this.ballPos);
    if (!this.golfer) return;
    // Exact right-handed PS2 Street Golfer stance (golfer stands LEFT of target line facing RIGHT toward ball!)
    const fx = Math.sin(this.aimYaw);
    const fz = Math.cos(this.aimYaw);
    const lx = fz;  // Left of shot direction in Three.js (+X right, -Z north -> left is -X when aiming -Z!)
    const lz = -fx;
    const gx = this.ballPos.x + lx * 0.56 - fx * 0.04;
    const gz = this.ballPos.z + lz * 0.56 - fz * 0.04;
    const gy = this._groundY(gx, gz);
    this.golfer.position.set(gx, gy, gz);
    // In GLB: local +X = target swing direction, local +Z = golfer front -> rotY = aimYaw - PI/2!
    this.golfer.rotation.y = this.aimYaw - Math.PI * 0.5;
    this.golfer.visible = (this.phase !== 'FLIGHT') || (this.ballPos.distanceTo(this.golfer.position) < 42);

    this.golferShadow.position.set(gx, gy + 0.025, gz);
    this.golferShadow.visible = this.golfer.visible;
  }

  _updateAimChevrons() {
    const show = (this.phase === 'AIM' || this.phase === 'CHARGE');
    this.aimChevrons.forEach((m) => { m.visible = show; });
    this.landingRing.visible = show;
    if (!show || !this.course) return;

    // 1. Place the 5 sleek translucent gradient chevrons rising neatly above the launch line (Screenshot 2!)
    const fx = Math.sin(this.aimYaw);
    const fz = Math.cos(this.aimYaw);
    const rx = -fz;
    const rz = fx;
    const windShift = (this.course.windVec.x * rx + this.course.windVec.y * rz) * 0.16 + this.spin.x * 0.35;

    this.aimChevrons.forEach((m, i) => {
      const dist = 2.6 + i * 1.15;
      const h = 0.85 + i * 0.62 + Math.sin(this.time * 4.5 - i * 0.6) * 0.05;
      const lat = windShift * i * 0.42;
      m.position.set(
        this.ballPos.x + fx * dist + rx * lat,
        this.ballPos.y + h,
        this.ballPos.z + fz * dist + rz * lat
      );
      m.lookAt(this.camera.position);
    });

    // 2. Simulate exact predicted first landing point for crisp green target ring!
    const club = CLUBS[this.clubIdx];
    const pwr = this.phase === 'CHARGE' ? Math.max(0.2, this.powerVal) : 0.90;
    const spd = club.speed * pwr * (this.turboArmed ? 1.15 : 1.0);
    const loftRad = THREE.MathUtils.degToRad(club.loft);
    const p = this.ballPos.clone();
    const v = new THREE.Vector3(fx * spd * Math.cos(loftRad), spd * Math.sin(loftRad), fz * spd * Math.cos(loftRad));
    for (let step = 0; step < 65; step++) {
      const dt = 0.08;
      v.y -= GRAVITY * dt;
      v.x += (this.course.windVec.x * 0.55 + rx * this.spin.x * 4.5) * dt;
      v.z += (this.course.windVec.y * 0.55 + rz * this.spin.x * 4.5) * dt;
      p.addScaledVector(v, dt);
      const gy = this._groundY(p.x, p.z) + 0.06;
      if (p.y <= gy) {
        p.y = gy;
        break;
      }
    }
    this.landingRing.position.copy(p);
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
    if (!this.course) return;
    const fx = Math.sin(this.aimYaw);
    const fz = Math.cos(this.aimYaw);

    if (this.scoutMode) {
      const mid = this.ballPos.clone().lerp(this.course.pinPos, 0.52);
      const tgt = new THREE.Vector3(mid.x - fx * 30, 32, mid.z - fz * 30);
      this.camera.position.lerp(tgt, Math.min(1, dt * 4.5));
      this.camera.lookAt(this.course.pinPos.x, 2.0, this.course.pinPos.z);
      return;
    }

    if (this.phase === 'FLIGHT') {
      const hSpd = Math.hypot(this.ballVel.x, this.ballVel.z);
      const dx = hSpd > 2.0 ? this.ballVel.x / hSpd : fx;
      const dz = hSpd > 2.0 ? this.ballVel.z / hSpd : fz;
      const desired = new THREE.Vector3(
        this.ballPos.x - dx * 7.8,
        Math.max(2.2, this.ballPos.y + 3.2),
        this.ballPos.z - dz * 7.8
      );
      this.camera.position.lerp(desired, Math.min(1, dt * 6.5));
      this.camera.lookAt(this.ballPos.x + dx * 6.0, this.ballPos.y + 0.6, this.ballPos.z + dz * 6.0);
    } else if (this.phase === 'HOLE_OUT') {
      const a = this.time * 0.65;
      const desired = new THREE.Vector3(
        this.course.pinPos.x + Math.cos(a) * 6.8,
        3.2,
        this.course.pinPos.z + Math.sin(a) * 6.8
      );
      this.camera.position.lerp(desired, Math.min(1, dt * 3.5));
      this.camera.lookAt(this.course.pinPos.x, 1.0, this.course.pinPos.z);
    } else {
      // EXACT PS2 STREET GOLFER LOW-ANGLE HERO PERSPECTIVE (Screenshot 2!)
      // Golfer stands left-center in full body, ball sits bottom-center, long Tokyo avenue ahead!
      const yaw = this.aimYaw + this.orbitOffset.x;
      const vx = Math.sin(yaw);
      const vz = Math.cos(yaw);
      const rx = -vz;
      const rz = vx;
      const desired = new THREE.Vector3(
        this.ballPos.x - vx * 3.85 + rx * 0.22,
        this.ballPos.y + 1.38 + this.orbitOffset.y * 2.2,
        this.ballPos.z - vz * 3.85 + rz * 0.22
      );
      this.camera.position.lerp(desired, Math.min(1, dt * 9.0));
      this.camera.lookAt(
        this.ballPos.x + vx * 18.0 - rx * 0.15,
        this.ballPos.y + 1.48,
        this.ballPos.z + vz * 18.0 - rz * 0.15
      );
    }
  }

  _updateLivingWorld(dt) {
    if (!this.course) return;
    if (this.crowdCheerT > 0) this.crowdCheerT = Math.max(0, this.crowdCheerT - dt);

    // Animate Sky Blimp & Yamanote E231 Train cleanly!
    for (const ap of this.course.animatedProps) {
      if (ap.kind === 'blimp') {
        ap.mesh.position.x = Math.sin(this.time * 0.08) * 34;
        ap.mesh.position.y = 52 + Math.sin(this.time * 0.6) * 1.4;
        ap.mesh.rotation.y = Math.cos(this.time * 0.08) > 0 ? 0 : Math.PI;
      } else if (ap.kind === 'train') {
        ap.mesh.position.x += 16.5 * dt;
        if (ap.mesh.position.x > ap.maxX) ap.mesh.position.x = ap.minX;
      }
    }

    // Waving flagstick
    if (this.course.flagstick) {
      const wAng = Math.atan2(this.course.windVec.x, this.course.windVec.y);
      this.course.flagstick.rotation.y = wAng + Math.sin(this.time * 7.0) * 0.16;
    }

    // Cheering Japanese spectators on sidewalks & building rooftops!
    const cheer = this.crowdCheerT > 0;
    for (const cr of this.course.crowdRows) {
      if (cheer) {
        cr.mesh.position.y = cr.baseY + Math.abs(Math.sin(this.time * 11 + cr.phase)) * (cr.is3D ? 0.22 : 0.18);
      } else {
        cr.mesh.position.y = cr.baseY + Math.sin(this.time * 2.5 + cr.phase) * 0.025;
      }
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
    const dt = Math.min(0.05, (ts - this.lastTs) / 1000);
    this.lastTs = ts;
    this.time += dt;
    if (this.phase !== 'HOLE_OUT') this.elapsedSec += dt;

    if (this.mixer && this.phase !== 'CHARGE') {
      this.mixer.update(dt);
    }

    if (this.phase === 'AIM') {
      const turn = (this.keys.has('KeyA') || this.keys.has('ArrowLeft') ? 1 : 0) -
                   (this.keys.has('KeyD') || this.keys.has('ArrowRight') ? 1 : 0);
      const fine = (this.keys.has('ShiftLeft') || this.keys.has('ShiftRight')) ? 0.35 : 1.0;
      if (turn !== 0) {
        this.aimYaw += turn * 1.35 * fine * dt;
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
      const spd = this.turboArmed ? 1.55 : 1.32;
      this.powerVal += this.powerDir * spd * dt;
      if (this.powerVal >= 1.12) { this.powerVal = 1.12; this.powerDir = -1; }
      else if (this.powerVal <= 0.08) { this.powerVal = 0.08; this.powerDir = 1; }
      this._scrubBackswing(Math.min(1.0, this.powerVal / 1.04));
    } else if (this.phase === 'SWING') {
      this.swingTimer -= dt;
      if (this.swingTimer <= 0) this._fireShot();
    } else if (this.phase === 'FLIGHT') {
      this._stepBallPhysics(dt);
    }

    this._updateLivingWorld(dt);
    this._updateAimChevrons();
    this._updateCamera(dt);

    if (this.course) {
      const restM = Math.hypot(this.ballPos.x - this.course.pinPos.x, this.ballPos.z - this.course.pinPos.z);
      const flightM = Math.hypot(this.ballPos.x - this.shotStartPos.x, this.ballPos.z - this.shotStartPos.z);
      const windAng = Math.atan2(this.course.windVec.x, this.course.windVec.y) - this.aimYaw;
      this.hud.update(dt, {
        holeInfo: this.course.holeInfo,
        totalRelPar: this.shots - this.course.holeInfo.par,
        shots: this.shots,
        elapsedSec: this.elapsedSec,
        points: this.points,
        combo: this.combo,
        elevYd: Math.max(0, (this.course.pinPos.y - this.ballPos.y) * 1.0936),
        lie: this._surfaceType(this.ballPos.x, this.ballPos.z),
        restYd: restM * 1.0936,
        flightYd: flightM * 1.0936,
        inFlight: this.phase === 'FLIGHT',
        windSpeed: this.course.windVec.length(),
        windRelRad: windAng,
        club: CLUBS[this.clubIdx],
        turboEnergy: Math.round(this.turboEnergy),
        turboArmed: this.turboArmed,
        powerVal: this.phase === 'CHARGE' ? this.powerVal : 0,
        phase: this.phase,
        spin: this.spin,
        buildings: this.course.buildings,
        waterZones: this.course.waterZones,
        ballPos: this.ballPos,
        pinPos: this.course.pinPos,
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
      if (['Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Tab'].includes(e.code)) {
        e.preventDefault();
      }
      if (e.repeat) return;
      this.keys.add(e.code);

      if (e.code === 'Space') this._startCharge();
      else if (e.code === 'KeyQ') this._switchClub(-1);
      else if (e.code === 'KeyE') this._switchClub(+1);
      else if (e.code === 'KeyT' && this.phase === 'AIM') {
        if (this.turboEnergy >= 50) {
          this.turboArmed = !this.turboArmed;
          this.audio.playTick(this.turboArmed ? 1.45 : 0.9);
        }
      } else if (e.code === 'Tab') {
        this.scoutMode = !this.scoutMode;
      } else if (e.code === 'KeyR') {
        this.loadHole(this.holeIndex);
      } else if (e.code === 'Digit1') {
        this.loadHole(0);
      } else if (e.code === 'Digit2') {
        this.loadHole(1);
      } else if (e.code === 'KeyV') {
        this.audio.muted = !this.audio.muted;
      } else if (e.code === 'Enter' && this.phase === 'HOLE_OUT') {
        this.loadHole((this.holeIndex + 1) % 2);
      }
    });

    window.addEventListener('keyup', (e) => {
      this.keys.delete(e.code);
      if (e.code === 'Space') this._releaseCharge();
    });

    const el = this.renderer.domElement;
    el.addEventListener('contextmenu', (e) => e.preventDefault());
    el.addEventListener('pointerdown', (e) => {
      this.lastMouse = { x: e.clientX, y: e.clientY };
      if (e.button === 2) {
        this.draggingOrbit = true;
      } else if (e.button === 0) {
        this._startCharge();
      }
    });
    window.addEventListener('pointermove', (e) => {
      const dx = e.clientX - this.lastMouse.x;
      const dy = e.clientY - this.lastMouse.y;
      this.lastMouse = { x: e.clientX, y: e.clientY };
      if (this.draggingOrbit) {
        this.orbitOffset.x -= dx * 0.006;
        this.orbitOffset.y = Math.max(-0.2, Math.min(2.5, this.orbitOffset.y + dy * 0.008));
      } else if (this.phase === 'AIM' && e.buttons === 0 && false) {
        // reserved
      }
    });
    window.addEventListener('pointerup', (e) => {
      if (e.button === 2) this.draggingOrbit = false;
      if (e.button === 0) this._releaseCharge();
    });
    el.addEventListener('wheel', (e) => {
      if (this.phase === 'AIM') {
        this._switchClub(e.deltaY > 0 ? 1 : -1);
      }
    }, { passive: true });
  }
}

window.addEventListener('DOMContentLoaded', () => {
  window.__streetGolfer = new StreetGolferGame();
});
