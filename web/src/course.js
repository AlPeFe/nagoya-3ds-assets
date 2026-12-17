// High-Detail Blender 3d-environment Shibuya 2005 Course + 3 Winding 90-Degree Urban Golf Holes
// Loads our real 40-building Blender city (`scene_shibuya_to01.glb` w/ recessed 3D shopfronts,
// QFRONT, SHIBUYA 109, Center-Gai, Hachiko Plaza + Aogaeru 5000, JR Yamanote Viaduct + E231 train,
// Shuto Expwy 3, inner Yokocho alley) + adds 2005 Tokyo street details, vending machines, utility poles,
// parked vehicles, OB banners, cheering 3d-character spectators & arcade bonus rings!
import * as THREE from 'three';

const SG_DIR = '../assets/street_golf/';
const SB_TEX = '../assets/scene_shibuya_to01/textures/';

// Exact 40 Zero-Overlap Building Lots in scene_shibuya_to01.glb (Three.js/Godot coords: X, Z=-Y_b, H)
export const CITY_BUILDINGS = [
  [-29.5, -117.5, -11.5,  -97.5, 26.5, 'QFRONT CAROM!'],
  [-55.0, -117.5, -39.0,  -97.5, 31.0, 'SHIBUYA 109 CAROM!'],
  [-29.5, -139.0, -11.5, -119.5, 28.0, 'WALL CAROM!'],
  [-55.0, -139.0, -38.5, -119.5, 22.0, 'WALL CAROM!'],
  [-76.0, -120.0, -57.0,  -97.5, 32.0, 'WALL CAROM!'],
  [-30.0,  -74.5, -11.5,  -56.5, 24.0, 'DEPT CAROM!'],
  [-28.0,  -54.5, -11.5,  -36.0, 15.5, 'RAMEN SHOP CAROM!'],
  [-30.0,  -34.0, -11.5,  -11.5, 29.0, 'WALL CAROM!'],
  [-54.0,  -74.5, -32.0,  -56.5, 21.0, 'WALL CAROM!'],
  [-54.0,  -34.0, -32.0,  -11.5, 25.0, 'WALL CAROM!'],
  [-54.0,  -54.5, -32.0,  -36.0, 19.0, 'WALL CAROM!'],
  [ 11.5,  -53.0,  37.0,  -33.0, 27.5, 'TOKYU DEPT CAROM!'],
  [ 11.5,  -31.0,  37.0,  -11.5, 22.0, 'KONBINI CAROM!'],
  [ 56.5,  -74.5,  74.5,  -55.5, 14.5, 'YOKOCHO CAROM!'],
  [ 76.5,  -74.5,  94.5,  -55.5, 25.0, 'MEIJI CORNER CAROM!'],
  [ 76.5,  -53.5,  94.5,  -33.5, 31.0, 'OFFICE CAROM!'],
  [ 56.5,  -53.5,  74.5,  -33.5, 16.5, 'YOKOCHO CAROM!'],
  [ 76.5,  -31.5,  94.5,  -11.5, 28.0, 'TOWER CAROM!'],
  [ 56.5,  -31.5,  74.5,  -11.5, 19.0, 'WALL CAROM!'],
  [ 11.5, -117.5,  36.5,  -97.5, 26.0, 'SCRAMBLE NE CAROM!'],
  [ 11.5, -138.0,  36.5, -119.5, 32.0, 'WALL CAROM!'],
  [ 51.5, -116.5,  66.5,  -97.5, 15.0, 'MIYAMASUZAKA CAROM!'],
  [ 68.5, -116.5,  81.0,  -97.5, 13.5, 'RAMEN CAROM!'],
  [ 82.5, -117.5,  94.5,  -97.5, 27.0, 'KARAOKE TOWER CAROM!'],
  [ 51.5, -138.0,  74.0, -119.0, 34.0, 'WALL CAROM!'],
  [ 76.0, -138.0,  94.5, -119.0, 29.0, 'WALL CAROM!'],
  [117.5,  -74.5, 138.0,  -55.5, 29.0, 'MEIJI EAST CAROM!'],
  [117.5,  -53.5, 136.0,  -33.5, 17.5, 'ZAKKYO CAROM!'],
  [117.5,  -31.5, 138.0,  -11.5, 24.0, 'DEPT CAROM!'],
  [140.0,  -74.5, 160.0,  -44.0, 35.0, 'WALL CAROM!'],
  [140.0,  -41.5, 160.0,  -11.5, 28.0, 'WALL CAROM!'],
  [117.5, -118.5, 139.0,  -97.5, 31.0, 'AOYAMA CORNER CAROM!'],
  [141.0, -118.5, 162.0,  -97.5, 23.0, 'WALL CAROM!'],
  [-52.0,   11.5, -32.0,   34.0, 24.0, 'WALL CAROM!'],
  [-30.0,   11.5, -11.5,   34.0, 27.0, 'ROUTE 246 CAROM!'],
  [ 11.5,   11.5,  36.5,   34.0, 22.0, 'ROUTE 246 CAROM!'],
  [ 51.5,   11.5,  73.0,   34.0, 16.0, 'ROUTE 246 CAROM!'],
  [ 75.0,   11.5,  94.5,   34.0, 30.0, 'ROUTE 246 CAROM!'],
  [117.5,   11.5, 139.0,   34.0, 26.0, 'ROUTE 246 CAROM!'],
  [141.0,   11.5, 162.0,   34.0, 32.0, 'WALL CAROM!'],
].map(([x0, z0, x1, z1, h, label]) => ({ x0, z0, x1, z1, h, label }));

export const OVERHEAD_BOXES = [
  { x0:  37.2, y0:  5.75, z0: -130.0, x1:  47.8, y1: 10.6, z1:  45.0, label: 'JR YAMANOTE VIADUCT!' },
  { x0:  37.6, y0:  0.00, z0:  -66.0, x1:  47.4, y1:  6.2, z1: -62.0, label: 'VIADUCT PIER!' },
  { x0:  37.6, y0:  0.00, z0:  -24.0, x1:  47.4, y1:  6.2, z1: -20.0, label: 'VIADUCT PIER!' },
  { x0: -75.0, y0: 10.80, z0:   -7.4, x1: 165.0, y1: 13.8, z1:   7.4, label: 'SHUTO EXPRESSWAY 3!' },
];

export const SIDEWALK_ZONES = [
  [-78.0, -144.0,  -7.2, -93.0, 0.18], [  7.2, -144.0,  98.8, -93.0, 0.18],
  [113.2, -144.0, 166.0, -93.0, 0.18], [-78.0,  -78.8,  -7.2,  -7.2, 0.18],
  [  7.2,  -78.8,  46.5,  -7.2, 0.18], [ 55.5,  -78.8,  98.8,  -7.2, 0.18],
  [113.2,  -78.8, 166.0,  -7.2, 0.18], [-78.0,    7.2,  -7.2,  38.0, 0.18],
  [  7.2,    7.2,  98.8,  38.0, 0.18], [113.2,    7.2, 166.0,  38.0, 0.18],
];

// 3 REAL WINDING, MULTI-TURN URBAN GOLF HOLES INSIDE SHIBUYA 2005!
export const HOLE_DEFS = [
  {
    num: 1, name: 'SHIBUYA SCRAMBLE 90°', par: 4, yards: 115,
    tee: new THREE.Vector3(-2.2, 0.0, -22.0),
    pin: new THREE.Vector3(23.5, 0.28, -64.5), // Hachiko Plaza right beside Aogaeru 5000!
    greenRadius: 5.8,
    initYaw: Math.PI, // North straight into 5-way Shibuya Scramble, then SHARP 90° RIGHT!
    wind: new THREE.Vector2(1.4, 0.5),
    routePts: [[-2.2, -22], [-1.0, -86], [23.5, -86], [23.5, -64.5]],
    boards: [
      // Tee gallery sponsor rails along Koen-dori sidewalks
      { x: -7.5, y: 0.18, z: -24, ry: Math.PI * 0.5 },
      { x: -7.5, y: 0.18, z: -29, ry: Math.PI * 0.5 },
      { x:  7.5, y: 0.18, z: -24, ry: Math.PI * 0.5 },
      { x:  7.5, y: 0.18, z: -29, ry: Math.PI * 0.5 },
      // 45-degree Pro Bank-Shot Wall at Scramble NE corner -> ricochet right into Hachiko!
      { x:  6.2, y: 0.01, z: -92.5, ry: -0.78, carom: true, label: 'SCRAMBLE BANK!' },
      { x:  9.4, y: 0.01, z: -89.3, ry: -0.78, carom: true, label: 'SCRAMBLE BANK!' },
    ],
    rings: [
      { pos: new THREE.Vector3(-0.5, 3.2, -78.0), ry: 0.0, label: 'SCRAMBLE GATE! +500' },
      { pos: new THREE.Vector3(16.0, 2.8, -76.0), ry: Math.PI * 0.35, label: 'HACHIKO CUT! +500' },
    ],
  },
  {
    num: 2, name: 'YAMANOTE → MEIJI S-TURN', par: 4, yards: 138,
    tee: new THREE.Vector3(8.5, 0.0, -86.0),
    pin: new THREE.Vector3(105.5, 0.08, -44.0), // Meiji-dori after 90° right turn!
    greenRadius: 6.2,
    initYaw: Math.PI * 0.5, // East UNDER JR Yamanote Viaduct -> 90° RIGHT onto Meiji-dori!
    wind: new THREE.Vector2(-0.9, 1.9),
    routePts: [[8.5, -86], [42.5, -86], [106, -86], [105.5, -44]],
    boards: [
      { x:  9.0, y: 0.18, z: -93.2, ry: 0 },
      { x: 14.0, y: 0.18, z: -93.2, ry: 0 },
      { x:  9.0, y: 0.18, z: -78.8, ry: 0 },
      // 45-deg Bank Wall at Miyamasuzaka x Meiji-dori corner!
      { x: 111.5, y: 0.01, z: -90.2, ry: -0.78, carom: true, label: 'MEIJI CORNER BANK!' },
      { x: 114.6, y: 0.01, z: -87.1, ry: -0.78, carom: true, label: 'MEIJI CORNER BANK!' },
    ],
    rings: [
      { pos: new THREE.Vector3(42.5, 2.9, -86.0), ry: Math.PI * 0.5, label: 'YAMANOTE THREAD! +600' },
      { pos: new THREE.Vector3(106.0, 3.0, -76.0), ry: 0.0, label: 'MEIJI TURN! +500' },
    ],
  },
  {
    num: 3, name: 'ROUTE 246 SHUTO CHICANE', par: 5, yards: 158,
    tee: new THREE.Vector3(106.0, 0.0, -48.0),
    pin: new THREE.Vector3(2.5, 0.08, -1.5), // Shibuya West Exit under Shuto Expwy 3!
    greenRadius: 6.4,
    initYaw: 0.0, // South down Meiji-dori -> SHARP 90° RIGHT WEST along Route 246 under Shuto 3!
    wind: new THREE.Vector2(-1.6, -1.5),
    routePts: [[106, -48], [106, 0], [50, 0], [2.5, -1.5]],
    boards: [
      { x:  98.8, y: 0.18, z: -48, ry: Math.PI * 0.5 },
      { x: 113.2, y: 0.18, z: -48, ry: Math.PI * 0.5 },
      // 45-deg Bank Wall at Meiji-dori x Route 246 corner -> deflects West under Shuto 3!
      { x: 110.2, y: 0.01, z:  5.8, ry:  0.78, carom: true, label: 'ROUTE 246 BANK!' },
      { x: 107.0, y: 0.01, z:  9.0, ry:  0.78, carom: true, label: 'ROUTE 246 BANK!' },
    ],
    rings: [
      { pos: new THREE.Vector3(106.0, 3.0, -10.0), ry: 0.0, label: '246 CORNER! +500' },
      { pos: new THREE.Vector3(42.5, 3.4, 0.0), ry: Math.PI * 0.5, label: 'SHUTO EXPRESS! +600' },
    ],
  },
];

function makeCanvasTex(w, h, drawFn) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  drawFn(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

export function createSkyDome() {
  const tex = makeCanvasTex(1024, 512, (ctx, w, h) => {
    const grd = ctx.createLinearGradient(0, 0, 0, h);
    grd.addColorStop(0.00, '#1664c4');
    grd.addColorStop(0.28, '#3f96e8');
    grd.addColorStop(0.47, '#a2d6f8');
    grd.addColorStop(0.51, '#e0f0ff');
    grd.addColorStop(0.56, '#8da0b2');
    grd.addColorStop(1.00, '#363e48');
    ctx.fillStyle = grd;
    ctx.fillRect(0, 0, w, h);
    for (let i = 0; i < 42; i++) {
      const cx = (i * 97 + 40) % w;
      const cy = 65 + ((i * 53) % 148);
      const rx = 48 + (i % 5) * 26;
      const ry = 14 + (i % 4) * 8;
      const g = ctx.createRadialGradient(cx, cy, ry * 0.2, cx, cy, rx);
      g.addColorStop(0.0, 'rgba(255,255,255,0.88)');
      g.addColorStop(0.55, 'rgba(244,250,255,0.44)');
      g.addColorStop(1.0, 'rgba(244,250,255,0.0)');
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
      ctx.fill();
    }
  });
  return new THREE.Mesh(
    new THREE.SphereGeometry(480, 24, 16),
    new THREE.MeshBasicMaterial({ map: tex, side: THREE.BackSide, fog: false })
  );
}

function createVendingTex(red = true) {
  return makeCanvasTex(128, 256, (ctx, w, h) => {
    ctx.fillStyle = red ? '#c62828' : '#1e5ba8';
    ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = '#eaf2f6';
    ctx.fillRect(10, 14, w - 20, 128);
    // Colorful Japanese drink rows
    const cols = ['#e53935', '#1e88e5', '#43a047', '#fdd835', '#fb8c00', '#8e24aa', '#d8e6ec'];
    for (let r = 0; r < 3; r++) {
      for (let c = 0; c < 6; c++) {
        ctx.fillStyle = cols[(r * 6 + c) % cols.length];
        ctx.fillRect(16 + c * 16, 22 + r * 38, 11, 24);
      }
      ctx.fillStyle = '#222830';
      ctx.fillRect(14, 48 + r * 38, w - 28, 5);
    }
    // Pickup slot + glowing coin panel
    ctx.fillStyle = '#181c22';
    ctx.fillRect(14, 184, w - 28, 44);
    ctx.fillStyle = '#fff0a0';
    ctx.fillRect(86, 150, 26, 24);
  });
}

function createCrowdStripTex(seed = 1) {
  return makeCanvasTex(512, 128, (ctx, w, h) => {
    ctx.clearRect(0, 0, w, h);
    const jackets = ['#2b3e5c', '#923030', '#356948', '#d4c8b4', '#424750', '#c4842c', '#4c5e8a', '#b84e62', '#262b33'];
    const pants = ['#282c34', '#464d59', '#6e6456', '#202636', '#564c44'];
    const skins = ['#f0c8a8', '#e8bc9a', '#f2cfb2'];
    const hairs = ['#1a1a1e', '#2c221c', '#463426', '#767a82'];
    let s = seed * 997;
    const rnd = () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
    for (let i = 0; i < 14; i++) {
      const cx = 18 + i * 35 + (rnd() - 0.5) * 6;
      const sc = 0.88 + rnd() * 0.20;
      const topY = h - 102 * sc;
      ctx.fillStyle = pants[Math.floor(rnd() * pants.length)];
      ctx.fillRect(cx - 8 * sc, h - 46 * sc, 7 * sc, 46 * sc);
      ctx.fillRect(cx + 1 * sc, h - 46 * sc, 7 * sc, 46 * sc);
      ctx.fillStyle = jackets[Math.floor(rnd() * jackets.length)];
      ctx.fillRect(cx - 11 * sc, topY + 22 * sc, 22 * sc, 38 * sc);
      if (rnd() > 0.55) {
        ctx.fillRect(cx - 16 * sc, topY + 8 * sc, 5 * sc, 24 * sc);
        ctx.fillRect(cx + 11 * sc, topY + 8 * sc, 5 * sc, 24 * sc);
      } else {
        ctx.fillRect(cx - 15 * sc, topY + 24 * sc, 5 * sc, 26 * sc);
        ctx.fillRect(cx + 10 * sc, topY + 24 * sc, 5 * sc, 26 * sc);
      }
      ctx.fillStyle = skins[Math.floor(rnd() * skins.length)];
      ctx.beginPath(); ctx.arc(cx, topY + 12 * sc, 9 * sc, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = hairs[Math.floor(rnd() * hairs.length)];
      ctx.beginPath(); ctx.arc(cx, topY + 9 * sc, 9.5 * sc, Math.PI, Math.PI * 2); ctx.fill();
    }
  });
}

export class ShibuyaWorldManager {
  constructor(gltfLoader) {
    this.gltfLoader = gltfLoader;
    this.cityRoot = null;
    this.holeRoot = new THREE.Group();
    this.sharedAssets = {};
    this.crowdNodes = [];
    this.bonusRings = [];
    this.busBoxes = [];
    this.blimp = null;
    this.flagstick = null;
    this.matVendRed = new THREE.MeshStandardMaterial({ map: createVendingTex(true), roughness: 0.42 });
    this.matVendBlu = new THREE.MeshStandardMaterial({ map: createVendingTex(false), roughness: 0.42 });
    this.matPostRed = new THREE.MeshStandardMaterial({ color: 0xc62420, roughness: 0.45 });
    this.matSteel   = new THREE.MeshStandardMaterial({ color: 0x2a2f36, roughness: 0.55, metalness: 0.40 });
    this.matMirror  = new THREE.MeshStandardMaterial({ color: 0xe87a1c, roughness: 0.35 });
    this.crowdMats  = [1, 2, 3].map((sd) => new THREE.MeshStandardMaterial({
      map: createCrowdStripTex(sd), alphaTest: 0.45, side: THREE.DoubleSide, roughness: 0.85,
    }));
  }

  async _loadGlb(path, isChar = false) {
    return new Promise((resolve) => {
      this.gltfLoader.load(path, (gltf) => {
        gltf.scene.traverse((o) => {
          if (o.isMesh) {
            o.castShadow = true;
            o.receiveShadow = true;
            const mats = Array.isArray(o.material) ? o.material : [o.material];
            mats.forEach((m) => {
              if (!m) return;
              const nm = m.name || '';
              if (isChar || nm.startsWith('PSX3DS_')) {
                if (!nm.includes('Club') && !nm.includes('Brass') && !nm.includes('Badge')) {
                  m.metalness = 0.0;
                  m.roughness = Math.max(0.68, m.roughness || 0.78);
                }
              }
              if (nm.includes('ZelkovaLeaf')) {
                m.alphaTest = 0.42;
                m.transparent = false;
                m.side = THREE.DoubleSide;
              } else if (nm.includes('ShopGlass') || nm.includes('ShelterGlass') || nm.includes('TintedGlass')) {
                m.transparent = true;
                m.opacity = nm.includes('Tinted') ? 0.42 : 0.28;
                m.side = THREE.DoubleSide;
              } else if (nm.includes('FlagPennant') || nm.includes('Awning') || nm.includes('Noren')) {
                m.side = THREE.DoubleSide;
              }
            });
          }
        });
        resolve(gltf);
      }, undefined, () => resolve(null));
    });
  }

  async initCity(scene) {
    // Load our FULL 40-building Blender 3d-environment Shibuya 2005 city + reusable props & 3d-character NPCs!
    const [cityGltf, blimpGltf, greenGltf, teeGltf, boardGltf, busGltf, taxiGltf, lapinGltf, ...npcs] = await Promise.all([
      this._loadGlb('../assets/scene_shibuya_to01/scene_shibuya_to01.glb'),
      this._loadGlb(SG_DIR + 'golf_blimp.glb'),
      this._loadGlb(SG_DIR + 'golf_green_pad.glb'),
      this._loadGlb(SG_DIR + 'golf_tee_mat.glb'),
      this._loadGlb(SG_DIR + 'golf_sponsor_board.glb'),
      this._loadGlb('../assets/bus_toei_u23/toei_bus_blue_ribbon_2005.glb'),
      this._loadGlb('../assets/vehicles_jp_3ds/veh_jp_taxi_crown_3ds.glb'),
      this._loadGlb('../assets/vehicles_jp_3ds/veh_jp_lapin_3ds.glb'),
      this._loadGlb('../assets/npc_jp_student_psx3ds/npc_jp_student_psx3ds.glb', true),
      this._loadGlb('../assets/npc_nagoya_woman_psx3ds/npc_nagoya_woman_psx3ds.glb', true),
      this._loadGlb('../assets/npc_nagoya_adult_psx3ds/npc_nagoya_adult_psx3ds.glb', true),
      this._loadGlb('../assets/npc_jp_shopper_psx3ds/npc_jp_shopper_psx3ds.glb', true),
      this._loadGlb('../assets/npc_jp_elder_psx3ds/npc_jp_elder_psx3ds.glb', true),
    ]);

    this.sharedAssets = {
      green: greenGltf, tee: teeGltf, board: boardGltf,
      npcs: npcs.filter(Boolean),
    };

    if (cityGltf) {
      this.cityRoot = cityGltf.scene;
      scene.add(this.cityRoot);
    }

    // Add persistent 3d-environment 2005 Tokyo street details (vending machines, postboxes,
    // convex street mirrors, parked Toei Bus & Tokyo Taxis neatly parallel to curbs!)
    const detailGrp = new THREE.Group();
    const vendSpots = [
      [-10.4, -36, Math.PI * 0.5, true], [-10.4, -56, Math.PI * 0.5, false],
      [ 10.4, -22, -Math.PI * 0.5, true], [ 56.2, -62, -Math.PI * 0.5, false],
      [ 98.2, -36,  Math.PI * 0.5, true], [113.8, -58, -Math.PI * 0.5, false],
      [ 66.0, -96.5, 0, true], [ 24.0, -9.8, Math.PI, false],
    ];
    vendSpots.forEach(([x, z, ry, isRed]) => {
      const m = new THREE.Mesh(new THREE.BoxGeometry(1.1, 1.85, 0.72), isRed ? this.matVendRed : this.matVendBlu);
      m.position.set(x, 0.18 + 0.925, z);
      m.rotation.y = ry;
      m.castShadow = true;
      detailGrp.add(m);
    });

    // Iconic red Japanese postboxes (〒) & orange-rimmed convex street mirrors (kābu mirā) at corners!
    [[-9.5, -75], [9.5, -75], [97.5, -76], [97.5, -10]].forEach(([x, z]) => {
      const pb = new THREE.Mesh(new THREE.BoxGeometry(0.46, 1.15, 0.46), this.matPostRed);
      pb.position.set(x, 0.18 + 0.58, z);
      pb.castShadow = true;
      detailGrp.add(pb);
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 3.2, 6), this.matSteel);
      pole.position.set(x + 1.2, 0.18 + 1.6, z);
      detailGrp.add(pole);
      const mir = new THREE.Mesh(new THREE.CylinderGeometry(0.38, 0.38, 0.08, 12), this.matMirror);
      mir.rotation.z = Math.PI * 0.5;
      mir.position.set(x + 1.2, 0.18 + 3.0, z);
      detailGrp.add(mir);
    });

    // Parked Sculpted Toei Bus + Tokyo Taxis cleanly aligned parallel to curbs (ZERO crab-sliding!)
    if (busGltf) {
      const b1 = busGltf.scene.clone();
      // Bus local -X = forward -> ry = -PI/2 faces North (-Z); ry = 0 faces West (-X)!
      b1.position.set(-5.2, 0.02, -52.0);
      b1.rotation.y = -Math.PI * 0.5;
      detailGrp.add(b1);
      this.busBoxes.push({ x0: -6.5, z0: -57.5, x1: -3.9, z1: -46.5, h: 3.1, label: 'TOEI BUS CAROM!' });

      const b2 = busGltf.scene.clone();
      b2.position.set(62.0, 0.02, 4.8);
      b2.rotation.y = 0.0; // Facing West (-X) cleanly along Route 246 curb!
      detailGrp.add(b2);
      this.busBoxes.push({ x0: 56.5, z0: 3.5, x1: 67.5, z1: 6.1, h: 3.1, label: 'TOEI BUS CAROM!' });
    }
    if (taxiGltf) {
      [
        [5.0, -38.0, Math.PI * 0.5],
        [76.0, -90.6, Math.PI],
        [110.6, -24.0, Math.PI * 0.5],
      ].forEach(([tx, tz, ry]) => {
        const t = taxiGltf.scene.clone();
        t.position.set(tx, 0.02, tz);
        t.rotation.y = ry;
        detailGrp.add(t);
        this.busBoxes.push({ x0: tx - 2.3, z0: tz - 2.3, x1: tx + 2.3, z1: tz + 2.3, h: 1.6, label: 'TAXI CAROM!' });
      });
    }
    if (lapinGltf) {
      const lp = lapinGltf.scene.clone();
      lp.position.set(28.0, 0.02, -4.6);
      lp.rotation.y = 0.0;
      detailGrp.add(lp);
    }

    // Floating PS2 Street Golfer Sky Blimp cruising high over Shibuya!
    if (blimpGltf) {
      this.blimp = blimpGltf.scene;
      this.blimp.scale.setScalar(1.3);
      this.blimp.position.set(16, 48, -96);
      detailGrp.add(this.blimp);
    }

    scene.add(detailGrp);
    scene.add(this.holeRoot);
  }

  setupHole(idx) {
    // Clear previous hole dynamic objects
    while (this.holeRoot.children.length > 0) {
      this.holeRoot.remove(this.holeRoot.children[0]);
    }
    this.crowdNodes = [];
    this.bonusRings = [];

    const def = HOLE_DEFS[idx % HOLE_DEFS.length];

    // 1. Place Tee Mat
    if (this.sharedAssets.tee) {
      const tee = this.sharedAssets.tee.scene.clone();
      tee.position.set(def.tee.x, def.tee.y + 0.005, def.tee.z);
      tee.rotation.y = def.initYaw;
      this.holeRoot.add(tee);
    }

    // 2. Place Recessed Artificial Turf Green Pad & Flagstick!
    this.flagstick = null;
    if (this.sharedAssets.green) {
      const grn = this.sharedAssets.green.scene.clone();
      grn.position.set(def.pin.x, def.pin.y - 0.07, def.pin.z);
      const scXZ = def.greenRadius / 5.4;
      grn.scale.set(scXZ, 1.0, scXZ);
      this.holeRoot.add(grn);
      this.flagstick = grn.getObjectByName('FlagstickRoot') || null;
      if (this.flagstick) {
        this.flagstick.scale.set(1.0 / scXZ, 1.25, 1.0 / scXZ);
      }
    }

    // 3. Place Sponsor Barricades & 45° Carom Bank Walls
    const caromWalls = [];
    if (this.sharedAssets.board) {
      def.boards.forEach((b) => {
        const m = this.sharedAssets.board.scene.clone();
        m.position.set(b.x, b.y, b.z);
        m.rotation.y = b.ry;
        this.holeRoot.add(m);
        caromWalls.push({
          x: b.x, z: b.z, rotY: b.ry, hw: 2.25, ht: 0.28, h: 1.35,
          label: b.label || 'BARRICADE CAROM!',
        });
      });
    }

    // 4. Place Arcade Floating Golden Skill Rings (+500 & TURBO Refill!)
    const ringGeo = new THREE.TorusGeometry(2.05, 0.14, 10, 28);
    const ringMat = new THREE.MeshStandardMaterial({
      color: 0xffd832, emissive: 0xff9810, emissiveIntensity: 0.85, roughness: 0.25, metalness: 0.7,
    });
    def.rings.forEach((r) => {
      const m = new THREE.Mesh(ringGeo, ringMat.clone());
      m.position.copy(r.pos);
      m.rotation.y = r.ry;
      this.holeRoot.add(m);
      this.bonusRings.push({
        mesh: m, pos: r.pos.clone(), radius: 2.35, hit: false, label: r.label,
      });
    });

    // 5. Place Cheering 3d-character Japanese Spectators RIGHT AROUND THE TEE & GREEN + Crowd Strips!
    const fwd = new THREE.Vector3(Math.sin(def.initYaw), 0, Math.cos(def.initYaw));
    const right = new THREE.Vector3(-fwd.z, 0, fwd.x);
    const npcs = this.sharedAssets.npcs || [];
    for (let i = 0; i < 12; i++) {
      if (!npcs.length) break;
      const side = i % 2 === 0 ? -1 : 1;
      const k = Math.floor(i / 2);
      const sp = def.tee.clone()
        .addScaledVector(fwd, -3.5 + k * 2.8)
        .addScaledVector(right, side * 8.9);
      const npc = npcs[i % npcs.length].scene.clone();
      const gy = this.sampleGroundY(sp.x, sp.z, def);
      npc.position.set(sp.x, gy, sp.z);
      npc.rotation.y = Math.atan2(def.tee.x - sp.x, def.tee.z - sp.z);
      this.holeRoot.add(npc);
      this.crowdNodes.push({ mesh: npc, baseY: gy, phase: i * 0.75 });
    }
    // Sidewalk crowd gallery strips flanking the active tee & Scramble!
    [-1, 1].forEach((side) => {
      const p = def.tee.clone().addScaledVector(fwd, 5.5).addScaledVector(right, side * 10.2);
      const cm = new THREE.Mesh(new THREE.PlaneGeometry(13.0, 2.0), this.crowdMats[(idx + (side > 0 ? 1 : 0)) % 3]);
      const gy = this.sampleGroundY(p.x, p.z, def);
      cm.position.set(p.x, gy + 1.0, p.z);
      cm.rotation.y = Math.atan2(def.tee.x - p.x, def.tee.z - p.z);
      this.holeRoot.add(cm);
      this.crowdNodes.push({ mesh: cm, baseY: gy + 1.0, phase: side * 1.4 });
    });

    return {
      def,
      caromWalls,
      buildings: CITY_BUILDINGS,
      overheadBoxes: OVERHEAD_BOXES,
      busBoxes: this.busBoxes,
      bonusRings: this.bonusRings,
    };
  }

  sampleGroundY(x, z, holeDef) {
    if (holeDef) {
      const dg = Math.hypot(x - holeDef.pin.x, z - holeDef.pin.z);
      if (dg <= holeDef.greenRadius) return holeDef.pin.y;
    }
    if (x >= 11.5 && x <= 36.0 && z >= -74.5 && z <= -54.5) return 0.28; // Hachiko Plaza
    for (const sw of SIDEWALK_ZONES) {
      if (x >= sw[0] && x <= sw[2] && z >= sw[1] && z <= sw[3]) return sw[4];
    }
    return 0.0;
  }

  sampleSurface(x, z, holeDef) {
    if (holeDef && Math.hypot(x - holeDef.pin.x, z - holeDef.pin.z) <= holeDef.greenRadius) return 'GREEN';
    return this.sampleGroundY(x, z, holeDef) >= 0.16 ? 'SIDEWALK' : 'ASPHALT';
  }
}
