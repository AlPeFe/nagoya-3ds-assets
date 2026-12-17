// Compact, Iconic PS2 Street Golfer Urban Tokyo Course Builder (Three.js r169)
// Reuses our real Blender-authored gritty Shibuya textures & GLB models (Golfer, 5 Japanese NPCs,
// Toei Bus, Blimp, Sponsor Barricades, Green Pad) — ZERO random arcade clutter, 100% authentic Tokyo!
import * as THREE from 'three';

const SB_TEX = '../assets/scene_shibuya_to01/textures/';
const SG_DIR = '../assets/street_golf/';

function makeCanvasTex(w, h, drawFn, repeatX = 1, repeatY = 1) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const ctx = c.getContext('2d');
  drawFn(ctx, w, h);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.anisotropy = 8;
  return tex;
}

export function createSkyDome() {
  const tex = makeCanvasTex(1024, 512, (ctx, w, h) => {
    // Crisp bright PS2 Street Golfer Tokyo blue sky gradient + fluffy painted clouds!
    const grd = ctx.createLinearGradient(0, 0, 0, h);
    grd.addColorStop(0.00, '#1868c8');
    grd.addColorStop(0.28, '#3f95e8');
    grd.addColorStop(0.47, '#9fd4f8');
    grd.addColorStop(0.51, '#dbeeff');
    grd.addColorStop(0.55, '#8fa0b0');
    grd.addColorStop(1.00, '#3a424c');
    ctx.fillStyle = grd;
    ctx.fillRect(0, 0, w, h);

    // Soft layered cumulus clouds in upper hemisphere
    for (let i = 0; i < 42; i++) {
      const cx = (i * 97 + 40) % w;
      const cy = 70 + ((i * 53) % 145);
      const rx = 45 + (i % 5) * 26;
      const ry = 14 + (i % 4) * 8;
      const g = ctx.createRadialGradient(cx, cy, ry * 0.2, cx, cy, rx);
      g.addColorStop(0.0, 'rgba(255,255,255,0.88)');
      g.addColorStop(0.55, 'rgba(244,250,255,0.45)');
      g.addColorStop(1.0, 'rgba(244,250,255,0.0)');
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
      ctx.fill();
    }
  });
  const mesh = new THREE.Mesh(
    new THREE.SphereGeometry(420, 24, 16),
    new THREE.MeshBasicMaterial({ map: tex, side: THREE.BackSide, fog: false })
  );
  return mesh;
}

function createOBZoneBannerTex(label = 'SHIBUYA') {
  return makeCanvasTex(512, 128, (ctx, w, h) => {
    // Iconic PS2 Street Golfer emerald green & white OB ZONE / SHIBUYA banner (Screenshot 2!)
    const grd = ctx.createLinearGradient(0, 0, 0, h);
    grd.addColorStop(0, '#36b544');
    grd.addColorStop(0.55, '#1d8a32');
    grd.addColorStop(1, '#125c22');
    ctx.fillStyle = grd;
    ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = '#e8f7ea';
    ctx.fillRect(0, 82, w, 40);
    // Fiery stylized red/orange swoosh along lower white strip
    ctx.fillStyle = '#e04224';
    ctx.beginPath();
    ctx.moveTo(0, 122);
    ctx.quadraticCurveTo(w * 0.35, 86, w * 0.72, 114);
    ctx.lineTo(w, 96);
    ctx.lineTo(w, 122);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = '#f6ff70';
    ctx.font = 'bold 28px sans-serif';
    ctx.fillText('OB ZONE', 24, 34);
    ctx.fillText('OB ZONE', 330, 34);
    ctx.fillStyle = '#ffffff';
    ctx.font = '900 34px sans-serif';
    ctx.fillText('STREET GOLFER', 135, 68);
    ctx.fillStyle = '#0e4a1c';
    ctx.font = '900 30px sans-serif';
    ctx.fillText(label, 28, 112);
  });
}

function createCrowdRowTex(seed = 1) {
  // Crisp PS2 Street Golfer sidewalk & rooftop cheering spectator row (alpha-cutout!)
  return makeCanvasTex(512, 128, (ctx, w, h) => {
    ctx.clearRect(0, 0, w, h);
    const jackets = ['#2b3e5c', '#8c3232', '#356948', '#d4c8b4', '#424750', '#c4842c', '#4c5e8a', '#b84e62', '#262b33'];
    const pants = ['#282c34', '#464d59', '#6e6456', '#202636', '#564c44'];
    const skins = ['#f0c8a8', '#e8bc9a', '#f2cfb2'];
    const hairs = ['#1a1a1e', '#2c221c', '#463426', '#767a82'];
    let s = seed * 997;
    const rnd = () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };

    for (let i = 0; i < 15; i++) {
      const cx = 18 + i * 33 + (rnd() - 0.5) * 7;
      const sc = 0.88 + rnd() * 0.20;
      const topY = h - 102 * sc;
      const jCol = jackets[Math.floor(rnd() * jackets.length)];
      const pCol = pants[Math.floor(rnd() * pants.length)];
      const skCol = skins[Math.floor(rnd() * skins.length)];
      const hCol = hairs[Math.floor(rnd() * hairs.length)];

      // Legs
      ctx.fillStyle = pCol;
      ctx.fillRect(cx - 8 * sc, h - 46 * sc, 7 * sc, 46 * sc);
      ctx.fillRect(cx + 1 * sc, h - 46 * sc, 7 * sc, 46 * sc);
      // Torso jacket
      ctx.fillStyle = jCol;
      ctx.fillRect(cx - 11 * sc, topY + 22 * sc, 22 * sc, 38 * sc);
      // Raised cheering arms on ~40% of crowd!
      if (rnd() > 0.58) {
        ctx.fillRect(cx - 16 * sc, topY + 8 * sc, 5 * sc, 24 * sc);
        ctx.fillRect(cx + 11 * sc, topY + 8 * sc, 5 * sc, 24 * sc);
      } else {
        ctx.fillRect(cx - 15 * sc, topY + 24 * sc, 5 * sc, 26 * sc);
        ctx.fillRect(cx + 10 * sc, topY + 24 * sc, 5 * sc, 26 * sc);
      }
      // Head & hair
      ctx.fillStyle = skCol;
      ctx.beginPath();
      ctx.arc(cx, topY + 12 * sc, 9 * sc, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = hCol;
      ctx.beginPath();
      ctx.arc(cx, topY + 9 * sc, 9.5 * sc, Math.PI, Math.PI * 2);
      ctx.fill();
    }
  });
}

function createBrickPlazaTex() {
  // Iconic Screenshot 1 Dotonbori herringbone red/cream brick promenade!
  return makeCanvasTex(512, 512, (ctx, w, h) => {
    ctx.fillStyle = '#5c4e52';
    ctx.fillRect(0, 0, w, h);
    const step = 32;
    for (let y = 0; y < h; y += step) {
      for (let x = 0; x < w; x += step) {
        const alt = ((x / step + y / step) % 2) === 0;
        ctx.fillStyle = alt ? '#8e6268' : '#b8a8a2';
        ctx.fillRect(x + 2, y + 2, step - 4, step - 4);
        ctx.fillStyle = alt ? '#764e54' : '#9c8c88';
        ctx.fillRect(x + 4, y + step - 7, step - 8, 4);
      }
    }
  }, 16, 44);
}

function createDotonboriNeonWallTex() {
  // Iconic Screenshot 1 giant Osaka/Shibuya glowing neon canal billboards!
  return makeCanvasTex(1024, 512, (ctx, w, h) => {
    ctx.fillStyle = '#142032';
    ctx.fillRect(0, 0, w, h);

    // Panel 1: Blue Snowflake / Snow Brand style billboard
    ctx.fillStyle = '#1b64b5';
    ctx.fillRect(10, 12, 230, 488);
    ctx.strokeStyle = '#d8f0ff';
    ctx.lineWidth = 8;
    for (let a = 0; a < 6; a++) {
      const ang = (a / 6) * Math.PI;
      ctx.beginPath();
      ctx.moveTo(125 - Math.cos(ang) * 70, 175 - Math.sin(ang) * 70);
      ctx.lineTo(125 + Math.cos(ang) * 70, 175 + Math.sin(ang) * 70);
      ctx.stroke();
    }
    ctx.fillStyle = '#ffffff';
    ctx.font = 'bold 54px sans-serif';
    ctx.fillText('雪印', 68, 360);

    // Panel 2: Iconic Runner / Glico-inspired Street Golfer Hero Neon Sign!
    const grd = ctx.createLinearGradient(252, 12, 252, 500);
    grd.addColorStop(0, '#0c78d8');
    grd.addColorStop(0.55, '#1ea8e8');
    grd.addColorStop(1, '#0d4a88');
    ctx.fillStyle = grd;
    ctx.fillRect(252, 12, 250, 488);
    // Blue track lanes & bright sunburst
    ctx.fillStyle = '#f83c2c';
    ctx.beginPath();
    ctx.arc(377, 150, 74, 0, Math.PI * 2);
    ctx.fill();
    // Stylized victorious runner silhouette raising both arms!
    ctx.fillStyle = '#ffffff';
    ctx.beginPath();
    ctx.arc(377, 146, 22, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillRect(356, 174, 42, 110);
    ctx.strokeStyle = '#ffffff';
    ctx.lineWidth = 22;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(356, 188); ctx.lineTo(298, 92);
    ctx.moveTo(398, 188); ctx.lineTo(456, 92);
    ctx.moveTo(368, 282); ctx.lineTo(356, 425);
    ctx.moveTo(388, 282); ctx.lineTo(426, 376);
    ctx.stroke();
    ctx.fillStyle = '#ffe838';
    ctx.font = '900 44px sans-serif';
    ctx.fillText('GOLFER', 284, 72);

    // Panel 3: Colorful Red/Yellow Japanese Ramen & Mascot Sign
    ctx.fillStyle = '#1854a0';
    ctx.fillRect(514, 12, 240, 260);
    ctx.fillStyle = '#f8d22e';
    ctx.beginPath();
    ctx.arc(634, 145, 76, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#e02820';
    ctx.font = '900 48px sans-serif';
    ctx.fillText('渋谷道頓', 536, 70);
    ctx.fillStyle = '#1a2e4a';
    ctx.fillRect(514, 280, 240, 220);
    ctx.fillStyle = '#ffffff';
    ctx.font = '900 48px sans-serif';
    ctx.fillText('CHINTAI', 528, 405);

    // Panel 4: Gold & Emerald Vertical Tower Sign
    ctx.fillStyle = '#d49a18';
    ctx.fillRect(766, 12, 248, 260);
    ctx.fillStyle = '#201812';
    ctx.font = '900 50px sans-serif';
    ctx.fillText('プロミス', 788, 155);
    ctx.fillStyle = '#1a884c';
    ctx.fillRect(766, 280, 248, 220);
    ctx.fillStyle = '#ffffff';
    ctx.font = '900 56px sans-serif';
    ctx.fillText('レイク', 806, 405);
  });
}

function create109CrownTex() {
  return makeCanvasTex(512, 128, (ctx, w, h) => {
    ctx.fillStyle = '#e8eaec';
    ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = '#b8242c';
    ctx.font = '900 84px sans-serif';
    ctx.fillText('109', 174, 96);
    ctx.fillStyle = '#28303a';
    ctx.fillRect(0, 0, w, 10);
    ctx.fillRect(0, h - 10, w, 10);
  });
}

export class StreetCourseBuilder {
  constructor(gltfLoader) {
    this.gltfLoader = gltfLoader;
    this.texLoader = new THREE.TextureLoader();
    this.mats = {};
    this._initMaterials();
  }

  _loadTex(file, rx = 1, ry = 1) {
    const t = this.texLoader.load(SB_TEX + file);
    t.colorSpace = THREE.SRGBColorSpace;
    t.wrapS = THREE.RepeatWrapping;
    t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(rx, ry);
    t.anisotropy = 8;
    return t;
  }

  _initMaterials() {
    this.mats.asphalt = new THREE.MeshStandardMaterial({
      map: this._loadTex('ps2_asphalt_worn.png', 2, 28),
      roughness: 0.90, metalness: 0.04,
    });
    this.mats.sidewalk = new THREE.MeshStandardMaterial({
      map: this._loadTex('ps2_sidewalk_grit.png', 2, 34),
      roughness: 0.88, metalness: 0.02,
    });
    this.mats.paint = new THREE.MeshStandardMaterial({
      map: this._loadTex('ps2_paint_worn.png', 1, 1),
      roughness: 0.85,
    });
    this.mats.concrete = new THREE.MeshStandardMaterial({
      map: this._loadTex('ps2_concrete_dirty.png', 2, 2),
      roughness: 0.88,
    });
    this.mats.ribbed = new THREE.MeshStandardMaterial({
      map: this._loadTex('ps2_fac_ribbed_office.png', 2, 3),
      roughness: 0.72,
    });
    this.mats.stone = new THREE.MeshStandardMaterial({
      map: this._loadTex('ps2_fac_corner_stone.png', 2, 3),
      roughness: 0.82,
    });
    this.mats.curtain = new THREE.MeshStandardMaterial({
      map: this._loadTex('ps2_fac_curtain_muted.png', 2, 3),
      roughness: 0.28, metalness: 0.25,
    });
    this.mats.stucco = new THREE.MeshStandardMaterial({
      map: this._loadTex('ps2_fac_stained_stucco.png', 2, 2),
      roughness: 0.90,
    });
    this.mats.tile = new THREE.MeshStandardMaterial({
      map: this._loadTex('ps2_fac_showa_tile.png', 2, 2),
      roughness: 0.84,
    });
    this.mats.darkSlate = new THREE.MeshStandardMaterial({
      map: this._loadTex('ps2_fac_dark_slate.png', 1, 1),
      roughness: 0.76, metalness: 0.16,
    });
    this.mats.steel = new THREE.MeshStandardMaterial({ color: 0x2a2f36, roughness: 0.52, metalness: 0.42 });
    this.mats.shopGlow = new THREE.MeshStandardMaterial({
      color: 0xffe0a8, emissive: 0xffb858, emissiveIntensity: 0.65, roughness: 0.6,
    });
    this.mats.shopGlass = new THREE.MeshStandardMaterial({
      color: 0x263848, transparent: true, opacity: 0.34, roughness: 0.18, metalness: 0.35, side: THREE.DoubleSide,
    });
    this.mats.leaf = new THREE.MeshStandardMaterial({ color: 0x274c28, roughness: 0.88 });
    this.mats.trunk = new THREE.MeshStandardMaterial({ color: 0x463a30, roughness: 0.92 });
    this.mats.obShibuya = new THREE.MeshStandardMaterial({
      map: createOBZoneBannerTex('SHIBUYA'), roughness: 0.42,
    });
    this.mats.obDoton = new THREE.MeshStandardMaterial({
      map: createOBZoneBannerTex('DOTONBORI'), roughness: 0.42,
    });
    this.mats.crown109 = new THREE.MeshStandardMaterial({
      map: create109CrownTex(), roughness: 0.38,
    });
    this.mats.qfrontScr = new THREE.MeshStandardMaterial({
      map: this._loadTex('sb_qfront_screen.png'), emissive: 0xffffff,
      emissiveMap: this._loadTex('sb_qfront_screen.png'), emissiveIntensity: 0.65, roughness: 0.25,
    });
    this.mats.yamanote = new THREE.MeshStandardMaterial({
      map: this._loadTex('sb_yamanote_e231.png', 1, 1), roughness: 0.34, metalness: 0.32,
    });
    this.mats.brickPlaza = new THREE.MeshStandardMaterial({
      map: createBrickPlazaTex(), roughness: 0.84,
    });
    this.mats.dotonNeon = new THREE.MeshStandardMaterial({
      map: createDotonboriNeonWallTex(),
      emissive: 0xffffff,
      emissiveMap: createDotonboriNeonWallTex(),
      emissiveIntensity: 0.55,
      roughness: 0.35,
    });
    this.mats.water = new THREE.MeshStandardMaterial({
      color: 0x164a6c, roughness: 0.16, metalness: 0.45,
    });

    this.bladeMats = [
      'sb_disc_neon.png', 'sb_karaoke_neon.png', 'sb_ramen_neon.png', 'sb_camera_neon.png',
    ].map((f) => {
      const t = this._loadTex(f);
      return new THREE.MeshStandardMaterial({
        map: t, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: 0.48, roughness: 0.35,
      });
    });

    this.crowdMats = [1, 2, 3].map((sd) => new THREE.MeshStandardMaterial({
      map: createCrowdRowTex(sd),
      alphaTest: 0.45,
      side: THREE.DoubleSide,
      roughness: 0.85,
    }));
  }

  _box(parent, w, h, d, mat, x, y, z, ry = 0, cast = true) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
    m.position.set(x, y, z);
    m.rotation.y = ry;
    m.castShadow = cast;
    m.receiveShadow = true;
    parent.add(m);
    return m;
  }

  _addBuilding(parent, colliders, x0, z0, x1, z1, h, style = 'ribbed', streetSide = 'E', opts = {}) {
    const w = x1 - x0;
    const d = z1 - z0;
    const cx = (x0 + x1) * 0.5;
    const cz = (z0 + z1) * 0.5;

    // 1F Recessed Storefront Core + Corner Concrete Pillars + Glowing Shop Interior!
    const matUpper = this.mats[style] || this.mats.ribbed;
    this._box(parent, w - 1.6, 3.8, d - 0.8, this.mats.darkSlate, cx, 1.9, cz);
    const sx = streetSide === 'E' ? x1 : x0;
    const dir = streetSide === 'E' ? 1 : -1;
    // Recessed glowing shop window & awning on the avenue-facing side!
    this._box(parent, 0.25, 2.8, d - 2.2, this.mats.shopGlow, sx - dir * 0.85, 1.75, cz, 0, false);
    this._box(parent, 0.10, 3.1, d - 1.6, this.mats.shopGlass, sx - dir * 0.15, 1.80, cz, 0, false);
    this._box(parent, 1.15, 0.26, d - 0.6, this.mats.steel, sx + dir * 0.35, 3.65, cz);
    // Corner structural columns
    for (const dz of [-d * 0.46, d * 0.46]) {
      this._box(parent, 1.0, 3.8, 1.0, this.mats.concrete, sx - dir * 0.5, 1.9, cz + dz);
    }

    // Upper tower massing with physical floor cornice & stepped setback on tall towers!
    const hMid = h > 22 ? h * 0.72 : h;
    this._box(parent, w, hMid - 3.8, d, matUpper, cx, 3.8 + (hMid - 3.8) * 0.5, cz);
    this._box(parent, w + 0.36, 0.36, d + 0.36, this.mats.concrete, cx, 3.85, cz);
    if (h > 22) {
      this._box(parent, w - 2.0, h - hMid, d - 2.0, matUpper, cx, hMid + (h - hMid) * 0.5, cz);
      this._box(parent, w + 0.3, 0.42, d + 0.3, this.mats.concrete, cx, hMid, cz);
    }
    // Rooftop parapet & penthouse
    this._box(parent, w * 0.45, 2.4, d * 0.45, this.mats.concrete, cx, h + 1.2, cz);

    // Optional Green "OB ZONE" tournament fascia banner (Screenshot 2!)
    if (opts.obBanner) {
      this._box(parent, 0.18, 2.1, d - 0.8, opts.obMat || this.mats.obShibuya, sx + dir * 0.12, 4.9, cz, 0, false);
    }
    // Optional Vertical Japanese Neon Blade Sign
    if (opts.blade !== undefined) {
      const bm = this.bladeMats[opts.blade % this.bladeMats.length];
      this._box(parent, 1.15, 5.2, 0.28, bm, sx + dir * 0.85, Math.min(h - 3.2, 11.5), cz + d * 0.32, 0, false);
    }
    // Optional Rooftop / 2F Terrace Cheering Spectators (iconic Screenshot 2 detail!)
    if (opts.rooftopCrowd && opts.crowdList) {
      const rH = opts.rooftopHeight || hMid;
      const cm = new THREE.Mesh(
        new THREE.PlaneGeometry(Math.min(d - 1.5, 12), 2.1),
        this.crowdMats[(opts.blade || 0) % this.crowdMats.length]
      );
      cm.position.set(sx - dir * 0.35, rH + 1.05, cz);
      cm.rotation.y = streetSide === 'E' ? Math.PI * 0.5 : -Math.PI * 0.5;
      parent.add(cm);
      opts.crowdList.push({ mesh: cm, baseY: rH + 1.05, phase: Math.random() * 6.28 });
    }

    colliders.push({ x0, z0, x1, z1, h: h + 1.0, label: opts.label || 'WALL CAROM!' });
  }

  _addTree(parent, x, z, scale = 1.0) {
    const g = new THREE.Group();
    g.position.set(x, 0.18, z);
    const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.16 * scale, 0.24 * scale, 2.8 * scale, 7), this.mats.trunk);
    trunk.position.y = 1.4 * scale;
    trunk.castShadow = true;
    g.add(trunk);
    const blobs = [[0, 3.8, 0, 1.9], [-0.9, 3.4, 0.6, 1.35], [0.9, 3.5, -0.5, 1.4], [0.1, 4.9, 0.2, 1.35]];
    for (const [bx, by, bz, br] of blobs) {
      const m = new THREE.Mesh(new THREE.DodecahedronGeometry(br * scale, 1), this.mats.leaf);
      m.position.set(bx * scale, by * scale, bz * scale);
      m.castShadow = true;
      m.receiveShadow = true;
      g.add(m);
    }
    parent.add(g);
  }

  _addTrafficSignal(parent, x, z, dirX = 1) {
    this._box(parent, 0.22, 6.2, 0.22, this.mats.steel, x, 3.1, z);
    this._box(parent, 5.2, 0.14, 0.14, this.mats.steel, x + dirX * 2.6, 5.75, z);
    this._box(parent, 1.45, 0.44, 0.38, this.mats.steel, x + dirX * 3.1, 5.75, z);
    const cols = [0x22e066, 0xffb820, 0xf22828];
    cols.forEach((c, i) => {
      const m = new THREE.Mesh(
        new THREE.CircleGeometry(0.13, 10),
        new THREE.MeshBasicMaterial({ color: c })
      );
      m.position.set(x + dirX * (2.68 + i * 0.42), 5.75, z + 0.20);
      parent.add(m);
    });
  }

  _addCrosswalk(parent, zCenter, width = 15.0, stripeLen = 4.4) {
    const count = 11;
    for (let i = 0; i < count; i++) {
      const x = -width * 0.45 + (i / (count - 1)) * width * 0.90;
      this._box(parent, 0.62, 0.02, stripeLen, this.mats.paint, x, 0.015, zCenter, 0, false);
    }
  }

  async _loadGlb(path) {
    return new Promise((resolve) => {
      this.gltfLoader.load(path, (gltf) => {
        gltf.scene.traverse((o) => {
          if (o.isMesh) {
            o.castShadow = true;
            o.receiveShadow = true;
            if (o.material && o.material.name && o.material.name.includes('FlagPennant')) {
              o.material.side = THREE.DoubleSide;
            }
          }
        });
        resolve(gltf);
      }, undefined, () => resolve(null));
    });
  }

  async buildHole(holeIndex = 0) {
    const root = new THREE.Group();
    const buildings = [];
    const caromWalls = [];
    const overheadBoxes = [];
    const waterZones = [];
    const busBoxes = [];
    const crowdRows = [];
    const animatedProps = [];

    const isDoton = holeIndex === 1;

    // 1. Load Reusable Blender GLBs in parallel
    const [blimpGltf, greenGltf, boardGltf, busGltf, ...npcGltfs] = await Promise.all([
      this._loadGlb(SG_DIR + 'golf_blimp.glb'),
      this._loadGlb(SG_DIR + 'golf_green_pad.glb'),
      this._loadGlb(SG_DIR + 'golf_sponsor_board.glb'),
      this._loadGlb('../assets/bus_toei_u23/toei_bus_blue_ribbon_2005.glb'),
      this._loadGlb('../assets/npc_jp_student_psx3ds/npc_jp_student_psx3ds.glb'),
      this._loadGlb('../assets/npc_nagoya_woman_psx3ds/npc_nagoya_woman_psx3ds.glb'),
      this._loadGlb('../assets/npc_nagoya_adult_psx3ds/npc_nagoya_adult_psx3ds.glb'),
      this._loadGlb('../assets/npc_jp_shopper_psx3ds/npc_jp_shopper_psx3ds.glb'),
      this._loadGlb('../assets/npc_jp_elder_psx3ds/npc_jp_elder_psx3ds.glb'),
    ]);

    // 2. Floating Street Golfer Sky Blimp (Screenshots 2 & 3!)
    if (blimpGltf) {
      const blimp = blimpGltf.scene;
      blimp.scale.setScalar(1.35);
      blimp.position.set(14, 52, -75);
      root.add(blimp);
      animatedProps.push({ kind: 'blimp', mesh: blimp });
    }

    let teePos, pinPos, greenRadius, holeInfo, windVec, initYaw;

    if (!isDoton) {
      // =========================================================================
      // HOLE 01: SHIBUYA PARK ST. (PAR 4 · 215 YD — Directly faithful to Screenshots 2 & 3!)
      // =========================================================================
      holeInfo = { num: 1, name: 'SHIBUYA PARK ST.', par: 4, yards: 215 };
      teePos = new THREE.Vector3(0.0, 0.0, 96.0);
      pinPos = new THREE.Vector3(2.0, 0.08, -96.0);
      greenRadius = 8.4;
      windVec = new THREE.Vector2(1.2, -0.4);
      initYaw = Math.PI; // Straight North (-Z)!

      // Clean 16m Tokyo Asphalt Avenue + Raised Concrete Sidewalks (Z: +128 .. -132)
      this._box(root, 180, 0.4, 290, this.mats.asphalt, 0, -0.22, 0, 0, false);
      this._box(root, 16.4, 0.04, 250, this.mats.asphalt, 0, -0.01, -4, 0, false);
      this._box(root, 28, 0.18, 250, this.mats.sidewalk, -22.2, 0.09, -4, 0, false);
      this._box(root, 28, 0.18, 250, this.mats.sidewalk,  22.2, 0.09, -4, 0, false);

      // Crisp Centerline, Lane Dividers & 3 Wide Shibuya Crosswalks (right in front of Tee like Screenshot 2!)
      for (let z = -80; z <= 104; z += 7.5) {
        if (Math.abs(z - 88) < 5 || Math.abs(z - 22) < 10 || Math.abs(z + 44) < 6) continue;
        this._box(root, 0.16, 0.015, 3.8, this.mats.paint, -0.18, 0.012, z, 0, false);
        this._box(root, 0.16, 0.015, 3.8, this.mats.paint,  0.18, 0.012, z, 0, false);
        this._box(root, 0.12, 0.015, 2.8, this.mats.paint, -4.1, 0.012, z, 0, false);
        this._box(root, 0.12, 0.015, 2.8, this.mats.paint,  4.1, 0.012, z, 0, false);
      }
      this._addCrosswalk(root, 88.0, 15.8, 4.6);  // Hero Tee Crosswalk (Screenshot 2!)
      this._addCrosswalk(root, 22.0, 16.0, 5.2);  // Mid Shibuya Scramble Crosswalk!
      this._addCrosswalk(root, -44.0, 15.8, 4.4); // Park Approach Crosswalk!

      // Iconic Tokyo Building Canyons lining BOTH sides (ZERO overlap, clean urban silhouette!)
      const leftLots = [
        [ 76, 114, 28, 'ribbed',  0, false],
        [ 44,  74, 24, 'stone',   1, false],
        [ -4,  20, 29, 'curtain', 2, true],  // QFRONT-style corner tower w/ glowing screen!
        [-48, -22, 22, 'tile',    3, false],
        [-84, -52, 27, 'ribbed',  0, false],
        [-120,-88, 25, 'stone',   1, false],
      ];
      leftLots.forEach(([z0, z1, h, st, bl, isQf]) => {
        this._addBuilding(root, buildings, -32, z0, -11.5, z1, h, st, 'E', {
          blade: bl, rooftopCrowd: true, crowdList: crowdRows, label: 'BUILDING CAROM!',
        });
        if (isQf) {
          this._box(root, 0.25, 9.5, 16.0, this.mats.qfrontScr, -11.3, 13.5, (z0 + z1) * 0.5, 0, false);
        }
      });

      // Iconic Cylindrical "109" Corner Landmark right at the mid-avenue bend (Screenshot 3!)
      const cyl109 = new THREE.Group();
      cyl109.position.set(-16.5, 0, 32.0);
      const body109 = new THREE.Mesh(new THREE.CylinderGeometry(6.4, 6.4, 28, 20), this.mats.concrete);
      body109.position.y = 14;
      body109.castShadow = true;
      body109.receiveShadow = true;
      cyl109.add(body109);
      const crown109 = new THREE.Mesh(new THREE.CylinderGeometry(6.55, 6.55, 4.2, 20), this.mats.crown109);
      crown109.position.y = 26.5;
      crown109.rotation.y = Math.PI * 0.25;
      cyl109.add(crown109);
      root.add(cyl109);
      buildings.push({ x0: -23.0, z0: 25.5, x1: -10.1, z1: 38.5, h: 30, label: 'SHIBUYA 109 CAROM!' });

      const rightLots = [
        [ 76, 114, 26, 'stone',   2, true,  14],
        [ 42,  74, 15, 'tile',    1, true,  15], // Low terrace w/ rooftop gallery (Screenshot 2!)
        [ 10,  38, 30, 'ribbed',  3, true,  21],
        [-22,   6, 24, 'curtain', 0, false, 18],
        [-54, -26, 18, 'stucco',  2, true,  18],
        [-86, -58, 26, 'ribbed',  1, false, 20],
        [-120,-90, 28, 'stone',   3, false, 22],
      ];
      rightLots.forEach(([z0, z1, h, st, bl, hasOB, rH]) => {
        this._addBuilding(root, buildings, 11.5, z0, 32, z1, h, st, 'W', {
          blade: bl, obBanner: hasOB, rooftopCrowd: true, rooftopHeight: rH, crowdList: crowdRows,
          label: 'BUILDING CAROM!',
        });
      });

      // Distant Tokyo Horizon Backdrop closing the far end cleanly behind the Green!
      this._addBuilding(root, buildings, -24, -134, -4, -116, 36, 'curtain', 'E', { label: 'BACKSTOP WALL!' });
      this._addBuilding(root, buildings,   4, -134, 24, -116, 32, 'ribbed',  'W', { label: 'BACKSTOP WALL!' });
      // OB ZONE green banner wall behind the green (exact Screenshot 2 framing!)
      this._box(root, 24.0, 2.6, 0.45, this.mats.obShibuya, 0, 1.3, -113.0, 0, false);
      caromWalls.push({ x: 0, z: -113.0, rotY: 0, hw: 12.0, ht: 0.35, h: 2.8, label: 'OB BACKSTOP CAROM!' });

      // Elevated JR Yamanote Steel Viaduct + Live Gliding 4-Car E231 Train at Z = -58!
      this._box(root, 30, 1.2, 7.6, this.mats.steel, 0, 8.2, -58, 0, true);
      this._box(root, 30, 1.8, 0.6, this.mats.steel, 0, 8.6, -54.2, 0, true);
      this._box(root, 30, 1.8, 0.6, this.mats.steel, 0, 8.6, -61.8, 0, true);
      overheadBoxes.push({ x0: -16, y0: 7.4, z0: -62.2, x1: 16, y1: 11.5, z1: -53.8, label: 'JR YAMANOTE VIADUCT!' });

      const trainGrp = new THREE.Group();
      for (let c = 0; c < 4; c++) {
        this._box(trainGrp, 13.5, 3.1, 2.8, this.mats.yamanote, c * 14.2, 10.4, -58.0);
      }
      root.add(trainGrp);
      animatedProps.push({ kind: 'train', mesh: trainGrp, minX: -95, maxX: 65 });

      // Parked Toei Non-Step Bus cleanly parallel to the left curb (bus bay at Z = +12 — 0 sideways movement!)
      if (busGltf) {
        const bus = busGltf.scene;
        bus.position.set(-5.8, 0.02, 12.0);
        bus.rotation.y = -Math.PI * 0.5; // Facing cleanly North along the left curb!
        root.add(bus);
        busBoxes.push({ x0: -7.2, z0: 6.4, x1: -4.4, z1: 17.6, h: 3.2, label: 'TOEI BUS CAROM!' });
      }

      // Neat Street Trees & Black Horizontal Japanese Traffic Lights (Screenshot 2!)
      for (const tz of [72, 42, 6, -24, -74, -96]) {
        this._addTree(root, -9.8, tz, 1.05);
        this._addTree(root,  9.8, tz, 1.05);
      }
      this._addTrafficSignal(root, -8.8, 82,  1);
      this._addTrafficSignal(root,  8.8, 28, -1);
      this._addTrafficSignal(root, -8.8, -38, 1);

      // Continuous PS2 Street Golfer Sponsor Barricades along BOTH sidewalks + Angled Corner Carom Board!
      if (boardGltf) {
        for (let bz = 102; bz >= 56; bz -= 4.5) {
          for (const sx of [-8.2, 8.2]) {
            const b = boardGltf.scene.clone();
            b.position.set(sx, 0.18, bz);
            b.rotation.y = Math.PI * 0.5;
            root.add(b);
            caromWalls.push({ x: sx, z: bz, rotY: Math.PI * 0.5, hw: 2.2, ht: 0.25, h: 1.3, label: 'RAIL CAROM!' });
          }
        }
        // Subtle tournament boards flanking the Green Plaza
        for (const [bx, bz, ry] of [[-9.2, -96, Math.PI * 0.5], [9.2, -96, Math.PI * 0.5]]) {
          const b = boardGltf.scene.clone();
          b.position.set(bx, 0.18, bz);
          b.rotation.y = ry;
          root.add(b);
        }
      }

      // PACKED CHEERING SPECTATORS right around the golfer + along BOTH sidewalks (Screenshot 2!)
      const validNpcs = npcGltfs.filter(Boolean);
      for (let i = 0; i < 14; i++) {
        if (!validNpcs.length) break;
        const side = i % 2 === 0 ? -1 : 1;
        const idx = Math.floor(i / 2);
        const npc = validNpcs[i % validNpcs.length].scene.clone();
        const nx = side * (9.6 + (i % 3) * 0.45);
        const nz = 101 - idx * 3.4;
        npc.position.set(nx, 0.18, nz);
        npc.rotation.y = side < 0 ? Math.PI * 0.5 : -Math.PI * 0.5;
        root.add(npc);
        crowdRows.push({ mesh: npc, baseY: 0.18, phase: i * 0.85, is3D: true });
      }
      // Dense PS2 crowd gallery strips behind the barricades down the avenue!
      for (let cz = 94; cz >= -90; cz -= 14) {
        for (const side of [-1, 1]) {
          const cm = new THREE.Mesh(
            new THREE.PlaneGeometry(12.5, 2.0),
            this.crowdMats[(Math.abs(cz) + (side > 0 ? 1 : 0)) % this.crowdMats.length]
          );
          cm.position.set(side * 10.6, 1.18, cz);
          cm.rotation.y = side < 0 ? Math.PI * 0.5 : -Math.PI * 0.5;
          root.add(cm);
          crowdRows.push({ mesh: cm, baseY: 1.18, phase: cz * 0.2 });
        }
      }

    } else {
      // =========================================================================
      // HOLE 02: DOTONBORI NEON CANAL (PAR 4 · 185 YD — Directly faithful to Screenshot 1!)
      // =========================================================================
      holeInfo = { num: 2, name: 'DOTONBORI NEON CANAL', par: 4, yards: 185 };
      teePos = new THREE.Vector3(-4.0, 0.0, 84.0);
      pinPos = new THREE.Vector3(2.0, 0.08, -82.0);
      greenRadius = 8.4;
      windVec = new THREE.Vector2(-1.8, 0.6);
      initYaw = Math.PI;

      // Herringbone Red/Cream Brick Promenade (left bank) + Bridge + Green Plaza!
      this._box(root, 20.0, 0.24, 210.0, this.mats.brickPlaza, -4.0, -0.12, 0, 0, false);
      // Shimmering Dotonbori Canal Water on the right (X: +6 .. +32)
      this._box(root, 34.0, 0.2, 230.0, this.mats.water, 23.0, -1.65, 0, 0, false);
      waterZones.push({ x0: 6.4, z0: -115, x1: 40, z1: 115 });
      // Stone Canal Balustrade Wall with classic arched piers (Screenshot 1!)
      for (let bz = 95; bz >= -98; bz -= 6) {
        this._box(root, 0.55, 1.05, 5.6, this.mats.concrete, 6.2, 0.52, bz);
        this._box(root, 0.72, 1.25, 0.72, this.mats.concrete, 6.2, 0.62, bz + 2.8);
      }
      caromWalls.push({ x: 6.2, z: 0, rotY: Math.PI * 0.5, hw: 98, ht: 0.4, h: 1.25, label: 'CANAL RAIL CAROM!' });

      // GIANT ICONIC DOTONBORI NEON BILLBOARDS across the Canal (Screenshot 1!)
      for (let nz = 70; nz >= -80; nz -= 42) {
        this._box(root, 1.2, 22.0, 40.0, this.mats.dotonNeon, 32.0, 11.0, nz, 0, false);
        this._box(root, 12.0, 26.0, 38.0, this.mats.darkSlate, 39.0, 13.0, nz);
      }
      // Left-side Osaka Arcade Buildings (wall caroms!)
      for (let lz = 82; lz >= -92; lz -= 32) {
        this._addBuilding(root, buildings, -32, lz - 14, -14.2, lz + 14, 24 + (Math.abs(lz) % 8),
          (Math.abs(lz) % 64 === 0) ? 'tile' : 'ribbed', 'E', {
            blade: Math.abs(lz) % 4, obBanner: true, obMat: this.mats.obDoton,
            rooftopCrowd: true, crowdList: crowdRows, label: 'ARCADE CAROM!',
          });
      }
      // Backstop banner behind Green
      this._box(root, 24.0, 2.8, 0.45, this.mats.obDoton, -2, 1.4, -99.0, 0, false);
      caromWalls.push({ x: -2, z: -99.0, rotY: 0, hw: 12.0, ht: 0.35, h: 2.8, label: 'DOTONBORI BACKSTOP!' });

      // Cheering Spectators right beside the golfer along the left arcade!
      const validNpcs = npcGltfs.filter(Boolean);
      for (let i = 0; i < 10; i++) {
        if (!validNpcs.length) break;
        const npc = validNpcs[i % validNpcs.length].scene.clone();
        npc.position.set(-12.2, 0.02, 90 - i * 3.8);
        npc.rotation.y = Math.PI * 0.5;
        root.add(npc);
        crowdRows.push({ mesh: npc, baseY: 0.02, phase: i * 0.9, is3D: true });
      }
      for (let cz = 84; cz >= -76; cz -= 16) {
        const cm = new THREE.Mesh(new THREE.PlaneGeometry(13.0, 2.0), this.crowdMats[Math.abs(cz) % this.crowdMats.length]);
        cm.position.set(-13.2, 1.0, cz);
        cm.rotation.y = Math.PI * 0.5;
        root.add(cm);
        crowdRows.push({ mesh: cm, baseY: 1.0, phase: cz * 0.25 });
      }
    }

    // 3. Place Recessed Artificial Turf Green Pad & Flagstick cleanly at pinPos!
    let flagstick = null;
    if (greenGltf) {
      const grn = greenGltf.scene;
      grn.position.set(pinPos.x, 0.01, pinPos.z);
      const scaleXZ = greenRadius / 5.4;
      grn.scale.set(scaleXZ, 1.0, scaleXZ);
      root.add(grn);
      flagstick = grn.getObjectByName('FlagstickRoot') || null;
      if (flagstick) {
        // Keep flagstick unstretched cleanly!
        flagstick.scale.set(1.0 / scaleXZ, 1.15, 1.0 / scaleXZ);
      }
    }

    return {
      root,
      holeInfo,
      teePos,
      pinPos,
      greenRadius,
      windVec,
      initYaw,
      buildings,
      caromWalls,
      overheadBoxes,
      waterZones,
      busBoxes,
      crowdRows,
      animatedProps,
      flagstick,
    };
  }
}
